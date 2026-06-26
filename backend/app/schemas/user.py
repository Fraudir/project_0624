"""模式定义模块 - 用户相关 Pydantic 模型，涵盖注册、登录、用户信息和令牌响应"""
from datetime import datetime  # 导入 datetime 类型，用于表示用户创建时间等时间戳字段

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证器）


class UserCreate(BaseModel):
    """用户注册/创建请求模型，用于接收前端提交的注册表单数据"""
    username: str = Field(min_length=3, max_length=50)  # 用户名，长度限制在 3 到 50 个字符之间
    password: str = Field(min_length=8, max_length=32)  # 登录密码，长度限制在 8 到 32 个字符之间
    phone: str | None = None  # 手机号码，可选字段，未填写时为 None
    real_name: str | None = None  # 真实姓名，可选字段，未填写时为 None


class UserLogin(BaseModel):
    """用户登录请求模型，用于接收前端提交的登录表单数据"""
    username: str  # 登录用户名，必填
    password: str  # 登录密码，必填


class UserResponse(BaseModel):
    """用户信息响应模型，用于在 API 返回中展示用户的基本信息"""
    id: int  # 用户唯一标识 ID，数据库主键
    username: str  # 用户名
    real_name: str | None = None  # 真实姓名，可能为空
    phone: str | None = None  # 手机号码，可能为空
    email: str | None = None  # 电子邮箱地址，可能为空
    role: str  # 用户角色（如 admin、advisor、user 等）
    avatar: str | None = None  # 用户头像的 URL 地址，可能为空
    is_active: bool  # 账户是否处于激活状态（True 激活，False 禁用）
    created_at: datetime | None = None  # 账户创建时间，可能为空（对于尚未持久化的对象）

    class Config:
        """Pydantic 模型配置类，控制模型的运行时行为"""
        from_attributes = True  # 启用 ORM 模式，允许从 SQLAlchemy 模型实例直接构建 Pydantic 模型


class TokenResponse(BaseModel):
    """JWT 令牌响应模型，登录成功后返回访问令牌及用户信息"""
    access_token: str  # JWT 访问令牌字符串，客户端需在后续请求的 Authorization 头中携带
    token_type: str = "bearer"  # 令牌类型标识，遵循 OAuth2 规范，默认为 "bearer"
    user: UserResponse  # 当前登录的用户详细信息，嵌套 UserResponse 模型
