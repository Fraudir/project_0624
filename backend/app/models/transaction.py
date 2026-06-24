"""交易记录表"""
from datetime import datetime

from sqlalchemy import (
    DateTime, Integer, String, DECIMAL, ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class TransactionType(str, enum.Enum):
    subscribe = "subscribe"   # 申购
    redeem = "redeem"         # 赎回
    dividend = "dividend"     # 分红
    transfer = "transfer"     # 转换
    interest = "interest"     # 结息


class TransactionStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    failed = "failed"
    cancelled = "cancelled"


class Transaction(Base):
    __tablename__ = "transaction"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), nullable=False, index=True)
    portfolio_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("portfolio.id"), nullable=True)
    type: Mapped[TransactionType] = mapped_column(
        SAEnum(TransactionType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    product_type: Mapped[str] = mapped_column(String(20), nullable=False)
    product_code: Mapped[str] = mapped_column(String(20), nullable=False)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False)
    nav_at_transaction: Mapped[float | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    status: Mapped[TransactionStatus] = mapped_column(
        SAEnum(TransactionStatus, values_callable=lambda x: [e.value for e in x]),
        default=TransactionStatus.pending,
    )
    trade_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    remarks: Mapped[str | None] = mapped_column(String(500), nullable=True)
