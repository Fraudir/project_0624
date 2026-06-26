# 从用户模块导入用户相关的 Pydantic 模式类（创建、登录、响应、令牌）
from app.schemas.user import UserCreate, UserLogin, UserResponse, TokenResponse  # noqa: F401
# 从通用模块导入通用响应模式类（统一 API 响应、分页响应）
from app.schemas.common import ApiResponse, PaginatedResponse  # noqa: F401

# 定义模块对外暴露的公共接口列表
__all__ = [
    "UserCreate",          # 用户注册/创建请求的模式类
    "UserLogin",           # 用户登录请求的模式类
    "UserResponse",        # 用户信息响应的模式类
    "TokenResponse",       # JWT 令牌响应的模式类
    "ApiResponse",         # 统一 API 响应包装的模式类
    "PaginatedResponse",   # 分页数据响应的模式类
]
