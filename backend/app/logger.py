"""统一日志配置 — 基于 structlog 的结构化日志"""
import logging
import structlog

# 配置标准库日志（供 SQLAlchemy / uvicorn 使用）
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)

# 配置 structlog（业务代码使用）
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,             # 按级别过滤
        structlog.stdlib.add_logger_name,             # 添加 logger 名称
        structlog.stdlib.add_log_level,               # 添加日志级别
        structlog.stdlib.PositionalArgumentsFormatter(),  # 格式化 %s 占位符
        structlog.processors.TimeStamper(fmt="iso"),   # ISO 8601 时间戳
        structlog.processors.StackInfoRenderer(),      # 堆栈信息渲染
        structlog.processors.format_exc_info,          # 异常信息格式化
        structlog.dev.ConsoleRenderer(),               # 开发环境彩色输出
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """获取结构化日志实例"""
    return structlog.get_logger(name or __name__)
