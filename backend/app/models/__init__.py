from app.database import Base

# 导入所有模型，确保它们被注册到 Base.metadata
from app.models.user import SysUser
from app.models.risk_profile import RiskProfile
from app.models.fund import Fund
from app.models.wealth_product import WealthProduct
from app.models.portfolio import Portfolio
from app.models.transaction import Transaction
from app.models.advice_record import AdviceRecord
from app.models.article import Article

__all__ = [
    "Base",
    "SysUser",
    "RiskProfile",
    "Fund",
    "WealthProduct",
    "Portfolio",
    "Transaction",
    "AdviceRecord",
    "Article",
]
