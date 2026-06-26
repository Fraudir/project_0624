"""交易记录表"""  # 模块文档字符串：交易记录表
from datetime import datetime  # 从 datetime 模块导入 datetime 类，用于表示交易时间

# 从 sqlalchemy 导入列类型和约束相关的类
from sqlalchemy import (
    DateTime, Integer, String, DECIMAL, ForeignKey,  # 导入 DateTime（日期时间）、Integer（整数）、String（字符串）、DECIMAL（定点小数）、ForeignKey（外键）类型
    Enum as SAEnum,  # 导入 SQLAlchemy 的 Enum 类型并重命名为 SAEnum，避免与 Python 标准库的 enum.Enum 冲突
)
from sqlalchemy.orm import Mapped, mapped_column  # 从 sqlalchemy.orm 导入 Mapped 类型注解和 mapped_column 列映射函数

from app.database import Base  # 从 app.database 模块导入 SQLAlchemy 声明式基类 Base
import enum  # 导入 Python 标准库的 enum 模块，用于定义枚举类型

# 空行：分隔导入语句和类定义
class TransactionType(str, enum.Enum):  # 定义交易类型枚举类，继承自 str 和 enum.Enum，支持字符串比较和序列化
    subscribe = "subscribe"   # 申购：客户购买基金/理财产品的交易类型
    redeem = "redeem"         # 赎回：客户卖出或赎回基金/理财产品的交易类型
    dividend = "dividend"     # 分红：产品分红产生的交易类型
    transfer = "transfer"     # 转换：产品之间转换产生的交易类型
    interest = "interest"     # 结息：利息结算产生的交易类型

# 空行：分隔两个枚举类定义
class TransactionStatus(str, enum.Enum):  # 定义交易状态枚举类，继承自 str 和 enum.Enum，用于表示交易的处理状态
    pending = "pending"  # 待处理：交易已提交但尚未确认
    confirmed = "confirmed"  # 已确认：交易已被系统确认并生效
    failed = "failed"  # 失败：交易处理过程中发生错误，未能完成
    cancelled = "cancelled"  # 已取消：交易被用户或系统取消

# 空行：分隔枚举类定义和数据模型类定义
class Transaction(Base):  # 定义交易记录 ORM 模型类，继承自 Base（SQLAlchemy 声明式基类）
    __tablename__ = "transaction"  # 指定对应的数据库表名为 "transaction"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键 ID：整数类型，自增主键，唯一标识每笔交易记录
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)  # 用户 ID：外键关联到 sys_user 表的 id 字段，不可为空，建立索引以加速查询
    portfolio_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("portfolio.id"), nullable=True)  # 组合 ID：外键关联到 portfolio 表的 id 字段，可为空（部分交易可能不关联组合）
    type: Mapped[TransactionType] = mapped_column(  # 交易类型：使用 SAEnum 映射到 TransactionType 枚举，不可为空
        SAEnum(TransactionType, values_callable=lambda x: [e.value for e in x]),  # 创建 SAEnum 列，使用 values_callable 从枚举成员中提取实际存储的字符串值
        nullable=False,  # 指示该列不可为空，每笔交易必须有明确的交易类型
    )
    product_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 产品类型：字符串类型，最大长度 20 个字符，不可为空，用于区分基金/理财等产品大类
    product_code: Mapped[str] = mapped_column(String(20), nullable=False)  # 产品代码：字符串类型，最大长度 20 个字符，不可为空，存储产品的唯一业务代码
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)  # 产品名称：字符串类型，最大长度 200 个字符，不可为空，存储产品的完整名称
    amount: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)  # 交易金额：定点小数类型，共 15 位其中 2 位小数，不可为空，记录交易的资金数额
    nav_at_transaction: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)  # 交易时净值：定点小数类型，共 10 位其中 4 位小数，可为空，记录交易发生时的产品单位净值
    status: Mapped[TransactionStatus] = mapped_column(  # 交易状态：使用 SAEnum 映射到 TransactionStatus 枚举
        SAEnum(TransactionStatus, values_callable=lambda x: [e.value for e in x]),  # 创建 SAEnum 列，使用 values_callable 从枚举成员中提取实际存储的字符串值
        default=TransactionStatus.pending,  # 默认值为 TransactionStatus.pending（待处理），新创建的交易默认为待处理状态
    )
    trade_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)  # 交易时间：DateTime 类型，不可为空，记录交易实际发生的日期和时间
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 确认时间：DateTime 类型，可为空，记录交易被系统确认的日期和时间（未确认时为空）
    remarks: Mapped[str | None] = mapped_column(String(500), nullable=True)  # 备注信息：字符串类型，最大长度 500 个字符，可为空，用于存储交易的附加说明信息
