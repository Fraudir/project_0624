"""模式定义模块 - 理财产品 Pydantic 模型，包括银行理财、结构性存款等产品的完整字段定义"""
from datetime import date, datetime  # 导入 date（日期类型）和 datetime（时间戳类型）

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证与约束）


class WealthProductCreate(BaseModel):
    """理财产品创建请求模型，用于管理员新增理财产品时提交的完整产品信息"""
    code: str = Field(..., min_length=1, max_length=20)  # 理财产品代码，必填，长度范围 1-20 字符
    name: str = Field(..., min_length=1, max_length=200)  # 理财产品全称，必填，长度范围 1-200 字符
    issuer: str = Field(..., min_length=1, max_length=200)  # 发行机构名称（如某银行或理财子公司），必填，长度范围 1-200 字符
    type: str = Field(..., pattern="^(fixed_income|structured|net_value|deposit|insurance)$")  # 理财产品类型，仅允许：固定收益/结构性/净值型/存款/保险
    risk_level: str = Field(..., pattern="^(R1|R2|R3|R4|R5)$")  # 风险等级（银行标准 R1-R5），R1 最低风险，R5 最高风险
    term_days: int | None = None  # 产品期限（单位：天），无固定期限时可为 None
    expected_return_low: float | None = None  # 预期收益率下限（百分比），可选字段
    expected_return_high: float | None = None  # 预期收益率上限（百分比），可选字段
    min_amount: float = 1.0  # 起购金额（单位：万元），默认为 1.0 万元
    increment_amount: float | None = None  # 递增金额（单位：万元），即每次追加的最小金额，可选字段
    subscription_period_start: date | None = None  # 认购期开始日期，可选字段
    subscription_period_end: date | None = None  # 认购期结束日期，可选字段
    value_date: date | None = None  # 起息日（产品开始计算收益的日期），可选字段
    maturity_date: date | None = None  # 到期日（产品结束的日期），可选字段
    early_redemption: bool = False  # 是否支持提前赎回，默认为 False（不可提前赎回）
    redemption_rule: str | None = None  # 赎回规则描述文本（如 "T+2 到账"），可选字段
    guarantee_principal: bool = False  # 是否保本，默认为 False（不保证本金安全）
    description: str | None = None  # 产品详细介绍文本，可选字段
    status: str = "available"  # 产品状态：available（可售）、unavailable（停售），默认可售


class WealthProductUpdate(BaseModel):
    """理财产品更新请求模型，所有字段均为可选，仅提交需要更新的字段即可"""
    name: str | None = None  # 产品全称（更新时可选）
    issuer: str | None = None  # 发行机构名称（更新时可选）
    type: str | None = None  # 产品类型（更新时可选）
    risk_level: str | None = None  # 风险等级 R1-R5（更新时可选）
    term_days: int | None = None  # 产品期限天数（更新时可选）
    expected_return_low: float | None = None  # 预期收益率下限（更新时可选）
    expected_return_high: float | None = None  # 预期收益率上限（更新时可选）
    min_amount: float | None = None  # 起购金额万元（更新时可选）
    increment_amount: float | None = None  # 递增金额万元（更新时可选）
    subscription_period_start: date | None = None  # 认购期开始日期（更新时可选）
    subscription_period_end: date | None = None  # 认购期结束日期（更新时可选）
    value_date: date | None = None  # 起息日（更新时可选）
    maturity_date: date | None = None  # 到期日（更新时可选）
    early_redemption: bool | None = None  # 是否支持提前赎回（更新时可选）
    redemption_rule: str | None = None  # 赎回规则描述（更新时可选）
    guarantee_principal: bool | None = None  # 是否保本（更新时可选）
    description: str | None = None  # 产品详细介绍（更新时可选）
    status: str | None = None  # 产品状态（更新时可选）


class WealthProductResponse(BaseModel):
    """理财产品响应模型，用于在 API 返回中展示理财产品的完整详细信息"""
    id: int  # 产品在数据库中的唯一标识 ID（主键）
    code: str  # 理财产品代码
    name: str  # 理财产品全称
    issuer: str  # 发行机构名称
    type: str  # 产品类型（fixed_income/structured/net_value/deposit/insurance）
    risk_level: str  # 风险等级（R1/R2/R3/R4/R5）
    term_days: int | None = None  # 产品期限（天）
    expected_return_low: float | None = None  # 预期收益率下限
    expected_return_high: float | None = None  # 预期收益率上限
    min_amount: float  # 起购金额（万元）
    increment_amount: float | None = None  # 递增金额（万元）
    subscription_period_start: date | None = None  # 认购期开始日期
    subscription_period_end: date | None = None  # 认购期结束日期
    value_date: date | None = None  # 起息日
    maturity_date: date | None = None  # 到期日
    early_redemption: bool = False  # 是否支持提前赎回
    redemption_rule: str | None = None  # 赎回规则描述
    guarantee_principal: bool = False  # 是否保本
    description: str | None = None  # 产品详细介绍文本
    status: str | None = None  # 产品状态（available 或 unavailable）
    created_at: datetime | None = None  # 理财产品记录在数据库中的创建时间

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型
