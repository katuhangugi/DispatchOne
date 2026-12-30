import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from database import get_db
from models import CustomerAddress, DispatchPoolTask, DriverBindingRule, DriverLocationHistory, DriverTrip, DriverTripStop, DriverTripWaybill, User, WebhookEvent
from services.amap_service import AmapService

router = APIRouter(tags=["客户、Webhook、车辆与车次"])

class AddressRequest(BaseModel):
    customer_code: str = ""
    customer_name: str
    alias: str = "默认地址"
    address: str
    contact_name: str = ""
    contact_phone: str = ""
    city: str = "郑州"
    lng: Optional[float] = None
    lat: Optional[float] = None
    geocode: bool = True
    driver_id: Optional[str] = None
    driver_name: Optional[str] = None

class DriverBindingRequest(BaseModel):
    rule_type: str = "CUSTOMER"  # "CUSTOMER" (按客户关联) 或 "ADDRESS" (按提货地址关联)
    target_key: str              # 客户名称 或 地址关键字
    driver_id: str
    driver_name: str
    vehicle_plate: Optional[str] = ""
    contact_phone: Optional[str] = ""
    is_active: bool = True
    remark: Optional[str] = ""

class WebhookOrder(BaseModel):
    event_id: str
    order: Dict[str, Any] = Field(default_factory=dict)

class TripBuildRequest(BaseModel):
    driver_id: str
    driver_name: str = ""

class StopCompleteRequest(BaseModel):
    status: str
    exception_reason: str = ""
    rescheduled_at: Optional[datetime] = None


def _address_json(row: CustomerAddress):
    return {
        "id": row.id,
        "customer_code": row.customer_code,
        "customer_name": row.customer_name,
        "alias": row.alias,
        "address": row.address,
        "contact_name": row.contact_name,
        "contact_phone": row.contact_phone,
        "city": row.city,
        "lng": row.lng,
        "lat": row.lat,
        "formatted_address": row.formatted_address,
        "geocode_status": row.geocode_status,
        "geocode_source": row.geocode_source,
        "driver_id": row.driver_id,
        "driver_name": row.driver_name,
        "updated_at": row.updated_at
    }

@router.get("/api/v1/ops/customers/addresses")
def list_customer_addresses(search: str = "", status: str = "all", db: Session = Depends(get_db)):
    rows = db.query(CustomerAddress).order_by(CustomerAddress.updated_at.desc()).all()
    if search.strip():
        q = search.strip().lower()
        rows = [r for r in rows if q in " ".join([r.customer_name or "", r.alias or "", r.address or "", r.contact_name or ""]).lower()]
    if status in {"located", "pending"}:
        rows = [r for r in rows if (r.geocode_status == "RESOLVED") == (status == "located")]
    return {"addresses": [_address_json(r) for r in rows]}

@router.post("/api/v1/ops/customers/addresses")
async def create_customer_address(req: AddressRequest, db: Session = Depends(get_db)):
    lng, lat, formatted, source = req.lng, req.lat, req.address, "MANUAL"
    if req.geocode and (lng is None or lat is None):
        lng, lat, formatted = await AmapService.geocode(req.address, req.city or "郑州")
        source = "AMAP" if os.getenv("AMAP_KEY", "mock_key_for_dev") != "mock_key_for_dev" else "FALLBACK"
    row = CustomerAddress(
        id=f"ADDR-{uuid.uuid4().hex[:12].upper()}",
        customer_code=req.customer_code.strip() or f"CUS-{uuid.uuid4().hex[:6].upper()}",
        customer_name=req.customer_name.strip(),
        alias=req.alias.strip(),
        address=req.address.strip(),
        contact_name=req.contact_name.strip(),
        contact_phone=req.contact_phone.strip(),
        city=req.city.strip(),
        lng=lng,
        lat=lat,
        formatted_address=formatted,
        geocode_status="RESOLVED" if lng is not None and lat is not None else "PENDING",
        geocode_source=source,
        driver_id=req.driver_id.strip() if req.driver_id else None,
        driver_name=req.driver_name.strip() if req.driver_name else None
    )
    db.add(row); db.commit(); db.refresh(row)
    return {"status": "SUCCESS", "address": _address_json(row)}

@router.put("/api/v1/ops/customers/addresses/{address_id}")
async def update_customer_address(address_id: str, req: AddressRequest, db: Session = Depends(get_db)):
    row = db.query(CustomerAddress).filter(CustomerAddress.id == address_id).first()
    if not row: raise HTTPException(404, "地址不存在")
    changed_address = row.address != req.address.strip()
    for field in ("customer_code", "customer_name", "alias", "address", "contact_name", "contact_phone", "city"):
        setattr(row, field, getattr(req, field).strip())
    if req.driver_id is not None:
        row.driver_id = req.driver_id.strip() if req.driver_id else None
    if req.driver_name is not None:
        row.driver_name = req.driver_name.strip() if req.driver_name else None
    if req.lng is not None and req.lat is not None:
        row.lng, row.lat, row.geocode_status, row.geocode_source = req.lng, req.lat, "RESOLVED", "MANUAL"
    elif changed_address and req.geocode:
        row.lng, row.lat, row.formatted_address = await AmapService.geocode(row.address, row.city or "郑州")
        row.geocode_status = "RESOLVED"; row.geocode_source = "AMAP" if os.getenv("AMAP_KEY", "mock_key_for_dev") != "mock_key_for_dev" else "FALLBACK"
    db.commit(); db.refresh(row)
    return {"status": "SUCCESS", "address": _address_json(row)}

@router.delete("/api/v1/ops/customers/addresses/{address_id}")
def delete_customer_address(address_id: str, db: Session = Depends(get_db)):
    row = db.query(CustomerAddress).filter(CustomerAddress.id == address_id).first()
    if not row: raise HTTPException(404, "地址不存在")
    db.delete(row); db.commit()
    return {"status": "SUCCESS", "message": "地址已成功删除"}


# =========================================================================
# 【需求 4: 司机管理规则】
# A. 建立提货地址与司机的关联关系
# B. 支持按客户关联司机、按揽件地址关联司机两种方式
# =========================================================================

@router.get("/api/v1/ops/driver-bindings")
def list_driver_bindings(
    rule_type: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DriverBindingRule)
    if rule_type and rule_type != "ALL":
        query = query.filter(DriverBindingRule.rule_type == rule_type)
    if search:
        kw = f"%{search.strip()}%"
        query = query.filter(
            (DriverBindingRule.target_key.ilike(kw)) |
            (DriverBindingRule.driver_name.ilike(kw)) |
            (DriverBindingRule.vehicle_plate.ilike(kw))
        )
    rules = query.order_by(DriverBindingRule.created_at.desc()).all()
    return {
        "code": 200,
        "total": len(rules),
        "data": [
            {
                "id": r.id,
                "rule_type": r.rule_type,
                "target_key": r.target_key,
                "driver_id": r.driver_id,
                "driver_name": r.driver_name,
                "vehicle_plate": r.vehicle_plate,
                "contact_phone": r.contact_phone,
                "is_active": r.is_active,
                "remark": r.remark,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
                "updated_at": r.updated_at.strftime("%Y-%m-%d %H:%M") if r.updated_at else ""
            } for r in rules
        ]
    }

@router.post("/api/v1/ops/driver-bindings")
def create_driver_binding(req: DriverBindingRequest, db: Session = Depends(get_db)):
    target = req.target_key.strip()
    if not target or not req.driver_id.strip() or not req.driver_name.strip():
        raise HTTPException(status_code=400, detail="关联目标、司机ID与司机姓名不能为空")
    
    rule = DriverBindingRule(
        id=f"RUL-{uuid.uuid4().hex[:8].upper()}",
        rule_type=req.rule_type.upper(),
        target_key=target,
        driver_id=req.driver_id.strip(),
        driver_name=req.driver_name.strip(),
        vehicle_plate=req.vehicle_plate.strip() if req.vehicle_plate else "",
        contact_phone=req.contact_phone.strip() if req.contact_phone else "",
        is_active=req.is_active,
        remark=req.remark.strip() if req.remark else ""
    )
    db.add(rule); db.commit(); db.refresh(rule)
    return {"code": 200, "message": "司机绑定规则创建成功", "data": {"id": rule.id}}

@router.put("/api/v1/ops/driver-bindings/{rule_id}")
def update_driver_binding(rule_id: str, req: DriverBindingRequest, db: Session = Depends(get_db)):
    rule = db.query(DriverBindingRule).filter(DriverBindingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    rule.rule_type = req.rule_type.upper()
    rule.target_key = req.target_key.strip()
    rule.driver_id = req.driver_id.strip()
    rule.driver_name = req.driver_name.strip()
    rule.vehicle_plate = req.vehicle_plate.strip() if req.vehicle_plate else ""
    rule.contact_phone = req.contact_phone.strip() if req.contact_phone else ""
    rule.is_active = req.is_active
    rule.remark = req.remark.strip() if req.remark else ""
    rule.updated_at = datetime.utcnow()
    db.commit()
    return {"code": 200, "message": "司机绑定规则已更新"}

@router.delete("/api/v1/ops/driver-bindings/{rule_id}")
def delete_driver_binding(rule_id: str, db: Session = Depends(get_db)):
    rule = db.query(DriverBindingRule).filter(DriverBindingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    db.delete(rule); db.commit()
    return {"code": 200, "message": "司机绑定规则已删除"}

@router.post("/api/v1/webhooks/shunxin/orders")
def receive_shunxin_order(req: WebhookOrder, db: Session = Depends(get_db), x_webhook_secret: Optional[str] = Header(None)):
    expected = os.getenv("SHUNXIN_WEBHOOK_SECRET", "")
    if expected and x_webhook_secret != expected: raise HTTPException(401, "Webhook签名无效")
    existing = db.query(WebhookEvent).filter(WebhookEvent.event_id == req.event_id).first()
    if existing: return {"status": "DUPLICATE", "event_id": req.event_id, "message": "事件已处理，未重复建单"}
    order = req.order; waybill = str(order.get("waybill_no") or order.get("waybillNo") or "").strip()
    customer = str(order.get("shipper_name") or order.get("customer_name") or order.get("shipper") or "未知客户").strip()
    address = str(order.get("pickup_address") or order.get("pickupAddress") or "").strip()
    if not waybill or not address: raise HTTPException(400, "Webhook订单缺少运单号或提货地址")
    event = WebhookEvent(event_id=req.event_id, source="SHUNXIN", payload_json=json.dumps(order, ensure_ascii=False), status="PROCESSING")
    db.add(event); db.flush()
    existing_addr = db.query(CustomerAddress).filter(CustomerAddress.customer_name == customer, CustomerAddress.address == address).first()
    if not existing_addr:
        lng, lat, formatted = AmapService.geocode(address, str(order.get("city") or "郑州"))
        existing_addr = CustomerAddress(id=f"ADDR-{uuid.uuid4().hex[:12].upper()}", customer_code=str(order.get("customer_code") or f"CUS-{uuid.uuid4().hex[:6].upper()}"), customer_name=customer, alias=str(order.get("address_alias") or "顺心同步地址"), address=address, contact_name=str(order.get("contact_name") or ""), contact_phone=str(order.get("contact_phone") or ""), city=str(order.get("city") or "郑州"), lng=lng, lat=lat, formatted_address=formatted, geocode_status="RESOLVED", geocode_source="AMAP" if os.getenv("AMAP_KEY", "mock_key_for_dev") != "mock_key_for_dev" else "FALLBACK")
        db.add(existing_addr)
    pickup_time = order.get("available_pickup_time") or order.get("pickup_time")
    try: pickup_dt = datetime.fromisoformat(str(pickup_time).replace("Z", "+00:00")) if pickup_time else datetime.utcnow() + timedelta(hours=2)
    except ValueError: pickup_dt = datetime.utcnow() + timedelta(hours=2)
    task = DispatchPoolTask(id=f"SX-{waybill}", waybill_no=waybill, shipper_name=customer, pickup_address=address, pickup_lat=existing_addr.lat, pickup_lng=existing_addr.lng, packaging_category=str(order.get("packaging_category") or order.get("category") or "纸箱"), weight_tons=float(order.get("weight_tons") or order.get("weight") or 0), available_pickup_time=pickup_dt, source_type="顺心Webhook", status="PENDING")
    if not db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no == waybill).first(): db.add(task)
    event.status = "PROCESSED"; event.processed_at = datetime.utcnow(); db.commit()
    return {"status": "SUCCESS", "event_id": req.event_id, "waybill_no": waybill, "address_id": existing_addr.id, "task_id": task.id}

@router.get("/api/v1/ops/vehicles")
def list_vehicles(db: Session = Depends(get_db)):
    latest = {}
    for row in db.query(DriverLocationHistory).order_by(DriverLocationHistory.recorded_at.desc()).all():
        latest.setdefault(row.driver_id, row)
    return {"vehicles": [{"driver_id": driver_id, "driver_name": row.driver_name, "status": row.status, "lng": row.lng, "lat": row.lat, "speed_kmh": row.speed_kmh, "updated_at": row.recorded_at} for driver_id, row in latest.items()]}

@router.get("/api/v1/ops/vehicles/{driver_id}/history")
def vehicle_history(driver_id: str, limit: int = Query(100, le=1000), db: Session = Depends(get_db)):
    rows = db.query(DriverLocationHistory).filter(DriverLocationHistory.driver_id == driver_id).order_by(DriverLocationHistory.recorded_at.desc()).limit(limit).all()
    return {"driver_id": driver_id, "history": [{"lng": r.lng, "lat": r.lat, "speed_kmh": r.speed_kmh, "status": r.status, "recorded_at": r.recorded_at} for r in rows]}

@router.post("/api/v1/ops/trips/build")
def build_driver_trip(req: TripBuildRequest, db: Session = Depends(get_db)):
    active = db.query(DriverTrip).filter(DriverTrip.driver_id == req.driver_id, DriverTrip.status.in_(["ASSIGNED", "IN_PROGRESS"])).first()
    if active: return {"status": "EXISTS", "trip_id": active.id}
    tasks = db.query(DispatchPoolTask).filter(DispatchPoolTask.assigned_driver_id == req.driver_id, DispatchPoolTask.status == "DISPATCHED").order_by(DispatchPoolTask.available_pickup_time.asc()).all()
    if not tasks: raise HTTPException(404, "该司机没有已派工任务")
    trip = DriverTrip(id=f"TRIP-{uuid.uuid4().hex[:10].upper()}", driver_id=req.driver_id, driver_name=req.driver_name, status="ASSIGNED")
    db.add(trip); groups = {}
    for task in tasks:
        key = (task.pickup_address, "PICKUP")
        if key not in groups:
            stop = DriverTripStop(id=f"STOP-{uuid.uuid4().hex[:10].upper()}", trip_id=trip.id, sequence=len(groups)+1, stop_type="PICKUP", customer_name=task.shipper_name, address=task.pickup_address, lng=task.pickup_lng, lat=task.pickup_lat, appointment_time=task.available_pickup_time, status="PENDING")
            db.add(stop); groups[key] = stop
        db.flush(); db.add(DriverTripWaybill(stop_id=groups[key].id, waybill_no=task.waybill_no, weight_tons=task.weight_tons, packaging_category=task.packaging_category))
    db.commit(); return {"status": "SUCCESS", "trip_id": trip.id}

@router.get("/api/v1/driver/trips")
def list_driver_trips(driver_id: str = Query(...), db: Session = Depends(get_db)):
    trips = db.query(DriverTrip).filter(DriverTrip.driver_id == driver_id, DriverTrip.status != "COMPLETED").order_by(DriverTrip.created_at.desc()).all()
    if not trips and db.query(DispatchPoolTask).filter(DispatchPoolTask.assigned_driver_id == driver_id, DispatchPoolTask.status == "DISPATCHED").first():
        build_driver_trip(TripBuildRequest(driver_id=driver_id), db)
        trips = db.query(DriverTrip).filter(DriverTrip.driver_id == driver_id, DriverTrip.status != "COMPLETED").order_by(DriverTrip.created_at.desc()).all()
    return {"trips": [{"id": t.id, "driver_id": t.driver_id, "driver_name": t.driver_name, "status": t.status, "stops": _trip_stops(t.id, db)} for t in trips]}

def _trip_stops(trip_id, db):
    stops = db.query(DriverTripStop).filter(DriverTripStop.trip_id == trip_id).order_by(DriverTripStop.sequence.asc()).all()
    return [{"id": s.id, "sequence": s.sequence, "stop_type": s.stop_type, "customer_name": s.customer_name, "address": s.address, "lng": s.lng, "lat": s.lat, "appointment_time": s.appointment_time, "status": s.status, "waybills": [{"waybill_no": w.waybill_no, "weight_tons": w.weight_tons, "packaging_category": w.packaging_category, "status": w.status, "proof_url": w.proof_url} for w in db.query(DriverTripWaybill).filter(DriverTripWaybill.stop_id == s.id).all()]} for s in stops]

@router.post("/api/v1/driver/trips/{trip_id}/waybills/{waybill_no}/scan")
def scan_trip_waybill(trip_id: str, waybill_no: str, db: Session = Depends(get_db)):
    stop = db.query(DriverTripStop).filter(DriverTripStop.trip_id == trip_id).first()
    row = db.query(DriverTripWaybill).join(DriverTripStop, DriverTripWaybill.stop_id == DriverTripStop.id).filter(DriverTripStop.trip_id == trip_id, DriverTripWaybill.waybill_no == waybill_no).first()
    if not row: raise HTTPException(404, "运单不属于当前车次")
    row.status = "SCANNED"; db.commit(); return {"status": "SUCCESS", "waybill_no": waybill_no}

@router.post("/api/v1/driver/trips/{trip_id}/stops/{stop_id}/complete")
def complete_trip_stop(trip_id: str, stop_id: str, req: StopCompleteRequest, db: Session = Depends(get_db)):
    stop = db.query(DriverTripStop).filter(DriverTripStop.id == stop_id, DriverTripStop.trip_id == trip_id).first()
    if not stop: raise HTTPException(404, "车次地址不存在")
    stop.status = req.status; stop.exception_reason = req.exception_reason; stop.rescheduled_at = req.rescheduled_at
    if req.status == "COMPLETED":
        db.query(DriverTripWaybill).filter(DriverTripWaybill.stop_id == stop_id).update({"status": "COMPLETED"})
    trip = db.query(DriverTrip).filter(DriverTrip.id == trip_id).first()
    if trip: trip.status = "COMPLETED" if all(s.status == "COMPLETED" for s in db.query(DriverTripStop).filter(DriverTripStop.trip_id == trip_id).all()) else "IN_PROGRESS"
    db.commit(); return {"status": "SUCCESS", "trip_status": trip.status if trip else "IN_PROGRESS"}



@router.post("/api/v1/ops/routes/drive")
async def plan_driving_route(points: list[dict]):
    coordinates = []
    for point in points:
        try:
            coordinates.append((float(point["lng"]), float(point["lat"])))
        except (KeyError, TypeError, ValueError):
            raise HTTPException(400, "路线点必须包含有效的 lng 和 lat")
    return await AmapService.driving_route(coordinates)
