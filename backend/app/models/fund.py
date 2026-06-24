"""基金产品表"""
from datetime import datetime

from sqlalchemy import (
    DateTime, Integer, String, Text, JSON, DECIMAL, Boolean,
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class FundType(str, enum.Enum):
    stock = "stock"
    bond = "bond"
    hybrid = "hybrid"
    money = "money"
    index = "index"
    qdii = "qdii"
    fof = "fof"


class FundRiskLevel(str, enum.Enum):
    low = "low"
    medium_low = "medium_low"
    medium = "medium"
    medium_high = "medium_high"
    high = "high"


class SubscriptionStatus(str, enum.Enum):
    open = "open"
    restricted = "restricted"
    closed = "closed"


class Fund(Base):
    __tablename__ = "fund"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    type: Mapped[FundType] = mapped_column(
        SAEnum(FundType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    risk_level: Mapped[FundRiskLevel] = mapped_column(
        SAEnum(FundRiskLevel, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    accumulated_nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    daily_return: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)
    annual_return_1y: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)
    annual_return_3y: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)
    max_drawdown: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)
    fund_size: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)
    manager_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    manager_tenure: Mapped[str | None] = mapped_column(String(50), nullable=True)
    management_fee: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)
    min_subscription: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    subscription_status: Mapped[SubscriptionStatus] = mapped_column(
        SAEnum(SubscriptionStatus, values_callable=lambda x: [e.value for e in x]),
        default=SubscriptionStatus.open,
    )
    redemption_rule: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tags: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
