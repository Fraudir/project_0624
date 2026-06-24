"""用户认证API"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user import UserCreate, UserLogin, UserResponse, TokenResponse
from app.schemas.common import ApiResponse
from app.services.auth_service import (
    create_user,
    get_user_by_username,
    verify_password,
    create_access_token,
)
from app.middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/auth", tags=["用户认证"])


@router.post("/register", response_model=ApiResponse, status_code=201)
def register(req: UserCreate, db: Session = Depends(get_db)):
    """用户注册"""
    # 检查用户名是否已存在
    existing = get_user_by_username(db, req.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    user = create_user(
        db,
        username=req.username,
        password=req.password,
        phone=req.phone,
        real_name=req.real_name,
    )

    return ApiResponse.ok(
        data=UserResponse.model_validate(user).model_dump(),
        message="注册成功",
    )


@router.post("/login", response_model=ApiResponse)
def login(req: UserLogin, db: Session = Depends(get_db)):
    """用户登录"""
    user = get_user_by_username(db, req.username)
    if not user or not verify_password(req.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用",
        )

    token = create_access_token(user.id, user.username, user.role.value)

    return ApiResponse.ok(
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": UserResponse.model_validate(user).model_dump(),
        },
        message="登录成功",
    )


@router.get("/me", response_model=ApiResponse)
def get_me(current_user=Depends(get_current_user)):
    """获取当前用户信息"""
    return ApiResponse.ok(data=UserResponse.model_validate(current_user).model_dump())
