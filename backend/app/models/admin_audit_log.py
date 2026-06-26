"""管理员操作审计日志表"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AdminAuditLog(Base):
    """管理员操作审计日志"""

    __tablename__ = "admin_audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # CREATE/UPDATE/DELETE
    target_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # fund/wealth_product/article
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    target_name: Mapped[str] = mapped_column(String(200), nullable=True)
    old_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 改前的值（仅 UPDATE）
    new_values: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 改后的值（CREATE/UPDATE）
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
