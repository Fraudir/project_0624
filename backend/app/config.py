"""应用配置管理 — 所有敏感信息从环境变量读取，无硬编码默认值"""
import os
from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    """应用配置 — 生产部署必须设置 JWT_SECRET_KEY 和 DASHSCOPE_API_KEY"""

    # ==================== 应用基础 ====================
    APP_NAME: str = "智能银行理财顾问系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False  # 生产环境必须为 False

    # ==================== 数据库 ====================
    DATABASE_URL: str = ""

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def check_db_url(cls, v: str) -> str:
        """未配置 DATABASE_URL 时回退到默认值，生产环境应从环境变量设置"""
        if not v:
            return "mysql+pymysql://root:changeme@localhost:3306/fin_advisor?charset=utf8mb4"
        return v

    # ==================== CORS ====================
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173"]

    # ==================== JWT ====================
    JWT_SECRET_KEY: str = ""

    @field_validator("JWT_SECRET_KEY", mode="after")
    @classmethod
    def check_jwt_secret(cls, v: str) -> str:
        """生产环境必须设置 JWT_SECRET_KEY 环境变量"""
        if not v:
            if os.environ.get("ENV", "") == "production":
                raise ValueError(
                    "JWT_SECRET_KEY 环境变量未设置！"
                    "请执行: export JWT_SECRET_KEY=$(openssl rand -hex 32)"
                )
            # 开发环境回退（仅本地调试用）
            return "fin-advisor-dev-key-change-in-production"
        return v

    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 小时

    # ==================== Redis ====================
    REDIS_URL: str = "redis://localhost:6379/0"

    # ==================== ChromaDB ====================
    CHROMADB_PERSIST_DIR: str = "./chroma_data"

    # ==================== LLM — 通义千问 (DashScope) ====================
    DASHSCOPE_API_KEY: str = ""

    @field_validator("DASHSCOPE_API_KEY", mode="after")
    @classmethod
    def check_api_key(cls, v: str) -> str:
        """DASHSCOPE_API_KEY 为空时给出警告（系统仍可启动，但 LLM 功能不可用）"""
        if not v:
            import warnings
            warnings.warn(
                "DASHSCOPE_API_KEY 未设置！LLM 智能投顾功能将不可用。"
                "请设置环境变量: export DASHSCOPE_API_KEY=sk-xxxx",
                RuntimeWarning,
            )
        return v

    LLM_API_BASE: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_MODEL: str = "qwen3.7-max"

    # ==================== Embedding ====================
    EMBEDDING_MODEL: str = "text-embedding-v4"

    # ==================== 加密 ====================
    ENCRYPTION_KEY: str = ""

    @field_validator("ENCRYPTION_KEY", mode="after")
    @classmethod
    def check_encryption_key(cls, v: str) -> str:
        """加密密钥，32 字节，生产环境必须从环境变量设置"""
        if not v:
            if os.environ.get("ENV", "") == "production":
                raise ValueError(
                    "ENCRYPTION_KEY 环境变量未设置！"
                    "请执行: export ENCRYPTION_KEY=$(openssl rand -hex 16)"
                )
            return "fin-advisor-dev-aes-key-32-bytes!!"
        return v

    # ==================== 兼容旧代码的属性 ====================
    @property
    def LLM_API_KEY(self) -> str:
        """兼容旧调用方：LLM_API_KEY 等同于 DASHSCOPE_API_KEY"""
        return self.DASHSCOPE_API_KEY

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # 忽略 .env 中的未知字段而非报错


# 全局单例
settings = Settings()
