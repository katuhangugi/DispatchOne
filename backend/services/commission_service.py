import logging
from typing import Tuple, Optional
from sqlalchemy.orm import Session
from models import CommissionRule, DriverCommissionLedger

logger = logging.getLogger("dispatchone.commission")

# 司机半提成基准标准 (木/纸/托/床 × 大/中/小客户规模)
# 提货地址(工厂)日均发货量: 0-100KG -> 小(0-3T), 100-500KG -> 中(3-15T), 500KG以上 -> 大(15T以上)
COMMISSION_MATRIX = {
    "木": {"大": 22.0, "中": 45.0, "小": 85.0},
    "纸": {"大": 16.0, "中": 32.0, "小": 64.0},
    "托": {"大": 6.0, "中": 14.0, "小": 24.0},
    "床": {"大": 9.0, "中": 18.0, "小": 36.0},
}

DEFAULT_FALLBACK = {"大": 16.0, "中": 32.0, "小": 64.0}

def normalize_category(cat: str) -> str:
    if not cat: return "纸"
    c = str(cat).strip()
    if "木" in c: return "木"
    if "纸" in c: return "纸"
    if "托" in c: return "托"
    if "床" in c: return "床"
    return "纸"

def determine_client_tier(weight_tons: float, monthly_tons: Optional[float] = None) -> str:
    if monthly_tons is not None and monthly_tons > 0:
        if monthly_tons > 15.0: return "大"
        if monthly_tons >= 3.0: return "中"
        return "小"
    # 单次吨位对照日发货量段: >500KG为大, 100-500KG为中, <100KG为小
    if weight_tons >= 0.5: return "大"
    if weight_tons >= 0.1: return "中"
    return "小"

class CommissionService:

    @staticmethod
    def match_rate(db: Session, target_name: str, category: str, weight_tons: float = 0.5) -> Tuple[float, str, str]:
        """
        匹配计提单价：
        1. 优先在数据库 commission_rules 查找客户专属规则
        2. 若无专属规则，则按照 阶梯吨位(大/中/小) × 包装品类(木/纸/托/床) 半提成标准核算
        返回: (单价, 品类简称, 客户规模大中小)
        """
        norm_cat = normalize_category(category)
        tier = determine_client_tier(weight_tons)

        # 数据库中查找定制规则
        rule = db.query(CommissionRule).filter(
            CommissionRule.is_active == True,
            CommissionRule.packaging_category.ilike(f"%{norm_cat}%"),
            CommissionRule.target_name.ilike(f"%{target_name}%")
        ).first()

        if rule:
            logger.info(f"Matched custom rule: {rule.target_name} ({category}) -> {rule.rate_per_ton} 元/吨")
            return float(rule.rate_per_ton), norm_cat, tier

        # 匹配半提成标准矩阵
        cat_matrix = COMMISSION_MATRIX.get(norm_cat, DEFAULT_FALLBACK)
        rate = cat_matrix.get(tier, 32.0)
        logger.info(f"Matrix benchmark matched: 品类={norm_cat}, 客户规模={tier} -> 单价={rate} 元/单位")
        return float(rate), norm_cat, tier

    @staticmethod
    def record_commission(
        db: Session,
        driver_id: str,
        driver_name: str,
        waybill_no: str,
        shipper_name: str,
        category: str,
        weight_tons: float
    ) -> Tuple[float, float, DriverCommissionLedger]:
        """
        计算并入账单笔提成
        返回: (单价, 总提成金额, 流水记录对象)
        """
        rate, norm_cat, tier = CommissionService.match_rate(db, shipper_name, category, weight_tons)
        total_amount = round(weight_tons * rate, 2)

        ledger_entry = DriverCommissionLedger(
            driver_id=driver_id,
            driver_name=driver_name,
            waybill_no=waybill_no,
            shipper_name=shipper_name,
            packaging_category=f"{norm_cat} ({tier}客户)",
            weight_tons=weight_tons,
            rate_per_ton=rate,
            total_commission=total_amount,
            status="SETTLED"
        )
        db.add(ledger_entry)
        db.commit()
        db.refresh(ledger_entry)

        logger.info(f"Commission settled: {driver_name} - {waybill_no}: {weight_tons}t * {rate} ({norm_cat}/{tier}) = +¥{total_amount}")
        return rate, total_amount, ledger_entry
