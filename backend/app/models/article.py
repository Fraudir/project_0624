"""资讯文章表"""
from datetime import datetime

from sqlalchemy import (
    DateTime, Integer, String, Text, JSON, Boolean,
    Enum as SAEnum,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
import enum


class ArticleCategory(str, enum.Enum):
    market = "market"
    fund = "fund"
    education = "education"
    policy = "policy"
    notice = "notice"


class Article(Base):
    __tablename__ = "article"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category: Mapped[ArticleCategory] = mapped_column(
        SAEnum(ArticleCategory, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )
    tags: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    cover_image: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
