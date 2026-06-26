"""基金产品表"""  # 模块文档字符串：定义基金产品数据表
from datetime import datetime  # 从datetime模块导入datetime类，用于记录时间戳

from sqlalchemy import (  # 从SQLAlchemy导入所需的列类型和函数
    DateTime, Integer, String, Text, JSON, DECIMAL, Boolean,  # 导入日期时间、整数、字符串、长文本、JSON、定点小数、布尔类型
    Enum as SAEnum,  # 导入枚举类型并重命名为SAEnum，用于数据库枚举列
)
from sqlalchemy.orm import Mapped, mapped_column  # 从ORM模块导入Mapped类型注解和mapped_column列定义函数

from app.database import Base  # 从app.database模块导入Base基类，所有ORM模型均需继承它
import enum  # 导入Python标准库enum，用于定义枚举类


class FundType(str, enum.Enum):  # 定义基金类型枚举类，继承str和Enum，便于序列化和比较
    stock = "stock"  # 股票型基金
    bond = "bond"  # 债券型基金
    hybrid = "hybrid"  # 混合型基金
    money = "money"  # 货币市场基金
    index = "index"  # 指数型基金
    qdii = "qdii"  # QDII基金（合格境内机构投资者，可投资海外市场）
    fof = "fof"  # FOF基金（基金中的基金，投资于其他基金）


class FundRiskLevel(str, enum.Enum):  # 定义基金风险等级枚举类，继承str和Enum
    low = "low"  # 低风险等级
    medium_low = "medium_low"  # 中低风险等级
    medium = "medium"  # 中等风险等级
    medium_high = "medium_high"  # 中高风险等级
    high = "high"  # 高风险等级


class SubscriptionStatus(str, enum.Enum):  # 定义基金申购状态枚举类，继承str和Enum
    open = "open"  # 开放申购状态
    restricted = "restricted"  # 限制申购状态（如限制大额申购）
    closed = "closed"  # 暂停申购状态


class Fund(Base):  # 定义Fund ORM模型类，继承Base，映射到数据库的fund表
    __tablename__ = "fund"  # 指定数据库表名为"fund"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键ID，整数类型，自增
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 基金代码，最长20字符，唯一且不能为空
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)  # 基金名称，最长200字符，不能为空，建立索引加速查询
    type: Mapped[FundType] = mapped_column(  # 基金类型字段，使用FundType枚举
        SAEnum(FundType, values_callable=lambda x: [e.value for e in x]),  # 将FundType枚举的值映射为数据库枚举列
        nullable=False,  # 不能为空
    )
    risk_level: Mapped[FundRiskLevel] = mapped_column(  # 风险等级字段，使用FundRiskLevel枚举
        SAEnum(FundRiskLevel, values_callable=lambda x: [e.value for e in x]),  # 将FundRiskLevel枚举的值映射为数据库枚举列
        nullable=False,  # 不能为空
    )
    nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)  # 单位净值（NAV），精度10位含4位小数，可为空
    accumulated_nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)  # 累计净值，精度10位含4位小数，可为空
    daily_return: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)  # 日收益率，精度8位含4位小数，可为空
    annual_return_1y: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)  # 近1年年化收益率，精度8位含4位小数，可为空
    annual_return_3y: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)  # 近3年年化收益率，精度8位含4位小数，可为空
    max_drawdown: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)  # 最大回撤，精度8位含4位小数，可为空
    fund_size: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)  # 基金规模（亿元），精度15位含2位小数，可为空
    manager_name: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 基金经理姓名，最长100字符，可为空
    manager_tenure: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 基金经理任职期限，最长50字符，可为空
    management_fee: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)  # 管理费率，精度6位含4位小数，可为空
    min_subscription: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)  # 最低认购金额，精度12位含2位小数，可为空
    subscription_status: Mapped[SubscriptionStatus] = mapped_column(  # 申购状态字段，使用SubscriptionStatus枚举
        SAEnum(SubscriptionStatus, values_callable=lambda x: [e.value for e in x]),  # 将SubscriptionStatus枚举的值映射为数据库枚举列
        default=SubscriptionStatus.open,  # 默认值为开放申购状态
    )
    redemption_rule: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 赎回规则描述，最长100字符，可为空
    tags: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 标签字段，JSON类型存储键值对，可为空
    description: Mapped[str | None] = mapped_column(Text, nullable=True)  # 基金简介描述，Text长文本类型，可为空
    embedding_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 向量嵌入ID，用于RAG检索，最长100字符，可为空
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 记录创建时间，默认值为当前时间
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 记录更新时间，创建时默认当前时间，更新时自动刷新
