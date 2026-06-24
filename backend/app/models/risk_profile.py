"""风险偏好档案表"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class RiskLevel(str, enum.Enum):
    conservative = "conservative"
    moderate = "moderate"
    balanced = "balanced"
    growth = "growth"
    aggressive = "aggressive"


class InvestmentHorizon(str, enum.Enum):
    short = "short"
    medium = "medium"
    long = "long"


class RiskProfile(Base):
    __tablename__ = "risk_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), unique=True, nullable=False)
    risk_level: Mapped[RiskLevel] = mapped_column(
        SAEnum(RiskLevel, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    investment_horizon: Mapped[InvestmentHorizon | None] = mapped_column(
        SAEnum(InvestmentHorizon, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )
    investment_goal: Mapped[str | None] = mapped_column(String(50), nullable=True)
    answers: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
