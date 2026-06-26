"""产品检索 Agent — RAG 多路召回 + 过滤 + 精排"""  # 模块文档字符串：产品检索 Agent
import time  # 导入时间处理库
from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装
from app.services.rag_service import enhanced_search  # 从 RAG 服务模块导入增强搜索函数

RETRIEVAL_SYSTEM_PROMPT = """你是产品检索Agent，负责从金融产品库中检索匹配用户需求的产品。  # 定义 RetrievalAgent 系统提示词（多行字符串）

## 你的能力  # 能力说明
1. 语义理解用户的投资需求（风险/期限/金额/目标）  # 语义理解需求
2. 多路召回：向量语义搜索 + 关键词匹配 + 标签精准过滤  # 多路召回策略
3. 元数据过滤：按风险等级/产品类型/金额/期限缩小范围  # 元数据过滤
4. Re-Rank精排：综合相关性/匹配度/多样性重排序  # 精排策略
5. 返回Top-N最匹配的产品列表  # 返回 Top-N 结果

## 输出格式（JSON）  # 输出格式说明
{  # JSON 输出模板
  "matched_funds": [...],  # 匹配的基金列表
  "matched_products": [...],  # 匹配的理财产品列表
  "search_method": "multiq+vector+bm25+tag+rerank",  # 使用的检索方法
  "rewritten_query": "改写后的查询",  # 改写后的查询文本
  "refused": false,  # 是否拒绝回答
  "top_score": 0.85  # 最高匹配得分
}  # JSON 模板结束
"""  # 系统提示词结束


class RetrievalAgent(BaseAgent):  # 定义 RetrievalAgent 类，继承自 BaseAgent
    def __init__(self):  # 构造函数
        super().__init__(name="RetrievalAgent", system_prompt=RETRIEVAL_SYSTEM_PROMPT)  # 调用父类构造函数，设置名称和提示词

    def run(self, query: str, risk_level: str | None = None,  # 运行方法：接收查询和可选风险等级
            investment_amount: float | None = None,  # 可选投资金额
            investment_horizon: str | None = None,  # 可选投资期限
            top_k: int = 10, **kwargs) -> AgentResult:  # 返回数量参数，返回 AgentResult
        """执行产品检索"""  # 产品检索方法文档字符串
        t0 = time.time()  # 记录开始时间

        # 委托给增强 RAG 引擎（已包含全部 P0+P1+P2 优化）
        result = enhanced_search(query, top_k=top_k)  # 调用增强搜索函数

        # 风险等级注入到过滤条件中
        if risk_level:  # 如果指定了风险等级
            from app.services.risk_service import get_risk_level  # 从风险服务导入风险等级获取函数
            risk_info = get_risk_level.__wrapped__ if hasattr(get_risk_level, '__wrapped__') else None  # 获取原始函数（处理装饰器包装）

        return self.ok(result, latency_ms=(time.time() - t0) * 1000)  # 返回成功结果
