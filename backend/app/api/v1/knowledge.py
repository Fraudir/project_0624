"""知识库语义搜索 API"""  # 模块文档字符串：本模块提供基于向量数据库的语义搜索API接口
from fastapi import APIRouter, Depends, HTTPException  # 从FastAPI导入路由、依赖注入和HTTP异常

from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.services.embedding_service import search_all  # 导入向量嵌入搜索函数，用于语义搜索所有知识库
from app.database import get_db  # 导入数据库会话获取函数
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理
from app.models.fund import Fund  # 导入基金ORM模型
from app.models.wealth_product import WealthProduct  # 导入理财产品ORM模型

from app.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/knowledge", tags=["知识库搜索"])  # 创建APIRouter实例，设置路由前缀为/knowledge，标签为知识库搜索


@router.post("/search", response_model=ApiResponse)  # 知识库搜索POST路由：/knowledge/search，返回ApiResponse格式
def search_knowledge(  # 知识库语义搜索视图函数
    query: dict,  # 接收请求体字典，包含query（搜索关键词）和top_k（返回结果数量）字段
    db: Session = Depends(get_db),  # 数据库会话依赖注入
):
    """  # 函数文档字符串开始
    语义搜索知识库  # 函数功能说明：语义搜索知识库
    Body: { "query": "稳健型基金", "top_k": 5 }  # 请求体示例格式
    """  # 函数文档字符串结束
    query_text = query.get("query", "").strip()  # 从请求体中提取查询文本，默认空字符串，去除首尾空格
    top_k = query.get("top_k", 5)  # 从请求体中提取返回结果数量，默认值为5

    if not query_text:  # 如果查询文本为空
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")  # 抛出400异常，提示搜索关键词不能为空

    # 语义搜索  # 注释：优先使用向量数据库进行语义搜索
    try:  # 尝试调用语义搜索（ChromaDB可能不可用）
        semantic_results = search_all(query_text, top_k)  # 调用全库语义搜索函数，返回包含基金和理财产品的搜索结果
    except Exception:  # 如果ChromaDB服务不可用
        logger.warning("语义搜索失败，回退到空结果", query_text=query_text)
        semantic_results = {"funds": [], "products": []}  # 返回空的搜索结果字典

    # 补充数据库精确查询  # 注释：根据语义搜索结果，从关系数据库获取完整的基金和产品信息
    fund_ids = [r["id"] for r in semantic_results.get("funds", [])]  # 从语义搜索结果中提取基金ID列表
    product_ids = [r["id"] for r in semantic_results.get("products", [])]  # 从语义搜索结果中提取产品ID列表

    funds = db.query(Fund).filter(Fund.id.in_(fund_ids)).all() if fund_ids else []  # 如果有基金ID，从数据库查询对应的基金记录；否则返回空列表
    products = db.query(WealthProduct).filter(WealthProduct.id.in_(product_ids)).all() if product_ids else []  # 如果有产品ID，从数据库查询对应的产品记录；否则返回空列表

    # 如果语义搜索结果不足，用关键词模糊匹配补充  # 注释：当向量搜索返回为空时，回退到传统的关键词模糊搜索
    if not funds:  # 如果基金语义搜索结果为空
        funds = db.query(Fund).filter(  # 使用模糊搜索作为补充
            Fund.name.contains(query_text) | Fund.code.contains(query_text) | Fund.description.contains(query_text)  # 按名称、代码或描述模糊匹配
        ).limit(top_k).all()  # 限制返回数量为top_k
    if not products:  # 如果理财产品语义搜索结果为空
        products = db.query(WealthProduct).filter(  # 使用模糊搜索作为补充
            WealthProduct.name.contains(query_text) | WealthProduct.code.contains(query_text) | WealthProduct.description.contains(query_text)  # 按名称、代码或描述模糊匹配
        ).limit(top_k).all()  # 限制返回数量为top_k

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "funds": [  # 基金搜索结果列表
            {  # 单个基金结果字典
                "id": f.id,  # 基金ID
                "code": f.code,  # 基金代码
                "name": f.name,  # 基金名称
                "type": f.type.value if f.type else None,  # 基金类型枚举值，如果类型为空则返回None
                "risk_level": f.risk_level.value if f.risk_level else None,  # 风险等级枚举值，如果为空则返回None
                "nav": float(f.nav) if f.nav else None,  # 基金净值，转换为浮点数，如果为空则返回None
                "annual_return_1y": float(f.annual_return_1y) if f.annual_return_1y else None,  # 年化收益率，转换为浮点数，如果为空则返回None
            }
            for f in funds  # 遍历每个基金对象构建结果字典
        ],
        "products": [  # 理财产品搜索结果列表
            {  # 单个产品结果字典
                "id": p.id,  # 产品ID
                "code": p.code,  # 产品代码
                "name": p.name,  # 产品名称
                "issuer": p.issuer,  # 发行机构
                "type": p.type.value if p.type else None,  # 产品类型枚举值，如果类型为空则返回None
                "risk_level": p.risk_level.value if p.risk_level else None,  # 风险等级枚举值，如果为空则返回None
                "term_days": p.term_days,  # 产品期限（天）
                "expected_return_low": float(p.expected_return_low) if p.expected_return_low else None,  # 预期收益率下限，转换为浮点数
                "expected_return_high": float(p.expected_return_high) if p.expected_return_high else None,  # 预期收益率上限，转换为浮点数
                "min_amount": float(p.min_amount) if p.min_amount else None,  # 起购金额，转换为浮点数
            }
            for p in products  # 遍历每个理财产品对象构建结果字典
        ],
    })
