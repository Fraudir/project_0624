"""模式定义模块 - 文章相关 Pydantic 模型，用于资讯、公告、教育类文章的管理和展示"""
from datetime import datetime  # 导入 datetime 类型，用于表示文章的创建时间和更新时间

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证与约束）


class ArticleCreate(BaseModel):
    """文章创建请求模型，用于管理员发布新文章时提交的完整文章信息"""
    title: str = Field(..., min_length=1, max_length=255)  # 文章标题，必填，长度范围 1-255 字符
    content: str = Field(..., min_length=1)  # 文章正文内容，必填，至少包含 1 个字符
    summary: str | None = None  # 文章摘要/简介，可选字段，未填写时为 None
    category: str = Field(..., pattern="^(market|fund|education|policy|notice)$")  # 文章分类，仅允许：市场/基金/教育/政策/公告
    tags: list[str] | None = None  # 文章标签列表（如 ["投资", "股市"]），可选字段
    source: str | None = None  # 文章来源（如转载自某媒体或原创作者），可选字段
    cover_image: str | None = None  # 文章封面图片的 URL 地址，可选字段
    is_featured: bool = False  # 是否为精选/推荐文章，默认为 False（非精选）


class ArticleUpdate(BaseModel):
    """文章更新请求模型，所有字段均为可选，仅提交需要更新的字段即可"""
    title: str | None = None  # 文章标题（更新时可选）
    content: str | None = None  # 文章正文内容（更新时可选）
    summary: str | None = None  # 文章摘要/简介（更新时可选）
    category: str | None = None  # 文章分类（更新时可选）
    tags: list[str] | None = None  # 文章标签列表（更新时可选）
    source: str | None = None  # 文章来源（更新时可选）
    cover_image: str | None = None  # 封面图片 URL（更新时可选）
    is_featured: bool | None = None  # 是否为精选文章（更新时可选）


class ArticleResponse(BaseModel):
    """文章响应模型，用于在 API 返回中展示文章的完整信息"""
    id: int  # 文章在数据库中的唯一标识 ID（主键）
    title: str  # 文章标题
    content: str | None = None  # 文章正文内容（列表接口可能不返回完整正文，此时为 None）
    summary: str | None = None  # 文章摘要/简介
    category: str  # 文章分类（market/fund/education/policy/notice）
    tags: list | None = None  # 文章标签列表
    source: str | None = None  # 文章来源
    cover_image: str | None = None  # 封面图片 URL
    is_featured: bool = False  # 是否为精选/推荐文章
    view_count: int = 0  # 文章浏览次数（阅读量），默认为 0
    created_at: datetime | None = None  # 文章创建/发布时间
    updated_at: datetime | None = None  # 文章最近一次更新时间

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型
