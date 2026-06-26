"""用户表"""  # 模块文档字符串：定义用户相关的数据模型
from datetime import datetime  # 导入 datetime 类，用于记录创建和更新时间

from sqlalchemy import Boolean, DateTime, Integer, String, Enum as SAEnum  # 从 SQLAlchemy 导入列类型：布尔、日期时间、整数、字符串，以及将 Enum 别名为 SAEnum
from sqlalchemy.orm import Mapped, mapped_column  # 从 SQLAlchemy ORM 导入类型注解 Mapped 和列映射函数 mapped_column

from app.database import Base  # 从应用数据库模块导入声明式基类 Base
import enum  # 导入 Python 标准库 enum 模块，用于定义枚举类型


class UserRole(str, enum.Enum):  # 定义 UserRole 枚举类，继承 str 和 Enum，表示用户的角色类型
    investor = "investor"  # 投资者角色，值为 "investor"
    advisor = "advisor"  # 顾问角色，值为 "advisor"
    admin = "admin"  # 管理员角色，值为 "admin"


class SysUser(Base):  # 定义 SysUser 模型类，继承自 Base，映射到数据库中的系统用户表
    __tablename__ = "sys_user"  # 指定数据库表名为 sys_user

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键 ID 字段，整数类型，自增
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)  # 用户名字段，最大长度 50，唯一且非空，建立索引
    password: Mapped[str] = mapped_column(String(255), nullable=False)  # 密码字段，最大长度 255，非空
    real_name: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 真实姓名字段，最大长度 50，可为空
    id_number: Mapped[str | None] = mapped_column(String(255), nullable=True)  # 身份证号字段，最大长度 255，可为空
    phone: Mapped[str | None] = mapped_column(String(255), nullable=True)  # 手机号字段，最大长度 255，可为空
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 邮箱字段，最大长度 100，可为空
    role: Mapped[UserRole] = mapped_column(  # 角色字段，使用 UserRole 枚举类型
        SAEnum(UserRole, values_callable=lambda x: [e.value for e in x]),  # 使用 SQLAlchemy 枚举类型，通过 lambda 提取枚举值列表
        default=UserRole.investor,  # 默认角色为投资者
        nullable=False,  # 角色字段不允许为空
    )  # 结束 mapped_column 调用
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)  # 头像字段，存储头像 URL 或路径，最大长度 255，可为空
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # 是否激活字段，布尔类型，默认为 True（激活状态）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 创建时间字段，默认为当前时间
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 更新时间字段，默认为当前时间，并在每次更新时自动刷新
