from app.database import Base  # 从 app.database 模块导入 Base 基类（SQLAlchemy 声明式基类）

# 导入所有模型，确保它们被注册到 Base.metadata
# 通过导入操作将各 ORM 模型类注册到 Base.metadata 中，以便 Alembic 迁移和建表时能识别所有模型
from app.models.user import SysUser  # 从 app.models.user 模块导入 SysUser 系统用户模型
from app.models.risk_profile import RiskProfile  # 从 app.models.risk_profile 模块导入 RiskProfile 风险画像模型
from app.models.fund import Fund  # 从 app.models.fund 模块导入 Fund 基金模型
from app.models.wealth_product import WealthProduct  # 从 app.models.wealth_product 模块导入 WealthProduct 理财产品模型
from app.models.portfolio import Portfolio  # 从 app.models.portfolio 模块导入 Portfolio 投资组合模型
from app.models.transaction import Transaction  # 从 app.models.transaction 模块导入 Transaction 交易记录模型
from app.models.advice_record import AdviceRecord  # 从 app.models.advice_record 模块导入 AdviceRecord 投资建议记录模型
from app.models.article import Article  # 从 app.models.article 模块导入 Article 文章/资讯模型
from app.models.admin_audit_log import AdminAuditLog

__all__ = [  # 定义本模块的公开接口列表，限制 from module import * 时可导出的名称
    "Base",  # 公开 Base 基类，供外部使用者进行数据库表定义和查询
    "SysUser",  # 公开 SysUser 系统用户模型，对应数据库中的系统用户表
    "RiskProfile",  # 公开 RiskProfile 风险画像模型，对应数据库中的风险测评表
    "Fund",  # 公开 Fund 基金模型，对应数据库中的基金信息表
    "WealthProduct",  # 公开 WealthProduct 理财产品模型，对应数据库中的理财产品表
    "Portfolio",  # 公开 Portfolio 投资组合模型，对应数据库中的用户持仓表
    "Transaction",  # 公开 Transaction 交易记录模型，对应数据库中的交易流水表
    "AdviceRecord",  # 公开 AdviceRecord 投资建议记录模型，对应数据库中的投顾建议历史表
    "Article",
    "AdminAuditLog",  # 公开 Article 文章/资讯模型，对应数据库中的内容文章表
]
