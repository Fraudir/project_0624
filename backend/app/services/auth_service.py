# 用户认证服务模块文档字符串：描述用户认证相关功能
"""用户认证服务"""
# 从datetime模块导入datetime、timedelta和timezone类，用于处理JWT令牌的过期时间
from datetime import datetime, timedelta, timezone

# 导入bcrypt库，用于密码的哈希加密和验证
import bcrypt
# 导入jwt库（PyJWT），用于生成和解析JSON Web Token
import jwt
# 从SQLAlchemy ORM模块导入Session类型，用于数据库会话类型标注
from sqlalchemy.orm import Session

# 从应用配置模块导入全局设置对象
from app.config import settings
# 从用户模型模块导入SysUser ORM模型类
from app.models.user import SysUser


# 定义密码加密函数，使用bcrypt算法对明文密码进行哈希处理
def hash_password(password: str) -> str:
    # 函数文档字符串：说明密码加密功能
    """密码加密"""
    # 将密码字符串编码为UTF-8字节，使用bcrypt生成随机盐值并进行哈希，然后解码回UTF-8字符串返回
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# 定义密码验证函数，比对明文密码和已哈希密码是否匹配
def verify_password(plain_password: str, hashed_password: str) -> bool:
    # 函数文档字符串：说明密码验证功能
    """密码验证"""
    # 将明文密码和哈希密码分别编码为UTF-8字节，使用bcrypt验证是否匹配，返回布尔结果
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


# 定义JWT访问令牌创建函数
def create_access_token(user_id: int, username: str, role: str) -> str:
    # 函数文档字符串：说明生成JWT Token的功能
    """生成 JWT Token"""
    # 获取当前UTC时间作为令牌创建时间
    now = datetime.now(timezone.utc)
    # 计算令牌过期时间：当前时间 + 配置中的过期分钟数
    expire = now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    # 构造JWT令牌的载荷字典
    payload = {
        # 用户ID
        "user_id": user_id,
        # 用户名
        "username": username,
        # 用户角色
        "role": role,
        # 令牌过期时间（Unix时间戳格式）
        "exp": expire,
        # 令牌签发时间（Unix时间戳格式）
        "iat": now,
    }
    # 使用配置的密钥和算法对载荷进行编码签名，返回JWT字符串
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# 定义JWT令牌解码函数
def decode_access_token(token: str) -> dict | None:
    # 函数文档字符串：说明解析JWT Token的功能
    """解析 JWT Token"""
    # 尝试解码并验证JWT令牌
    try:
        # 使用配置的密钥和算法列表解码令牌，返回载荷字典
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    # 捕获令牌过期异常
    except jwt.ExpiredSignatureError:
        # 令牌已过期，返回None
        return None
    # 捕获无效令牌异常（签名错误、格式错误等）
    except jwt.InvalidTokenError:
        # 令牌无效，返回None
        return None


# 定义根据用户名查询用户的数据库操作函数
def get_user_by_username(db: Session, username: str) -> SysUser | None:
    # 函数文档字符串：说明根据用户名查询用户的功能
    """根据用户名查询用户"""
    # 在数据库中查询用户名匹配的第一条记录，不存在则返回None
    return db.query(SysUser).filter(SysUser.username == username).first()


# 定义根据用户ID查询用户的数据库操作函数
def get_user_by_id(db: Session, user_id: int) -> SysUser | None:
    # 函数文档字符串：说明根据ID查询用户的功能
    """根据ID查询用户"""
    # 在数据库中查询ID匹配的第一条记录，不存在则返回None
    return db.query(SysUser).filter(SysUser.id == user_id).first()


# 定义创建新用户的数据库操作函数
def create_user(db: Session, username: str, password: str, phone: str | None = None, real_name: str | None = None) -> SysUser:
    # 函数文档字符串：说明创建新用户的功能
    """创建新用户"""
    # 构造新的SysUser ORM实例
    user = SysUser(
        # 设置用户名
        username=username,
        # 对明文密码进行哈希处理后设置
        password=hash_password(password),
        # 设置手机号（可选）
        phone=phone,
        # 设置真实姓名（可选）
        real_name=real_name,
    )
    # 将新用户添加到数据库会话
    db.add(user)
    # 提交数据库事务，将用户持久化到数据库
    db.commit()
    # 刷新用户实例，获取数据库生成的ID等默认值
    db.refresh(user)
    # 返回新创建的用户实例
    return user
