"""模式定义模块 - 持仓相关 Pydantic 模型，包括持仓记录、持仓汇总和交易流水"""
from datetime import datetime  # 导入 datetime 类型，用于表示持仓购买时间和交易时间等时间戳字段

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证与约束）


class PortfolioCreate(BaseModel):
    """持仓记录创建请求模型，用于用户新增一条持仓记录"""
    product_type: str = Field(..., pattern="^(fund|wealth_product)$")  # 产品类型，仅允许 fund（基金）或 wealth_product（理财产品）
    product_id: int  # 关联的产品在对应表中的唯一标识 ID
    product_code: str  # 产品代码（基金代码或理财产品代码）
    product_name: str  # 产品名称（基金全称或理财产品全称）
    hold_shares: float | None = None  # 持有份额（基金单位为份，理财产品可能为万元），可选字段
    hold_amount: float = Field(..., gt=0)  # 持有金额（单位：元），必填，必须大于 0
    cost_amount: float | None = None  # 成本金额（购买时的总投入金额，单位：元），可选字段
    current_nav: float | None = None  # 当前净值（基金的当前单位净值），可选字段
    market_value: float | None = None  # 当前市值（根据当前净值和份额计算得出的总价值），可选字段
    total_return: float | None = None  # 累计收益金额（单位：元），可能为负值表示亏损，可选字段
    return_rate: float | None = None  # 累计收益率（百分比），可能为负值表示亏损，可选字段


class PortfolioUpdate(BaseModel):
    """持仓记录更新请求模型，所有字段均为可选，通常用于刷新市值和收益数据"""
    hold_shares: float | None = None  # 持有份额（更新时可选）
    hold_amount: float | None = None  # 持有金额（更新时可选）
    cost_amount: float | None = None  # 成本金额（更新时可选）
    current_nav: float | None = None  # 当前净值（更新时可选）
    market_value: float | None = None  # 当前市值（更新时可选）
    total_return: float | None = None  # 累计收益金额（更新时可选）
    return_rate: float | None = None  # 累计收益率（更新时可选）


class PortfolioResponse(BaseModel):
    """持仓记录响应模型，用于在 API 返回中展示单个持仓的完整详细信息"""
    id: int  # 持仓记录在数据库中的唯一标识 ID（主键）
    user_id: int  # 关联的用户 ID，标识该持仓记录的所属用户
    product_type: str  # 产品类型（fund 或 wealth_product）
    product_id: int  # 关联的产品 ID
    product_code: str  # 产品代码
    product_name: str  # 产品名称
    hold_shares: float | None = None  # 持有份额
    hold_amount: float  # 持有金额（元）
    cost_amount: float | None = None  # 成本金额（元）
    current_nav: float | None = None  # 当前净值
    market_value: float | None = None  # 当前市值（元）
    total_return: float | None = None  # 累计收益金额（元）
    return_rate: float | None = None  # 累计收益率（百分比）
    purchased_at: datetime | None = None  # 首次购买该产品的时间
    updated_at: datetime | None = None  # 持仓记录最近一次更新的时间

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型


class PortfolioSummary(BaseModel):
    """投资组合汇总模型，聚合统计用户全部持仓的总市值、总成本和总收益"""
    total_market_value: float = 0  # 所有持仓的当前总市值（元），默认为 0
    total_cost: float = 0  # 所有持仓的总成本金额（元），默认为 0
    total_return: float = 0  # 所有持仓的累计总收益金额（元），可能为负值，默认为 0
    total_return_rate: float = 0  # 所有持仓的总体收益率（百分比），默认为 0
    daily_return: float = 0  # 当日总收益金额（元），默认为 0
    daily_return_rate: float = 0  # 当日收益率（百分比），默认为 0
    holdings_count: int = 0  # 持有的产品种类数量（不同产品的个数），默认为 0


class TransactionCreate(BaseModel):
    """交易记录创建请求模型，用于记录用户的申购、赎回、分红等交易行为"""
    type: str = Field(..., pattern="^(subscribe|redeem|dividend|transfer|interest)$")  # 交易类型，仅允许：申购/赎回/分红/转账/利息
    product_type: str = Field(..., pattern="^(fund|wealth_product)$")  # 交易涉及的产品类型，仅允许 fund 或 wealth_product
    product_code: str  # 交易涉及的产品代码
    product_name: str  # 交易涉及的产品名称
    amount: float  # 交易金额（单位：元），正数表示入账，负数表示出账
    nav_at_transaction: float | None = None  # 交易时的产品净值，可选字段
    trade_time: str  # 交易时间，使用 ISO 格式的日期时间字符串
    remarks: str | None = None  # 交易备注信息，可选字段


class TransactionResponse(BaseModel):
    """交易记录响应模型，用于在 API 返回中展示单条交易的完整信息"""
    id: int  # 交易记录在数据库中的唯一标识 ID（主键）
    user_id: int  # 关联的用户 ID，标识该交易的所属用户
    portfolio_id: int | None = None  # 关联的持仓记录 ID，若交易不关联具体持仓则为 None
    type: str  # 交易类型（subscribe/redeem/dividend/transfer/interest）
    product_type: str  # 产品类型（fund 或 wealth_product）
    product_code: str  # 产品代码
    product_name: str  # 产品名称
    amount: float  # 交易金额（元）
    nav_at_transaction: float | None = None  # 交易时的产品净值
    status: str  # 交易状态（如 pending 待处理、confirmed 已确认、cancelled 已取消）
    trade_time: datetime  # 交易发生的时间
    confirmed_at: datetime | None = None  # 交易确认时间（如赎回到账确认时间），可选字段
    remarks: str | None = None  # 交易备注信息

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型
