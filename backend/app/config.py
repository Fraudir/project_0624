"""应用配置管理"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "智能银行理财顾问系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 数据库
    DATABASE_URL: str = "mysql+pymysql://root:877011@localhost:3306/fin_advisor?charset=utf8mb4"

    # JWT
    JWT_SECRET_KEY: str = "fin-advisor-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24小时

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ChromaDB
    CHROMADB_HOST: str = "localhost"
    CHROMADB_PORT: int = 8001
    CHROMADB_PERSIST_DIR: str = "./chroma_data"

    # LLM
    LLM_API_KEY: str = ""
    LLM_API_BASE: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o"

    # 加密
    ENCRYPTION_KEY: str = "fin-advisor-aes-key-32-bytes!!"  # 生产环境需更换

    class Config:
        env_file = ".env"


settings = Settings()
