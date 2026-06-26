"""数据库连接管理"""  # 模块文档字符串：描述本模块负责数据库连接、会话管理和初始化
from sqlalchemy import create_engine  # 从 SQLAlchemy 库导入 create_engine 函数，用于创建数据库引擎
from sqlalchemy.orm import sessionmaker, DeclarativeBase  # 从 SQLAlchemy ORM 模块导入 sessionmaker（会话工厂）和 DeclarativeBase（声明式基类）

from app.config import settings  # 从应用配置模块导入 settings 实例，用于获取数据库连接 URL 等配置

engine = create_engine(  # 调用 create_engine 创建数据库引擎对象，引擎负责管理数据库连接池和 SQL 执行
    settings.DATABASE_URL,  # 数据库连接 URL：从配置中读取，例如 "mysql+pymysql://root:...@localhost:3306/fin_advisor"
    pool_size=20,  # 连接池大小：常规情况下保持 20 个数据库连接处于就绪状态
    max_overflow=40,  # 连接池最大溢出数：当连接池满时，最多额外再创建 40 个连接（峰值最大 60 个连接）
    pool_pre_ping=True,  # 连接预检开关：每次从连接池获取连接时，先发送 ping 检查连接是否仍然有效
    echo=settings.DEBUG,  # SQL 回显开关：当 DEBUG 模式启用时，将所有执行的 SQL 语句打印到控制台
)  # create_engine 调用结束

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)  # 创建会话工厂 SessionLocal：关闭自动提交和自动刷新，绑定到上面的引擎；每次调用 SessionLocal() 获取一个新的数据库会话


class Base(DeclarativeBase):  # 定义 Base 声明式基类：所有 ORM 模型类都需继承此类，SQLAlchemy 通过它管理模型与表的映射
    pass  # 空语句：Base 类不添加任何额外方法或属性，仅作为声明式映射的基类使用


def get_db():  # 定义 get_db 函数：作为 FastAPI 的依赖项使用，提供数据库会话的生命周期管理
    """FastAPI 依赖注入：获取数据库会话"""  # 函数文档字符串：说明该函数用于 FastAPI 的依赖注入系统，每次请求获取一个会话
    db = SessionLocal()  # 创建新的数据库会话实例：调用 SessionLocal 工厂函数获取一个 SQLAlchemy 会话
    try:  # 开始 try 块：用于确保无论请求处理是否成功，会话都会被正确关闭
        yield db  # yield 产出数据库会话对象：FastAPI 依赖注入会将该 db 对象注入到路由处理函数中
    finally:  # finally 块：无论请求处理过程中是否发生异常，都会执行此代码块
        db.close()  # 关闭数据库会话：将会话归还到连接池，释放数据库连接资源


def init_db():  # 定义 init_db 函数：在应用启动时调用，用于初始化数据库表结构
    """初始化数据库：创建所有表"""  # 函数文档字符串：说明该函数的作用是根据 ORM 模型自动创建所有数据库表
    import app.models  # noqa: F401  确保所有模型被注册到 Base.metadata  # 导入 app.models 模块（触发模型类的注册），使 SQLAlchemy 能识别所有继承 Base 的表模型；noqa: F401 抑制未使用导入的 linter 警告
    Base.metadata.create_all(bind=engine)  # 调用 create_all 方法：根据 Base.metadata 中注册的所有模型，在引擎绑定的数据库中自动创建对应的表（已存在的表会被跳过）
