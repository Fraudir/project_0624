"""持仓表"""
from datetime import datetime

from sqlalchemy import (
    DateTime, Integer, String, DECIMAL, ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class ProductTypeEnum(str, enum.Enum):
    fund = "fund"
    wealth_product = "wealth_product"


class Portfolio(Base):
    __tablename__ = "portfolio"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)
    product_type: Mapped[ProductTypeEnum] = mapped_column(
        SAEnum(ProductTypeEnum, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    product_id: Mapped[int] = mapped_column(Integer, nullable=False)
    product_code: Mapped[str] = mapped_column(String(20), nullable=False)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    hold_shares: Mapped[float | None] = mapped_column(DECIMAL(15, 4), nullable=True)
    hold_amount: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    cost_amount: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)
    current_nav: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    market_value: Mapped[float | None] = mapped_column(DECIMAL(15, 2), nullable=True)
    total_return: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    return_rate: Mapped[float | None] = mapped_column(DECIMAL(8, 4), nullable=True)
    purchased_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
