"""模式定义模块 - 基金产品 Pydantic 模型，包括创建、更新和响应的完整字段定义"""
from datetime import datetime  # 导入 datetime 类型，用于表示基金的创建时间戳

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证与约束）


class FundCreate(BaseModel):
    """基金产品创建请求模型，用于管理员新增基金时提交的完整基金信息"""
    code: str = Field(..., min_length=1, max_length=20)  # 基金代码，必填，长度范围 1-20 字符（如 "000001"）
    name: str = Field(..., min_length=1, max_length=200)  # 基金全称，必填，长度范围 1-200 字符
    type: str = Field(..., pattern="^(stock|bond|hybrid|money|index|qdii|fof)$")  # 基金类型，仅允许：股票/债券/混合/货币/指数/QDII/FOF
    risk_level: str = Field(..., pattern="^(low|medium_low|medium|medium_high|high)$")  # 风险等级，仅允许：低/中低/中/中高/高 五个等级
    nav: float | None = None  # 基金单位净值（Net Asset Value），可选字段，暂无数据时为 None
    accumulated_nav: float | None = None  # 基金累计净值，可选字段，暂无数据时为 None
    daily_return: float | None = None  # 基金日涨跌幅（百分比），可选字段
    annual_return_1y: float | None = None  # 近一年年化收益率，可选字段
    annual_return_3y: float | None = None  # 近三年年化收益率，可选字段
    max_drawdown: float | None = None  # 历史最大回撤率（百分比），可选字段
    fund_size: float | None = None  # 基金规模（单位：亿元），可选字段
    manager_name: str | None = None  # 基金经理姓名，可选字段
    manager_tenure: str | None = None  # 基金经理任职年限描述（如 "5年"），可选字段
    management_fee: float | None = None  # 管理费率（百分比），可选字段
    min_subscription: float | None = None  # 最低认购金额（单位：元），可选字段
    subscription_status: str = "open"  # 认购状态：open（开放申购）、closed（暂停申购），默认开放
    redemption_rule: str | None = None  # 赎回规则描述（如 "T+1 到账"），可选字段
    tags: list[str] | None = None  # 基金标签列表（如 ["稳健", "大盘"]），可选字段
    description: str | None = None  # 基金详细介绍文本，可选字段


class FundUpdate(BaseModel):
    """基金产品更新请求模型，所有字段均为可选，仅提交需要更新的字段即可"""
    name: str | None = None  # 基金全称（更新时可选）
    type: str | None = None  # 基金类型（更新时可选，支持类型切换）
    risk_level: str | None = None  # 风险等级（更新时可选，可调整风险评级）
    nav: float | None = None  # 基金单位净值（更新时可选）
    accumulated_nav: float | None = None  # 基金累计净值（更新时可选）
    daily_return: float | None = None  # 日涨跌幅（更新时可选）
    annual_return_1y: float | None = None  # 近一年年化收益率（更新时可选）
    annual_return_3y: float | None = None  # 近三年年化收益率（更新时可选）
    max_drawdown: float | None = None  # 历史最大回撤率（更新时可选）
    fund_size: float | None = None  # 基金规模（更新时可选）
    manager_name: str | None = None  # 基金经理姓名（更新时可选）
    manager_tenure: str | None = None  # 基金经理任职年限描述（更新时可选）
    management_fee: float | None = None  # 管理费率（更新时可选）
    min_subscription: float | None = None  # 最低认购金额（更新时可选）
    subscription_status: str | None = None  # 认购状态（更新时可选）
    redemption_rule: str | None = None  # 赎回规则描述（更新时可选）
    tags: list[str] | None = None  # 基金标签列表（更新时可选）
    description: str | None = None  # 基金详细介绍文本（更新时可选）


class FundResponse(BaseModel):
    """基金产品响应模型，用于在 API 返回中展示基金的完整详细信息"""
    id: int  # 基金在数据库中的唯一标识 ID（主键）
    code: str  # 基金代码（如 "000001"）
    name: str  # 基金全称
    type: str  # 基金类型（stock/bond/hybrid/money/index/qdii/fof）
    risk_level: str  # 风险等级（low/medium_low/medium/medium_high/high）
    nav: float | None = None  # 基金单位净值
    accumulated_nav: float | None = None  # 基金累计净值
    daily_return: float | None = None  # 日涨跌幅
    annual_return_1y: float | None = None  # 近一年年化收益率
    annual_return_3y: float | None = None  # 近三年年化收益率
    max_drawdown: float | None = None  # 历史最大回撤率
    fund_size: float | None = None  # 基金规模（亿元）
    manager_name: str | None = None  # 基金经理姓名
    manager_tenure: str | None = None  # 基金经理任职年限描述
    management_fee: float | None = None  # 管理费率
    min_subscription: float | None = None  # 最低认购金额（元）
    subscription_status: str | None = None  # 认购状态（open 或 closed）
    redemption_rule: str | None = None  # 赎回规则描述
    tags: list | None = None  # 基金标签列表
    description: str | None = None  # 基金详细介绍文本
    created_at: datetime | None = None  # 基金记录在数据库中的创建时间

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型
