"""JWT 认证中间件"""  # 模块文档字符串：JWT 认证中间件
from fastapi import Depends, HTTPException, status  # 从 fastapi 导入依赖注入、HTTP 异常和 HTTP 状态码
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials  # 从 fastapi.security 导入 HTTP Bearer 认证方案和凭证类型
from sqlalchemy.orm import Session  # 从 sqlalchemy.orm 导入数据库会话类型

from app.database import get_db  # 从 app.database 导入数据库会话获取函数
from app.services.auth_service import decode_access_token, get_user_by_id  # 从 auth_service 导入 Token 解码和按 ID 获取用户函数

security = HTTPBearer()  # 创建 HTTP Bearer 认证方案实例


async def get_current_user(  # 定义获取当前登录用户的异步函数
    credentials: HTTPAuthorizationCredentials = Depends(security),  # 从请求中提取 Bearer Token 凭证，通过依赖注入获取
    db: Session = Depends(get_db),  # 通过依赖注入获取数据库会话
):
    """获取当前登录用户"""  # 函数文档字符串：获取当前登录用户
    token = credentials.credentials  # 从凭证对象中提取 JWT Token 字符串
    payload = decode_access_token(token)  # 解码 JWT Token，获取载荷数据

    if payload is None:  # 如果载荷为 None，说明 Token 无效或已过期
        raise HTTPException(  # 抛出 HTTP 异常
            status_code=status.HTTP_401_UNAUTHORIZED,  # 设置状态码为 401 未授权
            detail="Token 已过期或无效",  # 错误详情信息
        )

    user_id = payload.get("user_id")  # 从载荷中获取 user_id 字段
    user = get_user_by_id(db, user_id)  # 根据 user_id 从数据库中查询用户

    if user is None:  # 如果用户不存在
        raise HTTPException(  # 抛出 HTTP 异常
            status_code=status.HTTP_401_UNAUTHORIZED,  # 设置状态码为 401 未授权
            detail="用户不存在",  # 错误详情信息
        )

    if not user.is_active:  # 检查用户是否处于激活状态
        raise HTTPException(  # 抛出 HTTP 异常
            status_code=status.HTTP_403_FORBIDDEN,  # 设置状态码为 403 禁止访问
            detail="用户已被禁用",  # 错误详情信息
        )

    return user  # 返回当前登录用户对象


def require_role(*roles: str):  # 定义角色权限校验装饰器工厂函数，接收可变数量的角色字符串参数
    """角色权限校验装饰器工厂"""  # 函数文档字符串：角色权限校验装饰器工厂

    async def role_checker(current_user=Depends(get_current_user)):  # 定义内部异步角色检查函数，依赖注入获取当前用户
        if current_user.role.value not in roles:  # 如果当前用户的角色值不在允许的角色列表中
            raise HTTPException(  # 抛出 HTTP 异常
                status_code=status.HTTP_403_FORBIDDEN,  # 设置状态码为 403 禁止访问
                detail=f"权限不足，需要以下角色之一: {', '.join(roles)}",  # 错误详情：提示需要哪些角色
            )
        return current_user  # 权限校验通过，返回当前用户

    return role_checker  # 返回内部角色检查函数
