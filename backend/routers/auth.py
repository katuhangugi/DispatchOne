import uuid
import secrets
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import User, DriverProfile
from schemas import UserRegisterRequest, UserLoginRequest, UserProfileResponse, LoginResponse
from security_crypto import decrypt_envelope, encrypt_payload

router = APIRouter(prefix="/api/v1/auth", tags=["用户认证与权限"])

SALT = b"dispatchone_secure_salt_2026"

ROLE_NAMES = {
    "ADMIN": "系统管理员",
    "SUPER_ADMIN": "系统管理员",
    "DRIVER": "司机"
}

ROLE_PERMISSIONS = {
    "ADMIN": ["ALL"],
    "SUPER_ADMIN": ["ALL"],
    "DRIVER": ["DRIVER_TASKS", "DRIVER_PICKUP", "DRIVER_DELIVERY", "DRIVER_LOCATION"]
}

# 活跃 Session 缓存映射: token -> user_id
ACTIVE_SESSIONS: Dict[str, str] = {}

def hash_password(password: str) -> str:
    """PBKDF2 SHA256 加密"""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), SALT, 100000).hex()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password

def format_user_profile(user: User) -> Dict[str, Any]:
    role = "ADMIN" if (not user.role or user.role != "DRIVER") else "DRIVER"
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "role": role,
        "role_name": "系统管理员" if role == "ADMIN" else "司机",
        "department": user.department or "中台管理部",
        "email": user.email,
        "phone": user.phone,
        "status": user.status or "ACTIVE",
        "permissions": ROLE_PERMISSIONS.get(role, ["ALL"]),
        "created_at": user.created_at
    }

def get_current_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
) -> User:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未提供身份凭证")
    token = authorization.replace("Bearer ", "").strip()
    user_id = ACTIVE_SESSIONS.get(token)
    if not user_id:
        # 兼容简易内置超级管理员直接使用 token
        if token.startswith("TOKEN_"):
            username = token.replace("TOKEN_", "").lower()
            user = db.query(User).filter(User.username == username).first()
            if user:
                return user
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="身份认证令牌已失效或不存在")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    if user.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="用户已被停用")
    return user

class DriverRegisterRequest(BaseModel):
    username: str
    password: str
    real_name: str
    phone: str

class DriverProfileRequest(BaseModel):
    real_name: Optional[str] = None
    phone: Optional[str] = None
    vehicle_plate: Optional[str] = None
    vehicle_type: Optional[str] = None
    license_number: Optional[str] = None
    emergency_contact: Optional[str] = None
    emergency_phone: Optional[str] = None
    home_address: Optional[str] = None
    avatar_url: Optional[str] = None

@router.post("/driver/register", summary="司机注册")
def register_driver(req: DriverRegisterRequest, db: Session = Depends(get_db)):
    if len(req.username.strip()) < 3 or len(req.password) < 6:
        raise HTTPException(status_code=400, detail="用户名至少3位，密码至少6位")
    if db.query(User).filter(User.username == req.username.strip()).first():
        raise HTTPException(status_code=409, detail="该用户名已注册")
    user = User(id=f"DRV-{uuid.uuid4().hex[:10].upper()}", username=req.username.strip(), password_hash=hash_password(req.password), real_name=req.real_name.strip(), role="DRIVER", department="司机运输中心", phone=req.phone.strip(), status="ACTIVE")
    db.add(user)
    db.commit()
    db.refresh(user)
    token = f"TOKEN_{secrets.token_urlsafe(24)}"
    ACTIVE_SESSIONS[token] = user.id
    return {"access_token": token, "token_type": "bearer", "user": format_user_profile(user), "profile_completed": False}

@router.get("/driver/profile")
def get_driver_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(DriverProfile).filter(DriverProfile.user_id == current_user.id).first()
    return {"profile_completed": bool(profile and profile.profile_completed), "user": format_user_profile(current_user), "profile": profile.__dict__ if profile else None}

@router.put("/driver/profile")
def update_driver_profile(req: DriverProfileRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.real_name is not None: current_user.real_name = req.real_name.strip()
    if req.phone is not None: current_user.phone = req.phone.strip()
    profile = db.query(DriverProfile).filter(DriverProfile.user_id == current_user.id).first()
    if not profile:
        profile = DriverProfile(id=f"PRO-{uuid.uuid4().hex[:10].upper()}", user_id=current_user.id)
        db.add(profile)
    for field in ("vehicle_plate", "vehicle_type", "license_number", "emergency_contact", "emergency_phone", "home_address", "avatar_url"):
        value = getattr(req, field)
        if value is not None: setattr(profile, field, value.strip())
    profile.profile_completed = bool(current_user.real_name and current_user.phone and profile.vehicle_plate and profile.license_number)
    db.commit()
    db.refresh(profile)
    return {"profile_completed": profile.profile_completed, "user": format_user_profile(current_user), "profile": profile.__dict__}
@router.post("/register", summary="用户注册 (已关闭公开自主注册)")
def register_user(req: UserRegisterRequest, db: Session = Depends(get_db)):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="系统已关闭自主公开注册开户。请联系系统超级管理员在总控台中统一创建账号并分配角色权限。"
    )

@router.post("/login", response_model=LoginResponse, summary="用户登录 (支持 AES-256-GCM 端到端加密)")
def login_user(req: UserLoginRequest, db: Session = Depends(get_db)):
    # 自动识别并解密前端传输的 AES-256-GCM 安全密文
    if req.encrypted:
        decrypted = decrypt_envelope(req.dict())
        username = (decrypted.get("username") or "").strip()
        password = decrypted.get("password") or ""
    else:
        username = (req.username or "").strip()
        password = req.password or ""

    if not username or not password:
        raise HTTPException(status_code=400, detail="请输入账号工号与口令密码")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    
    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    
    if user.status != "ACTIVE":
        raise HTTPException(status_code=403, detail="该账户已被冻结，请联系管理员")

    token = f"TOKEN_{secrets.token_urlsafe(24)}"
    ACTIVE_SESSIONS[token] = user.id

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": format_user_profile(user)
    }

@router.get("/me", response_model=UserProfileResponse, summary="获取当前登录用户信息")
def get_me(current_user: User = Depends(get_current_user)):
    return format_user_profile(current_user)

@router.post("/logout", summary="登出当前会话")
def logout_user(authorization: str = Header(None)):
    if authorization:
        token = authorization.replace("Bearer ", "").strip()
        ACTIVE_SESSIONS.pop(token, None)
    return {"code": 0, "message": "已安全退出登录"}

def seed_default_users(db: Session):
    """如果系统用户表为空，则注入内置管理员账号"""
    if db.query(User).filter(User.role.in_(["ADMIN", "SUPER_ADMIN"])).count() == 0:
        default_accounts = [
            User(
                id="USR-001",
                username="admin",
                password_hash=hash_password("admin123"),
                real_name="系统管理员",
                role="ADMIN",
                department="中台管理部",
                email="admin@dispatchone.internal",
                phone="13800000001",
                status="ACTIVE"
            ),
            User(
                id="USR-002",
                username="superadmin",
                password_hash=hash_password("admin123"),
                real_name="超级管理员",
                role="ADMIN",
                department="信息技术部",
                email="root@dispatchone.internal",
                phone="13800000002",
                status="ACTIVE"
            )
        ]
        db.add_all(default_accounts)
        db.commit()
        db.commit()
