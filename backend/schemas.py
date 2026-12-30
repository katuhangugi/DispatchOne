from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

# ----------------- 调度池 Schemas -----------------
class TaskBase(BaseModel):
    waybill_no: str
    shipper_name: str
    pickup_address: str
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    packaging_category: str = "纸箱"
    weight_tons: float = 0.0
    available_pickup_time: datetime
    source_type: str = "顺心同步"
    exception_reason: Optional[str] = None

class TaskCreate(TaskBase):
    pass

class TaskResponse(TaskBase):
    id: str
    status: str
    assigned_driver_id: Optional[str] = None
    assigned_driver_name: Optional[str] = None
    volume_cbm: Optional[float] = 0.0
    branch_store_name: Optional[str] = "顺心总店"
    biller_name: Optional[str] = None
    is_priority_flagged: Optional[bool] = False
    driver_confirm_status: Optional[str] = "NONE"
    confirm_deadline: Optional[datetime] = None
    finalized_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class BatchRemoveRequest(BaseModel):
    task_ids: List[str]

class RescheduleRequest(BaseModel):
    new_pickup_time: datetime
    reason: Optional[str] = None

class DispatchDriverRequest(BaseModel):
    driver_id: str
    driver_name: str

# ----------------- 计提规则与核算 Schemas -----------------
class CommissionRuleBase(BaseModel):
    target_name: str
    packaging_category: str
    volume_tier: Optional[str] = None
    rate_per_ton: float = Field(..., gt=0, description="单吨提成价格，必须大于0")
    is_active: bool = True

class CommissionRuleCreate(CommissionRuleBase):
    pass

class CommissionRuleUpdate(BaseModel):
    target_name: Optional[str] = None
    packaging_category: Optional[str] = None
    volume_tier: Optional[str] = None
    rate_per_ton: Optional[float] = None
    is_active: Optional[bool] = None

class CommissionRuleResponse(CommissionRuleBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class CommissionLedgerResponse(BaseModel):
    id: int
    driver_id: str
    driver_name: str
    waybill_no: str
    shipper_name: str
    packaging_category: str
    weight_tons: float
    rate_per_ton: float
    total_commission: float
    settled_at: datetime
    status: str

    class Config:
        from_attributes = True

class DriverMonthlySummary(BaseModel):
    driver_id: str
    driver_name: str
    total_waybills: int
    total_weight_tons: float
    avg_rate_per_ton: float
    total_commission_earned: float

# ----------------- 司机APP流程 Schemas -----------------
class ScannedItem(BaseModel):
    waybill_no: str
    weight_tons: float
    packaging_category: str = "纸箱"

class UnpickedItem(BaseModel):
    waybill_no: str
    weight_tons: float
    packaging_category: str = "纸箱"

class PartialPickupFinishRequest(BaseModel):
    driver_id: str
    driver_name: str
    shipper_name: str
    pickup_address: str
    picked_items: List[ScannedItem]
    unpicked_items: List[UnpickedItem]
    exception_reason: str
    rescheduled_pickup_time: datetime

class DeliverySignOffRequest(BaseModel):
    driver_id: str
    driver_name: str
    waybill_no: str
    store_name: str
    sign_type: str  # "正常签收" 或 "异常完结"
    exception_reason: Optional[str] = None
    photo_urls: Optional[List[str]] = None

class DriverLocationReport(BaseModel):
    driver_id: str
    driver_name: str
    lng: float
    lat: float
    speed_kmh: Optional[float] = 0.0

class DriverStatusUpdate(BaseModel):
    driver_id: str
    status: str  # "ONLINE", "REST", "BUSY"


# ----------------- 用户认证与 RBAC Schemas -----------------
class EncryptedPayloadRequest(BaseModel):
    encrypted: bool = True
    iv: str
    ciphertext: str
    timestamp: Optional[int] = None

class UserRegisterRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    real_name: Optional[str] = None
    role: Optional[str] = "DISPATCH_ADMIN"  # SUPER_ADMIN, MANAGEMENT, DISPATCH_ADMIN, FINANCE_ADMIN
    department: Optional[str] = "干支线调度中心"
    email: Optional[str] = None
    phone: Optional[str] = None
    encrypted: Optional[bool] = None
    iv: Optional[str] = None
    ciphertext: Optional[str] = None

class UserLoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    encrypted: Optional[bool] = None
    iv: Optional[str] = None
    ciphertext: Optional[str] = None

class UserProfileResponse(BaseModel):
    id: str
    username: str
    real_name: str
    role: str
    role_name: str
    department: str
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str
    permissions: List[str]
    created_at: datetime

    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse

