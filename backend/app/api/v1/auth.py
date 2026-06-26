"""用户认证API"""  # 模块文档字符串：本模块提供用户认证相关的API接口
from fastapi import APIRouter, Depends, HTTPException, status  # 从FastAPI导入路由、依赖注入、HTTP异常和状态码
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.schemas.user import UserCreate, UserLogin, UserResponse, TokenResponse  # 导入用户相关的Pydantic模型：创建、登录、响应和令牌
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.services.auth_service import (  # 从认证服务模块导入以下函数
    create_user,  # 创建新用户的函数
    get_user_by_username,  # 根据用户名查询用户的函数
    verify_password,  # 验证密码是否匹配的函数
    create_access_token,  # 创建JWT访问令牌的函数
)
from app.middleware.auth_middleware import get_current_user  # 从认证中间件导入获取当前登录用户的依赖

router = APIRouter(prefix="/auth", tags=["用户认证"])  # 创建APIRouter实例，设置路由前缀为/auth，标签为用户认证


@router.post("/register", response_model=ApiResponse, status_code=201)  # 注册POST路由：/auth/register，返回ApiResponse格式，成功状态码201
def register(req: UserCreate, db: Session = Depends(get_db)):  # 用户注册视图函数，接收UserCreate请求体和数据库会话
    """用户注册"""  # 函数文档字符串：用户注册
    # 检查用户名是否已存在  # 注释：检查用户名是否已被注册
    existing = get_user_by_username(db, req.username)  # 调用服务层查询该用户名是否已存在于数据库
    if existing:  # 如果用户名已存在
        raise HTTPException(  # 抛出HTTP异常
            status_code=status.HTTP_409_CONFLICT,  # 状态码设为409冲突
            detail="用户名已存在",  # 返回错误详情：用户名已存在
        )

    user = create_user(  # 调用创建用户函数，传入以下参数
        db,  # 数据库会话
        username=req.username,  # 用户名来自请求体
        password=req.password,  # 密码来自请求体
        phone=req.phone,  # 手机号来自请求体
        real_name=req.real_name,  # 真实姓名来自请求体
    )

    return ApiResponse.ok(  # 返回统一格式的成功响应
        data=UserResponse.model_validate(user).model_dump(),  # 将ORM模型转换为UserResponse Pydantic模型后序列化为字典
        message="注册成功",  # 返回成功提示消息
    )


@router.post("/login", response_model=ApiResponse)  # 登录POST路由：/auth/login，返回ApiResponse格式
def login(req: UserLogin, db: Session = Depends(get_db)):  # 用户登录视图函数，接收UserLogin请求体和数据库会话
    """用户登录"""  # 函数文档字符串：用户登录
    user = get_user_by_username(db, req.username)  # 根据用户名查询用户是否存在
    if not user or not verify_password(req.password, user.password):  # 如果用户不存在或密码验证失败
        raise HTTPException(  # 抛出HTTP异常
            status_code=status.HTTP_401_UNAUTHORIZED,  # 状态码设为401未授权
            detail="用户名或密码错误",  # 返回错误详情：用户名或密码错误
        )

    if not user.is_active:  # 如果用户账号已被禁用
        raise HTTPException(  # 抛出HTTP异常
            status_code=status.HTTP_403_FORBIDDEN,  # 状态码设为403禁止访问
            detail="用户已被禁用",  # 返回错误详情：用户已被禁用
        )

    token = create_access_token(user.id, user.username, user.role.value)  # 为用户生成JWT访问令牌，包含用户ID、用户名和角色

    return ApiResponse.ok(  # 返回统一格式的成功响应
        data={  # 响应数据字典
            "access_token": token,  # JWT访问令牌
            "token_type": "bearer",  # 令牌类型为bearer
            "user": UserResponse.model_validate(user).model_dump(),  # 将用户ORM模型序列化为字典
        },
        message="登录成功",  # 返回成功提示消息
    )


@router.get("/me", response_model=ApiResponse)  # 获取当前用户信息的GET路由：/auth/me，返回ApiResponse格式
def get_me(current_user=Depends(get_current_user)):  # 获取当前用户信息视图函数，通过依赖注入获取当前登录用户
    """获取当前用户信息"""  # 函数文档字符串：获取当前用户信息
    return ApiResponse.ok(data=UserResponse.model_validate(current_user).model_dump())  # 返回当前用户的序列化数据
