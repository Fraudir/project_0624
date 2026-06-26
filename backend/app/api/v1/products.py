"""理财产品 API"""  # 模块文档字符串：本模块提供理财产品的增删改查API接口
from fastapi import APIRouter, Depends, HTTPException, Query  # 从FastAPI导入路由、依赖注入、HTTP异常和查询参数
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.models.wealth_product import WealthProduct  # 导入理财产品ORM模型
from app.schemas.wealth_product import WealthProductCreate, WealthProductUpdate, WealthProductResponse  # 导入理财产品相关的Pydantic模型
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.middleware.auth_middleware import get_current_user, require_role  # 从认证中间件导入获取当前用户和角色验证依赖
from app.services.embedding_service import upsert_product_embedding, delete_embedding  # 导入向量嵌入服务：更新/插入理财产品向量、删除向量
from app.services.audit_service import log_action
from app.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/products", tags=["理财产品"])  # 创建APIRouter实例，设置路由前缀为/products，标签为理财产品


@router.get("", response_model=ApiResponse)  # 理财产品列表GET路由：/products，返回ApiResponse格式（公开接口）
def list_products(  # 理财产品列表视图函数
    page: int = Query(1, ge=1),  # 页码查询参数，默认值为1，最小值为1
    page_size: int = Query(20, ge=1, le=100),  # 每页条数查询参数，默认值为20，最小为1，最大为100
    type: str | None = None,  # 产品类型筛选参数（可选）
    risk_level: str | None = None,  # 风险等级筛选参数（可选）
    keyword: str | None = None,  # 关键词搜索参数（可选）
    status: str = Query("available", pattern="^(available|sold_out|expired|all)$"),  # 产品状态筛选参数，默认只查可售状态，限定允许的状态值
    db: Session = Depends(get_db),  # 数据库会话依赖注入
):
    """理财产品列表（公开）"""  # 函数文档字符串：理财产品列表，公开接口
    q = db.query(WealthProduct)  # 创建Query对象，查询WealthProduct表
    if type:  # 如果传入了类型筛选参数
        q = q.filter(WealthProduct.type == type)  # 添加按产品类型筛选的条件
    if risk_level:  # 如果传入了风险等级筛选参数
        q = q.filter(WealthProduct.risk_level == risk_level)  # 添加按风险等级筛选的条件
    if keyword:  # 如果传入了关键词搜索参数
        q = q.filter(WealthProduct.name.contains(keyword) | WealthProduct.code.contains(keyword))  # 添加按产品名称或代码模糊匹配的筛选条件
    if status != "all":  # 如果状态参数不是"全部"
        q = q.filter(WealthProduct.status == status)  # 添加按产品状态筛选的条件

    total = q.count()  # 统计符合条件的总记录数
    items = q.order_by(WealthProduct.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()  # 按创建时间降序排序并分页查询

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "items": [WealthProductResponse.model_validate(p).model_dump() for p in items],  # 将ORM模型列表序列化为字典列表
        "total": total,  # 总记录数
        "page": page,  # 当前页码
        "page_size": page_size,  # 每页条数
    })


@router.get("/{product_id}", response_model=ApiResponse)  # 理财产品详情GET路由：/products/{product_id}，返回ApiResponse格式（公开接口）
def get_product(product_id: int, db: Session = Depends(get_db)):  # 理财产品详情视图函数，接收产品ID路径参数和数据库会话
    """理财产品详情（公开）"""  # 函数文档字符串：理财产品详情，公开接口
    product = db.query(WealthProduct).filter(WealthProduct.id == product_id).first()  # 根据产品ID查询单条理财产品记录
    if not product:  # 如果产品不存在
        raise HTTPException(status_code=404, detail="理财产品不存在")  # 抛出404异常，提示理财产品不存在
    return ApiResponse.ok(data=WealthProductResponse.model_validate(product).model_dump())  # 返回产品详情的序列化数据


@router.post("", response_model=ApiResponse, status_code=201)  # 新增理财产品POST路由：/products，返回ApiResponse格式，成功状态码201
def create_product(  # 新增理财产品视图函数
    req: WealthProductCreate,  # 接收WealthProductCreate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """新增理财产品（管理员）"""  # 函数文档字符串：新增理财产品，仅管理员可操作
    existing = db.query(WealthProduct).filter(WealthProduct.code == req.code).first()  # 检查该产品代码是否已存在
    if existing:  # 如果产品代码已存在
        raise HTTPException(status_code=409, detail="产品代码已存在")  # 抛出409异常，提示产品代码已存在

    product = WealthProduct(**req.model_dump())  # 使用请求体数据创建WealthProduct ORM实例
    db.add(product)  # 将新产品添加到数据库会话
    db.commit()  # 提交事务，保存到数据库
    db.refresh(product)  # 刷新对象，获取数据库生成的值（如自增ID）

    log_action(db, current_user.id, current_user.username, "CREATE", "wealth_product",
               target_id=product.id, target_name=product.name,
               new_values=WealthProductResponse.model_validate(product).model_dump())

    try:  # 尝试写入向量索引（ChromaDB可能不可用）
        emb_id = upsert_product_embedding(product.id, WealthProductResponse.model_validate(product).model_dump())  # 创建或更新理财产品的向量嵌入
        product.embedding_id = emb_id  # 将嵌入ID保存到产品记录中
        db.commit()  # 提交嵌入ID的更新
    except Exception:  # 如果ChromaDB服务不可用
        logger.warning("embedding_index_failed", product_code=product.code, product_id=product.id, exc_info=True)

    return ApiResponse.ok(data=WealthProductResponse.model_validate(product).model_dump(), message="创建成功")  # 返回成功响应


@router.put("/{product_id}", response_model=ApiResponse)  # 更新理财产品PUT路由：/products/{product_id}，返回ApiResponse格式
def update_product(  # 更新理财产品视图函数
    product_id: int,  # 产品ID路径参数
    req: WealthProductUpdate,  # 接收WealthProductUpdate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """更新理财产品（管理员）"""  # 函数文档字符串：更新理财产品，仅管理员可操作
    product = db.query(WealthProduct).filter(WealthProduct.id == product_id).first()  # 根据产品ID查询理财产品记录
    if not product:  # 如果产品不存在
        raise HTTPException(status_code=404, detail="理财产品不存在")  # 抛出404异常，提示理财产品不存在

    old_data = WealthProductResponse.model_validate(product).model_dump()

    update_data = req.model_dump(exclude_unset=True, exclude_none=True)  # 将请求体转为字典，排除未设置和值为None的字段
    for key, val in update_data.items():  # 遍历需要更新的字段
        setattr(product, key, val)  # 使用setattr动态设置产品对象的属性值

    db.commit()  # 提交事务，保存更新到数据库
    db.refresh(product)  # 刷新对象，获取最新的数据库值

    log_action(db, current_user.id, current_user.username, "UPDATE", "wealth_product",
               target_id=product.id, target_name=product.name,
               old_values=old_data,
               new_values=WealthProductResponse.model_validate(product).model_dump())

    try:  # 尝试更新向量索引
        upsert_product_embedding(product.id, WealthProductResponse.model_validate(product).model_dump())  # 更新理财产品的向量嵌入数据
    except Exception:  # 如果ChromaDB服务不可用
        logger.warning("embedding_index_failed", product_code=product.code, product_id=product.id, exc_info=True)

    return ApiResponse.ok(data=WealthProductResponse.model_validate(product).model_dump(), message="更新成功")  # 返回成功响应


@router.delete("/{product_id}", response_model=ApiResponse)  # 删除理财产品DELETE路由：/products/{product_id}，返回ApiResponse格式
def delete_product(  # 删除理财产品视图函数
    product_id: int,  # 产品ID路径参数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """删除理财产品（管理员）"""  # 函数文档字符串：删除理财产品，仅管理员可操作
    product = db.query(WealthProduct).filter(WealthProduct.id == product_id).first()  # 根据产品ID查询理财产品记录
    if not product:  # 如果产品不存在
        raise HTTPException(status_code=404, detail="理财产品不存在")  # 抛出404异常，提示理财产品不存在

    emb_id = product.embedding_id  # 保存产品对应的向量嵌入ID，用于后续删除向量数据

    log_action(db, current_user.id, current_user.username, "DELETE", "wealth_product",
               target_id=product.id, target_name=product.name,
               old_values=WealthProductResponse.model_validate(product).model_dump())

    db.delete(product)  # 从数据库中删除该理财产品记录
    db.commit()  # 提交事务，确认删除

    if emb_id:  # 如果该产品有对应的向量嵌入记录
        try:  # 尝试删除向量索引
            delete_embedding("wealth_products", emb_id)  # 从ChromaDB的wealth_products集合中删除对应的向量嵌入
        except Exception:  # 如果ChromaDB服务不可用
            logger.warning("embedding_index_failed", product_code=product.code, product_id=product.id, exc_info=True)

    return ApiResponse.ok(message="删除成功")  # 返回成功响应
