"""用户认证服务"""
from datetime import datetime, timedelta

import bcrypt
import jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import SysUser


def hash_password(password: str) -> str:
    """密码加密"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """密码验证"""
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(user_id: int, username: str, role: str) -> str:
    """生成 JWT Token"""
    expire = datetime.now() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": expire,
        "iat": datetime.now(),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """解析 JWT Token"""
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_user_by_username(db: Session, username: str) -> SysUser | None:
    """根据用户名查询用户"""
    return db.query(SysUser).filter(SysUser.username == username).first()


def get_user_by_id(db: Session, user_id: int) -> SysUser | None:
    """根据ID查询用户"""
    return db.query(SysUser).filter(SysUser.id == user_id).first()


def create_user(db: Session, username: str, password: str, phone: str | None = None, real_name: str | None = None) -> SysUser:
    """创建新用户"""
    user = SysUser(
        username=username,
        password=hash_password(password),
        phone=phone,
        real_name=real_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
