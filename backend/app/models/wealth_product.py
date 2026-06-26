"""理财产品表"""  # 模块文档字符串：描述本模块为理财产品表模型
from datetime import date, datetime  # 从标准库datetime导入date和datetime类，用于日期时间字段

from sqlalchemy import (  # 从SQLAlchemy导入所需的列类型和枚举工厂
    Date, DateTime, Integer, String, Text, JSON, DECIMAL, Boolean,  # 列类型：日期、日期时间、整数、字符串、文本、JSON、定点小数、布尔
    Enum as SAEnum,  # SQLAlchemy的枚举类型，别名为SAEnum以区别于Python标准库enum
)
from sqlalchemy.orm import Mapped, mapped_column  # 从SQLAlchemy ORM导入类型标注Mapped和列映射函数mapped_column

from app.database import Base  # 从应用数据库模块导入声明性基类Base
import enum  # 导入Python标准库enum，用于定义枚举类


class ProductType(str, enum.Enum):  # 理财产品类型枚举，继承str和Enum，枚举值可直接比较
    fixed_income = "fixed_income"  # 固定收益类产品
    structured = "structured"  # 结构性理财产品
    net_value = "net_value"  # 净值型产品
    deposit = "deposit"  # 存款类产品
    insurance = "insurance"  # 保险类产品


class ProductRiskLevel(str, enum.Enum):  # 产品风险等级枚举，继承str和Enum
    R1 = "R1"  # 风险等级R1（最低风险，保守型）
    R2 = "R2"  # 风险等级R2（较低风险，稳健型）
    R3 = "R3"  # 风险等级R3（中等风险，平衡型）
    R4 = "R4"  # 风险等级R4（较高风险，成长型）
    R5 = "R5"  # 风险等级R5（高风险，进取型）


class ProductStatus(str, enum.Enum):  # 产品销售状态枚举，继承str和Enum
    available = "available"  # 可售状态：产品当前可购买
    sold_out = "sold_out"  # 售罄状态：产品已售完
    expired = "expired"  # 已过期：产品已到期或下线


class WealthProduct(Base):  # 理财产品ORM模型类，继承自Base声明性基类
    __tablename__ = "wealth_product"  # 指定对应的数据库表名为wealth_product

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键ID，整数类型，自增
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 产品唯一代码，最长20字符，唯一且非空
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)  # 产品名称，最长200字符，非空，建立索引以便查询
    issuer: Mapped[str] = mapped_column(String(200), nullable=False)  # 发行机构名称，最长200字符，非空
    type: Mapped[ProductType] = mapped_column(  # 产品类型，使用ProductType枚举
        SAEnum(ProductType, values_callable=lambda x: [e.value for e in x]),  # 创建SAEnum列，枚举值通过lambda提取所有成员的值列表
        nullable=False,  # 产品类型字段不可为空
    )
    risk_level: Mapped[ProductRiskLevel] = mapped_column(  # 风险等级，使用ProductRiskLevel枚举
        SAEnum(ProductRiskLevel, values_callable=lambda x: [e.value for e in x]),  # 创建SAEnum列，枚举值通过lambda提取所有成员的值列表
        nullable=False,  # 风险等级字段不可为空
    )
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 产品期限（天），可为空
    expected_return_low: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)  # 预期最低收益率，DECIMAL(6,4)精度，可为空
    expected_return_high: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)  # 预期最高收益率，DECIMAL(6,4)精度，可为空
    min_amount: Mapped[float] = mapped_column(DECIMAL(12, 2), nullable=False)  # 最低起购金额，DECIMAL(12,2)精度，非空
    increment_amount: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)  # 递增购买金额（步长），DECIMAL(12,2)精度，可为空
    subscription_period_start: Mapped[date | None] = mapped_column(Date, nullable=True)  # 认购期开始日期，可为空
    subscription_period_end: Mapped[date | None] = mapped_column(Date, nullable=True)  # 认购期结束日期，可为空
    value_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 产品起息日（T日），可为空
    maturity_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 产品到期日，可为空
    early_redemption: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否支持提前赎回，布尔类型，默认False
    redemption_rule: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 赎回规则说明，最长200字符，可为空
    guarantee_principal: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否保本，布尔类型，默认False（不保本）
    description: Mapped[str | None] = mapped_column(Text, nullable=True)  # 产品详细描述，文本类型，可为空
    embedding_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 向量嵌入ID，用于RAG检索，最长100字符，可为空
    status: Mapped[ProductStatus] = mapped_column(  # 产品销售状态，使用ProductStatus枚举
        SAEnum(ProductStatus, values_callable=lambda x: [e.value for e in x]),  # 创建SAEnum列，枚举值通过lambda提取所有成员的值列表
        default=ProductStatus.available,  # 默认值为可售状态
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 记录创建时间，默认值为当前时间
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 记录更新时间，创建时默认为当前时间，更新时自动刷新
