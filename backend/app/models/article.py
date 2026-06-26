"""资讯文章表"""  # 模块文档字符串：说明本模块定义资讯文章的数据表模型
from datetime import datetime  # 从 datetime 标准库导入 datetime 类，用于记录创建和更新时间
  # 空行：分隔标准库导入与第三方库导入
from sqlalchemy import (  # 从 sqlalchemy 核心包导入所需的字段类型和枚举支持
    DateTime, Integer, String, Text, JSON, Boolean,  # 导入各数据库列类型：日期时间、整数、字符串、长文本、JSON、布尔值
    Enum as SAEnum,  # 导入 SQLAlchemy 的 Enum 类型并重命名为 SAEnum，用于数据库枚举列
)  # 结束 sqlalchemy 核心包导入语句
from sqlalchemy.orm import Mapped, mapped_column  # 从 sqlalchemy.orm 导入类型注解 Mapped 和列映射函数 mapped_column
  # 空行：分隔第三方库导入与应用内部模块导入
from app.database import Base  # 从应用数据库模块导入声明式基类 Base，所有模型均需继承它
import enum  # 导入 Python 标准库 enum 模块，用于定义 Python 枚举类
  # 空行：分隔导入区域与类定义区域
  # 空行：分隔导入区域与类定义区域（延续）
class ArticleCategory(str, enum.Enum):  # 定义文章分类枚举类，继承 str 和 Enum，使枚举值可直接作为字符串使用
    market = "market"  # 市场行情分类：值为 "market"
    fund = "fund"  # 基金相关分类：值为 "fund"
    education = "education"  # 投资教育分类：值为 "education"
    policy = "policy"  # 政策法规分类：值为 "policy"
    notice = "notice"  # 公告通知分类：值为 "notice"
  # 空行：分隔枚举类定义与模型类定义
  # 空行：分隔枚举类定义与模型类定义（延续）
class Article(Base):  # 定义资讯文章 ORM 模型类，继承自 Base，对应数据库 article 表
    __tablename__ = "article"  # 指定本模型映射的数据库表名为 article
  # 空行：分隔表名声明与列定义区域
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # 主键 id 列：整数类型，自增，唯一标识每条文章记录
    title: Mapped[str] = mapped_column(String(255), nullable=False)  # 文章标题列：最长 255 字符，不允许为空
    content: Mapped[str] = mapped_column(Text, nullable=False)  # 文章正文内容列：长文本类型，不允许为空
    summary: Mapped[str | None] = mapped_column(String(500), nullable=True)  # 文章摘要列：最长 500 字符，可为空
    category: Mapped[ArticleCategory] = mapped_column(  # 文章分类列：使用 ArticleCategory 枚举类型
        SAEnum(ArticleCategory, values_callable=lambda x: [e.value for e in x]),  # 创建数据库枚举列，values_callable 从枚举成员提取实际字符串值
        nullable=False,  # 分类字段不允许为空
        index=True,  # 为分类字段建立数据库索引，加速按分类查询
    )  # 结束 category 列的 mapped_column 调用
    tags: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 标签列：JSON 字典类型存储多个标签，可为空
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 文章来源列：最长 200 字符，可为空
    cover_image: Mapped[str | None] = mapped_column(String(255), nullable=True)  # 封面图片 URL 列：最长 255 字符，可为空
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否精选/推荐列：布尔类型，默认值为 False
    view_count: Mapped[int] = mapped_column(Integer, default=0)  # 浏览次数列：整数类型，默认值为 0
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)  # 创建时间列：日期时间类型，默认值为插入时的当前时间
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)  # 更新时间列：日期时间类型，默认值为当前时间，每次更新记录时自动刷新
