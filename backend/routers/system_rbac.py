import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import User

router = APIRouter(prefix="/api/v1/system", tags=["系统管理与RBAC权限中心"])

# 内存模拟审计日志与用户存储（生产环境可映射至PostgreSQL用户表）
AUDIT_LOGS = [
    {
        "id": "LOG-1001",
        "timestamp": (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "superadmin (超级管理员)",
        "role": "SUPER_ADMIN",
        "action": "UPDATE_SYSTEM_CONFIG",
        "detail": "修改高德地图LBS调用频次限制为 200次/分",
        "ip": "192.168.1.102",
        "status": "SUCCESS"
    },
    {
        "id": "LOG-1002",
        "timestamp": (datetime.now() - timedelta(minutes=18)).strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "dispatcher_01 (王小美)",
        "role": "DISPATCH_ADMIN",
        "action": "DELETE_POOL_ORDER",
        "detail": "从待调度池删减错单: SXJD025 (超重退回)",
        "ip": "192.168.1.145",
        "status": "SUCCESS"
    },
    {
        "id": "LOG-1003",
        "timestamp": (datetime.now() - timedelta(minutes=42)).strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "finance_01 (李会计)",
        "role": "FINANCE_ADMIN",
        "action": "APPROVE_COMMISSION",
        "detail": "审批通过司机张强 2026年10月上旬提成结算单 (¥ 1,842.50)",
        "ip": "192.168.1.88",
        "status": "SUCCESS"
    },
    {
        "id": "LOG-1004",
        "timestamp": (datetime.now() - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "superadmin (超级管理员)",
        "role": "SUPER_ADMIN",
        "action": "CREATE_USER",
        "detail": "新增经营管理层账号: manager_zhao (赵总监)",
        "ip": "192.168.1.102",
        "status": "SUCCESS"
    }
]

USERS_DB = [
    {
        "id": "USR-001",
        "username": "admin",
        "real_name": "系统管理员",
        "role": "ADMIN",
        "role_name": "系统管理员",
        "department": "中台管理部",
        "email": "admin@dispatchone.internal",
        "status": "ACTIVE",
        "permissions": ["ALL"]
    },
    {
        "id": "USR-002",
        "username": "superadmin",
        "real_name": "超级管理员",
        "role": "ADMIN",
        "role_name": "系统管理员",
        "department": "信息技术部",
        "email": "root@dispatchone.internal",
        "status": "ACTIVE",
        "permissions": ["ALL"]
    }
]

SYSTEM_CONFIG = {
    "system_name": "DispatchOne 智能全域调度中台",
    "version": "V2.4.2 Enterprise",
    "amap_api_key": "amap_sec_live_772839182390a",
    "amap_lbs_mode": "ACTIVE",
    "amap_quota_used": 1420,
    "amap_quota_limit": 50000,
    "shunxin_webhook_enabled": True,
    "shunxin_sync_interval_sec": 3,
    "auto_dispatch_interval_sec": 15,
    "auto_dispatch_radius_km": 15.0,
    "max_overload_tolerance_pct": 5.0,
    "default_carton_rate": 32.0,
    "default_wood_rate": 22.0
}

# --- Pydantic Schemas ---
class CreateUserRequest(BaseModel):
    username: str
    real_name: str
    role: str
    department: Optional[str] = "干支线调度中心"
    email: Optional[str] = ""
    phone: Optional[str] = ""
    password: Optional[str] = "admin123"

class UpdateUserRequest(BaseModel):
    real_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    status: Optional[str] = None

class UpdateConfigRequest(BaseModel):
    amap_api_key: Optional[str] = None
    shunxin_webhook_enabled: Optional[bool] = None
    auto_dispatch_interval_sec: Optional[int] = None
    auto_dispatch_radius_km: Optional[float] = None
    default_carton_rate: Optional[float] = None
    default_wood_rate: Optional[float] = None

class CustomerOrderRequest(BaseModel):
    shipper_name: str
    shipper_phone: str
    pickup_address: str
    destination_city: str
    goods_name: str
    packaging_category: str
    weight_kg: float
    volume_cbm: float
    appointment_time: str
    notes: Optional[str] = ""

# --- API Endpoints ---

ROLE_NAME_MAP = {
    "ADMIN": "系统管理员",
    "SUPER_ADMIN": "系统管理员"
}

@router.get("/roles")
def get_system_roles():
    """获取系统支持的RBAC角色清单及其权限范围"""
    return {
        "code": 200,
        "data": [
            {
                "key": "ADMIN",
                "name": "系统管理员 (Admin)",
                "description": "拥有全中台最高管理权限，掌控智能调度、财务计提、运营分析及管理员账号开设与删减",
                "badge": "👑 管理员"
            }
        ]
    }

@router.get("/users")
def get_system_users(db: Session = Depends(get_db)):
    """获取管理员用户列表（PostgreSQL 驱动）"""
    db_users = db.query(User).filter(User.role.in_(["ADMIN", "SUPER_ADMIN"])).all()
    if db_users:
        res = []
        for u in db_users:
            res.append({
                "id": u.id,
                "username": u.username,
                "real_name": u.real_name,
                "role": "ADMIN",
                "role_name": "系统管理员",
                "department": u.department or "中台管理部",
                "email": u.email or "",
                "phone": u.phone or "",
                "status": u.status or "ACTIVE",
                "created_at": u.created_at.strftime("%Y-%m-%d %H:%M") if u.created_at else "系统内置",
                "permissions": ["ALL"]
            })
        return {"code": 200, "data": res}
    return {"code": 200, "data": USERS_DB}

@router.post("/users")
def create_system_user(req: CreateUserRequest, db: Session = Depends(get_db)):
    """管理员开户：创建新的管理人员账号并设置分配角色"""
    from routers.auth import hash_password

    username = req.username.strip()
    real_name = req.real_name.strip()
    role = "ADMIN"
    password = (req.password or "admin123").strip()

    if not username or not real_name:
        raise HTTPException(status_code=400, detail="工号/用户名与员工真实姓名为必填项")

    # 检查工号/用户名是否重复
    existing = db.query(User).filter(User.username == username).first()
    if existing or any(u["username"] == username for u in USERS_DB):
        raise HTTPException(status_code=400, detail=f"工号/用户名 '{username}' 已存在，请更换")

    user_id = f"USR-{uuid.uuid4().hex[:6].upper()}"
    new_user_db = User(
        id=user_id,
        username=username,
        password_hash=hash_password(password),
        real_name=real_name,
        role=role,
        department=req.department or "中台管理部",
        email=req.email or "",
        phone=req.phone or "",
        status="ACTIVE"
    )
    db.add(new_user_db)
    db.commit()
    db.refresh(new_user_db)

    user_dict = {
        "id": user_id,
        "username": username,
        "real_name": real_name,
        "role": role,
        "role_name": "系统管理员",
        "department": req.department or "中台管理部",
        "email": req.email or "",
        "phone": req.phone or "",
        "status": "ACTIVE",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "permissions": ["ALL"]
    }
    USERS_DB.append(user_dict)

    # 记录审计日志
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "admin (系统管理员)",
        "role": "ADMIN",
        "action": "CREATE_USER",
        "detail": f"管理员开户: 新增管理员账号 {username} ({real_name}) - 设定角色: 系统管理员",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })
    return {"code": 200, "message": "管理员账号创建成功", "data": user_dict}
    new_user_db = User(
        id=user_id,
        username=username,
        password_hash=hash_password(password),
        real_name=real_name,
        role=role,
        department=req.department or "干支线调度中心",
        email=req.email or "",
        phone=req.phone or "",
        status="ACTIVE"
    )
    db.add(new_user_db)
    db.commit()
    db.refresh(new_user_db)

    user_dict = {
        "id": user_id,
        "username": username,
        "real_name": real_name,
        "role": role,
        "role_name": ROLE_NAME_MAP.get(role, "调度管理员"),
        "department": req.department or "干支线调度中心",
        "email": req.email or "",
        "phone": req.phone or "",
        "status": "ACTIVE",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "permissions": ["ALL"] if role == "SUPER_ADMIN" else ["DISPATCH_POOL_MANAGE"]
    }
    USERS_DB.append(user_dict)

    # 记录审计日志
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "superadmin (超级管理员)",
        "role": "SUPER_ADMIN",
        "action": "CREATE_USER",
        "detail": f"管理员开户: 新增管理员账号 {username} ({real_name}) - 设定角色: {user_dict['role_name']}",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })
    return {"code": 200, "message": "管理员账号创建成功", "data": user_dict}

@router.put("/users/{user_id}")
def update_system_user(user_id: str, req: UpdateUserRequest, db: Session = Depends(get_db)):
    """管理员设置/修改用户角色、部门或重置密码"""
    from routers.auth import hash_password

    u = db.query(User).filter((User.id == user_id) | (User.username == user_id)).first()
    mem_u = next((x for x in USERS_DB if x["id"] == user_id or x["username"] == user_id), None)

    if not u and not mem_u:
        raise HTTPException(status_code=404, detail="未找到指定用户")

    changes = []
    new_role = None

    if req.role and req.role in ROLE_NAME_MAP:
        old_role = u.role if u else mem_u.get("role")
        if old_role != req.role:
            changes.append(f"角色从 {ROLE_NAME_MAP.get(old_role, old_role)} 变更为 {ROLE_NAME_MAP.get(req.role, req.role)}")
        if u:
            u.role = req.role
        if mem_u:
            mem_u["role"] = req.role
            mem_u["role_name"] = ROLE_NAME_MAP.get(req.role, req.role)
        new_role = req.role

    if req.real_name:
        if u:
            u.real_name = req.real_name.strip()
        if mem_u:
            mem_u["real_name"] = req.real_name.strip()
        changes.append("更新真实姓名")

    if req.department is not None:
        if u:
            u.department = req.department.strip()
        if mem_u:
            mem_u["department"] = req.department.strip()
        changes.append("调整所属部门")

    if req.phone is not None:
        if u:
            u.phone = req.phone.strip()
        if mem_u:
            mem_u["phone"] = req.phone.strip()

    if req.email is not None:
        if u:
            u.email = req.email.strip()
        if mem_u:
            mem_u["email"] = req.email.strip()

    if req.status:
        if u:
            u.status = req.status
        if mem_u:
            mem_u["status"] = req.status
        changes.append(f"账户状态变更为 {req.status}")

    if req.password and req.password.strip():
        if u:
            u.password_hash = hash_password(req.password.strip())
        changes.append("重置登录口令密码")

    if u:
        db.commit()
        db.refresh(u)

    user_name = u.username if u else mem_u["username"]

    # 记录审计日志
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "superadmin (超级管理员)",
        "role": "SUPER_ADMIN",
        "action": "UPDATE_USER_ROLE",
        "detail": f"管理权配置调整: {user_name} ({', '.join(changes) if changes else '更新基本信息'})",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })

    return {
        "code": 200,
        "message": "用户设置与角色分配已更新",
        "data": {
            "id": u.id if u else mem_u["id"],
            "username": u.username if u else mem_u["username"],
            "real_name": u.real_name if u else mem_u["real_name"],
            "role": u.role if u else mem_u["role"],
            "role_name": ROLE_NAME_MAP.get(u.role if u else mem_u["role"], "调度管理员"),
            "department": u.department if u else mem_u.get("department", ""),
            "phone": u.phone if u else mem_u.get("phone", ""),
            "email": u.email if u else mem_u.get("email", ""),
            "status": u.status if u else mem_u.get("status", "ACTIVE")
        }
    }

@router.delete("/users/{user_id}")
def delete_system_user(user_id: str, db: Session = Depends(get_db)):
    """删除管理员账号 (确保系统中至少保留一个管理员)"""
    u = db.query(User).filter((User.id == user_id) | (User.username == user_id)).first()
    mem_u = next((x for x in USERS_DB if x["id"] == user_id or x["username"] == user_id), None)

    if not u and not mem_u:
        raise HTTPException(status_code=404, detail="未找到指定管理员用户")

    username = u.username if u else (mem_u["username"] if mem_u else user_id)

    # 检查当前在册管理员数量，确保至少保留一名管理员
    admin_count = db.query(User).filter(User.role.in_(["ADMIN", "SUPER_ADMIN"])).count()
    if admin_count <= 1:
        raise HTTPException(status_code=400, detail="系统中必须至少保留一个管理员账号，不可全部删除")

    if u:
        db.delete(u)
        db.commit()

    if mem_u and mem_u in USERS_DB:
        USERS_DB.remove(mem_u)

    # 记录审计日志
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "admin (系统管理员)",
        "role": "ADMIN",
        "action": "DELETE_USER",
        "detail": f"注销/删除管理员账号: {username}",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })

    return {"code": 200, "message": f"管理员账号 [{username}] 已成功注销删除"}


@router.get("/audit-logs")
def get_audit_logs(limit: int = 20):
    """查询全局安全操作审计日志"""
    return {"code": 200, "total": len(AUDIT_LOGS), "data": AUDIT_LOGS[:limit]}

@router.get("/management/metrics")
def get_management_metrics():
    """
    经营决策层高管驾驶舱核心指标:
    包括今日总吨位、干支线运费总流水、司机计提成本、经营毛利、SLA准时履约率
    """
    return {
        "code": 200,
        "data": {
            "period": "TODAY_REALTIME",
            "kpi_overview": {
                "total_tonnage": 148.65,
                "total_tonnage_growth": "+12.4%",
                "total_waybills": 142,
                "gross_revenue": 58420.0,
                "gross_revenue_growth": "+8.7%",
                "driver_payout_cost": 4126.8,
                "net_operating_margin": 54293.2,
                "margin_rate_pct": 92.94,
                "sla_ontime_rate_pct": 99.2,
                "fleet_load_factor_pct": 88.5
            },
            "packaging_distribution": [
                {"category": "纸箱 (Carton)", "tonnage": 84.2, "rate_per_ton": 32.0, "total_payout": 2694.4, "pct": 56.6},
                {"category": "木架 (Wood Frame)", "tonnage": 42.8, "rate_per_ton": 22.0, "total_payout": 941.6, "pct": 28.8},
                {"category": "托盘 (Pallet)", "tonnage": 16.5, "rate_per_ton": 25.0, "total_payout": 412.5, "pct": 11.1},
                {"category": "异形散件 (Other)", "tonnage": 5.15, "rate_per_ton": 15.2, "total_payout": 78.3, "pct": 3.5}
            ],
            "fleet_leaderboard": [
                {"rank": 1, "driver_name": "张强", "plate_no": "豫A·88F21", "tonnage": 24.8, "stops": 14, "payout": 742.4, "rating": 4.98},
                {"rank": 2, "driver_name": "李海", "plate_no": "豫A·55K90", "tonnage": 21.2, "stops": 11, "payout": 586.4, "rating": 4.95},
                {"rank": 3, "driver_name": "王建国", "plate_no": "豫A·33D76", "tonnage": 18.6, "stops": 9, "payout": 512.0, "rating": 4.92},
                {"rank": 4, "driver_name": "赵志敏", "plate_no": "豫A·91E44", "tonnage": 15.4, "stops": 8, "payout": 428.8, "rating": 4.90}
            ],
            "hourly_dispatch_trend": [
                {"hour": "08:00", "waybills": 18, "tonnage": 19.2},
                {"hour": "10:00", "waybills": 34, "tonnage": 36.5},
                {"hour": "12:00", "waybills": 26, "tonnage": 28.1},
                {"hour": "14:00", "waybills": 42, "tonnage": 44.8},
                {"hour": "16:00", "waybills": 22, "tonnage": 20.0}
            ]
        }
    }

@router.get("/config")
def get_system_config():
    """获取系统基础配置与外部服务集成状态"""
    return {"code": 200, "data": SYSTEM_CONFIG}

@router.post("/config")
def update_system_config(req: UpdateConfigRequest):
    """超级管理员更新系统配置"""
    if req.amap_api_key is not None:
        SYSTEM_CONFIG["amap_api_key"] = req.amap_api_key
    if req.shunxin_webhook_enabled is not None:
        SYSTEM_CONFIG["shunxin_webhook_enabled"] = req.shunxin_webhook_enabled
    if req.auto_dispatch_interval_sec is not None:
        SYSTEM_CONFIG["auto_dispatch_interval_sec"] = req.auto_dispatch_interval_sec
    if req.auto_dispatch_radius_km is not None:
        SYSTEM_CONFIG["auto_dispatch_radius_km"] = req.auto_dispatch_radius_km
    if req.default_carton_rate is not None:
        SYSTEM_CONFIG["default_carton_rate"] = req.default_carton_rate
    if req.default_wood_rate is not None:
        SYSTEM_CONFIG["default_wood_rate"] = req.default_wood_rate

    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "superadmin (超级管理员)",
        "role": "SUPER_ADMIN",
        "action": "UPDATE_SYSTEM_CONFIG",
        "detail": "修改系统参数设置与接口配置",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })
    return {"code": 200, "message": "系统配置已保存", "data": SYSTEM_CONFIG}

# --- 货主/用户端移动API ---
CUSTOMER_ORDERS = [
    {
        "id": "CUST-9001",
        "waybill_no": "SXJD018",
        "shipper_name": "张三物流 (洛阳经开区分部)",
        "pickup_address": "洛阳市经开区太康东路88号智能装备园A区",
        "goods_name": "精密五金配件",
        "packaging_category": "纸箱",
        "weight_kg": 800,
        "status": "DRIVER_EN_ROUTE",
        "status_text": "司机已接单·正在前往提货",
        "assigned_driver": "张强 (豫A·88F21)",
        "driver_phone": "138-0013-8000",
        "driver_eta": "12分钟 (约 3.2km)",
        "driver_lng": 112.4532,
        "driver_lat": 34.6201,
        "created_at": "2026-10-17 08:15"
    },
    {
        "id": "CUST-9002",
        "waybill_no": "SXJD022",
        "shipper_name": "洛阳木业制造厂",
        "pickup_address": "洛阳市瀍河区中州东路512号",
        "goods_name": "出口定制木架底座",
        "packaging_category": "木架",
        "weight_kg": 2500,
        "status": "WAIT_DISPATCH",
        "status_text": "已录入调度池·智能算路匹配中",
        "assigned_driver": "待分配",
        "driver_phone": "-",
        "driver_eta": "预约提货: 14:00",
        "driver_lng": None,
        "driver_lat": None,
        "created_at": "2026-10-17 08:45"
    }
]

@router.get("/customer/orders")
def get_customer_orders():
    """货主端用户查询我的发货订单"""
    return {"code": 200, "data": CUSTOMER_ORDERS}

@router.post("/customer/orders")
def create_customer_order(req: CustomerOrderRequest):
    """货主端用户手机在线快速下单"""
    new_wb = f"SXJD{len(CUSTOMER_ORDERS)+20:03d}"
    order = {
        "id": f"CUST-{9000+len(CUSTOMER_ORDERS)+1}",
        "waybill_no": new_wb,
        "shipper_name": req.shipper_name,
        "pickup_address": req.pickup_address,
        "goods_name": req.goods_name,
        "packaging_category": req.packaging_category,
        "weight_kg": req.weight_kg,
        "status": "WAIT_DISPATCH",
        "status_text": "预约成功·待调度指派",
        "assigned_driver": "智能排单中",
        "driver_phone": "400-888-6688",
        "driver_eta": req.appointment_time,
        "driver_lng": 112.448,
        "driver_lat": 34.622,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    CUSTOMER_ORDERS.insert(0, order)
    return {"code": 200, "message": "发货预约已提交", "data": order}

# --- 财务对账结算中心 ---
SETTLEMENT_ITEMS = [
    {"no": "SET-20261017-01", "driver": "张强", "bill": "SXJD001", "cust": "张三物流", "cat": "纸箱", "weight": 2.5, "rate": 32.0, "payout": 80.00, "status": "PENDING"},
    {"no": "SET-20261017-02", "driver": "张强", "bill": "SXJD002", "cust": "张三物流", "cat": "纸箱", "weight": 3.2, "rate": 32.0, "payout": 102.40, "status": "PENDING"},
    {"no": "SET-20261017-03", "driver": "李海", "bill": "SXJD008", "cust": "某某木架", "cat": "木架", "weight": 4.0, "rate": 22.0, "payout": 88.00, "status": "PENDING"},
    {"no": "SET-20261017-04", "driver": "李海", "bill": "SXJD010", "cust": "某某木架", "cat": "木架", "weight": 5.5, "rate": 22.0, "payout": 121.00, "status": "PENDING"},
    {"no": "SET-20261017-05", "driver": "王建国", "bill": "SXJD015", "cust": "通达五金", "cat": "托盘", "weight": 6.0, "rate": 25.0, "payout": 150.00, "status": "SETTLED"}
]

@router.get("/settlement")
def get_settlement_items():
    """获取财务待核准与已核准提成对账单"""
    return {"code": 200, "data": SETTLEMENT_ITEMS}

@router.post("/settlement/{no}/approve")
def approve_single_settlement(no: str):
    """单个核准对账单"""
    item = next((x for x in SETTLEMENT_ITEMS if x["no"] == no), None)
    if not item:
        raise HTTPException(status_code=404, detail="对账单不存在")
    item["status"] = "SETTLED" if item["status"] != "SETTLED" else "PENDING"
    
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "finance_li (李雅琴)",
        "role": "FINANCE_ADMIN",
        "action": "APPROVE_SETTLEMENT",
        "detail": f"核准司机 {item['driver']} 提成单号 {no} (¥ {item['payout']:.2f})",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })
    return {"code": 200, "message": f"对账单 [{no}] 状态已更新", "data": item}

@router.post("/settlement/batch-approve")
def batch_approve_settlement():
    """批量核准全部结算单"""
    count = 0
    for s in SETTLEMENT_ITEMS:
        if s["status"] == "PENDING":
            s["status"] = "SETTLED"
            count += 1
    
    AUDIT_LOGS.insert(0, {
        "id": f"LOG-{1000+len(AUDIT_LOGS)+1}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operator": "finance_li (李雅琴)",
        "role": "FINANCE_ADMIN",
        "action": "BATCH_APPROVE_SETTLEMENT",
        "detail": f"批量核准通过 {count} 笔对账结算",
        "ip": "127.0.0.1",
        "status": "SUCCESS"
    })
    return {"code": 200, "message": f"成功批量核准 {count} 笔结算单", "count": count}
