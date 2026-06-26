"""持仓表"""  # 模块文档字符串：表示该模块为持仓表模型
from datetime import datetime  # 从datetime模块导入datetime类，用于记录时间字段

# 空行：分隔导入区块，增强可读性
from sqlalchemy import (  # 从sqlalchemy核心包导入多个类型和函数
    DateTime, Integer, String, DECIMAL, ForeignKey,  # 导入列类型：日期时间、整数、字符串、定点小数、外键
    Enum as SAEnum,  # 导入Enum并重命名为SAEnum，用于定义数据库枚举列
)  # 结束sqlalchemy核心导入语句
from sqlalchemy.orm import Mapped, mapped_column  # 从ORM包导入Mapped类型注解和mapped_column列定义函数

# 空行：分隔导入区块，增强可读性
from app.database import Base  # 从应用的database模块导入Base基类，用于声明式ORM映射
import enum  # 导入Python标准库enum，用于定义Python枚举类型

# 空行：分隔导入与类定义区块
# 空行：在类定义前添加额外间隔，增强可读性
class ProductTypeEnum(str, enum.Enum):  # 定义产品类型枚举类，继承自str和Enum，值可直接作字符串比较
    fund = "fund"  # 枚举成员：基金类型，值为"fund"
    wealth_product = "wealth_product"  # 枚举成员：理财产品类型，值为"wealth_product"

# 空行：分隔两个类的定义
# 空行：为Portfolio类定义添加额外间隔
class Portfolio(Base):  # 定义持仓表ORM模型类，继承自Base基类
    __tablename__ = "portfolio"  # 指定对应的数据库表名为"portfolio"

    # 空行：分隔表名声明与列定义
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键ID列：整数类型，自增主键
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)  # 用户ID列：外键关联sys_user.id，非空，建立索引
    product_type: Mapped[ProductTypeEnum] = mapped_column(  # 产品类型列：使用ProductTypeEnum枚举类型
        SAEnum(ProductTypeEnum, values_callable=lambda x: [e.value for e in x]),  # 数据库枚举列定义，使用lambda提取枚举成员的值列表
        nullable=False,  # 产品类型字段不允许为空
    )  # 结束product_type列的mapped_column定义
    product_id: Mapped[int] = mapped_column(Integer, nullable=False)  # 产品ID列：整数类型，非空
    product_code: Mapped[str] = mapped_column(String(20), nullable=False)  # 产品代码列：字符串类型，最大长度20，非空
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)  # 产品名称列：字符串类型，最大长度200，非空
    hold_shares: Mapped[float | None] = mapped_column(DECIMAL(15, 4), nullable=True)  # 持有份额列：定点小数精度15位其中4位小数，可为空
    hold_amount: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)  # 持仓金额列：定点小数精度15位其中2位小数，非空
    cost_amount: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)  # 成本金额列：定点小数精度15位其中2位小数，可为空
    current_nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)  # 当前净值列：定点小数精度10位其中4位小数，可为空
    market_value: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)  # 市值列：定点小数精度15位其中2位小数，可为空
    total_return: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)  # 总收益列：定点小数精度12位其中2位小数，可为空
    return_rate: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)  # 收益率列：定点小数精度8位其中4位小数，可为空
    purchased_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 购买时间列：日期时间类型，默认值为当前时间
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 更新时间列：日期时间类型，默认值为当前时间，更新时自动设为当前时间
