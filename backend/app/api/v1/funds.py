"""基金产品 API"""  # 模块文档字符串：本模块提供基金产品的增删改查API接口
from fastapi import APIRouter, Depends, HTTPException, Query, status  # 从FastAPI导入路由、依赖注入、HTTP异常、查询参数和状态码
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.models.fund import Fund  # 导入基金ORM模型
from app.schemas.fund import FundCreate, FundUpdate, FundResponse  # 导入基金相关的Pydantic模型：创建、更新和响应
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.middleware.auth_middleware import get_current_user, require_role  # 从认证中间件导入获取当前用户和角色验证依赖
from app.services.embedding_service import upsert_fund_embedding, delete_embedding  # 导入向量嵌入服务：更新/插入基金向量、删除向量
from app.services.audit_service import log_action
from app.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/funds", tags=["基金产品"])  # 创建APIRouter实例，设置路由前缀为/funds，标签为基金产品


@router.get("", response_model=ApiResponse)  # 基金列表GET路由：/funds，返回ApiResponse格式（公开接口）
def list_funds(  # 基金列表视图函数
    page: int = Query(1, ge=1),  # 页码查询参数，默认值为1，最小值为1
    page_size: int = Query(20, ge=1, le=100),  # 每页条数查询参数，默认值为20，最小为1，最大为100
    type: str | None = None,  # 基金类型筛选参数（可选）
    risk_level: str | None = None,  # 风险等级筛选参数（可选）
    keyword: str | None = None,  # 关键词搜索参数（可选）
    sort_by: str = Query("created_at", pattern="^(name|nav|daily_return|annual_return_1y|fund_size|created_at)$"),  # 排序字段参数，默认按创建时间排序，限定允许的排序字段
    db: Session = Depends(get_db),  # 数据库会话依赖注入
):
    """基金列表（公开）"""  # 函数文档字符串：基金列表，公开接口
    q = db.query(Fund)  # 创建Query对象，查询Fund表
    if type:  # 如果传入了类型筛选参数
        q = q.filter(Fund.type == type)  # 添加按基金类型筛选的条件
    if risk_level:  # 如果传入了风险等级筛选参数
        q = q.filter(Fund.risk_level == risk_level)  # 添加按风险等级筛选的条件
    if keyword:  # 如果传入了关键词搜索参数
        q = q.filter(Fund.name.contains(keyword) | Fund.code.contains(keyword))  # 添加按基金名称或代码模糊匹配的筛选条件

    total = q.count()  # 统计符合条件的总记录数
    if sort_by == "name":  # 如果排序字段为基金名称
        q = q.order_by(Fund.name)  # 按基金名称升序排序
    elif sort_by == "nav":  # 如果排序字段为净值
        q = q.order_by(Fund.nav.desc().nullslast())  # 按净值降序排序，空值排在最后
    elif sort_by == "annual_return_1y":  # 如果排序字段为年化收益率
        q = q.order_by(Fund.annual_return_1y.desc().nullslast())  # 按年化收益率降序排序，空值排在最后
    elif sort_by == "fund_size":  # 如果排序字段为基金规模
        q = q.order_by(Fund.fund_size.desc().nullslast())  # 按基金规模降序排序，空值排在最后
    else:  # 默认排序（created_at）
        q = q.order_by(Fund.created_at.desc())  # 按创建时间降序排序

    items = q.offset((page - 1) * page_size).limit(page_size).all()  # 分页查询：跳过前(page-1)*page_size条记录，取page_size条
    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "items": [FundResponse.model_validate(f).model_dump() for f in items],  # 将ORM模型列表序列化为字典列表
        "total": total,  # 总记录数
        "page": page,  # 当前页码
        "page_size": page_size,  # 每页条数
    })


@router.get("/{fund_id}", response_model=ApiResponse)  # 基金详情GET路由：/funds/{fund_id}，返回ApiResponse格式（公开接口）
def get_fund(fund_id: int, db: Session = Depends(get_db)):  # 基金详情视图函数，接收基金ID路径参数和数据库会话
    """基金详情（公开）"""  # 函数文档字符串：基金详情，公开接口
    fund = db.query(Fund).filter(Fund.id == fund_id).first()  # 根据基金ID查询单条基金记录
    if not fund:  # 如果基金不存在
        raise HTTPException(status_code=404, detail="基金不存在")  # 抛出404异常，提示基金不存在
    return ApiResponse.ok(data=FundResponse.model_validate(fund).model_dump())  # 返回基金详情的序列化数据


@router.post("", response_model=ApiResponse, status_code=201)  # 新增基金POST路由：/funds，返回ApiResponse格式，成功状态码201
def create_fund(  # 新增基金视图函数
    req: FundCreate,  # 接收FundCreate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """新增基金（管理员）"""  # 函数文档字符串：新增基金，仅管理员可操作
    existing = db.query(Fund).filter(Fund.code == req.code).first()  # 检查该基金代码是否已存在
    if existing:  # 如果基金代码已存在
        raise HTTPException(status_code=409, detail="基金代码已存在")  # 抛出409异常，提示基金代码已存在

    fund = Fund(**req.model_dump())  # 使用请求体数据创建Fund ORM实例
    db.add(fund)  # 将新基金添加到数据库会话
    db.commit()  # 提交事务，保存到数据库
    db.refresh(fund)  # 刷新对象，获取数据库生成的值（如自增ID）

    log_action(db, current_user.id, current_user.username, "CREATE", "fund",
               target_id=fund.id, target_name=fund.name,
               new_values=FundResponse.model_validate(fund).model_dump())

    # 写入向量索引  # 注释：将基金信息写入ChromaDB向量数据库
    try:  # 尝试写入向量索引（ChromaDB可能不可用）
        emb_id = upsert_fund_embedding(fund.id, FundResponse.model_validate(fund).model_dump())  # 创建或更新基金的向量嵌入，获取嵌入ID
        fund.embedding_id = emb_id  # 将嵌入ID保存到基金记录中
        db.commit()  # 提交嵌入ID的更新
    except Exception:  # 如果ChromaDB服务不可用，捕获异常
        logger.warning("embedding_index_failed", fund_code=fund.code, fund_id=fund.id, exc_info=True)

    return ApiResponse.ok(data=FundResponse.model_validate(fund).model_dump(), message="创建成功")  # 返回成功响应


@router.put("/{fund_id}", response_model=ApiResponse)  # 更新基金PUT路由：/funds/{fund_id}，返回ApiResponse格式
def update_fund(  # 更新基金视图函数
    fund_id: int,  # 基金ID路径参数
    req: FundUpdate,  # 接收FundUpdate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """更新基金（管理员）"""  # 函数文档字符串：更新基金，仅管理员可操作
    fund = db.query(Fund).filter(Fund.id == fund_id).first()  # 根据基金ID查询基金记录
    if not fund:  # 如果基金不存在
        raise HTTPException(status_code=404, detail="基金不存在")  # 抛出404异常，提示基金不存在

    old_data = FundResponse.model_validate(fund).model_dump()

    update_data = req.model_dump(exclude_unset=True, exclude_none=True)  # 将请求体转为字典，排除未设置和值为None的字段
    for key, val in update_data.items():  # 遍历需要更新的字段
        setattr(fund, key, val)  # 使用setattr动态设置基金对象的属性值

    db.commit()  # 提交事务，保存更新到数据库
    db.refresh(fund)  # 刷新对象，获取最新的数据库值

    log_action(db, current_user.id, current_user.username, "UPDATE", "fund",
               target_id=fund.id, target_name=fund.name,
               old_values=old_data,
               new_values=FundResponse.model_validate(fund).model_dump())

    # 更新向量索引  # 注释：同步更新向量数据库中的基金信息
    try:  # 尝试更新向量索引
        upsert_fund_embedding(fund.id, FundResponse.model_validate(fund).model_dump())  # 更新基金的向量嵌入数据
    except Exception:  # 如果ChromaDB服务不可用
        logger.warning("embedding_index_failed", fund_code=fund.code, fund_id=fund.id, exc_info=True)

    return ApiResponse.ok(data=FundResponse.model_validate(fund).model_dump(), message="更新成功")  # 返回成功响应


@router.delete("/{fund_id}", response_model=ApiResponse)  # 删除基金DELETE路由：/funds/{fund_id}，返回ApiResponse格式
def delete_fund(  # 删除基金视图函数
    fund_id: int,  # 基金ID路径参数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(require_role("admin")),  # 权限验证依赖注入，仅允许admin角色访问
):
    """删除基金（管理员）"""  # 函数文档字符串：删除基金，仅管理员可操作
    fund = db.query(Fund).filter(Fund.id == fund_id).first()  # 根据基金ID查询基金记录
    if not fund:  # 如果基金不存在
        raise HTTPException(status_code=404, detail="基金不存在")  # 抛出404异常，提示基金不存在

    emb_id = fund.embedding_id  # 保存基金对应的向量嵌入ID，用于后续删除向量数据

    log_action(db, current_user.id, current_user.username, "DELETE", "fund",
               target_id=fund.id, target_name=fund.name,
               old_values=FundResponse.model_validate(fund).model_dump())

    db.delete(fund)  # 从数据库中删除该基金记录
    db.commit()  # 提交事务，确认删除

    if emb_id:  # 如果该基金有对应的向量嵌入记录
        try:  # 尝试删除向量索引
            delete_embedding("fund_products", emb_id)  # 从ChromaDB的fund_products集合中删除对应的向量嵌入
        except Exception:  # 如果ChromaDB服务不可用
            logger.warning("embedding_index_failed", fund_code=fund.code, fund_id=fund.id, exc_info=True)

    return ApiResponse.ok(message="删除成功")  # 返回成功响应
