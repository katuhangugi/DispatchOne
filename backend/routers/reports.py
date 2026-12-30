import io
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import DispatchPoolTask, DriverCommissionLedger, CustomerAddress, User

router = APIRouter(prefix="/api/v1/reports", tags=["运营与财务报表中心"])

@router.get("/daily-exceptions")
def get_daily_exceptions_report(
    date: Optional[str] = Query(None, description="查询日期 (YYYY-MM-DD)，默认为今日"),
    db: Session = Depends(get_db)
):
    """
    【需求 9.A: 当日提货异常明细单汇总】
    汇总当日发生异常消单、拒领退回、调度剔除或前期应提未提的异常订单明细
    """
    query = db.query(DispatchPoolTask).filter(
        (DispatchPoolTask.source_type.ilike("%异常%")) |
        (DispatchPoolTask.source_type.ilike("%退回%")) |
        (DispatchPoolTask.exception_reason.ilike("%异常%")) |
        (DispatchPoolTask.exception_reason.ilike("%拒领%")) |
        (DispatchPoolTask.is_priority_flagged == True) |
        (DispatchPoolTask.status.in_(["REMOVED", "FINALIZED"]))
    )

    tasks = query.order_by(DispatchPoolTask.updated_at.desc()).all()
    rows = []
    for t in tasks:
        rows.append({
            "task_id": t.id,
            "waybill_no": t.waybill_no,
            "shipper_name": t.shipper_name,
            "pickup_address": t.pickup_address,
            "packaging_category": t.packaging_category,
            "weight_tons": t.weight_tons,
            "volume_cbm": t.volume_cbm,
            "assigned_driver": t.assigned_driver_name or "未分配",
            "source_type": t.source_type,
            "status": t.status,
            "is_priority_flagged": bool(t.is_priority_flagged),
            "exception_reason": t.exception_reason or "无备注",
            "finalized_reason": t.finalized_reason or "",
            "updated_at": t.updated_at.strftime("%Y-%m-%d %H:%M:%S") if t.updated_at else ""
        })

    return {
        "code": 200,
        "query_date": date or datetime.now().strftime("%Y-%m-%d"),
        "total_exceptions": len(rows),
        "data": rows
    }


@router.get("/daily-completion")
def get_daily_completion_report(
    date: Optional[str] = Query(None, description="查询日期 (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    【需求 9.B: 当日提货完成报表】
    统计提货销账完成的单量、总重量(吨)、总体积(方)与提成发放总额
    """
    completed_tasks = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.status == "COMPLETED"
    ).order_by(DispatchPoolTask.updated_at.desc()).all()

    total_orders = len(completed_tasks)
    total_weight = round(sum(t.weight_tons for t in completed_tasks), 3)
    total_volume = round(sum(t.volume_cbm for t in completed_tasks), 2)

    # 关联提成支出
    total_comm = db.query(func.sum(DriverCommissionLedger.total_commission)).scalar() or 0.0

    items = []
    for t in completed_tasks:
        items.append({
            "waybill_no": t.waybill_no,
            "shipper_name": t.shipper_name,
            "pickup_address": t.pickup_address,
            "packaging_category": t.packaging_category,
            "weight_tons": t.weight_tons,
            "volume_cbm": t.volume_cbm,
            "driver_name": t.assigned_driver_name or "已揽收司机",
            "completed_at": t.updated_at.strftime("%Y-%m-%d %H:%M:%S") if t.updated_at else "",
            "remark": t.exception_reason or "正常揽收完成"
        })

    return {
        "code": 200,
        "query_date": date or datetime.now().strftime("%Y-%m-%d"),
        "summary": {
            "total_orders": total_orders,
            "total_weight_tons": total_weight,
            "total_volume_cbm": total_volume,
            "total_commission_paid": round(float(total_comm), 2)
        },
        "data": items
    }


@router.get("/driver-commission")
def get_driver_commission_report(
    driver_id: Optional[str] = None,
    packaging: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    【需求 9.C: 司机提成报表】
    实时显示按包装类型(木/纸/托/床)与客户阶梯(大/中/小)核算的运单提成流水与司机账目汇总
    """
    query = db.query(DriverCommissionLedger)
    if driver_id and driver_id != "ALL":
        query = query.filter(DriverCommissionLedger.driver_id == driver_id)
    if packaging and packaging != "ALL":
        query = query.filter(DriverCommissionLedger.packaging_category.ilike(f"%{packaging.strip()}%"))

    ledgers = query.order_by(DriverCommissionLedger.settled_at.desc()).all()

    # 司机分组汇总
    driver_summary = {}
    for l in ledgers:
        did = l.driver_id
        if did not in driver_summary:
            driver_summary[did] = {
                "driver_id": did,
                "driver_name": l.driver_name,
                "order_count": 0,
                "total_tonnage": 0.0,
                "total_commission": 0.0
            }
        ds = driver_summary[did]
        ds["order_count"] += 1
        ds["total_tonnage"] = round(ds["total_tonnage"] + l.weight_tons, 3)
        ds["total_commission"] = round(ds["total_commission"] + l.total_commission, 2)

    details = []
    for l in ledgers:
        details.append({
            "id": l.id,
            "driver_id": l.driver_id,
            "driver_name": l.driver_name,
            "waybill_no": l.waybill_no,
            "shipper_name": l.shipper_name,
            "packaging_category": l.packaging_category,
            "weight_tons": l.weight_tons,
            "rate_per_ton": l.rate_per_ton,
            "total_commission": l.total_commission,
            "status": l.status,
            "settled_at": l.settled_at.strftime("%Y-%m-%d %H:%M:%S") if l.settled_at else ""
        })

    return {
        "code": 200,
        "total_amount": round(sum(l.total_commission for l in ledgers), 2),
        "total_tonnage": round(sum(l.weight_tons for l in ledgers), 3),
        "total_waybills": len(ledgers),
        "driver_summary": list(driver_summary.values()),
        "details": details
    }


@router.get("/period-details")
def get_period_operational_details(
    start_date: Optional[str] = Query(None, description="起始日期 (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="截止日期 (YYYY-MM-DD)"),
    status: Optional[str] = Query(None, description="订单状态过滤"),
    search: Optional[str] = Query(None, description="运单/客户/地址关键字"),
    db: Session = Depends(get_db)
):
    """
    【需求 9.D: 调取阶段时间内作业明细】
    支持按时间段调取运输作业全过程明细清单
    """
    query = db.query(DispatchPoolTask)
    if status and status != "ALL":
        query = query.filter(DispatchPoolTask.status == status)
    if search:
        kw = f"%{search.strip()}%"
        query = query.filter(
            (DispatchPoolTask.waybill_no.ilike(kw)) |
            (DispatchPoolTask.shipper_name.ilike(kw)) |
            (DispatchPoolTask.pickup_address.ilike(kw)) |
            (DispatchPoolTask.assigned_driver_name.ilike(kw))
        )

    tasks = query.order_by(DispatchPoolTask.updated_at.desc()).all()

    # 日期区间过滤
    if start_date:
        try:
            s_dt = datetime.strptime(start_date, "%Y-%m-%d")
            tasks = [t for t in tasks if t.updated_at and t.updated_at >= s_dt]
        except ValueError:
            pass
    if end_date:
        try:
            e_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            tasks = [t for t in tasks if t.updated_at and t.updated_at <= e_dt]
        except ValueError:
            pass

    res = []
    for t in tasks:
        res.append({
            "task_id": t.id,
            "waybill_no": t.waybill_no,
            "shipper_name": t.shipper_name,
            "pickup_address": t.pickup_address,
            "packaging_category": t.packaging_category,
            "weight_tons": t.weight_tons,
            "volume_cbm": t.volume_cbm,
            "branch_store_name": t.branch_store_name or "顺心总店",
            "biller_name": t.biller_name or "",
            "assigned_driver": t.assigned_driver_name or "未分配",
            "status": t.status,
            "source_type": t.source_type,
            "is_priority_flagged": bool(t.is_priority_flagged),
            "exception_reason": t.exception_reason or "",
            "finalized_reason": t.finalized_reason or "",
            "available_pickup_time": t.available_pickup_time.strftime("%Y-%m-%d %H:%M") if t.available_pickup_time else "",
            "updated_at": t.updated_at.strftime("%Y-%m-%d %H:%M:%S") if t.updated_at else ""
        })

    return {
        "code": 200,
        "total_records": len(res),
        "data": res
    }


@router.get("/period-details/export")
def export_period_details_excel(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    【需求 9.D: 阶段时间作业明细一键导出 Excel】
    """
    data = get_period_operational_details(
        start_date=start_date,
        end_date=end_date,
        status=status,
        search=None,
        db=db
    )["data"]

    export_rows = []
    status_map = {
        "PENDING": "待调度",
        "DISPATCHED": "已派工待接单",
        "COMPLETED": "提货完结",
        "FINALIZED": "任务终结(不回池)",
        "REMOVED": "从调度池删减"
    }
    for item in data:
        export_rows.append({
            "运单号": item["waybill_no"],
            "客户名称": item["shipper_name"],
            "提货地址": item["pickup_address"],
            "品类": item["packaging_category"],
            "重量(吨)": item["weight_tons"],
            "体积(方)": item["volume_cbm"],
            "承运司机": item["assigned_driver"],
            "作业状态": status_map.get(item["status"], item["status"]),
            "来源方式": item["source_type"],
            "是否优先标记单": "★是" if item["is_priority_flagged"] else "否",
            "预约可提货时间": item["available_pickup_time"],
            "业务备注/异常记录": item["exception_reason"],
            "更新时间": item["updated_at"]
        })

    df = pd.DataFrame(export_rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="作业明细报表")
    output.seek(0)

    filename = f"DispatchOne_Operation_Report_{datetime.now().strftime('%Y%m%d%H%M')}.xlsx"
    headers = {
        "Content-Disposition": f"attachment; filename={filename}"
    }
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers
    )

