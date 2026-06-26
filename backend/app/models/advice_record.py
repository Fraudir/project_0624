"""投顾记录表"""  # 模块文档字符串：说明本模块定义投顾记录数据表模型
from datetime import datetime  # 从datetime模块导入datetime类，用于记录创建时间

from sqlalchemy import DateTime, Integer, String, Text, JSON, Boolean, ForeignKey  # 从SQLAlchemy导入所需的列类型和约束类型
from sqlalchemy.orm import Mapped, mapped_column  # 从SQLAlchemy ORM导入类型注解Mapped和列映射函数mapped_column

from app.database import Base  # 从应用的database模块导入声明式基类Base


class AdviceRecord(Base):  # 定义投顾记录模型类，继承自SQLAlchemy声明式基类Base
    __tablename__ = "advice_record"  # 设置该模型对应的数据库表名为advice_record

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键id字段：整数类型，自增
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)  # 用户ID字段：整数类型，外键关联sys_user表的id列，不允许为空，建立索引
    risk_level: Mapped[str | None] = mapped_column(String(30), nullable=True)  # 风险等级字段：字符串类型（最大长度30），可为空
    user_query: Mapped[str | None] = mapped_column(Text, nullable=True)  # 用户查询内容字段：长文本类型，可为空
    agent_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)  # 智能投顾分析结果字段：长文本类型，可为空
    recommended_products: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 推荐产品字段：JSON字典类型，可为空
    portfolio_suggestion: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 投资组合建议字段：JSON字典类型，可为空
    disclaimer_shown: Mapped[bool] = mapped_column(Boolean, default=True)  # 免责声明是否已展示字段：布尔类型，默认值为True
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 记录创建时间字段：日期时间类型，默认为当前时间
