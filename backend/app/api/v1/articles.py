"""资讯文章 API"""  # 模块文档字符串：本模块提供资讯文章的增删改查API接口
from fastapi import APIRouter, Depends, HTTPException, Query  # 从FastAPI导入路由、依赖注入、HTTP异常和查询参数
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.models.article import Article  # 导入文章ORM模型
from app.schemas.article import ArticleCreate, ArticleUpdate, ArticleResponse  # 导入文章相关的Pydantic模型：创建、更新和响应
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.middleware.auth_middleware import get_current_user, require_role  # 从认证中间件导入获取当前用户和角色验证依赖
from app.services.audit_service import log_action  # 导入审计日志记录函数

router = APIRouter(prefix="/articles", tags=["资讯文章"])  # 创建APIRouter实例，设置路由前缀为/articles，标签为资讯文章


@router.get("", response_model=ApiResponse)  # 文章列表GET路由：/articles，返回ApiResponse格式（公开接口）
def list_articles(  # 文章列表视图函数
    page: int = Query(1, ge=1),  # 页码查询参数，默认值为1，最小值为1
    page_size: int = Query(20, ge=1, le=100),  # 每页条数查询参数，默认值为20，最小为1，最大为100
    category: str | None = None,  # 文章分类筛选参数（可选）
    keyword: str | None = None,  # 关键词搜索参数（可选）
    is_featured: bool | None = None,  # 是否精选文章筛选参数（可选）
    db: Session = Depends(get_db),  # 数据库会话依赖注入
):
    """文章列表（公开）"""  # 函数文档字符串：文章列表，公开接口
    q = db.query(Article)  # 创建Query对象，查询Article表
    if category:  # 如果传入了分类筛选参数
        q = q.filter(Article.category == category)  # 添加按文章分类筛选的条件
    if keyword:  # 如果传入了关键词搜索参数
        q = q.filter(Article.title.contains(keyword) | Article.summary.contains(keyword))  # 添加按标题或摘要模糊匹配的筛选条件
    if is_featured is not None:  # 如果传入了精选状态参数
        q = q.filter(Article.is_featured == is_featured)  # 添加按是否精选筛选的条件

    total = q.count()  # 统计符合条件的总记录数
    items = q.order_by(Article.is_featured.desc(), Article.created_at.desc()) \
              .offset((page - 1) * page_size).limit(page_size).all()  # 按精选状态降序排序+分页查询

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "items": [ArticleResponse.model_validate(a).model_dump() for a in items],  # 将ORM模型列表序列化为字典列表
        "total": total,  # 总记录数
        "page": page,  # 当前页码
        "page_size": page_size,  # 每页条数
    })


@router.get("/{article_id}", response_model=ApiResponse)  # 文章详情GET路由：/articles/{article_id}，返回ApiResponse格式（公开接口）
def get_article(article_id: int, db: Session = Depends(get_db)):  # 文章详情视图函数，接收文章ID路径参数和数据库会话
    """文章详情（公开，自动增加浏览量）"""  # 函数文档字符串：文章详情，公开接口，每次访问自动增加浏览量
    article = db.query(Article).filter(Article.id == article_id).first()  # 根据文章ID查询单篇文章记录
    if not article:  # 如果文章不存在
        raise HTTPException(status_code=404, detail="文章不存在")  # 抛出404异常，提示文章不存在

    # 增加浏览量  # 注释：每次访问文章详情，浏览量加1
    article.view_count = (article.view_count or 0) + 1  # 浏览量在原值基础上加1，如果原值为None则从0开始
    db.commit()  # 提交事务，保存浏览量更新
    db.refresh(article)  # 刷新对象，获取最新的数据库值

    return ApiResponse.ok(data=ArticleResponse.model_validate(article).model_dump())  # 返回文章详情的序列化数据


@router.post("", response_model=ApiResponse, status_code=201)  # 创建文章POST路由：/articles，返回ApiResponse格式，成功状态码201
def create_article(  # 创建文章视图函数
    req: ArticleCreate,  # 接收ArticleCreate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """创建文章（管理员）"""  # 函数文档字符串：创建文章，仅管理员可操作
    article = Article(**req.model_dump())  # 使用请求体数据创建Article ORM实例
    db.add(article)  # 将新文章添加到数据库会话
    db.commit()  # 提交事务，保存到数据库
    db.refresh(article)  # 刷新对象，获取数据库生成的值
    log_action(db, current_user.id, current_user.username, "CREATE", "article", target_id=article.id, target_name=article.title, new_values=ArticleResponse.model_validate(article).model_dump())  # 记录审计日志
    return ApiResponse.ok(data=ArticleResponse.model_validate(article).model_dump(), message="创建成功")  # 返回成功响应


@router.put("/{article_id}", response_model=ApiResponse)  # 更新文章PUT路由：/articles/{article_id}，返回ApiResponse格式
def update_article(  # 更新文章视图函数
    article_id: int,  # 文章ID路径参数
    req: ArticleUpdate,  # 接收ArticleUpdate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """更新文章（管理员）"""  # 函数文档字符串：更新文章，仅管理员可操作
    article = db.query(Article).filter(Article.id == article_id).first()  # 根据文章ID查询文章记录
    if not article:  # 如果文章不存在
        raise HTTPException(status_code=404, detail="文章不存在")  # 抛出404异常，提示文章不存在

    update_data = req.model_dump(exclude_unset=True, exclude_none=True)  # 将请求体转为字典，排除未设置和值为None的字段
    old_values = ArticleResponse.model_validate(article).model_dump()  # 捕获更新前的旧值用于审计日志
    for k, v in update_data.items():  # 遍历需要更新的字段
        setattr(article, k, v)  # 使用setattr动态设置文章对象的属性值
    db.commit()  # 提交事务，保存更新到数据库
    db.refresh(article)  # 刷新对象，获取最新的数据库值
    log_action(db, current_user.id, current_user.username, "UPDATE", "article", target_id=article.id, target_name=article.title, old_values=old_values, new_values=ArticleResponse.model_validate(article).model_dump())  # 记录审计日志
    return ApiResponse.ok(data=ArticleResponse.model_validate(article).model_dump(), message="更新成功")  # 返回成功响应


@router.delete("/{article_id}", response_model=ApiResponse)  # 删除文章DELETE路由：/articles/{article_id}，返回ApiResponse格式
def delete_article(  # 删除文章视图函数
    article_id: int,  # 文章ID路径参数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """删除文章（管理员）"""  # 函数文档字符串：删除文章，仅管理员可操作
    article = db.query(Article).filter(Article.id == article_id).first()  # 根据文章ID查询文章记录
    if not article:  # 如果文章不存在
        raise HTTPException(status_code=404, detail="文章不存在")  # 抛出404异常，提示文章不存在
    old_values = ArticleResponse.model_validate(article).model_dump()  # 捕获删除前的旧值用于审计日志
    db.delete(article)  # 从数据库中删除该文章记录
    db.commit()  # 提交事务，确认删除
    log_action(db, current_user.id, current_user.username, "DELETE", "article", target_id=article_id, target_name=article.title, old_values=old_values)  # 记录审计日志
    return ApiResponse.ok(message="删除成功")  # 返回成功响应
