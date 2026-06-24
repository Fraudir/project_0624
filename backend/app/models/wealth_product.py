"""理财产品表"""
from datetime import date, datetime

from sqlalchemy import (
    Date, DateTime, Integer, String, Text, JSON, DECIMAL, Boolean,
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class ProductType(str, enum.Enum):
    fixed_income = "fixed_income"
    structured = "structured"
    net_value = "net_value"
    deposit = "deposit"
    insurance = "insurance"


class ProductRiskLevel(str, enum.Enum):
    R1 = "R1"
    R2 = "R2"
    R3 = "R3"
    R4 = "R4"
    R5 = "R5"


class ProductStatus(str, enum.Enum):
    available = "available"
    sold_out = "sold_out"
    expired = "expired"


class WealthProduct(Base):
    __tablename__ = "wealth_product"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    issuer: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[ProductType] = mapped_column(
        SAEnum(ProductType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    risk_level: Mapped[ProductRiskLevel] = mapped_column(
        SAEnum(ProductRiskLevel, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_return_low: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)
    expected_return_high: Mapped[float | None] = mapped_column(DECIMAL(6, 4), nullable=True)
    min_amount: Mapped[float] = mapped_column(DECIMAL(12, 2), nullable=False)
    increment_amount: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    subscription_period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    subscription_period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    value_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    maturity_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    early_redemption: Mapped[bool] = mapped_column(Boolean, default=False)
    redemption_rule: Mapped[str | None] = mapped_column(String(200), nullable=True)
    guarantee_principal: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[ProductStatus] = mapped_column(
        SAEnum(ProductStatus, values_callable=lambda x: [e.value for e in x]),
        default=ProductStatus.available,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
