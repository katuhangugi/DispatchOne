from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import CommissionRule, DriverCommissionLedger
from schemas import (
    CommissionRuleCreate,
    CommissionRuleUpdate,
    CommissionRuleResponse,
    CommissionLedgerResponse,
    DriverMonthlySummary,
)

router = APIRouter(prefix="/api/v1/commission", tags=["司机运费计提与统计管理"])

@router.get("/rules", response_model=List[CommissionRuleResponse])
def get_commission_rules(db: Session = Depends(get_db)):
    """
    获取全部客户/提货地址单吨计提单价规则
    """
    return db.query(CommissionRule).order_by(CommissionRule.id.asc()).all()


@router.post("/rules", response_model=CommissionRuleResponse)
def create_commission_rule(req: CommissionRuleCreate, db: Session = Depends(get_db)):
    """
    新增客户/提货地址计提规则
    例如: 张三物流 + 纸箱 + 32元/吨
    """
    rule = CommissionRule(
        target_name=req.target_name.strip(),
        packaging_category=req.packaging_category.strip(),
        volume_tier=req.volume_tier,
        rate_per_ton=req.rate_per_ton,
        is_active=req.is_active
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/rules/{rule_id}", response_model=CommissionRuleResponse)
def update_commission_rule(
    rule_id: int,
    req: CommissionRuleUpdate,
    db: Session = Depends(get_db)
):
    """
    修改指定规则单价或生效状态
    """
    rule = db.query(CommissionRule).filter(CommissionRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    if req.target_name is not None:
        rule.target_name = req.target_name.strip()
    if req.packaging_category is not None:
        rule.packaging_category = req.packaging_category.strip()
    if req.volume_tier is not None:
        rule.volume_tier = req.volume_tier
    if req.rate_per_ton is not None:
        rule.rate_per_ton = req.rate_per_ton
    if req.is_active is not None:
        rule.is_active = req.is_active

    db.commit()
    db.refresh(rule)
    return rule


@router.get("/monthly-summary", response_model=List[DriverMonthlySummary])
def get_driver_monthly_summary(
    db: Session = Depends(get_db)
):
    """
    【财务月度看板】
    按司机聚合统计当月提货票数、总吨数、平均单价及总提成金额
    """
    results = db.query(
        DriverCommissionLedger.driver_id,
        DriverCommissionLedger.driver_name,
        func.count(DriverCommissionLedger.id).label("total_waybills"),
        func.sum(DriverCommissionLedger.weight_tons).label("total_weight"),
        func.sum(DriverCommissionLedger.total_commission).label("total_commission")
    ).group_by(
        DriverCommissionLedger.driver_id,
        DriverCommissionLedger.driver_name
    ).all()

    summary_list = []
    for r in results:
        w = round(float(r.total_weight or 0.0), 2)
        c = round(float(r.total_commission or 0.0), 2)
        avg_rate = round(c / w, 1) if w > 0 else 0.0
        summary_list.append(DriverMonthlySummary(
            driver_id=r.driver_id,
            driver_name=r.driver_name,
            total_waybills=int(r.total_waybills or 0),
            total_weight_tons=w,
            avg_rate_per_ton=avg_rate,
            total_commission_earned=c
        ))

    return summary_list


@router.get("/ledger", response_model=List[CommissionLedgerResponse])
def get_commission_ledger(
    driver_id: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db)
):
    """
    获取司机提成流水明细列表（实时入账记录）
    """
    query = db.query(DriverCommissionLedger)
    if driver_id:
        query = query.filter(DriverCommissionLedger.driver_id == driver_id)
    return query.order_by(DriverCommissionLedger.settled_at.desc()).limit(limit).all()
