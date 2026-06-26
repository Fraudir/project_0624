# RAG检索服务模块文档字符串：描述增强RAG检索服务的功能层级
"""
增强 RAG 检索服务
P0: 查询改写 + 元数据过滤 + 拒答机制
P1: 混合检索(BM25+向量) + Re-Rank重排序 + 来源引用
"""
# 导入json模块，用于JSON数据的序列化和反序列化
import json
# 导入re模块，用于正则表达式匹配和文本处理
import re
# 导入requests模块，用于发送HTTP请求调用LLM API
import requests
# 从math模块导入log函数，用于BM25算法中的IDF计算
from math import log

from app.logger import get_logger

# 从应用配置模块导入全局设置对象
from app.config import settings

logger = get_logger(__name__)
# 从数据库模块导入SessionLocal，用于创建数据库会话
from app.database import SessionLocal
# 从基金模型模块导入Fund ORM模型类
from app.models.fund import Fund
# 从理财产品模型模块导入WealthProduct ORM模型类
from app.models.wealth_product import WealthProduct
# 从向量嵌入服务模块导入基金搜索和理财产品搜索函数
from app.services.embedding_service import search_funds, search_products

# 相似度阈值常量：低于此值将触发拒答机制
SIMILARITY_THRESHOLD = 0.5
# 混合检索中的向量权重参数（0-1之间），BM25权重 = 1 - alpha
HYBRID_ALPHA = 0.6  # 向量权重 (0-1), BM25 权重 = 1-alpha
# 粗召回阶段返回的最大候选数量
RECALL_SIZE = 20     # 粗召回数量
# 精排后最终返回的Top-K结果数量
FINAL_TOP_K = 5       # 精排后返回数量


# 分隔注释：标记P0-1查询改写功能区域的开始
# ============================================================
# P0-1: 查询改写
# ============================================================
# 定义查询改写函数，将用户原始口语化查询转换为标准检索关键词
def rewrite_query(raw_query: str) -> str:
    # 函数文档字符串：说明此函数通过LLM将口语化查询改写为标准检索词
    """LLM 查询改写 — 口语→标准检索词"""
    # 检查DashScope API Key是否已配置，未配置则直接返回原始查询
    if not settings.DASHSCOPE_API_KEY:
        # 返回原始查询字符串，不做改写
        return raw_query
    # 尝试调用LLM API进行查询改写，捕获所有异常以防止服务中断
    try:
        # 发送POST请求到LLM API的chat/completions端点
        resp = requests.post(
            # 构造完整的API请求URL，使用配置中的LLM API基础地址
            f"{settings.LLM_API_BASE}/chat/completions",
            # 设置请求头，包含Bearer Token认证信息
            headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
            # 构造请求体JSON，包含模型名称、消息列表和生成参数
            json={
                # 指定使用的LLM模型名称
                "model": settings.LLM_MODEL,
                # 消息列表，包含系统提示词和用户输入
                "messages": [
                    # 系统消息：定义助手角色为金融检索查询改写助手
                    {
                        # 消息角色设置为system
                        "role": "system",
                        # 系统提示词内容：描述改写任务规则和示例
                        "content": (
                            # 定义助手角色和任务目标
                            "你是金融检索查询改写助手。将用户口语化的理财需求改写为简洁的关键词搜索短语。"
                            # 说明需要提取的关键信息类型
                            "提取金额、期限、风险偏好、产品类型等关键信息。"
                            # 强调输出格式要求：只返回改写后的短语
                            "只返回改写后的查询短语，不要加任何解释。"
                            # 提供改写示例，帮助模型理解任务格式
                            "例如：'我不想亏钱，有10万放3年' → '低风险 稳健理财 债券基金 10万 3年'"
                        ),
                    },
                    # 用户消息：传入原始查询字符串
                    {"role": "user", "content": raw_query},
                ],
                # 设置温度参数为0.1，使输出更加确定性
                "temperature": 0.1,
                # 设置最大输出token数为80，限制改写结果长度
                "max_tokens": 80,
            },
            # 设置请求超时时间为10秒
            timeout=10,
        )
        # 解析API返回的JSON响应，提取改写后的查询文本并去除首尾空白
        result = resp.json()["choices"][0]["message"]["content"].strip()
        # 如果改写结果非空则返回改写结果，否则回退到原始查询
        return result if result else raw_query
    # 捕获所有异常，包括网络错误、API错误等
    except Exception:
        # 发生异常时返回原始查询作为降级处理
        logger.warning("查询改写失败，回退到原始查询", raw_query=raw_query)
        return raw_query


# 分隔注释：标记P0-2元数据过滤功能区域的开始
# ============================================================
# P0-2: 元数据过滤
# ============================================================
# 定义元数据过滤器提取函数，从查询文本中提取结构化过滤条件
def extract_metadata_filters(query: str) -> dict:
    # 函数文档字符串：说明此函数从用户查询中提取风险等级、产品类型等结构化过滤条件
    """从查询中提取结构化过滤条件"""
    # 初始化空的过滤条件字典
    filters = {}
    # 定义风险关键词到风险等级枚举值的映射字典
    risk_keywords = {
        # 低风险关键词映射到R1、R2低风险等级
        "低风险": ["low", "R1", "R2"], "稳健": ["medium_low", "R2", "R3"],
        # 中风险关键词映射到R3中风险等级
        "中风险": ["medium", "R3"], "平衡": ["medium", "R3"],
        # 进取型关键词映射到R4中高风险等级
        "进取": ["medium_high", "R4"], "高风险": ["high", "R5"],
    }
    # 遍历风险关键词映射字典的每一项
    for kw, levels in risk_keywords.items():
        # 检查当前关键词是否出现在查询文本中
        if kw in query:
            # 将匹配的风险等级列表存入过滤条件字典
            filters["risk_levels"] = levels
            # 找到第一个匹配后跳出循环，避免重复匹配
            break

    # 定义产品类型关键词到类型枚举值的映射字典
    type_keywords = {
        # 货币类型关键词映射
        "货币": ["money"], "债券": ["bond"], "股票": ["stock"],
        # 混合、指数、QDII、FOF类型关键词映射
        "混合": ["hybrid"], "指数": ["index"], "QDII": ["qdii"], "FOF": ["fof"],
        # 固定收益、净值型产品类型关键词映射
        "固定收益": ["fixed_income"], "净值型": ["net_value"],
        # 结构性、存款、保险产品类型关键词映射
        "结构性": ["structured"], "存款": ["deposit"], "保险": ["insurance"],
    }
    # 初始化匹配到的产品类型列表
    matched_types = []
    # 遍历产品类型关键词映射字典的每一项
    for kw, types in type_keywords.items():
        # 检查当前关键词是否出现在查询文本中
        if kw in query:
            # 将匹配的类型枚举值扩展到匹配类型列表中
            matched_types.extend(types)
    # 如果匹配到了任何产品类型
    if matched_types:
        # 将匹配到的类型列表存入过滤条件字典
        filters["types"] = matched_types

    # 使用正则表达式从查询中提取金额信息（匹配"数字 + 万"模式）
    amount_match = re.search(r'(\d+)\s*万', query)
    # 如果匹配到了金额信息
    if amount_match:
        # 将提取的金额（万）转换为元并存入过滤条件字典
        filters["amount_hint"] = int(amount_match.group(1)) * 10000

    # 使用正则表达式从查询中提取期限信息（匹配"数字 + 年"模式）
    term_match = re.search(r'(\d+)\s*年', query)
    # 如果匹配到了期限信息
    if term_match:
        # 将提取的年限转换为天数并存入过滤条件字典
        filters["max_term_days"] = int(term_match.group(1)) * 365

    # 匹配"数字 + 个月"模式
    term_match = re.search(r'(\d+)\s*个月', query)
    if term_match:
        filters["max_term_days"] = int(term_match.group(1)) * 30

    # 返回包含所有提取到的过滤条件的字典
    return filters


# 分隔注释：标记P0-3拒答检测功能区域的开始
# ============================================================
# P0-3: 拒答检测
# ============================================================
# 定义拒答判断函数，根据相似度分数决定是否拒绝回答
def should_refuse(similarities: list[float]) -> bool:
    # 如果相似度列表为空（没有检索到任何结果）
    if not similarities:
        # 返回True表示应拒绝回答
        return True
    # 判断最高相似度分数是否低于全局阈值，低于则拒绝回答
    return max(similarities) < SIMILARITY_THRESHOLD


# 分隔注释：标记P1-1 BM25关键词检索功能区域的开始
# ============================================================
# P1-1: BM25 关键词检索
# ============================================================
# 定义BM25评分计算函数，对文档文本和查询词进行相关性打分
def _bm25_score(doc_text: str, query_terms: list[str], avg_dl: float = 50.0,
                # BM25参数k1：控制词频饱和度
                k1: float = 1.5, b: float = 0.75) -> float:
    # 函数文档字符串：说明这是简易BM25打分实现
    """简易 BM25 打分"""
    # 将文档文本转为小写并按空格分词
    doc_terms = doc_text.lower().split()
    # 计算文档长度，最少为1以避免除零错误
    dl = max(len(doc_terms), 1)
    # 初始化BM25得分为0.0
    score = 0.0
    # 遍历查询中的每个词项
    for term in query_terms:
        # 计算词项在文档中的出现频率（词频TF）
        tf = doc_terms.count(term)
        # 如果词频为0，跳过该词项
        if tf == 0:
            # 继续处理下一个词项
            continue
        # 计算简化的IDF值（逆文档频率）
        idf = log((1 + 1) / (1 + 0.5) + 1)  # 简化 IDF
        # 计算BM25公式中的分子部分
        numerator = tf * (k1 + 1)
        # 计算BM25公式中的分母部分（含文档长度归一化）
        denominator = tf + k1 * (1 - b + b * dl / avg_dl)
        # 累加当前词项对总分的贡献（IDF * 归一化TF）
        score += idf * numerator / denominator
    # 返回最终的BM25评分
    return score


# 定义关键词搜索基金函数，使用BM25算法在MySQL数据库中进行关键词匹配
def keyword_search_funds(query: str, top_k: int = 10) -> list[dict]:
    # 函数文档字符串：说明此函数在MySQL中通过关键词搜索基金（BM25降级方案）
    """MySQL 关键词搜索基金（降级 BM25）"""
    # 将查询文本转为小写并按空格分词，得到查询词项列表
    terms = query.lower().split()
    # 创建新的数据库会话实例
    db = SessionLocal()
    # 使用try-finally确保数据库会话在完成后正确关闭
    try:
        # 查询Fund表中的所有基金记录
        funds = db.query(Fund).all()
        # 初始化打分结果列表
        scored = []
        # 遍历每只基金记录
        for f in funds:
            # 拼接基金的各项属性字段为可搜索的文档文本
            doc = f"{f.code} {f.name} {f.type.value if f.type else ''} {f.description or ''} {' '.join(f.tags or [])}"
            # 调用BM25评分函数计算该基金与查询的相关性分数
            score = _bm25_score(doc, terms)
            # 如果相关性分数大于0（至少有一个词匹配）
            if score > 0:
                # 将基金信息作为字典追加到结果列表中
                scored.append({
                    # 基金记录的主键ID
                    "id": f.id, "score": score, "source": "keyword",
                    # 调用辅助函数获取基金详细信息字典
                    "_detail": _fund_detail(f),
                })
        # 按评分降序排序结果列表
        scored.sort(key=lambda x: x["score"], reverse=True)
        # 返回前top_k个结果
        return scored[:top_k]
    # finally块：确保数据库会话在所有情况下都被关闭
    finally:
        # 关闭数据库会话，释放连接资源
        db.close()


# 定义关键词搜索理财产品函数，使用BM25算法进行关键词匹配
def keyword_search_products(query: str, top_k: int = 10) -> list[dict]:
    # 函数文档字符串：说明此函数在MySQL中通过关键词搜索理财产品
    """MySQL 关键词搜索理财产品"""
    # 将查询文本转为小写并按空格分词，得到查询词项列表
    terms = query.lower().split()
    # 创建新的数据库会话实例
    db = SessionLocal()
    # 使用try-finally确保数据库会话在完成后正确关闭
    try:
        # 查询WealthProduct表中状态为available（可购买）的理财产品
        products = db.query(WealthProduct).filter(WealthProduct.status == "available").all()
        # 初始化打分结果列表
        scored = []
        # 遍历每个理财产品记录
        for p in products:
            # 拼接理财产品的各项属性字段为可搜索的文档文本
            doc = f"{p.code} {p.name} {p.issuer} {p.description or ''}"
            # 调用BM25评分函数计算该产品与查询的相关性分数
            score = _bm25_score(doc, terms)
            # 如果相关性分数大于0
            if score > 0:
                # 将产品信息作为字典追加到结果列表中
                scored.append({
                    # 产品记录的主键ID
                    "id": p.id, "score": score, "source": "keyword",
                    # 调用辅助函数获取产品详细信息字典
                    "_detail": _product_detail(p),
                })
        # 按评分降序排序结果列表
        scored.sort(key=lambda x: x["score"], reverse=True)
        # 返回前top_k个结果
        return scored[:top_k]
    # finally块：确保数据库会话在所有情况下都被关闭
    finally:
        # 关闭数据库会话，释放连接资源
        db.close()


# 分隔注释：标记P1-2混合检索与RRF融合功能区域的开始
# ============================================================
# P1-2: 混合检索 + RRF 融合
# ============================================================
# 定义RRF（倒数排名融合）函数，将向量检索和关键词检索结果进行加权融合
def _rrf_fuse(vector_results: list[dict], keyword_results: list[dict],
              # RRF参数k：平滑常数，默认60
              k: int = 60, alpha: float = HYBRID_ALPHA) -> list[dict]:
    # 函数文档字符串：说明RRF融合算法和权重分配方式
    """
    Reciprocal Rank Fusion + 加权融合
    alpha: 向量权重, (1-alpha): BM25 权重
    """
    # 初始化分数字典，键为项目唯一ID，值为融合后的综合得分
    scores = {}  # id -> combined score

    # 处理向量检索结果的排名打分
    # 遍历向量检索结果列表，同时获取排名序号
    for rank, item in enumerate(vector_results):
        # 构造项目唯一标识符：类型_主键ID
        item_id = f"{item.get('_detail',{}).get('type','fund')}_{item['id']}"
        # 计算向量搜索的RRF分数：1/(k+排名+1) * 向量权重
        vector_rrf = 1.0 / (k + rank + 1) * alpha
        # 累加当前项目的融合分数
        scores[item_id] = scores.get(item_id, 0) + vector_rrf

    # 处理关键词检索结果的排名打分
    # 遍历关键词检索结果列表，同时获取排名序号
    for rank, item in enumerate(keyword_results):
        # 构造项目唯一标识符：类型_主键ID
        item_id = f"{item.get('_detail',{}).get('type','fund')}_{item['id']}"
        # 计算关键词搜索的RRF分数：1/(k+排名+1) * (1-向量权重)
        kw_rrf = 1.0 / (k + rank + 1) * (1 - alpha)
        # 累加当前项目的融合分数
        scores[item_id] = scores.get(item_id, 0) + kw_rrf

    # 合并向量和关键词结果并去重
    # 初始化合并结果字典，键为项目ID，值为项目数据
    merged = {}
    # 遍历向量结果和关键词结果的并集
    for item in vector_results + keyword_results:
        # 构造项目唯一标识符
        item_id = f"{item.get('_detail',{}).get('type','fund')}_{item['id']}"
        # 如果该项目尚未加入合并字典
        if item_id not in merged:
            # 将RRF融合分数存入项目的_rrf_score字段
            item["_rrf_score"] = scores.get(item_id, 0)
            # 将项目存入合并字典
            merged[item_id] = item

    # 按RRF融合分数降序排序合并后的结果列表
    sorted_items = sorted(merged.values(), key=lambda x: x.get("_rrf_score", 0), reverse=True)
    # 返回排序后的融合结果列表
    return sorted_items


# 分隔注释：标记P1-2b Re-Rank重排序功能区域的开始
# ============================================================
# P1-2b: Re-Rank 重排序
# ============================================================
# 定义Re-Rank重排序函数，对融合结果进行多因素精排
def _rerank(items: list[dict], query: str, risk_levels: list | None = None,
            # types_filter参数：可选的产品类型过滤列表
            types_filter: list | None = None) -> list[dict]:
    # 函数文档字符串：说明多因素精排的计算公式和各因素权重
    """
    Re-Rank: 多因素精排
    综合得分 = RRF分 × 0.5 + 元数据匹配 × 0.3 + 金额/期限匹配 × 0.2
    """
    # 遍历结果列表中的每个项目
    for item in items:
        # 获取项目的详细信息字典
        detail = item.get("_detail", {})
        # 获取基础分数：优先使用RRF分数，其次使用原始分数，否则为0
        base = item.get("_rrf_score", item.get("score", 0) or 0)

        # 计算元数据匹配加分
        # 初始化元数据加分为0.0
        meta_bonus = 0.0
        # 如果风险等级匹配，增加0.3分
        if risk_levels and detail.get("risk_level") in risk_levels:
            # 风险等级匹配加分
            meta_bonus += 0.3
        # 如果产品类型匹配，增加0.15分
        if types_filter and detail.get("type") in types_filter:
            # 产品类型匹配加分
            meta_bonus += 0.15

        # 计算金额匹配加分
        # 初始化金额匹配加分为0.0
        amount_bonus = 0.0
        # 获取产品的最低认购金额或最低投资金额，默认为0
        min_amt = detail.get("min_subscription") or detail.get("min_amount") or 0
        # 如果最低金额不超过1万元（适合小额投资者）
        if min_amt and min_amt <= 10000:
            # 金额门槛较低加分
            amount_bonus += 0.1

        # 计算名称关键词命中加分
        # 初始化名称匹配加分为0.0
        name_bonus = 0.0
        # 获取产品名称字符串
        name = detail.get("name", "")
        # 遍历查询文本的前20个字符（逐字匹配）
        for term in query[:20]:
            # 如果查询字符出现在产品名称中
            if term in name:
                # 每个命中字符加0.05分
                name_bonus += 0.05

        # 计算综合重排序分数并存入项目字典
        item["_rerank_score"] = base * 0.5 + meta_bonus + amount_bonus + name_bonus

    # 按重排序分数降序排序并返回排序后的结果列表
    return sorted(items, key=lambda x: x.get("_rerank_score", 0), reverse=True)


# 分隔注释：标记辅助函数区域的开始
# ============================================================
# 辅助函数
# ============================================================
# 定义基金详细信息提取函数，将ORM对象转换为字典格式
def _fund_detail(f) -> dict:
    # 返回包含基金各项属性的字典
    return {
        # 基金代码
        "code": f.code, "name": f.name, "type": f.type.value if f.type else None,
        # 风险等级（取枚举值的字符串表示）
        "risk_level": f.risk_level.value if f.risk_level else None,
        # 基金净值（转换为浮点数）
        "nav": float(f.nav) if f.nav else None,
        # 近一年年化收益率（转换为浮点数）
        "annual_return_1y": float(f.annual_return_1y) if f.annual_return_1y else None,
        # 基金经理姓名
        "manager_name": f.manager_name,
        # 最低认购金额（转换为浮点数）
        "min_subscription": float(f.min_subscription) if f.min_subscription else None,
        # 数据更新时间（转换为ISO格式字符串）
        "updated_at": f.updated_at.isoformat() if f.updated_at else None,
        # 数据来源标注
        "source": "基金产品数据库",
    }


# 定义理财产品详细信息提取函数，将ORM对象转换为字典格式
def _product_detail(p) -> dict:
    # 返回包含理财产品各项属性的字典
    return {
        # 产品代码
        "code": p.code, "name": p.name, "issuer": p.issuer,
        # 产品类型（取枚举值的字符串表示）
        "type": p.type.value if p.type else None,
        # 风险等级（取枚举值的字符串表示）
        "risk_level": p.risk_level.value if p.risk_level else None,
        # 产品期限天数
        "term_days": p.term_days,
        # 预期收益率下限（转换为浮点数）
        "expected_return_low": float(p.expected_return_low) if p.expected_return_low else None,
        # 预期收益率上限（转换为浮点数）
        "expected_return_high": float(p.expected_return_high) if p.expected_return_high else None,
        # 最低投资金额（转换为浮点数）
        "min_amount": float(p.min_amount) if p.min_amount else None,
        # 数据更新时间（转换为ISO格式字符串）
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        # 数据来源标注
        "source": "理财产品数据库",
    }


# 分隔注释：标记P2-1多Query生成功能区域的开始
# ============================================================
# P2-1: 多 Query 生成
# ============================================================
# 定义多查询变体生成函数，通过LLM生成同一需求的多种表述方式
def generate_multi_queries(raw_query: str, n: int = 3) -> list[str]:
    # 函数文档字符串：说明此函数通过LLM生成多个查询变体，覆盖不同表述方式
    """LLM 生成多个查询变体，覆盖不同表述方式"""
    # 检查API Key是否已配置，未配置则返回仅含原始查询的列表
    if not settings.DASHSCOPE_API_KEY:
        # 返回仅包含原始查询的单元素列表
        return [raw_query]
    # 尝试调用LLM API生成多个查询变体
    try:
        # 发送POST请求到LLM API的chat/completions端点
        resp = requests.post(
            # 构造完整的API请求URL
            f"{settings.LLM_API_BASE}/chat/completions",
            # 设置请求头，包含Bearer Token认证信息
            headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
            # 构造请求体JSON
            json={
                # 指定使用的LLM模型名称
                "model": settings.LLM_MODEL,
                # 消息列表，包含系统提示词和用户输入
                "messages": [{
                    # 系统消息角色
                    "role": "system",
                    # 系统提示词：描述多查询变体生成任务
                    "content": (
                        # 提示词模板，要求生成n个不同的查询变体
                        "将用户的理财需求改写为{n}个不同的搜索查询变体，每行一个。"
                        # 要求覆盖不同表述方式
                        "覆盖不同的表述方式：口语化、专业术语、同义词替换。"
                        # 强调输出格式要求
                        "只返回查询变体，每行一个，不要编号或解释。"
                    # 将模板中的{n}替换为实际的变体数量
                    ).replace("{n}", str(n)),
                }, {
                    # 用户消息角色
                    "role": "user", "content": raw_query,
                }],
                # 设置温度参数为0.7，增加输出多样性
                "temperature": 0.7, "max_tokens": 120,
            },
            # 设置请求超时时间为10秒
            timeout=10,
        )
        # 解析API响应，按行分割生成结果并去除空白
        lines = resp.json()["choices"][0]["message"]["content"].strip().split("\n")
        # 过滤空行并截取前n个变体
        variants = [l.strip() for l in lines if l.strip()][:n]
        # 如果生成成功且非空则返回变体列表，否则回退到原始查询
        return variants if variants else [raw_query]
    # 捕获所有异常
    except Exception:
        # 发生异常时返回仅含原始查询的列表
        logger.warning("多查询变体生成失败，回退到原始查询")
        return [raw_query]


# 定义去重函数，根据product_id去除重复项并保留最高分
def _deduplicate_items(items: list[dict]) -> list[dict]:
    # 函数文档字符串：说明根据product_id去重并保留最高分
    """根据 product_id 去重，保留最高分"""
    # 初始化已见项目字典，键为项目唯一ID，值为项目数据
    seen = {}
    # 遍历输入项目列表中的每个项目
    for item in items:
        # 构造项目唯一标识符
        item_id = f"{item.get('_detail',{}).get('type','fund')}_{item['id']}"
        # 获取当前项目的分数（优先取rerank分数，其次rrf分数，再次原始分数）
        score = item.get("_rerank_score", item.get("_rrf_score", item.get("score", 0) or 0))
        # 如果项目未出现过，或当前项目分数更高则更新
        if item_id not in seen or score > seen[item_id].get("_rerank_score", seen[item_id].get("_rrf_score", 0)):
            # 将当前项目存入已见字典（覆盖低分重复项）
            seen[item_id] = item
    # 按分数降序排序去重后的结果并返回
    return sorted(seen.values(), key=lambda x: x.get("_rerank_score", x.get("_rrf_score", 0)), reverse=True)


# 分隔注释：标记P2-2幻觉检测功能区域的开始
# ============================================================
# P2-2: 幻觉检测
# ============================================================
# 定义幻觉检测函数，检查LLM生成内容中是否存在虚构的产品信息
def detect_hallucination(llm_output: str, rag_context_items: list[dict]) -> dict:
    # 函数文档字符串：说明幻觉检测功能和返回格式
    """
    检测 LLM 生成内容中的幻觉
    返回 { "has_hallucination": bool, "details": [...] }
    """
    # 初始化问题详情列表
    issues = []
    # 提取 LLM 输出中的数字（收益率/金额等）
    # 导入re模块用于正则表达式匹配（函数内部重新导入以确保可用性）
    import re
    # 使用正则表达式提取LLM输出中的百分比数字
    numbers = re.findall(r'([\d.]+)\s*%', llm_output)
    # 使用正则表达式提取LLM输出中的金额数字（含元和万单位）
    amounts = re.findall(r'¥?\s*([\d,]+(?:\.\d+)?)\s*(?:万|元)', llm_output)

    # 构建RAG检索结果中的可接受值范围字典
    # 初始化RAG值字典，键为产品代码，值为产品数据字典
    rag_values = {}
    # 遍历RAG上下文中的每个检索结果项
    for item in rag_context_items:
        # 获取项目的详细信息字典
        d = item.get("_detail", {})
        # 获取产品代码
        code = d.get("code", "")
        # 如果产品代码非空
        if code:
            # 将产品关键数据存入RAG值字典
            rag_values[code] = {
                # 近一年年化收益率
                "annual_return_1y": d.get("annual_return_1y"),
                # 基金净值
                "nav": d.get("nav"),
                # 预期收益率下限
                "expected_return_low": d.get("expected_return_low"),
                # 预期收益率上限
                "expected_return_high": d.get("expected_return_high"),
                # 产品名称
                "name": d.get("name", ""),
            }

    # 使用正则表达式提取LLM输出中引用的产品代码（格式：[六位数字]）
    # 查找LLM输出中所有被方括号括起来的6位数字产品代码
    codes_in_output = re.findall(r'\[(\d{6})\]', llm_output)
    # 遍历LLM输出中出现的每个产品代码
    for code in codes_in_output:
        # 检查产品代码是否存在于RAG检索结果中
        if code not in rag_values:
            # 如果代码不在检索结果中，记录为幻觉问题
            issues.append({
                # 问题类型标记为fake_product（虚构产品）
                "type": "fake_product",
                # 详细描述：指出该产品代码可能是幻觉生成的
                "detail": f"产品代码 [{code}] 不在检索结果中，可能是幻觉",
            })

    # 如果检测到任何幻觉问题
    if issues:
        # 返回包含幻觉标记和详情列表的字典
        return {"has_hallucination": True, "details": issues}
    # 未检测到幻觉问题，返回无幻觉标记的字典
    return {"has_hallucination": False, "details": []}


# 分隔注释：标记P2-3标签过滤召回功能区域的开始
# ============================================================
# P2-3: 标签过滤召回（第三路并行）
# ============================================================
# 定义标签过滤搜索函数，基于产品标签进行精准过滤召回
def tag_filter_search(query: str, filters: dict, top_k: int = 10) -> list[dict]:
    # 函数文档字符串：说明基于产品标签的精准过滤召回功能
    """基于产品标签的精准过滤召回"""
    # 从过滤条件中提取产品类型过滤列表
    types_filter = filters.get("types", [])
    # 从过滤条件中提取风险等级过滤列表
    risk_levels = filters.get("risk_levels", [])
    # 如果类型过滤和风险过滤均为空，直接返回空列表
    if not types_filter and not risk_levels:
        # 无过滤条件时返回空列表
        return []

    # 创建新的数据库会话实例
    db = SessionLocal()
    # 使用try-finally确保数据库会话正确关闭
    try:
        # 初始化结果列表
        results = []
        # 开始构建基金标签过滤查询
        # 创建Fund表的初始查询对象
        q = db.query(Fund)
        # 如果有类型过滤条件，添加类型IN过滤
        if types_filter:
            # 按基金类型进行过滤
            q = q.filter(Fund.type.in_(types_filter))
        # 如果有风险等级过滤条件，添加风险等级IN过滤
        if risk_levels:
            # 按风险等级进行过滤
            q = q.filter(Fund.risk_level.in_(risk_levels))
        # 遍历查询结果并限制返回数量
        for f in q.limit(top_k).all():
            # 将匹配的基金信息追加到结果列表中
            results.append({
                # 基金记录ID，固定相关性分数0.85，来源标记为tag_filter
                "id": f.id, "score": 0.85, "source": "tag_filter",
                # 调用辅助函数获取基金详细信息
                "_detail": _fund_detail(f),
            })

        # 开始构建理财产品标签过滤查询
        # 创建WealthProduct表的初始查询，只查询可用状态的产品
        q = db.query(WealthProduct).filter(WealthProduct.status == "available")
        # 如果有类型过滤条件，添加类型IN过滤
        if types_filter:
            # 按产品类型进行过滤
            q = q.filter(WealthProduct.type.in_(types_filter))
        # 如果有风险等级过滤条件，添加风险等级IN过滤
        if risk_levels:
            # 按风险等级进行过滤
            q = q.filter(WealthProduct.risk_level.in_(risk_levels))
        # 遍历查询结果并限制返回数量
        for p in q.limit(top_k).all():
            # 将匹配的理财产品信息追加到结果列表中
            results.append({
                # 产品记录ID，固定相关性分数0.85，来源标记为tag_filter
                "id": p.id, "score": 0.85, "source": "tag_filter",
                # 调用辅助函数获取产品详细信息
                "_detail": _product_detail(p),
            })

        # 返回标签过滤后的结果列表
        return results
    # finally块：确保数据库会话被关闭
    finally:
        # 关闭数据库会话
        db.close()


# 分隔注释：标记P2-4向量缓存功能区域的开始
# ============================================================
# P2-4: 向量缓存（Redis 可选）
# ============================================================
# 初始化内存缓存字典（降级方案，生产环境可换Redis）
_cache = {}  # 内存缓存（降级方案）

# 定义缓存键生成函数，对文本进行MD5哈希
def _get_cache_key(text: str) -> str:
    # 导入hashlib模块用于生成MD5哈希
    import hashlib
    # 对文本进行UTF-8编码后计算MD5哈希值并返回十六进制字符串
    return hashlib.md5(text.encode()).hexdigest()

# 定义带缓存的向量搜索函数
def cached_embedding_search(collection_name: str, query: str, top_k: int = 20) -> list[dict]:
    # 函数文档字符串：说明带缓存的向量搜索功能
    """带缓存的向量搜索"""
    # 构造缓存键：集合名称 + 查询文本的MD5哈希
    cache_key = f"{collection_name}:{_get_cache_key(query)}"
    # 检查缓存中是否已存在该查询结果
    if cache_key in _cache:
        # 命中缓存，直接返回缓存结果
        return _cache[cache_key]

    # 从向量嵌入服务模块导入搜索函数
    from app.services.embedding_service import search_funds, search_products
    # 根据集合名称判断搜索类型
    if "fund" in collection_name:
        # 执行基金向量搜索
        result = search_funds(query, top_k)
    # 否则执行理财产品搜索
    else:
        # 执行理财产品向量搜索
        result = search_products(query, top_k)

    # 如果搜索结果非空
    if result:
        # 将搜索结果存入缓存
        _cache[cache_key] = result
        # 检查缓存容量是否超过100条限制
        # 限制缓存大小（最多 100 条）
        if len(_cache) > 100:
            # 获取缓存中最早插入的键（Python 3.7+字典保持插入顺序）
            oldest = next(iter(_cache))
            # 删除最旧的缓存条目
            del _cache[oldest]
    # 返回搜索结果
    return result


# 分隔注释：标记主搜索入口功能区域的开始
# ============================================================
# 主搜索入口（P0 + P1 + P2 全流程）
# ============================================================
# 定义增强搜索主函数，整合所有P0/P1/P2优化流程
def enhanced_search(query: str, top_k: int = FINAL_TOP_K,
                    # use_multi_query参数：是否启用多查询变体生成
                    use_multi_query: bool = True,
                    # use_tag_filter参数：是否启用标签过滤召回
                    use_tag_filter: bool = True,
                    # use_cache参数：是否启用向量搜索缓存
                    use_cache: bool = True) -> dict:
    # 函数文档字符串：描述增强搜索的6步全流程
    """
    增强搜索全流程:
    Step 1: 查询改写 (P0-1)
    Step 2: 元数据提取 (P0-2)
    Step 3: 混合检索 — 向量 + BM25 双路召回 + RRF 融合 (P1-1)
    Step 4: Re-Rank 精排 (P1-2)
    Step 5: 附加来源引用 (P1-3)
    Step 6: 拒答检测 (P0-3)
    """
    # Step 1: 查询改写 + 多Query生成
    # 对原始查询进行LLM改写，得到标准化查询词
    rewritten = rewrite_query(query)
    # 初始化查询变体列表，首先包含原始查询
    all_variants = [query]
    # 如果启用了多查询变体生成功能
    if use_multi_query:
        # 调用多查询生成函数，生成2个额外变体
        variants = generate_multi_queries(query, 2)
        # 去重并限制最多2个变体（使用dict.fromkeys保持顺序并去重）
        all_variants = list(dict.fromkeys([v for v in variants if v != query][:2]))  # 去重最多2个变体
    # 如果变体列表为空（意外情况）
    if not all_variants:
        # 回退到仅使用原始查询
        all_variants = [query]

    # Step 2: 元数据提取
    # 从原始查询中提取风险等级、产品类型、金额等结构化过滤条件
    filters = extract_metadata_filters(query)
    # 从过滤条件中获取风险等级列表
    risk_levels = filters.get("risk_levels")
    # 从过滤条件中获取产品类型过滤列表
    types_filter = filters.get("types")

    # Step 3: 混合检索 — 三路并行召回
    # 初始化基金和理财产品的搜索结果累积列表
    all_funds, all_products = [], []

    # 遍历改写后的查询和所有查询变体（跳过已包含改写查询的第一个变体）
    for variant in [rewritten] + all_variants[1:]:
        # 向量检索路：根据缓存开关选择搜索方式
        # 向量路 (P2-4 缓存可选)
        if use_cache:
            # 使用带缓存的向量搜索基金产品
            vf = cached_embedding_search("fund_products", variant, RECALL_SIZE)
            # 使用带缓存的向量搜索理财产品
            vp = cached_embedding_search("wealth_products", variant, RECALL_SIZE)
        # 否则直接调用向量搜索
        else:
            # 直接调用基金向量搜索
            vf = search_funds(variant, RECALL_SIZE)
            # 直接调用理财产品向量搜索
            vp = search_products(variant, RECALL_SIZE)

        # BM25关键词检索路
        # BM25 关键词路 (P1-1)
        kf = keyword_search_funds(variant, RECALL_SIZE)
        # 对理财产品执行BM25关键词搜索
        kp = keyword_search_products(variant, RECALL_SIZE)

        # 标签过滤检索路（第三路并行召回）
        # 标签过滤路 (P2-3)
        tf_all = tag_filter_search(variant, filters, RECALL_SIZE) if use_tag_filter else []
        # 从标签过滤结果中提取基金类结果
        tf_funds = [t for t in tf_all if t.get("_detail",{}).get("type") in (types_filter or []) or not types_filter]
        # 从标签过滤结果中提取理财产品类结果
        tf_products = [t for t in tf_all if t.get("_detail",{}).get("type") in (types_filter or []) or not types_filter]

        # 对基金进行三路RRF融合：先融合关键词和标签结果，再与向量结果融合
        # 三路 RRF 融合
        merged_f = _rrf_fuse(vf, _rrf_fuse(kf, tf_funds))
        # 对理财产品进行三路RRF融合
        merged_p = _rrf_fuse(vp, _rrf_fuse(kp, tf_products))
        # 将融合后的基金结果追加到总基金列表
        all_funds.extend(merged_f)
        # 将融合后的理财产品结果追加到总产品列表
        all_products.extend(merged_p)

    # 多查询变体结果去重（不同变体可能返回相同产品）
    # 多Query去重 (P2-1)
    merged_funds = _deduplicate_items(all_funds)
    # 对理财产品列表执行去重
    merged_products = _deduplicate_items(all_products)

    # Step 4: 元数据过滤 + Re-Rank精排
    # 对基金结果应用风险等级和产品类型过滤
    filtered_funds = [f for f in merged_funds
                      # 排除不匹配风险等级的基金
                      if not (risk_levels and f.get("_detail",{}).get("risk_level") not in risk_levels)
                      # 排除不匹配产品类型的基金
                      and not (types_filter and f.get("_detail",{}).get("type") not in types_filter)]
    # 对理财产品结果应用风险等级和产品类型过滤
    filtered_products = [p for p in merged_products
                         # 排除不匹配风险等级的理财产品
                         if not (risk_levels and p.get("_detail",{}).get("risk_level") not in risk_levels)
                         # 排除不匹配产品类型的理财产品
                         and not (types_filter and p.get("_detail",{}).get("type") not in types_filter)]

    # 对过滤后的基金结果进行Re-Rank精排并截取top_k
    ranked_funds = _rerank(filtered_funds, query, risk_levels, types_filter)[:top_k]
    # 对过滤后的理财产品结果进行Re-Rank精排并截取top_k
    ranked_products = _rerank(filtered_products, query, risk_levels, types_filter)[:top_k]

    # Step 5: 来源引用（已在_detail.source和_detail.updated_at中包含）
    # Step 5: 来源引用包含在 _detail.source 和 _detail.updated_at (P1-3)

    # Step 6: 拒答检测
    # Step 6: 拒答检测 (P0-3)
    # 收集所有精排后基金+理财产品的重排序分数
    all_scores = [f.get("_rerank_score", 0) for f in ranked_funds] + \
                 [p.get("_rerank_score", 0) for p in ranked_products]
    # 判断是否需要拒答：有分数时检查最高分是否低于阈值，无分数时直接拒答
    refused = should_refuse(all_scores) if all_scores else True

    # 构建搜索方法标签列表，用于追踪启用了哪些优化
    # 构建方法标签
    methods = []
    # 如果启用了多查询变体，添加multiq标签
    if use_multi_query: methods.append("multiq")
    # 添加向量+BM25方法标签
    methods.append("vector+bm25")
    # 如果启用了标签过滤，添加tag标签
    if use_tag_filter: methods.append("tag")
    # 添加重排序方法标签
    methods.append("rerank")
    # 如果启用了缓存，添加cache标签
    if use_cache: methods.append("cache")

    # 返回增强搜索的完整结果字典
    return {
        # 原始用户查询
        "query": query,
        # LLM改写后的查询词
        "rewritten_query": rewritten,
        # 精排后的基金推荐列表
        "funds": ranked_funds,
        # 精排后的理财产品推荐列表
        "products": ranked_products,
        # 实际应用的元数据过滤条件
        "filters_applied": filters,
        # 是否触发拒答机制
        "refused": refused,
        # 所有结果中的最高重排序分数
        "top_score": max(all_scores) if all_scores else 0,
        # 使用的搜索方法组合标签（用+连接）
        "search_method": "+".join(methods),
    }
