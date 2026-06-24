"""投顾记录表"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, JSON, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AdviceRecord(Base):
    __tablename__ = "advice_record"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)
    risk_level: Mapped[str | None] = mapped_column(String(30), nullable=True)
    user_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_products: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    portfolio_suggestion: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    disclaimer_shown: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
