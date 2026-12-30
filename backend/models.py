from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Numeric, Boolean, DateTime, Text, Index
from database import Base

class DispatchPoolTask(Base):
    __tablename__ = "dispatch_pool_tasks"

    id = Column(String(64), primary_key=True, index=True)
    waybill_no = Column(String(64), nullable=False, index=True)
    shipper_name = Column(String(128), nullable=False, index=True)
    pickup_address = Column(String(256), nullable=False)
    pickup_lat = Column(Float, nullable=True)
    pickup_lng = Column(Float, nullable=True)
    packaging_category = Column(String(64), default="纸箱")
    weight_tons = Column(Float, nullable=False, default=0.0)
    volume_cbm = Column(Float, nullable=False, default=0.0)
    branch_store_name = Column(String(128), default="顺心总店", index=True)
    biller_name = Column(String(64), nullable=True, index=True)
    is_priority_flagged = Column(Boolean, default=False, index=True)
    
    # 核心字段：可提货时间，作为调度池默认正序排序依据
    available_pickup_time = Column(DateTime, nullable=False, index=True)
    
    # 任务来源: "顺心同步", "顺心预开单抓取", "Excel导入", "司机APP异常退回", "人工录入"
    source_type = Column(String(64), default="顺心同步")
    
    # 状态: "PENDING"(待调度), "DISPATCHED"(已派工), "REMOVED"(已从调度池删减), "FINALIZED"(已终结)
    status = Column(String(32), default="PENDING", index=True)
    
    # 异常说明或调度备注
    exception_reason = Column(Text, nullable=True)
    
    assigned_driver_id = Column(String(64), nullable=True)
    assigned_driver_name = Column(String(64), nullable=True)
    dispatch_time = Column(DateTime, nullable=True)
    driver_confirm_status = Column(String(32), default="NONE")  # NONE, PENDING_CONFIRM, CONFIRMED, REJECTED
    confirm_deadline = Column(DateTime, nullable=True)
    finalized_reason = Column(String(256), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_status_pickup_time", "status", "available_pickup_time"),
    )


class CommissionRule(Base):
    """
    客户/提货地址计提单价规则表
    例如:
    - 张三物流 (纸箱包装 · 月出货量3T) -> 32.00 元/吨
    - 某某木架 (木架包装 · 月出货量25T) -> 22.00 元/吨
    """
    __tablename__ = "commission_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_name = Column(String(128), nullable=False, index=True)       # 客户名称或提货地址名称
    packaging_category = Column(String(64), nullable=False, index=True) # 纸箱, 木架, 托盘, 异形件
    volume_tier = Column(String(64), nullable=True)                    # 月出货量定位描述，如 "月3T (货量小)"
    rate_per_ton = Column(Float, nullable=False)                       # 单吨提成单价 (元/吨)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DriverCommissionLedger(Base):
    """
    司机提成结算流水明细表
    司机扫码销账时即时触发生成
    """
    __tablename__ = "driver_commission_ledger"

    id = Column(Integer, primary_key=True, autoincrement=True)
    driver_id = Column(String(64), nullable=False, index=True)
    driver_name = Column(String(64), nullable=False)
    waybill_no = Column(String(64), nullable=False, index=True)
    shipper_name = Column(String(128), nullable=False)
    packaging_category = Column(String(64), nullable=False)
    weight_tons = Column(Float, nullable=False)
    rate_per_ton = Column(Float, nullable=False)
    total_commission = Column(Float, nullable=False)                   # weight_tons * rate_per_ton
    settled_at = Column(DateTime, default=datetime.utcnow, index=True)
    status = Column(String(32), default="SETTLED")                     # SETTLED(已结算), PENDING(待确认)


class User(Base):
    """
    系统用户表（支持 RBAC 角色体系）
    """
    __tablename__ = "users"

    id = Column(String(64), primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    real_name = Column(String(128), nullable=False)
    role = Column(String(32), nullable=False, default="DISPATCH_ADMIN")  # SUPER_ADMIN, MANAGEMENT, DISPATCH_ADMIN, FINANCE_ADMIN
    department = Column(String(128), default="干支线调度中心")
    email = Column(String(128), nullable=True)
    phone = Column(String(32), nullable=True)
    status = Column(String(32), default="ACTIVE")                       # ACTIVE, DISABLED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DriverProfile(Base):
    __tablename__ = "driver_profiles"

    id = Column(String(64), primary_key=True, index=True)
    user_id = Column(String(64), unique=True, nullable=False, index=True)
    vehicle_plate = Column(String(32), nullable=True)
    vehicle_type = Column(String(64), nullable=True)
    license_number = Column(String(64), nullable=True)
    emergency_contact = Column(String(128), nullable=True)
    emergency_phone = Column(String(32), nullable=True)
    home_address = Column(String(256), nullable=True)
    avatar_url = Column(String(512), nullable=True)
    profile_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DriverDocument(Base):
    __tablename__ = "driver_documents"
    id = Column(String, primary_key=True)
    driver_id = Column(String, nullable=False, index=True)
    document_type = Column(String, nullable=False)
    file_url = Column(String, nullable=False)
    status = Column(String, default="PENDING")
    created_at = Column(DateTime, default=datetime.utcnow)

class DriverPayoutAccount(Base):
    __tablename__ = "driver_payout_accounts"
    id = Column(String, primary_key=True)
    driver_id = Column(String, nullable=False, unique=True, index=True)
    account_type = Column(String, default="BANK")
    account_name = Column(String, nullable=False)
    account_number = Column(String, nullable=False)
    bank_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DriverSupportTicket(Base):
    __tablename__ = "driver_support_tickets"
    id = Column(String, primary_key=True)
    driver_id = Column(String, nullable=False, index=True)
    subject = Column(String, nullable=False)
    message = Column(String, nullable=False)
    status = Column(String, default="OPEN")
    created_at = Column(DateTime, default=datetime.utcnow)

class CustomerAddress(Base):
    __tablename__ = "customer_addresses"
    id = Column(String(64), primary_key=True, index=True)
    customer_code = Column(String(64), nullable=False, index=True)
    customer_name = Column(String(128), nullable=False, index=True)
    alias = Column(String(128), nullable=True)
    address = Column(String(256), nullable=False)
    contact_name = Column(String(128), nullable=True)
    contact_phone = Column(String(32), nullable=True)
    province = Column(String(64), nullable=True)
    city = Column(String(64), nullable=True)
    district = Column(String(64), nullable=True)
    formatted_address = Column(String(256), nullable=True)
    lng = Column(Float, nullable=True)
    lat = Column(Float, nullable=True)
    geocode_status = Column(String(32), default="PENDING")
    geocode_source = Column(String(32), default="AMAP")
    driver_id = Column(String(64), nullable=True)
    driver_name = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DriverBindingRule(Base):
    """
    司机管理规则：
    1. 按客户关联司机 (CUSTOMER)
    2. 按提货地址关联司机 (ADDRESS)
    """
    __tablename__ = "driver_binding_rules"

    id = Column(String(64), primary_key=True, index=True)
    rule_type = Column(String(32), nullable=False)  # "CUSTOMER" 或 "ADDRESS"
    target_key = Column(String(128), nullable=False, index=True)  # 客户名称 或 提货地址关键字
    driver_id = Column(String(64), nullable=False, index=True)
    driver_name = Column(String(64), nullable=False)
    vehicle_plate = Column(String(32), nullable=True)
    contact_phone = Column(String(32), nullable=True)
    is_active = Column(Boolean, default=True)
    remark = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PreBilledOrder(Base):
    """
    顺心预开单未激活订单池（用于高效条件筛选抓取与批量地址补录）
    """
    __tablename__ = "pre_billed_orders"

    id = Column(String(64), primary_key=True, index=True)
    waybill_no = Column(String(64), unique=True, nullable=False, index=True)
    order_date = Column(String(32), nullable=False, index=True)  # YYYY-MM-DD
    order_time = Column(String(32), nullable=False)              # HH:MM:SS
    branch_name = Column(String(128), nullable=False, index=True) # 二级店铺名称/网点
    customer_name = Column(String(128), nullable=False, index=True) # 客户
    biller_name = Column(String(64), nullable=False, index=True)   # 开单人
    pickup_address = Column(String(256), nullable=True)          # 提货地址（未激活单可能为空）
    packaging_category = Column(String(64), default="纸箱")
    weight_kg = Column(Float, default=0.0)
    weight_tons = Column(Float, default=0.0)
    volume_cbm = Column(Float, default=0.0)
    status = Column(String(32), default="UNACTIVATED", index=True) # UNACTIVATED(未激活), CAPTURED(已抓取), FINALIZED(已终结)
    account_id = Column(String(64), nullable=True, index=True)
    account_label = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ShunxinAccount(Base):
    __tablename__ = "shunxin_accounts"
    id = Column(String(64), primary_key=True, index=True)  # e.g. "ACC-01"
    label = Column(String(128), nullable=False)  # user-friendly name like "账号一(主)"
    login_url = Column(String(512), nullable=False, default="https://login.sxjdfreight.com/login-web/index.html")
    client_id = Column(String(128), default="sx-jm-portal")
    app_key = Column(String(128), default="sx-jm-portal")
    app_secret = Column(String(256), default="Sx@123456789")
    redirect_uri = Column(String(256), default="https://sxne.sxjdfreight.com")
    session_status = Column(String(32), default="PENDING_SCAN")  # PENDING_SCAN, CONNECTED_ACTIVE, EXPIRED
    session_token = Column(String(512), nullable=True)
    sub_stores = Column(Text, nullable=True)  # JSON list of sub-store names under this account
    is_self_operated = Column(Boolean, default=True)  # self-operated vs franchised
    last_scan_time = Column(DateTime, nullable=True)
    last_sync_time = Column(DateTime, nullable=True)
    auto_keep_alive = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(128), unique=True, nullable=False, index=True)
    source = Column(String(64), nullable=False)
    payload_json = Column(Text, nullable=False)
    status = Column(String(32), default="PROCESSED")
    received_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

class DriverLocationHistory(Base):
    __tablename__ = "driver_location_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    driver_id = Column(String(64), nullable=False, index=True)
    driver_name = Column(String(128), nullable=True)
    status = Column(String(32), default="ONLINE")
    lng = Column(Float, nullable=False)
    lat = Column(Float, nullable=False)
    speed_kmh = Column(Float, default=0.0)
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)

class DriverTrip(Base):
    __tablename__ = "driver_trips"
    id = Column(String(64), primary_key=True, index=True)
    driver_id = Column(String(64), nullable=False, index=True)
    driver_name = Column(String(128), nullable=True)
    status = Column(String(32), default="ASSIGNED", index=True)
    route_distance_km = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DriverTripStop(Base):
    __tablename__ = "driver_trip_stops"
    id = Column(String(64), primary_key=True, index=True)
    trip_id = Column(String(64), nullable=False, index=True)
    sequence = Column(Integer, nullable=False)
    stop_type = Column(String(16), nullable=False)
    customer_name = Column(String(128), nullable=False)
    address = Column(String(256), nullable=False)
    lng = Column(Float, nullable=True)
    lat = Column(Float, nullable=True)
    appointment_time = Column(DateTime, nullable=True)
    status = Column(String(32), default="PENDING")
    exception_reason = Column(Text, nullable=True)
    rescheduled_at = Column(DateTime, nullable=True)

class DriverTripWaybill(Base):
    __tablename__ = "driver_trip_waybills"
    id = Column(Integer, primary_key=True, autoincrement=True)
    stop_id = Column(String(64), nullable=False, index=True)
    waybill_no = Column(String(64), nullable=False, unique=True, index=True)
    weight_tons = Column(Float, nullable=False, default=0.0)
    packaging_category = Column(String(64), default="纸箱")
    status = Column(String(32), default="PENDING")
    proof_url = Column(String(512), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
