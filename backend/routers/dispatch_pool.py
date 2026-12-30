import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import DispatchPoolTask, DriverBindingRule, CustomerAddress
from schemas import (
    TaskCreate,
    TaskResponse,
    BatchRemoveRequest,
    RescheduleRequest,
    DispatchDriverRequest,
)
from services.amap_service import AmapService

router = APIRouter(prefix="/api/v1/dispatch-pool", tags=["调度任务池 (含删减与改约端口)"])

class BatchDispatchReq(BaseModel):
    task_ids: List[str]
    driver_id: str
    driver_name: str

class AutoDispatchReq(BaseModel):
    use_rules: bool = True
    prioritize_flagged: bool = True

@router.get("/tasks", response_model=List[TaskResponse])
def get_dispatch_pool_tasks(
    status: Optional[str] = Query("PENDING", description="状态过滤: PENDING, DISPATCHED, REMOVED, ALL"),
    search: Optional[str] = Query(None, description="搜索关键词 (运单号/客户/地址)"),
    address_filter: Optional[str] = Query(None, description="快速按地址筛选"),
    only_flagged: Optional[bool] = Query(False, description="仅显示标记优先订单"),
    db: Session = Depends(get_db)
):
    """
    获取调度池任务列表
    ★ 核心设计：标记订单(前期应提未提单)置顶，其后强制按可提货时间正序排列
    """
    query = db.query(DispatchPoolTask)
    
    if status != "ALL":
        query = query.filter(DispatchPoolTask.status == status)

    if only_flagged:
        query = query.filter(DispatchPoolTask.is_priority_flagged == True)

    if address_filter and address_filter.strip():
        query = query.filter(DispatchPoolTask.pickup_address.ilike(f"%{address_filter.strip()}%"))

    if search:
        kw = f"%{search.strip()}%"
        query = query.filter(
            (DispatchPoolTask.waybill_no.ilike(kw)) |
            (DispatchPoolTask.shipper_name.ilike(kw)) |
            (DispatchPoolTask.pickup_address.ilike(kw))
        )

    # 标记订单置顶优先，其次按可提货时间严格正序
    tasks = query.order_by(
        DispatchPoolTask.is_priority_flagged.desc(),
        DispatchPoolTask.available_pickup_time.asc()
    ).all()
    return tasks


@router.delete("/tasks/{task_id}")
def remove_single_task_from_pool(task_id: str, db: Session = Depends(get_db)):
    """
    【上线需求 1: 调度池删减端口】
    当提货异常、单号录错、或货主临时退单时，从待调度池彻底删减该任务
    """
    task = db.query(DispatchPoolTask).filter(DispatchPoolTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")

    # 标记为 REMOVED（逻辑移出，防止污染后续算路匹配）
    task.status = "REMOVED"
    task.exception_reason = (task.exception_reason or "") + " [调度员手动从调度池剔除]"
    db.commit()

    return {
        "status": "SUCCESS",
        "message": f"运单 [{task.waybill_no}] 已成功从调度池删减移出",
        "task_id": task_id
    }


@router.post("/batch-remove")
def batch_remove_tasks_from_pool(req: BatchRemoveRequest, db: Session = Depends(get_db)):
    """
    【上线需求 1: 批量删减端口】
    批量勾选多个异常/废弃单号一键移出调度池
    """
    if not req.task_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个需要删减的任务")

    updated_count = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.id.in_(req.task_ids)
    ).update(
        {
            DispatchPoolTask.status: "REMOVED",
            DispatchPoolTask.exception_reason: DispatchPoolTask.exception_reason + " [调度员批量删减]"
        },
        synchronize_session=False
    )
    db.commit()

    return {
        "status": "SUCCESS",
        "removed_count": updated_count,
        "message": f"成功批量删减 {updated_count} 个调度任务"
    }


@router.put("/tasks/{task_id}/reschedule")
def reschedule_task_pickup_time(
    task_id: str,
    req: RescheduleRequest,
    db: Session = Depends(get_db)
):
    """
    修改可提货时间，系统自动按新时间重新在调度池中排序
    """
    task = db.query(DispatchPoolTask).filter(DispatchPoolTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    task.available_pickup_time = req.new_pickup_time
    if req.reason:
        task.exception_reason = f"改约至 {req.new_pickup_time}: {req.reason}"
    db.commit()

    return {
        "status": "SUCCESS",
        "message": f"运单 [{task.waybill_no}] 可提货时间已调整为 {req.new_pickup_time}，调度池已自动重新排序"
    }


@router.post("/tasks/{task_id}/dispatch")
def dispatch_task_to_driver(
    task_id: str,
    req: DispatchDriverRequest,
    db: Session = Depends(get_db)
):
    """
    直接将调度池中的任务指派给指定司机（设置30分钟接单时效倒计时）
    """
    task = db.query(DispatchPoolTask).filter(DispatchPoolTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    now = datetime.utcnow()
    task.status = "DISPATCHED"
    task.assigned_driver_id = req.driver_id
    task.assigned_driver_name = req.driver_name
    task.dispatch_time = now
    task.driver_confirm_status = "PENDING_CONFIRM"
    task.confirm_deadline = now + timedelta(minutes=30)
    db.commit()

    return {
        "status": "SUCCESS",
        "message": f"运单 [{task.waybill_no}] 已指派给 [{req.driver_name}]，已推送至司机端（30分钟内需确认）",
        "task_id": task_id
    }

@router.post("/tasks/{task_id}/toggle-priority")
def toggle_task_priority(task_id: str, db: Session = Depends(get_db)):
    """
    【需求 6.D: 标记前期应提未提订单】
    切换任务的优先派工标记状态 (is_priority_flagged)
    """
    task = db.query(DispatchPoolTask).filter(DispatchPoolTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.is_priority_flagged = not bool(task.is_priority_flagged)
    db.commit()
    state_str = "已标记为优先提货订单(置顶排派)" if task.is_priority_flagged else "已取消优先标记"
    return {"status": "SUCCESS", "is_priority_flagged": task.is_priority_flagged, "message": f"运单 [{task.waybill_no}] {state_str}"}

@router.post("/batch-dispatch")
def batch_dispatch_tasks(req: BatchDispatchReq, db: Session = Depends(get_db)):
    """
    【需求 6.C: 通过地址快速筛选，批量指定司机派工】
    """
    if not req.task_ids:
        raise HTTPException(status_code=400, detail="请选择需要派工的任务")

    tasks = db.query(DispatchPoolTask).filter(DispatchPoolTask.id.in_(req.task_ids)).all()
    if not tasks:
        raise HTTPException(status_code=404, detail="未找到目标任务")

    now = datetime.utcnow()
    deadline = now + timedelta(minutes=30)
    for t in tasks:
        t.status = "DISPATCHED"
        t.assigned_driver_id = req.driver_id
        t.assigned_driver_name = req.driver_name
        t.dispatch_time = now
        t.driver_confirm_status = "PENDING_CONFIRM"
        t.confirm_deadline = deadline
        t.exception_reason = (t.exception_reason or "") + f" [调度员批量派工给 {req.driver_name}]"

    db.commit()
    return {
        "status": "SUCCESS",
        "dispatched_count": len(tasks),
        "message": f"成功批量将 {len(tasks)} 票运单指派给司机 [{req.driver_name}]！"
    }


@router.post("/tasks", response_model=TaskResponse)
async def create_single_task_in_pool(
    req: TaskCreate,
    db: Session = Depends(get_db)
):
    """
    手动录入或开单归组直接保存进调度池
    自动通过高德地理编码获取经纬度
    """
    lng = req.pickup_lng
    lat = req.pickup_lat
    if lng is None or lat is None:
        lng, lat, _ = await AmapService.geocode(req.pickup_address)

    new_task = DispatchPoolTask(
        id=f"P{uuid.uuid4().hex[:6].upper()}",
        waybill_no=req.waybill_no.strip(),
        shipper_name=req.shipper_name.strip(),
        pickup_address=req.pickup_address.strip(),
        pickup_lng=lng,
        pickup_lat=lat,
        packaging_category=req.packaging_category or "纸箱",
        weight_tons=req.weight_tons,
        available_pickup_time=req.available_pickup_time,
        source_type=req.source_type or "人工录入",
        status="PENDING",
        exception_reason=req.exception_reason or "正常待派工"
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@router.get("/stats")
def get_dispatch_pool_stats(db: Session = Depends(get_db)):
    """
    调度池看板实时统计指标
    """
    total_pending = db.query(DispatchPoolTask).filter(DispatchPoolTask.status == "PENDING").count()
    flagged_count = db.query(DispatchPoolTask).filter(DispatchPoolTask.status == "PENDING", DispatchPoolTask.is_priority_flagged == True).count()
    exception_count = db.query(DispatchPoolTask).filter(
        DispatchPoolTask.status == "PENDING",
        DispatchPoolTask.source_type.ilike("%异常%")
    ).count()
    total_weight = db.query(func.sum(DispatchPoolTask.weight_tons)).filter(DispatchPoolTask.status == "PENDING").scalar() or 0.0

    return {
        "code": 200,
        "data": {
            "total_pending": total_pending,
            "flagged_count": flagged_count,
            "exception_count": exception_count,
            "total_weight_tons": round(float(total_weight), 2)
        }
    }


@router.post("/auto-dispatch")
def auto_dispatch_pending_pool(
    req: Optional[AutoDispatchReq] = None,
    db: Session = Depends(get_db)
):
    """
    【需求 6.A、6.B、6.D: 自动派工/规则派工/优先排派】
    1. 获取待调度订单，优先排派 is_priority_flagged 标记单，其次按可提货时间正序
    2. 加载数据库中的司机管理规则 (DriverBindingRule):
       - 优先按提货地址匹配 (ADDRESS 规则)
       - 其次按客户名称匹配 (CUSTOMER 规则)
    3. 未匹配规则的分配至备用运力
    4. 统一写入派工记录，进入 30 分钟司机确认倒计时
    """
    use_rules = req.use_rules if req else True
    query = db.query(DispatchPoolTask).filter(DispatchPoolTask.status == "PENDING")

    # 优先派发标记订单，其次按预约时间
    pending_tasks = query.order_by(
        DispatchPoolTask.is_priority_flagged.desc(),
        DispatchPoolTask.available_pickup_time.asc()
    ).all()

    if not pending_tasks:
        return {
            "status": "SUCCESS",
            "dispatched_count": 0,
            "message": "当前调度池中无待派任务",
            "results": []
        }

    # 加载活跃司机管理规则
    active_rules = db.query(DriverBindingRule).filter(DriverBindingRule.is_active == True).all() if use_rules else []
    addr_rules = [r for r in active_rules if r.rule_type == "ADDRESS"]
    cust_rules = [r for r in active_rules if r.rule_type == "CUSTOMER"]

    fallback_driver = ("D04", "赵志敏 (豫A·91E44)")
    now = datetime.utcnow()
    deadline = now + timedelta(minutes=30)
    dispatched = []

    for task in pending_tasks:
        matched = None
        # 1. 优先按提货地址匹配
        for r in addr_rules:
            if r.target_key in task.pickup_address or task.pickup_address in r.target_key:
                matched = (r.driver_id, f"{r.driver_name} ({r.vehicle_plate or '专属车辆'})", "提货地址规则")
                break
        
        # 2. 其次按客户名称匹配
        if not matched:
            for r in cust_rules:
                if r.target_key in task.shipper_name or task.shipper_name in r.target_key:
                    matched = (r.driver_id, f"{r.driver_name} ({r.vehicle_plate or '专属车辆'})", "客户关联规则")
                    break

        # 3. 兜底默认运力
        if not matched:
            matched = (fallback_driver[0], fallback_driver[1], "系统默认运力")

        task.status = "DISPATCHED"
        task.assigned_driver_id = matched[0]
        task.assigned_driver_name = matched[1]
        task.dispatch_time = now
        task.driver_confirm_status = "PENDING_CONFIRM"
        task.confirm_deadline = deadline
        rule_desc = f" [{matched[2]}自动派发]" + (" ★优先标记单" if task.is_priority_flagged else "")
        task.exception_reason = (task.exception_reason or "") + rule_desc

        dispatched.append({
            "task_id": task.id,
            "waybill_no": task.waybill_no,
            "shipper_name": task.shipper_name,
            "pickup_address": task.pickup_address,
            "driver_name": matched[1],
            "rule_type": matched[2],
            "is_priority": bool(task.is_priority_flagged),
            "weight_tons": task.weight_tons
        })

    db.commit()

    return {
        "status": "SUCCESS",
        "dispatched_count": len(dispatched),
        "message": f"成功基于司机管理规则自动派发 {len(dispatched)} 个任务至司机端！",
        "results": dispatched
    }
