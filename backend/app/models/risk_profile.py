"""风险偏好档案表"""  # 模块文档字符串：描述本模块为风险偏好档案表
from datetime import datetime  # 从datetime模块导入datetime类，用于处理日期时间

  # 空行：分隔导入语句

from sqlalchemy import DateTime, Integer, String, JSON, ForeignKey, Enum as SAEnum  # 从SQLAlchemy导入列类型和约束：DateTime日期时间、Integer整数、String字符串、JSON类型、ForeignKey外键、Enum枚举（别名为SAEnum）
from sqlalchemy.orm import Mapped, mapped_column  # 从SQLAlchemy ORM导入类型注解Mapped和列映射函数mapped_column

  # 空行：分隔不同来源的导入

from app.database import Base  # 从应用数据库模块导入Base基类，用于声明式ORM映射
import enum  # 导入Python标准库enum，用于定义枚举类型

  # 空行：分隔导入部分与类定义

  # 空行：额外空行，增强代码可读性

class RiskLevel(str, enum.Enum):  # 定义风险等级枚举类，继承自str和enum.Enum，支持字符串比较
    conservative = "conservative"  # 保守型：风险承受能力最低，追求本金安全
    moderate = "moderate"  # 稳健型：能接受较低风险，追求稳定收益
    balanced = "balanced"  # 平衡型：风险与收益之间寻求均衡
    growth = "growth"  # 成长型：愿意承担较高风险以获取更高收益
    aggressive = "aggressive"  # 进取型：风险承受能力最高，追求最大资本增值

  # 空行：分隔不同的枚举类定义

  # 空行：额外空行，增强代码可读性

class InvestmentHorizon(str, enum.Enum):  # 定义投资期限枚举类，继承自str和enum.Enum，描述投资周期
    short = "short"  # 短期：投资期限较短，通常1年以内
    medium = "medium"  # 中期：投资期限中等，通常1-5年
    long = "long"  # 长期：投资期限较长，通常5年以上

  # 空行：分隔枚举类与数据模型类

  # 空行：额外空行，增强代码可读性

class RiskProfile(Base):  # 定义风险偏好档案ORM模型类，继承自Base基类
    __tablename__ = "risk_profile"  # 指定对应的数据库表名为risk_profile

  # 空行：分隔表名与列定义

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键ID字段：整数类型，自增主键
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), unique=True, nullable=False)  # 用户ID字段：整数类型，外键关联sys_user表的id列，唯一约束，不允许为空
    risk_level: Mapped[RiskLevel] = mapped_column(  # 风险等级字段：映射为RiskLevel枚举类型
        SAEnum(RiskLevel, values_callable=lambda x: [e.value for e in x]),  # 使用SQLAlchemy枚举类型，通过values_callable回调获取枚举所有值
        nullable=False,  # 风险等级字段不允许为空
    )  # 闭合risk_level的mapped_column调用
    score: Mapped[int] = mapped_column(Integer, nullable=False)  # 风险评分字段：整数类型，不允许为空，表示风险测评得分
    investment_horizon: Mapped[InvestmentHorizon | None] = mapped_column(  # 投资期限字段：可为空的InvestmentHorizon枚举类型
        SAEnum(InvestmentHorizon, values_callable=lambda x: [e.value for e in x]),  # 使用SQLAlchemy枚举类型，通过values_callable回调获取枚举所有值
        nullable=True,  # 投资期限字段允许为空
    )  # 闭合investment_horizon的mapped_column调用
    investment_goal: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 投资目标字段：可为空的字符串类型，最大长度50字符
    answers: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 测评答案字段：可为空的字典类型，以JSON格式存储用户答题记录
    tested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 测评时间字段：日期时间类型，默认值为当前时间（创建时记录）
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 更新时间字段：日期时间类型，默认值为当前时间，每次更新记录时自动刷新
