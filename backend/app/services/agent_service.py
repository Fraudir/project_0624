# Agent投顾服务模块文档字符串：描述5步分析流水线架构
"""Agent 投顾服务 — 5步分析流水线"""
# 导入json模块，用于JSON数据的序列化和解析
import json
# 导入requests模块，用于发送HTTP请求调用LLM API
import requests

# 从应用配置模块导入全局设置对象
from app.config import settings
# 从RAG服务模块导入增强搜索函数
from app.services.rag_service import enhanced_search
# 从风险评估服务模块导入风险等级查询函数
from app.services.risk_service import get_risk_level

from app.logger import get_logger

logger = get_logger(__name__)

# 定义Agent的系统提示词，设定理财顾问的角色、规则和输出格式
SYSTEM_PROMPT = """你是一位专业的银行理财顾问Agent，具有基金从业资格和CFA认证。
你需要根据用户的需求和系统检索到的产品信息，提供专业的投资建议。

## 重要规则
1. 必须基于检索到的产品数据给出建议，不能编造产品信息
2. 收益预期必须说明"基于历史数据，不代表未来表现"
3. 每一项建议后必须附带风险提示
4. 如果检索不到匹配的产品，诚实告知用户
5. 用简洁清晰的中文回答，适当使用项目符号
6. P1-3: 每条产品推荐必须标注数据来源和更新时间，格式：
   "[产品代码] 产品名称 — 数据来源: {source}, 更新于: {updated_at}"

## 输出格式
{{
  "analysis": "分析用户需求",
  "recommendations": [
    {{
      "product_code": "产品代码",
      "product_name": "产品名称",
      "allocation_ratio": 配置比例(百分比数字),
      "reason": "推荐理由",
      "source_citation": "数据来源: XX数据库, 更新于: YYYY-MM-DD"
    }}
  ],
  "portfolio_summary": "组合总结",
  "risk_warning": "风险提示",
  "data_sources": "本回答基于以下数据: ..."
}}
"""


# 定义RAG上下文构建函数，将检索结果格式化为LLM可理解的文本上下文
def build_rag_context(search_result: dict, top_k: int = 5) -> str:
    # 函数文档字符串：说明将检索结果格式化为LLM上下文的功能
    """将检索结果格式化为 LLM 上下文"""
    # 初始化上下文文本片段列表
    parts = []

    # 从搜索结果中获取基金列表，截取前top_k条
    funds = search_result.get("funds", [])[:top_k]
    # 如果存在匹配的基金产品
    if funds:
        # 添加基金产品的节标题（含来源引用标注）
        parts.append("## 匹配的基金产品（含来源引用）")
        # 遍历每只匹配的基金
        for f in funds:
            # 获取基金的详细信息字典
            d = f.get("_detail", {})
            # 获取数据来源标注，默认值为基金数据库
            src = d.get("source", "基金数据库")
            # 获取数据更新日期，截取前10位（年月日），未知则显示"未知"
            upd = d.get("updated_at", "未知")[:10] if d.get("updated_at") else "未知"
            # 将基金信息格式化为一行文本并追加到上下文片段列表
            parts.append(
                # 格式化字符串：产品代码、名称、类型、风险等级等关键字段
                f"- [{d.get('code','')}] {d.get('name','')} | "
                # 产品类型字段
                f"类型:{d.get('type','')} | 风险:{d.get('risk_level','')} | "
                # 净值和近一年收益率字段
                f"净值:{d.get('nav','--')} | 近1年:{d.get('annual_return_1y','--')}% | "
                # 基金经理和起购金额字段
                f"基金经理:{d.get('manager_name','--')} | 起购:{d.get('min_subscription','--')}元 | "
                # 数据来源和更新时间字段（P1-3来源引用）
                f"来源:{src} 更新:{upd}"
            )

    # 从搜索结果中获取理财产品列表，截取前top_k条
    products = search_result.get("products", [])[:top_k]
    # 如果存在匹配的理财产品
    if products:
        # 添加理财产品的节标题（含来源引用标注）
        parts.append("\n## 匹配的理财产品（含来源引用）")
        # 遍历每个匹配的理财产品
        for p in products:
            # 获取理财产品的详细信息字典
            d = p.get("_detail", {})
            # 构造预期收益率范围字符串（下限%~上限%）
            er = f"{d.get('expected_return_low','--')}%~{d.get('expected_return_high','--')}%"
            # 获取数据来源标注，默认值为理财数据库
            src = d.get("source", "理财数据库")
            # 获取数据更新日期，截取前10位，未知则显示"未知"
            upd = d.get("updated_at", "未知")[:10] if d.get("updated_at") else "未知"
            # 将理财产品信息格式化为一行文本并追加到上下文片段列表
            parts.append(
                # 格式化字符串：产品代码、名称、发行机构
                f"- [{d.get('code','')}] {d.get('name','')} | "
                # 发行机构、产品类型、风险等级字段
                f"{d.get('issuer','')} | 类型:{d.get('type','')} | 风险:{d.get('risk_level','')} | "
                # 产品期限、预期收益率、起购金额字段
                f"期限:{d.get('term_days','--')}天 | 预期:{er} | 起购:{d.get('min_amount','--')}元 | "
                # 数据来源和更新时间字段（P1-3来源引用）
                f"来源:{src} 更新:{upd}"
            )

    # 如果存在上下文内容则用换行符连接所有片段，否则返回未检索到匹配产品的提示
    return "\n".join(parts) if parts else "未检索到匹配产品"


# 定义按风险等级获取建议资产配置比例的函数
def get_allocation_by_risk(risk_level: str) -> dict:
    # 函数文档字符串：说明根据风险等级获取建议配置比例的功能
    """根据风险等级获取建议配置比例"""
    # 从风险评估服务模块导入LEVEL_MAP风险等级映射表
    from app.services.risk_service import LEVEL_MAP
    # 从LEVEL_MAP中获取对应风险等级的配置信息，默认使用平衡型配置
    info = LEVEL_MAP.get(risk_level, LEVEL_MAP["balanced"])
    # 返回该风险等级对应的资产配置比例字典
    return info["allocation"]


# 定义生成投资建议的主函数，实现5步分析流水线
def generate_advice(
    # user_query参数：用户的理财需求查询文本
    user_query: str,
    # risk_level参数：可选的风险等级字符串
    risk_level: str | None = None,
    # investment_amount参数：可选的投资金额（元）
    investment_amount: float | None = None,
    # investment_horizon参数：可选的投资期限（short/medium/long）
    investment_horizon: str | None = None,
    # investment_goal参数：可选的投资目标（retirement/education/house/wealth）
    investment_goal: str | None = None,
) -> dict:
    # 函数文档字符串：描述Agent主流程的5个分析步骤
    """
    Agent 主流程：5步分析流水线

    Step 1: 意图解析（从用户输入提取关键参数）
    Step 2: 风险匹配（校验风险等级，确定基准配置）
    Step 3: RAG 产品检索（增强搜索）
    Step 4: 组合优化（按风险等级 + 用户约束分配比例）
    Step 5: LLM 建议生成
    """
    # Step 1: 意图解析 — 构建包含额外约束的查询上下文
    # 初始化查询上下文为用户原始输入
    query_context = user_query
    # 初始化额外信息列表，用于拼接结构化约束
    extra_info = []
    # 如果提供了投资金额参数
    if investment_amount:
        # 将投资金额格式化为中文描述并追加到额外信息列表
        extra_info.append(f"投资金额:{investment_amount}元")
    # 如果提供了投资期限参数
    if investment_horizon:
        # 定义投资期限英文到中文的映射字典
        horizon_map = {"short": "1年以内", "medium": "1-3年", "long": "3年以上"}
        # 将投资期限映射为中文描述并追加到额外信息列表
        extra_info.append(f"投资期限:{horizon_map.get(investment_horizon, investment_horizon)}")
    # 如果提供了投资目标参数
    if investment_goal:
        # 定义投资目标英文到中文的映射字典
        goal_map = {"retirement": "养老", "education": "教育", "house": "购房", "wealth": "财富增值"}
        # 将投资目标映射为中文描述并追加到额外信息列表
        extra_info.append(f"投资目标:{goal_map.get(investment_goal, investment_goal)}")
    # 如果有额外的结构化约束信息
    if extra_info:
        # 将额外信息用中文逗号连接并追加到原始查询后面
        query_context = user_query + "\n" + "，".join(extra_info)

    # Step 2: 风险匹配 — 根据用户风险等级确定基准资产配置
    # 如果用户提供了风险等级
    if risk_level:
        # 根据用户风险等级获取建议的资产配置比例
        allocation = get_allocation_by_risk(risk_level)
    # 否则使用默认的平衡型配置
    else:
        # 使用平衡型风险等级获取默认资产配置比例
        allocation = get_allocation_by_risk("balanced")

    # Step 3: RAG 检索 — 调用增强搜索获取匹配的产品
    # 使用增强搜索函数检索匹配的基金和理财产品（top_k=10）
    search_result = enhanced_search(query_context, top_k=10)
    # 将检索结果构建为LLM可理解的文本上下文
    rag_context = build_rag_context(search_result)

    # Step 4: 组合优化 — 在检索结果基础上标注建议的配置比例
    # 初始化推荐列表
    recommendations = []
    # 从搜索结果中提取基金列表
    funds = search_result.get("funds", [])
    # 从搜索结果中提取理财产品列表
    products = search_result.get("products", [])
    # 合并基金和理财产品为统一项目列表
    all_items = funds + products

    # 如果存在匹配的产品
    if all_items:
        # 计算前5个推荐产品的总数
        # 简单比例分配：按相关性分配
        total = len(all_items[:5])
        # 遍历前5个产品的索引和产品数据
        for i, item in enumerate(all_items[:5]):
            # 获取产品的详细信息字典
            d = item.get("_detail", {})
            # 为前total-1个产品平均分配比例，最后一个产品取余数确保总和100%
            ratio = 100 // total if i < total - 1 else 100 - (100 // total) * (total - 1)
            # 将推荐信息追加到推荐列表
            recommendations.append({
                # 产品代码
                "product_code": d.get("code", ""),
                # 产品名称
                "product_name": d.get("name", ""),
                # 产品类型
                "type": d.get("type", ""),
                # 建议的配置比例
                "allocation_ratio": ratio,
                # 产品相关性分数
                "score": item.get("score"),
            })

    # Step 5: LLM 生成投资建议 — 调用大语言模型生成专业的投资建议文本
    # 初始化建议文本为空字符串
    advice_text = ""
    # 如果API Key已配置且RAG检索到了匹配产品
    if settings.DASHSCOPE_API_KEY and rag_context != "未检索到匹配产品":
        # 尝试调用LLM API生成建议
        try:
            # 构造发送给LLM的用户提示词，包含需求、风险等级和检索结果
            user_prompt = f"""## 用户需求
{query_context}

## 风险等级
{risk_level or '未测评'}（建议股债比例：股票{allocation.get('stock',40)}% / 债券{allocation.get('bond',40)}%）

## 检索结果
{rag_context}

请根据以上信息输出JSON格式的投资建议。"""
            # 发送POST请求到LLM API
            resp = requests.post(
                # 构造完整的API请求URL
                f"{settings.LLM_API_BASE}/chat/completions",
                # 设置请求头，包含Bearer Token认证
                headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},
                # 构造请求体JSON
                json={
                    # 指定使用的LLM模型
                    "model": settings.LLM_MODEL,
                    # 消息列表：系统提示词 + 用户提示词
                    "messages": [
                        # 系统消息：加载预设的系统提示词模板
                        {"role": "system", "content": SYSTEM_PROMPT},
                        # 用户消息：包含需求、风险等级和检索结果的提示词
                        {"role": "user", "content": user_prompt},
                    ],
                    # 设置温度参数为0.3，使输出较为确定性
                    "temperature": 0.3,
                    # 设置最大输出token数为1200
                    "max_tokens": 1200,
                },
                # 设置请求超时时间为30秒
                timeout=30,
            )
            # 解析API返回的JSON响应，提取LLM生成的投资建议文本
            advice_text = resp.json()["choices"][0]["message"]["content"]
        # 捕获LLM调用过程中的所有异常
        except Exception as e:
            logger.warning("LLM建议生成调用失败", error=str(e))
            # 将异常信息格式化为错误提示文本
            advice_text = f"LLM调用失败: {str(e)}"

    # P2-2: 幻觉检测 — 对LLM生成内容进行真实性校验
    # 从RAG服务模块导入幻觉检测函数
    from app.services.rag_service import detect_hallucination
    # 初始化幻觉检测结果为空字典
    hallucination = {}
    # 如果LLM成功生成了建议文本
    if advice_text and "LLM调用失败" not in advice_text:
        # 重新获取合并后的产品列表（确保数据一致性）
        all_items = list(funds) + list(products)
        # 调用幻觉检测函数检查LLM输出中的虚构内容
        hallucination = detect_hallucination(advice_text, all_items)

    # 返回Agent分析的完整结果字典
    return {
        # 搜索结果的摘要信息
        "search_result": {
            # LLM改写后的查询词
            "rewritten_query": search_result.get("rewritten_query", ""),
            # 使用的搜索方法组合
            "search_method": search_result.get("search_method", ""),
            # 匹配到的基金数量
            "funds_count": len(funds),
            # 匹配到的理财产品数量
            "products_count": len(products),
            # 是否触发了拒答机制
            "refused": search_result.get("refused", False),
            # 最高相关性分数
            "top_score": search_result.get("top_score", 0),
        },
        # 幻觉检测结果
        "hallucination_check": hallucination,
        # 建议的资产配置比例
        "allocation": allocation,
        # 产品推荐列表（含配置比例）
        "recommendations": recommendations,
        # LLM可读的RAG检索上下文
        "rag_context": rag_context,
        # LLM生成的投资建议文本
        "advice": advice_text,
    }
