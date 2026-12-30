import os
import uuid
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import DriverDocument, DriverPayoutAccount, DriverSupportTicket, User
from routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/driver", tags=["司机资料与客服"])

class PayoutAccountRequest(BaseModel):
    account_type: str = "BANK"
    account_name: str
    account_number: str
    bank_name: str = ""

class SupportRequest(BaseModel):
    subject: str
    message: str

@router.get("/documents")
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(DriverDocument).filter(DriverDocument.driver_id == current_user.id).order_by(DriverDocument.created_at.desc()).all()
    return {"documents": [{"id": row.id, "document_type": row.document_type, "file_url": row.file_url, "status": row.status, "created_at": row.created_at} for row in rows]}

@router.post("/documents/upload")
async def upload_driver_document(document_type: str, file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    allowed = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="仅支持 JPG、PNG、WEBP 或 PDF 文件")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过10MB")
    folder = Path(os.getenv("DRIVER_DOCUMENT_DIR", Path(__file__).resolve().parents[1] / "uploads" / "documents"))
    folder.mkdir(parents=True, exist_ok=True)
    suffix = allowed[file.content_type]
    filename = f"{current_user.id}_{document_type}_{uuid.uuid4().hex[:12]}{suffix}"
    (folder / filename).write_bytes(content)
    row = DriverDocument(id=f"DOC-{uuid.uuid4().hex[:12].upper()}", driver_id=current_user.id, document_type=document_type, file_url=f"/uploads/documents/{filename}")
    db.add(row)
    db.commit()
    return {"status": "SUCCESS", "document": {"id": row.id, "document_type": row.document_type, "file_url": row.file_url, "status": row.status}}

@router.get("/payout-account")
def get_payout_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(DriverPayoutAccount).filter(DriverPayoutAccount.driver_id == current_user.id).first()
    if not row:
        return {"account": None}
    return {"account": {"account_type": row.account_type, "account_name": row.account_name, "account_number": row.account_number, "bank_name": row.bank_name}}

@router.put("/payout-account")
def save_payout_account(req: PayoutAccountRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not req.account_name.strip() or not req.account_number.strip():
        raise HTTPException(status_code=400, detail="请填写账户姓名和账号")
    row = db.query(DriverPayoutAccount).filter(DriverPayoutAccount.driver_id == current_user.id).first()
    if not row:
        row = DriverPayoutAccount(id=f"PAY-{uuid.uuid4().hex[:12].upper()}", driver_id=current_user.id)
        db.add(row)
    row.account_type = req.account_type.strip() or "BANK"
    row.account_name = req.account_name.strip()
    row.account_number = req.account_number.strip()
    row.bank_name = req.bank_name.strip()
    db.commit()
    return {"status": "SUCCESS", "message": "收款账户已保存"}

@router.get("/support/tickets")
def list_support_tickets(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(DriverSupportTicket).filter(DriverSupportTicket.driver_id == current_user.id).order_by(DriverSupportTicket.created_at.desc()).all()
    return {"tickets": [{"id": row.id, "subject": row.subject, "message": row.message, "status": row.status, "created_at": row.created_at} for row in rows]}

@router.post("/support/tickets")
def create_support_ticket(req: SupportRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not req.subject.strip() or not req.message.strip():
        raise HTTPException(status_code=400, detail="请填写问题主题和问题描述")
    row = DriverSupportTicket(id=f"SUP-{uuid.uuid4().hex[:12].upper()}", driver_id=current_user.id, subject=req.subject.strip(), message=req.message.strip())
    db.add(row)
    db.commit()
    return {"status": "SUCCESS", "ticket_id": row.id, "message": "客服工单已提交"}
