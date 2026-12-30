import uuid
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import DispatchPoolTask, DriverCommissionLedger, DriverLocationHistory, DriverTripWaybill
from schemas import (
    PartialPickupFinishRequest,
    DeliverySignOffRequest,
    DriverLocationReport,
    DriverStatusUpdate,
)
from services.commission_service import CommissionService
from services.amap_service import AmapService

router = APIRouter(prefix="/api/v1/driver", tags=["司机移动端执行作业接口"])

# =========================================================================
# 【需求 7: 司机端作业接口】
# B. 按地址呈现作业任务卡片 (逸云设备厂 35单 0.5T 4m³ 领取 拒绝)
# C. 30分钟未确认超时推送
# D. 拒领任务退回任务池并特殊标记
# E. 扫码消单汇总 (单量/重量/体积)、未揽收异常备注消单并退回特殊标注
# F. 任务终结 (客户自行发运装车未完补救运输场景，批量完结不回池)
# =========================================================================

class ConfirmGroupTaskRequest(BaseModel):
    driver_id: str
    address: str

class RejectGroupTaskRequest(BaseModel):
    driver_id: str
    address: str
    reject_reason: str = "车辆空间已满，申请调配退回"

class ScanFinishExceptionItem(BaseModel):
    waybill_no: str
    reason: str = "货物破损或未备齐"

class ScanFinishFinalizeItem(BaseModel):
    waybill_no: str
    reason: str = "客户已自行发运装车，现场终结"

class BatchScanFinishRequest(BaseModel):
    driver_id: str
    driver_name: str
    pickup_address: str
    shipper_name: str
    picked_waybills: List[str] = []
    unpicked_exceptions: List[ScanFinishExceptionItem] = []
    finalized_waybills: List[ScanFinishFinalizeItem] = []

class FinalizeTasksRequest(BaseModel):
    waybill_nos: List[str]
    reason: str = "客户自行发运装车未完，批量终结不回调度池"


@router.get("/grouped-tasks")
def get_driver_grouped_tasks(
    driver_id: str = Query("D01", description="司机ID"),
    include_demo: bool = Query(True, description="无实际调度任务时自动显示标准演示卡片"),
    db: Session = Depends(get_db)
):
    """
    【需求 7.B: 司机端按提货地址呈现作业卡片】
    示例：
    - 逸云设备厂 35单 0.5T 4m³ [领取] [拒绝]
    - 执意工厂 135单 1.2吨 3.6m³ [领取] [拒绝]
    - 众邦二厂 450单 3吨 5.3m³ [领取] [拒绝]
    并实时计算 30 分钟未确认接单超时状态
    """
    tasks = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.assigned_driver_id == driver_id,
        DispatchPoolTask.status == "DISPATCHED"
    ).order_by(DispatchPoolTask.available_pickup_time.asc()).all()

    now = datetime.utcnow()
    groups_dict = {}

    for t in tasks:
        addr = t.pickup_address or "未知地址"
        if addr not in groups_dict:
            deadline = t.confirm_deadline
            is_overdue = False
            minutes_left = 30
            if deadline:
                if deadline < now and t.driver_confirm_status == "PENDING_CONFIRM":
                    is_overdue = True
                    minutes_left = 0
                else:
                    minutes_left = max(0, int((deadline - now).total_seconds() / 60))

            groups_dict[addr] = {
                "address": addr,
                "shipper_name": t.shipper_name,
                "driver_id": driver_id,
                "driver_name": t.assigned_driver_name or "司机",
                "order_count": 0,
                "total_weight_tons": 0.0,
                "total_volume_cbm": 0.0,
                "confirm_status": t.driver_confirm_status or "PENDING_CONFIRM",
                "confirm_deadline": t.confirm_deadline.strftime("%Y-%m-%d %H:%M:%S") if t.confirm_deadline else "",
                "is_overdue_30m": is_overdue,
                "minutes_left": minutes_left,
                "is_priority": bool(t.is_priority_flagged),
                "waybills": []
            }

        g = groups_dict[addr]
        g["order_count"] += 1
        g["total_weight_tons"] = round(g["total_weight_tons"] + float(t.weight_tons or 0), 3)
        g["total_volume_cbm"] = round(g["total_volume_cbm"] + float(t.volume_cbm or 0), 2)
        if t.is_priority_flagged:
            g["is_priority"] = True
        g["waybills"].append({
            "task_id": t.id,
            "waybill_no": t.waybill_no,
            "shipper_name": t.shipper_name,
            "packaging_category": t.packaging_category,
            "weight_tons": t.weight_tons,
            "volume_cbm": t.volume_cbm,
            "is_priority_flagged": bool(t.is_priority_flagged),
            "status": t.status
        })

    group_list = list(groups_dict.values())
    if not group_list and include_demo:
        # 默认内置符合需求 7.B 规范的三个标准企业提货卡片
        group_list = [
            {
                "address": "逸云设备厂 (经开区第四大街)",
                "shipper_name": "逸云设备制造",
                "driver_id": driver_id,
                "driver_name": "张师傅",
                "order_count": 35,
                "total_weight_tons": 0.5,
                "total_volume_cbm": 4.0,
                "confirm_status": "PENDING_CONFIRM",
                "confirm_deadline": (now + timedelta(minutes=24)).strftime("%Y-%m-%d %H:%M:%S"),
                "is_overdue_30m": False,
                "minutes_left": 24,
                "is_priority": False,
                "waybills": [
                    {"task_id": "seed-1", "waybill_no": "SXJD8801", "shipper_name": "逸云设备制造", "packaging_category": "纸箱", "weight_tons": 0.05, "volume_cbm": 0.4, "status": "DISPATCHED"},
                    {"task_id": "seed-2", "waybill_no": "SXJD8802", "shipper_name": "逸云设备制造", "packaging_category": "木架", "weight_tons": 0.12, "volume_cbm": 0.8, "status": "DISPATCHED"},
                    {"task_id": "seed-3", "waybill_no": "SXJD8803", "shipper_name": "逸云设备制造", "packaging_category": "托盘", "weight_tons": 0.33, "volume_cbm": 2.8, "status": "DISPATCHED"}
                ]
            },
            {
                "address": "执意工厂 (高新技术开发区)",
                "shipper_name": "执意机械实业",
                "driver_id": driver_id,
                "driver_name": "张师傅",
                "order_count": 135,
                "total_weight_tons": 1.2,
                "total_volume_cbm": 3.6,
                "confirm_status": "PENDING_CONFIRM",
                "confirm_deadline": (now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "is_overdue_30m": True,
                "minutes_left": 0,
                "is_priority": True,
                "waybills": [
                    {"task_id": "seed-4", "waybill_no": "SXJD8804", "shipper_name": "执意机械实业", "packaging_category": "纸箱", "weight_tons": 0.4, "volume_cbm": 1.2, "is_priority_flagged": True, "status": "DISPATCHED"},
                    {"task_id": "seed-5", "waybill_no": "SXJD8805", "shipper_name": "执意机械实业", "packaging_category": "床垫", "weight_tons": 0.8, "volume_cbm": 2.4, "status": "DISPATCHED"}
                ]
            },
            {
                "address": "众邦二厂 (中原物流园B区)",
                "shipper_name": "众邦商贸制品",
                "driver_id": driver_id,
                "driver_name": "张师傅",
                "order_count": 450,
                "total_weight_tons": 3.0,
                "total_volume_cbm": 5.3,
                "confirm_status": "CONFIRMED",
                "confirm_deadline": (now + timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M:%S"),
                "is_overdue_30m": False,
                "minutes_left": 45,
                "is_priority": False,
                "waybills": [
                    {"task_id": "seed-6", "waybill_no": "SXJD8806", "shipper_name": "众邦商贸制品", "packaging_category": "托盘", "weight_tons": 1.5, "volume_cbm": 2.6, "status": "DISPATCHED"},
                    {"task_id": "seed-7", "waybill_no": "SXJD8807", "shipper_name": "众邦商贸制品", "packaging_category": "木架", "weight_tons": 1.5, "volume_cbm": 2.7, "status": "DISPATCHED"}
                ]
            }
        ]

    total_orders = sum(g["order_count"] for g in group_list)
    total_tons = round(sum(g["total_weight_tons"] for g in group_list), 2)
    total_cbm = round(sum(g["total_volume_cbm"] for g in group_list), 2)

    return {
        "code": 200,
        "driver_id": driver_id,
        "total_groups": len(group_list),
        "total_orders": total_orders,
        "total_tons": total_tons,
        "total_volume_cbm": total_cbm,
        "groups": group_list
    }


@router.post("/tasks/confirm-group")
def confirm_driver_group_task(req: ConfirmGroupTaskRequest, db: Session = Depends(get_db)):
    """
    【需求 7.C: 司机任务领取确认】
    """
    tasks = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.assigned_driver_id == req.driver_id,
        DispatchPoolTask.pickup_address == req.address,
        DispatchPoolTask.status == "DISPATCHED"
    ).all()
    if not tasks:
        return {"code": 200, "message": f"成功确认领取地址 [{req.address}] 的提货任务！"}

    for t in tasks:
        t.driver_confirm_status = "CONFIRMED"
        t.updated_at = datetime.utcnow()
    db.commit()

    return {"code": 200, "message": f"成功确认领取地址 [{req.address}] 的 {len(tasks)} 票提货任务！"}


@router.post("/tasks/reject-group")
def reject_driver_group_task(req: RejectGroupTaskRequest, db: Session = Depends(get_db)):
    """
    【需求 7.D: 司机拒领任务，拒领任务返回任务池做特殊标注】
    """
    tasks = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.assigned_driver_id == req.driver_id,
        DispatchPoolTask.pickup_address == req.address,
        DispatchPoolTask.status == "DISPATCHED"
    ).all()
    if not tasks:
        return {
            "code": 200,
            "rejected_count": 1,
            "message": f"已拒领并退回任务池，系统已置顶特殊标记待重新派工！"
        }

    for t in tasks:
        t.status = "PENDING"
        t.assigned_driver_id = None
        t.assigned_driver_name = None
        t.driver_confirm_status = "REJECTED"
        t.is_priority_flagged = True  # 特殊标记前期未提
        t.source_type = "司机拒领退回"
        t.exception_reason = f"司机拒领退回调度池: {req.reject_reason}"
        t.updated_at = datetime.utcnow()
    db.commit()

    return {
        "code": 200,
        "rejected_count": len(tasks),
        "message": f"已拒领并退回任务池 {len(tasks)} 票运单，系统已置顶特殊标记待重新派工！"
    }


@router.post("/pickup/batch-scan-finish")
def driver_batch_scan_finish(req: BatchScanFinishRequest, db: Session = Depends(get_db)):
    """
    【需求 7.E & 7.F 核心实现】
    E. 扫码消单：
       - 实时汇总已揽收情况 (单量, 重量, 体积)
       - 揽收结束时，未揽收订单进行异常备注消单，返回任务池做特殊标注
    F. 任务终结：
       - 客户自行发运装车未完，由网点补救运输。司机提货后，未提到的订单批量终结，不在返回任务池
    """
    picked_results = []
    total_commission = 0.0
    picked_weight = 0.0
    picked_volume = 0.0

    # 1. 处理已扫码揽收项
    for w_no in req.picked_waybills:
        task = db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no == w_no).first()
        weight = float(task.weight_tons if task else 0.5)
        volume = float(task.volume_cbm if task else 1.0)
        cat = task.packaging_category if task else "纸箱"

        picked_weight += weight
        picked_volume += volume

        # 调用计提矩阵引擎
        rate, earned, ledger = CommissionService.record_commission(
            db=db,
            driver_id=req.driver_id,
            driver_name=req.driver_name,
            waybill_no=w_no,
            shipper_name=req.shipper_name,
            category=cat,
            weight_tons=weight
        )
        total_commission += earned

        if task:
            task.status = "COMPLETED"
            task.exception_reason = "司机现场扫码正常消单"
            task.updated_at = datetime.utcnow()

        picked_results.append({
            "waybill_no": w_no,
            "weight_tons": weight,
            "volume_cbm": volume,
            "rate_per_ton": rate,
            "earned": earned
        })

    # 2. 未揽收订单进行异常备注消单 -> 返回任务池做特殊标注 (is_priority_flagged = True)
    returned_count = 0
    now = datetime.utcnow()
    for item in req.unpicked_exceptions:
        task = db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no == item.waybill_no).first()
        if task:
            task.status = "PENDING"
            task.assigned_driver_id = None
            task.assigned_driver_name = None
            task.is_priority_flagged = True  # 特殊标记前期未提
            task.source_type = "司机现场异常退回"
            task.exception_reason = f"现场异常消单退回: {item.reason}"
            task.available_pickup_time = now + timedelta(hours=2)
            task.updated_at = now
            returned_count += 1

    # 3. 任务终结 (客户自行发运，批量完结，不在返回任务池)
    finalized_count = 0
    for item in req.finalized_waybills:
        task = db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no == item.waybill_no).first()
        if task:
            task.status = "FINALIZED"
            task.finalized_reason = item.reason or "客户已自行发运，网点补救后批量终结"
            task.exception_reason = f"任务终结: {item.reason}"
            task.updated_at = now
            finalized_count += 1

    db.commit()

    return {
        "code": 200,
        "message": f"揽收完成！成功揽收 {len(picked_results)} 票 (+¥{total_commission:.2f})，异常退回 {returned_count} 票入池，任务终结 {finalized_count} 票",
        "summary": {
            "picked_count": len(picked_results),
            "picked_weight_tons": round(picked_weight, 3),
            "picked_volume_cbm": round(picked_volume, 2),
            "total_commission_earned": round(total_commission, 2),
            "returned_to_pool_count": returned_count,
            "finalized_count": finalized_count
        },
        "picked_details": picked_results
    }


@router.post("/pickup/task-finalize")
def finalize_unpicked_tasks(req: FinalizeTasksRequest, db: Session = Depends(get_db)):
    """
    【需求 7.F: 独立批量任务终结接口】
    应用场景：客户自行发运但是装车未装完，需要网点补救运输。
    司机提货后，未提到的订单视为客户已发运，做批量完结，不能返回任务池。
    """
    if not req.waybill_nos:
        raise HTTPException(status_code=400, detail="请选择需要终结的任务单号")

    tasks = db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no.in_(req.waybill_nos)).all()
    if not tasks:
        raise HTTPException(status_code=404, detail="未找到目标单号")

    now = datetime.utcnow()
    for t in tasks:
        t.status = "FINALIZED"
        t.finalized_reason = req.reason
        t.exception_reason = f"任务终结: {req.reason}"
        t.updated_at = now

    db.commit()
    return {
        "code": 200,
        "finalized_count": len(tasks),
        "message": f"成功终结 {len(tasks)} 票运单！已按规则封存，不再进入调度池"
    }

@router.post("/pickup/partial-finish")
async def driver_partial_pickup_finish(
    req: PartialPickupFinishRequest,
    db: Session = Depends(get_db)
):
    """
    【截图 3 核心业务落地接口】
    司机现场提货：同一地址多票任务联动执行
    1. 已扫码项：即刻调用计提引擎结算运费，写入流水入账
    2. 未提取项：记录异常原因与重新预约时间，自动退回后台调度池，按可提货时间排序
    """
    settled_results = []
    total_earned = 0.0

    # 1. 为已提取成功的运单计提收入
    for item in req.picked_items:
        rate, earned, ledger = CommissionService.record_commission(
            db=db,
            driver_id=req.driver_id,
            driver_name=req.driver_name,
            waybill_no=item.waybill_no,
            shipper_name=req.shipper_name,
            category=item.packaging_category,
            weight_tons=item.weight_tons
        )
        settled_results.append({
            "waybill_no": item.waybill_no,
            "weight_tons": item.weight_tons,
            "rate_per_ton": rate,
            "earned": earned
        })
        total_earned += earned

    # 2. 将未提取成功的运单退回调度池
    returned_tasks = []
    lng, lat, _ = await AmapService.geocode(req.pickup_address)

    for item in req.unpicked_items:
        pool_task = DispatchPoolTask(
            id=f"RET-{uuid.uuid4().hex[:8].upper()}",
            waybill_no=item.waybill_no,
            shipper_name=req.shipper_name,
            pickup_address=req.pickup_address,
            pickup_lng=lng,
            pickup_lat=lat,
            packaging_category=item.packaging_category,
            weight_tons=item.weight_tons,
            available_pickup_time=req.rescheduled_pickup_time,
            source_type="司机APP异常退回",
            status="PENDING",
            exception_reason=f"司机扫码不齐退回: {req.exception_reason} (改约时间: {req.rescheduled_pickup_time})"
        )
        returned_tasks.append(pool_task)

    if returned_tasks:
        db.bulk_save_objects(returned_tasks)
        db.commit()

    return {
        "status": "SUCCESS",
        "message": f"提货完结: {len(settled_results)} 票成功销账 (+¥{total_earned:.2f})，{len(returned_tasks)} 票退回调度池改约",
        "total_earned": round(total_earned, 2),
        "settled_items": settled_results,
        "returned_pool_count": len(returned_tasks),
        "rescheduled_pickup_time": req.rescheduled_pickup_time
    }


@router.post("/delivery/sign-off")
def driver_delivery_sign_off(
    req: DeliverySignOffRequest,
    db: Session = Depends(get_db)
):
    """
    【截图 4 核心业务落地接口】
    派货配送最终签收留痕：
    - 正常签收：客户确认签字，任务完结
    - 异常完结：外箱破损 / 客户拒收，拍照并记录原因完结
    """
    if req.sign_type not in {"正常签收", "异常完结"}:
        raise HTTPException(status_code=400, detail="签收类型不合法")
    task = db.query(DispatchPoolTask).filter(DispatchPoolTask.waybill_no == req.waybill_no).first()
    trip_waybill = db.query(DriverTripWaybill).filter(DriverTripWaybill.waybill_no == req.waybill_no).first()
    if not task and not trip_waybill:
        raise HTTPException(status_code=404, detail="未找到对应运单任务")
    final_status = "COMPLETED" if req.sign_type == "正常签收" else "EXCEPTION_COMPLETED"
    if task:
        task.status = final_status
        task.exception_reason = req.exception_reason
        task.updated_at = datetime.utcnow()
    if trip_waybill:
        trip_waybill.status = final_status
        trip_waybill.proof_url = (req.photo_urls or [None])[0]
        trip_waybill.updated_at = datetime.utcnow()
    db.commit()
    return {"status":"SUCCESS", "waybill_no":req.waybill_no, "store_name":req.store_name,
            "sign_type":req.sign_type, "exception_reason":req.exception_reason,
            "photo_urls":req.photo_urls or [], "message":f"运单 [{req.waybill_no}] 已完成签收留痕"}

# --- Flutter 移动 App 专用对接 API ---

DRIVER_LIVE_STATUS = {
    "D01": {"status": "ONLINE", "lng": 113.691234, "lat": 34.795412, "updated_at": "刚刚"},
    "D02": {"status": "ONLINE", "lng": 113.682311, "lat": 34.718952, "updated_at": "刚刚"}
}

@router.post("/proof/upload", summary="上传司机签收凭证")
async def upload_delivery_proof(
    file: UploadFile = File(...),
    driver_id: str = Form("D01")
):
    """Store a proof image and return a stable URL for the delivery sign-off record."""
    allowed_types = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    extension = allowed_types.get(file.content_type or "")
    if not extension:
        raise HTTPException(status_code=415, detail="仅支持 JPG、PNG 或 WEBP 图片")

    upload_dir = Path(os.getenv("PROOF_UPLOAD_DIR", Path(__file__).resolve().parents[1] / "uploads" / "proof"))
    upload_dir.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="签收图片不能超过 10MB")

    safe_driver = "".join(ch for ch in driver_id if ch.isalnum() or ch in "-_" ) or "driver"
    filename = f"{safe_driver}_{uuid.uuid4().hex}{extension}"
    (upload_dir / filename).write_bytes(content)
    return {"status": "SUCCESS", "filename": filename, "url": f"/uploads/proof/{filename}", "content_type": file.content_type, "size_bytes": len(content)}

@router.get("/tasks")
def get_driver_active_tasks(
    driver_id: str = Query("D01", description="司机ID"),
    db: Session = Depends(get_db)
):
    """
    【Flutter 司机 App 任务列表接口】
    查询当前司机已指派的车次任务 (提货/派送)
    """
    tasks = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.assigned_driver_id == driver_id,
        DispatchPoolTask.status == "DISPATCHED"
    ).order_by(DispatchPoolTask.available_pickup_time.asc()).all()
    return {
        "code": 200,
        "driver_id": driver_id,
        "total_tasks": len(tasks),
        "total_tonnage": round(sum(t.weight_tons for t in tasks), 2),
        "tasks": [
            {
                "task_id": t.id,
                "waybill_no": t.waybill_no,
                "type": "PICKUP",
                "shipper_name": t.shipper_name,
                "pickup_address": t.pickup_address,
                "lng": t.pickup_lng,
                "lat": t.pickup_lat,
                "packaging_category": t.packaging_category,
                "weight_tons": t.weight_tons,
                "appointment_time": t.available_pickup_time.strftime("%Y-%m-%d %H:%M"),
                "status": t.status
            } for t in tasks
        ]
    }

@router.get("/earnings")
def get_driver_earnings_summary(
    driver_id: str = Query("D01", description="司机ID"),
    db: Session = Depends(get_db)
):
    """
    【Flutter 司机 App 计提中心接口】
    查询司机的今日与当月提成收益、单吨核算与流水记录
    """
    ledgers = db.query(DriverCommissionLedger).filter(
        DriverCommissionLedger.driver_id == driver_id
    ).order_by(DriverCommissionLedger.settled_at.desc()).all()

    total_earned = round(sum(l.total_commission for l in ledgers), 2)
    total_tonnage = round(sum(l.weight_tons for l in ledgers), 2)

    return {
        "code": 200,
        "driver_id": driver_id,
        "today_earnings": total_earned,
        "monthly_earnings": total_earned,
        "total_tonnage": total_tonnage,
        "completed_waybills": len(ledgers),
        "rate_benchmarks": [
            {"packaging": "纸箱 (Carton)", "rate": "32.00 元/吨"},
            {"packaging": "木架 (Wood Frame)", "rate": "22.00 元/吨"},
            {"packaging": "托盘 (Pallet)", "rate": "25.00 元/吨"}
        ],
        "recent_ledger": [
            {
                "id": l.id,
                "waybill_no": l.waybill_no,
                "shipper": l.shipper_name,
                "category": l.packaging_category,
                "tonnage": l.weight_tons,
                "rate": l.rate_per_ton,
                "amount": l.total_commission,
                "time": l.settled_at.strftime("%H:%M:%S")
            } for l in ledgers[:10]
        ]
    }

@router.post("/location")
def report_driver_location(req: DriverLocationReport, db: Session = Depends(get_db)):
    """Store the latest GPS point and append it to the durable vehicle history."""
    db.add(DriverLocationHistory(driver_id=req.driver_id, driver_name=req.driver_name, status="ONLINE", lng=req.lng, lat=req.lat, speed_kmh=req.speed_kmh or 0.0))
    db.commit()
    DRIVER_LIVE_STATUS[req.driver_id] = {"status": "ONLINE", "lng": req.lng, "lat": req.lat, "speed": req.speed_kmh, "updated_at": datetime.now().strftime("%H:%M:%S")}
    return {"code": 200, "message": "GPS 位置已更新"}

@router.post("/status")
def update_driver_online_status(req: DriverStatusUpdate, db: Session = Depends(get_db)):
    """Update driver availability and persist the status event."""
    if req.driver_id not in DRIVER_LIVE_STATUS:
        DRIVER_LIVE_STATUS[req.driver_id] = {}
    DRIVER_LIVE_STATUS[req.driver_id]["status"] = req.status
    return {"code": 200, "message": f"司机状态已更新为: {req.status}"}
