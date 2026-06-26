"""Orchestrator Agent — 意图路由 + 并行调度 + 结果聚合 + 对话记忆 + 流式"""  # 模块文档字符串：Orchestrator Agent
import json  # 导入 JSON 处理库
import time  # 导入时间处理库
from collections.abc import Generator  # 从 collections.abc 导入 Generator 类型
from concurrent.futures import ThreadPoolExecutor, as_completed  # 导入线程池执行器和完成迭代器

from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装
from app.services.agents.risk_agent import RiskAgent  # 从 risk_agent 模块导入风险测评 Agent
from app.services.agents.retrieval_agent import RetrievalAgent  # 从 retrieval_agent 模块导入产品检索 Agent
from app.services.agents.portfolio_agent import PortfolioAgent  # 从 portfolio_agent 模块导入组合构建 Agent
from app.services.agents.diagnosis_agent import DiagnosisAgent  # 从 diagnosis_agent 模块导入持仓诊断 Agent
from app.services.risk_service import LEVEL_MAP  # 从风险服务模块导入风险等级映射表
from app.services.memory import memory  # 从记忆服务模块导入全局记忆实例
from app.logger import get_logger

logger = get_logger(__name__)

ORCHESTRATOR_SYSTEM_PROMPT = """你是智能投顾总控Agent（Orchestrator），负责协调多个专业Agent完成用户的理财需求。  # 定义 Orchestrator 系统提示词（多行字符串）

## 你管理的Agent团队  # 团队说明
1. RiskAgent — 风险评估：问卷评分、等级判定、基准配置  # 风险评估 Agent 职责
2. RetrievalAgent — 产品检索：语义搜索、多路召回、Re-Rank精排  # 产品检索 Agent 职责
3. PortfolioAgent — 组合构建：组合优化、比例分配、预期收益  # 组合构建 Agent 职责
4. DiagnosisAgent — 持仓诊断：集中度检测、风险偏离、调整建议  # 持仓诊断 Agent 职责

## 意图路由规则  # 路由规则说明
- "测评/风险/问卷" → RiskAgent  # 风险测评意图路由
- "推荐/买/投资/理财/基金" → RetrievalAgent + PortfolioAgent（并行）  # 产品推荐意图路由（并行执行）
- "诊断/持仓/检查" → DiagnosisAgent  # 持仓诊断意图路由
- "聊天/咨询" → RetrievalAgent + PortfolioAgent（完整流程）  # 聊天咨询意图路由

## 你的职责  # 职责说明
1. 解析用户意图  # 意图解析
2. 调度对应的Agent（可并行的并行执行）  # Agent 调度
3. 聚合Agent结果  # 结果聚合
4. 组装最终回复  # 回复组装

## 输出格式（JSON）  # 输出格式说明
{  # JSON 输出模板
  "intent": "recommend|diagnosis|risk_test|chat",  # 意图分类字段
  "agents_called": ["RiskAgent", "RetrievalAgent", "PortfolioAgent"],  # 被调用的 Agent 列表
  "final_reply": "给用户的最终回复",  # 最终回复文本
  "risk_warning": "风险提示文本"  # 风险提示文本
}  # JSON 模板结束
"""  # 系统提示词结束


class Orchestrator(BaseAgent):  # 定义 Orchestrator 类，继承自 BaseAgent
    """总控 Agent：协调所有子 Agent"""  # Orchestrator 类文档字符串

    def __init__(self):  # 构造函数
        super().__init__(name="Orchestrator", system_prompt=ORCHESTRATOR_SYSTEM_PROMPT)  # 调用父类构造函数，设置名称和提示词
        self.risk_agent = RiskAgent()  # 初始化风险测评 Agent 实例
        self.retrieval_agent = RetrievalAgent()  # 初始化产品检索 Agent 实例
        self.portfolio_agent = PortfolioAgent()  # 初始化组合构建 Agent 实例
        self.diagnosis_agent = DiagnosisAgent()  # 初始化持仓诊断 Agent 实例

    def _classify_intent(self, user_query: str) -> str:  # 意图分类方法：根据用户查询判断意图
        """意图分类"""  # 意图分类方法文档字符串
        keywords = {  # 定义意图关键词字典
            "risk_test": ["测评", "风险问卷", "风险评测", "评估"],  # 风险测评相关关键词
            "diagnosis": ["诊断", "持仓检查", "看看持仓", "分析持仓", "仓位"],  # 持仓诊断相关关键词
            "recommend": ["推荐", "买", "投资", "理财", "基金", "产品", "定投", "收益"],  # 产品推荐相关关键词
        }
        q = user_query.lower()  # 将用户查询转换为小写
        for intent, kws in keywords.items():  # 遍历意图和对应关键词
            if any(kw in q for kw in kws):  # 检查查询中是否包含任意一个关键词
                return intent  # 匹配成功，返回对应意图
        return "chat"  # 默认完整流程

    def run(self, user_query: str,  # 主入口方法：接收用户查询
            user_id: int | None = None,  # 可选用户 ID
            risk_level: str | None = None,  # 可选风险等级
            risk_allocation: dict | None = None,  # 可选风险配置比例
            investment_amount: float | None = None,  # 可选投资金额
            investment_horizon: str | None = None,  # 可选投资期限
            investment_goal: str | None = None,  # 可选投资目标
            holdings: list | None = None,  # 可选持仓列表
            answers: list | None = None,  # 可选问卷答案列表
            **kwargs) -> dict:  # 接收额外关键字参数，返回字典
        """  # 开始多行文档字符串
        Orchestrator 主入口  # 主入口方法说明

        返回: {  # 返回值结构说明
            "intent", "results": {agent_name: AgentResult, ...},  # 意图和结果字典
            "final_reply", "agents_called", "total_latency_ms"  # 最终回复、调用列表、总延迟
        }  # 返回值结构结束
        """  # 结束文档字符串
        t0 = time.time()  # 记录开始时间戳
        intent = self._classify_intent(user_query)  # 调用意图分类方法
        logger.info("Orchestrator.run started", user_id=user_id, intent=intent, user_query=user_query[:100])

        results: dict[str, AgentResult] = {}  # 初始化结果字典，键为 Agent 名称，值为 AgentResult
        final_reply = ""  # 初始化最终回复为空字符串

        # ─── 风险测评 ───
        if intent == "risk_test":  # 如果意图为风险测评
            logger.info("Routing to RiskAgent", intent=intent)
            results["RiskAgent"] = self.risk_agent.run(answers=answers)  # 调用 RiskAgent 运行风险测评
            data = results["RiskAgent"].data  # 获取 RiskAgent 返回的数据
            final_reply = (  # 组装风险测评最终回复
                f"## 风险测评结果\n\n"  # 标题：风险测评结果
                f"**风险等级**: {data.get('risk_label', '未知')} ({data.get('risk_level', '')})\n"  # 风险等级显示
                f"**测评得分**: {data.get('score', 0)} / 100\n"  # 测评得分显示
                f"**解读**: {data.get('description', data.get('explanation', ''))}\n\n"  # 风险解读
                f"### 建议资产配置\n"  # 子标题：建议资产配置
                f"- 股票类: {data.get('suggested_allocation', {}).get('stock', 0)}%\n"  # 股票配置比例
                f"- 债券类: {data.get('suggested_allocation', {}).get('bond', 0)}%\n"  # 债券配置比例
                f"- 货币类: {data.get('suggested_allocation', {}).get('money', 0)}%\n"  # 货币配置比例
                f"- 其他: {data.get('suggested_allocation', {}).get('other', 0)}%\n\n"  # 其他配置比例
                f"> 风险提示：投资有风险，入市需谨慎。以上为参考建议。"  # 风险提示语
            )
            logger.info("Orchestrator.run completed", total_latency_ms=(time.time() - t0) * 1000)
            return self._build_response(intent, results, final_reply, t0)  # 构建并返回响应

        # ─── 持仓诊断 ───
        if intent == "diagnosis":  # 如果意图为持仓诊断
            logger.info("Routing to DiagnosisAgent", intent=intent)
            alloc = risk_allocation or LEVEL_MAP.get(risk_level, LEVEL_MAP["balanced"]).get("allocation", {})  # 获取风险配置，默认平衡型
            results["DiagnosisAgent"] = self.diagnosis_agent.run(  # 调用 DiagnosisAgent 运行持仓诊断
                holdings=holdings or [], risk_level=risk_level, allocation=alloc,  # 传入持仓、风险等级、配置
            )
            data = results["DiagnosisAgent"].data  # 获取诊断结果数据
            issues_text = "\n".join(  # 组装问题描述文本，用换行符连接
                f"### {i.get('type','')} [{i.get('severity','')}]\n"  # 问题类型和严重程度
                f"{i.get('detail','')}\n→ {i.get('suggestion','')}"  # 问题详情和建议
                for i in data.get("issues", [])  # 遍历所有诊断问题
            ) or "未发现明显问题"  # 没有问题则显示默认文本
            final_reply = (  # 组装诊断最终回复
                f"## 持仓诊断报告\n\n"  # 标题：持仓诊断报告
                f"**综合得分**: {data.get('overall_score', 0)} / 100\n"  # 综合得分显示
                f"**风险匹配**: {data.get('risk_alignment', {}).get('deviation', '无')}\n\n"  # 风险匹配度
                f"### 发现的问题\n{issues_text}\n\n"  # 问题列表
                f"### 调整建议\n"  # 调整建议子标题
                + "\n".join(f"- {s}" for s in data.get("suggested_adjustments", []))  # 遍历调整建议列表
                + "\n\n> 投资有风险，入市需谨慎。以上诊断仅供参考。"  # 风险提示
            )
            logger.info("Orchestrator.run completed", total_latency_ms=(time.time() - t0) * 1000)
            return self._build_response(intent, results, final_reply, t0)  # 构建并返回响应

        # ─── 产品推荐 / 完整流程 ───
        logger.info("Routing to RiskAgent + RetrievalAgent + PortfolioAgent", intent=intent)
        # Step A: 并行执行 RiskAgent + RetrievalAgent（两者独立）
        with ThreadPoolExecutor(max_workers=2) as pool:  # 创建线程池，最多 2 个并发线程
            risk_future = pool.submit(  # 提交 RiskAgent 任务到线程池
                self.risk_agent.run,  # 指定运行方法
                answers=answers,  # 传入问卷答案
                user_profile={"risk_level": risk_level} if risk_level else None,  # 构建用户画像（可选）
            )
            retrieval_future = pool.submit(  # 提交 RetrievalAgent 任务到线程池
                self.retrieval_agent.run,  # 指定运行方法
                query=user_query,  # 传入用户查询
                risk_level=risk_level,  # 传入风险等级
                investment_amount=investment_amount,  # 传入投资金额
                investment_horizon=investment_horizon,  # 传入投资期限
                top_k=10,  # 设置返回 10 个结果
            )

            results["RiskAgent"] = risk_future.result()  # 获取 RiskAgent 执行结果
            results["RetrievalAgent"] = retrieval_future.result()  # 获取 RetrievalAgent 执行结果

        # Step B: PortfolioAgent（依赖检索结果）
        products = self._extract_products(results["RetrievalAgent"].data)  # 从检索结果提取统一产品列表
        alloc = (risk_allocation or  # 获取风险配置：优先使用传入值
                 results["RiskAgent"].data.get("suggested_allocation") or  # 其次使用 RiskAgent 建议
                 {"stock": 40, "bond": 40, "money": 10, "other": 10})  # 最后使用默认平衡配置
        rl = risk_level or results["RiskAgent"].data.get("risk_level", "balanced")  # 确定最终风险等级

        results["PortfolioAgent"] = self.portfolio_agent.run(  # 调用 PortfolioAgent 构建组合
            user_query=user_query,  # 传入用户查询
            risk_level=rl,  # 传入风险等级
            allocation=alloc,  # 传入资产配置
            products=products,  # 传入产品列表
            investment_amount=investment_amount,  # 传入投资金额
        )

        # Step C: 组装最终回复
        final_reply = self._synthesize_reply(results, user_query, rl, intent,  # 调用回复合成方法
                                              user_id=user_id)  # 传入用户 ID

        # 记录对话记忆
        if user_id:  # 如果有用户 ID
            memory.add(user_id, "user", user_query)  # 将用户消息存入记忆
            memory.add(user_id, "assistant", final_reply[:500])  # 截断存储

        logger.info("Orchestrator.run completed", total_latency_ms=(time.time() - t0) * 1000)
        return self._build_response(intent, results, final_reply, t0)  # 构建并返回响应

    def _extract_products(self, retrieval_data: dict) -> list[dict]:  # 产品提取方法：从检索结果提取统一产品列表
        """从检索结果提取统一产品列表"""  # 产品提取方法文档字符串
        products = []  # 初始化产品列表
        for f in retrieval_data.get("funds", []):  # 遍历基金检索结果
            d = f.get("_detail", {})  # 获取基金详细信息字典
            products.append({  # 将基金信息添加到产品列表
                "product_code": d.get("code", ""),  # 产品代码
                "product_name": d.get("name", ""),  # 产品名称
                "product_type": "fund",  # 产品类型标记为 fund
                "type": d.get("type", ""),  # 基金具体类型
                "risk_level": d.get("risk_level", ""),  # 风险等级
                "nav": d.get("nav"),  # 净值
                "annual_return_1y": d.get("annual_return_1y"),  # 近一年年化收益
                "min_subscription": d.get("min_subscription"),  # 最低认购金额
                "source": d.get("source", ""),  # 数据来源
                "updated_at": d.get("updated_at", ""),  # 更新时间
                "score": f.get("_rerank_score", f.get("_rrf_score", f.get("score", 0))),  # 相关性得分（优先级递减）
            })
        for p in retrieval_data.get("products", []):  # 遍历理财产品检索结果
            d = p.get("_detail", {})  # 获取理财产品详细信息
            products.append({  # 将理财产品信息添加到产品列表
                "product_code": d.get("code", ""),  # 产品代码
                "product_name": d.get("name", ""),  # 产品名称
                "product_type": "wealth_product",  # 产品类型标记为 wealth_product
                "type": d.get("type", ""),  # 理财产品具体类型
                "risk_level": d.get("risk_level", ""),  # 风险等级
                "term_days": d.get("term_days"),  # 期限天数
                "expected_return_low": d.get("expected_return_low"),  # 预期收益下限
                "expected_return_high": d.get("expected_return_high"),  # 预期收益上限
                "min_amount": d.get("min_amount"),  # 最低购买金额
                "source": d.get("source", ""),  # 数据来源
                "updated_at": d.get("updated_at", ""),  # 更新时间
                "score": p.get("_rerank_score", p.get("_rrf_score", p.get("score", 0))),  # 相关性得分
            })
        # 先分配建议比例
        n = min(len(products), 5)  # 最多取前 5 个产品
        for i, pr in enumerate(products[:n]):  # 遍历前 n 个产品
            pr["allocation_ratio"] = 100 // n if i < n - 1 else 100 - (100 // n) * (n - 1)  # 均分配置比例，最后一个补齐到 100
            pr["allocation_amount"] = 0  # 初始化配置金额为 0
        return products[:n]  # 返回前 n 个产品

    def _synthesize_reply(self, results: dict, query: str, risk_level: str,  # 回复合成方法：聚合所有 Agent 结果
                          intent: str, user_id: int | None = None) -> str:  # 意图和用户 ID 参数，返回最终回复字符串
        """聚合所有 Agent 结果，生成最终回复"""  # 回复合成方法文档字符串
        risk_data = results.get("RiskAgent", AgentResult("", False)).data  # 获取风险测评数据（带默认值）
        retrieval_data = results.get("RetrievalAgent", AgentResult("", False)).data  # 获取检索数据
        portfolio_data = results.get("PortfolioAgent", AgentResult("", False)).data  # 获取组合数据

        # 用 LLM 做最终润色
        ctx = {  # 构建 LLM 上下文字典
            "risk": {  # 风险信息
                "level": risk_data.get("risk_label", risk_level),  # 风险等级标签
                "allocation": risk_data.get("suggested_allocation", {}),  # 建议配置比例
            },
            "products": [  # 产品列表
                {  # 单个产品信息
                    "code": p.get("product_code"), "name": p.get("product_name"),  # 产品代码和名称
                    "ratio": p.get("allocation_ratio"),  # 配置比例
                }
                for p in portfolio_data.get("holdings", [])[:5]  # 遍历前 5 个持仓
            ],
            "search_method": retrieval_data.get("search_method", ""),  # 检索方法
            "refused": retrieval_data.get("refused", False),  # 是否被拒绝
        }

        # 注入对话历史
        history_context = memory.get_context(user_id) if user_id else ""  # 获取对话历史上下文

        prompt = f"""## 对话历史  # 构建 LLM 提示词
{history_context if history_context else '（新会话）'}  # 显示对话历史或新会话标记

## 用户当前需求  # 用户需求区块
{query}  # 用户查询

## 调用Agent结果  # Agent 调用结果区块
- RiskAgent: {json.dumps(ctx['risk'], ensure_ascii=False)}  # 风险 Agent 结果
- RetrievalAgent: 方法={ctx['search_method']}, 拒绝={ctx['refused']}  # 检索 Agent 结果
- PortfolioAgent: {json.dumps(ctx['products'], ensure_ascii=False)}  # 组合 Agent 结果

## 要求  # 要求说明
请用自然的中文将上述结果整理成用户友好的回复。  # 自然语言整理要求
如果对话历史中有相关内容，请自然引用（如"根据您之前的偏好..."）。  # 历史引用要求
以"**投资建议报告**"开头，包含产品推荐表格和风险提示。"""  # 格式要求

        # 获取原始历史用于 LLM messages
        raw_history = memory.get_raw(user_id) if user_id else None  # 获取原始对话历史
        synthesized = self.call_llm(prompt, max_tokens=800, history=raw_history)  # 调用 LLM 生成回复
        if synthesized and "LLM_ERROR" not in synthesized:  # 检查 LLM 返回是否有效
            return synthesized  # 返回 LLM 合成的回复

        logger.error("LLM synthesis failed, using manual fallback", llm_output=(synthesized or "empty")[:200])
        # 回退：手工组装
        holdings_text = "\n".join(  # 手工构建持仓表格文本
            f"| {p.get('code','')} | {p.get('name','')} | {p.get('ratio',0)}% |"  # 表格行：代码、名称、比例
            for p in portfolio_data.get("holdings", [])[:5]  # 遍历前 5 个持仓
        )
        return (  # 返回手工组装的回复
            f"## 投资建议报告\n\n"  # 标题：投资建议报告
            f"**风险等级**: {risk_data.get('risk_label', risk_level)}\n\n"  # 风险等级
            f"### 推荐组合\n\n"  # 子标题：推荐组合
            f"| 代码 | 名称 | 比例 |\n|------|------|------|\n{holdings_text}\n\n"  # 组合表格
            f"**检索方法**: {ctx['search_method']}\n\n"  # 检索方法说明
            f"> 投资有风险，入市需谨慎。预期收益基于历史数据，不代表未来表现。"  # 风险提示
        )

    def _build_response(self, intent: str, results: dict, final_reply: str,  # 响应构建方法：构建统一响应
                        start_time: float) -> dict:  # 起始时间参数，返回字典
        """构建统一响应"""  # 响应构建方法文档字符串
        agents_called = [r.agent_name for r in results.values() if r.success]  # 收集所有成功执行的 Agent 名称
        return {  # 返回统一响应字典
            "intent": intent,  # 意图分类
            "results": {name: r.data for name, r in results.items()},  # 各 Agent 的结果数据
            "agents_called": agents_called,  # 被调用的 Agent 列表
            "final_reply": final_reply,  # 最终回复文本
            "total_latency_ms": (time.time() - start_time) * 1000,  # 计算总延迟（毫秒）
        }

    def run_stream(self, user_query: str, user_id: int | None = None,  # 流式运行方法：先分析后流式输出
                   risk_level: str | None = None, **kwargs) -> Generator[str, None, None]:  # 风险等级和额外参数，返回字符串生成器
        """  # 开始多行文档字符串
        流式运行：先执行 Agent 分析，然后流式输出 LLM 最终回复  # 流式运行方法说明

        用法（FastAPI）:  # 用法说明
            return StreamingResponse(  # FastAPI 流式响应示例
                orchestrator.run_stream(query, user_id=1, risk_level="balanced"),  # 调用流式方法
                media_type="text/event-stream"  # 设置媒体类型
            )  # 示例结束
        """  # 结束文档字符串
        t0 = time.time()  # 记录开始时间
        intent = self._classify_intent(user_query)  # 分类用户意图
        logger.info("Orchestrator.run_stream started", user_id=user_id, intent=intent, user_query=user_query[:100])

        # ── 非推荐类意图：不走流式，直接用 run() 结果 ──
        if intent == "risk_test":  # 如果意图为风险测评
            result = self.run(user_query=user_query, answers=kwargs.get("answers"),  # 调用同步 run 方法
                              user_id=user_id, risk_level=risk_level)  # 传入用户 ID 和风险等级
            yield f"data: {json.dumps({'type': 'done', 'reply': result['final_reply'], 'agents': result['agents_called'], 'latency_ms': result['total_latency_ms']}, ensure_ascii=False)}\n\n"  # 发送 SSE 完成事件
            return  # 提前返回

        if intent == "diagnosis":  # 如果意图为持仓诊断
            holdings = kwargs.get("holdings", [])  # 获取持仓列表
            alloc = LEVEL_MAP.get(risk_level, LEVEL_MAP["balanced"]).get("allocation", {})  # 获取风险等级对应的配置
            result = self.run(user_query=user_query, risk_level=risk_level,  # 调用同步 run 方法
                              holdings=holdings, risk_allocation=alloc, user_id=user_id)  # 传入持仓和配置
            yield f"data: {json.dumps({'type': 'done', 'reply': result['final_reply'], 'agents': result['agents_called'], 'latency_ms': result['total_latency_ms']}, ensure_ascii=False)}\n\n"  # 发送 SSE 完成事件
            return  # 提前返回

        # ── 推荐/聊天流程 ──
        # Step A: 并行执行 RiskAgent + RetrievalAgent
        with ThreadPoolExecutor(max_workers=2) as pool:  # 创建线程池，最多 2 个并发线程
            risk_future = pool.submit(self.risk_agent.run, answers=kwargs.get("answers"))  # 提交 RiskAgent 任务
            retrieval_future = pool.submit(  # 提交 RetrievalAgent 任务
                self.retrieval_agent.run, query=user_query,  # 指定方法和查询
                risk_level=risk_level,  # 传入风险等级
                investment_amount=kwargs.get("investment_amount"),  # 传入投资金额
                investment_horizon=kwargs.get("investment_horizon"),  # 传入投资期限
                top_k=10,  # 返回 10 个结果
            )
            risk_result = risk_future.result()  # 获取风险测评结果
            retrieval_result = retrieval_future.result()  # 获取检索结果

        # Step B: PortfolioAgent
        products = self._extract_products(retrieval_result.data)  # 提取产品列表
        alloc = (risk_result.data.get("suggested_allocation") or  # 获取建议配置（优先 RiskAgent）
                 {"stock": 40, "bond": 40, "money": 10, "other": 10})  # 默认平衡配置
        portfolio_result = self.portfolio_agent.run(  # 调用 PortfolioAgent 构建组合
            user_query=user_query, risk_level=risk_level or risk_result.data.get("risk_level", "balanced"),  # 传入查询和风险等级
            allocation=alloc, products=products,  # 传入配置和产品
            investment_amount=kwargs.get("investment_amount"),  # 传入投资金额
        )

        # 发送 Agent 调用元信息
        yield f"data: {json.dumps({'type': 'meta', 'agents': ['RiskAgent', 'RetrievalAgent', 'PortfolioAgent'], 'risk_level': risk_level, 'search_method': retrieval_result.data.get('search_method', '')}, ensure_ascii=False)}\n\n"  # 发送 SSE 元信息事件

        # Step C: 流式生成最终回复
        ctx = {  # 构建流式 LLM 上下文
            "risk": {"level": risk_result.data.get("risk_label", risk_level), "allocation": alloc},  # 风险信息
            "products": [{"code": p.get("product_code"), "name": p.get("product_name"), "ratio": p.get("allocation_ratio")}  # 产品列表
                         for p in portfolio_result.data.get("holdings", [])[:5]],  # 遍历前 5 个持仓
            "search_method": retrieval_result.data.get("search_method", ""),  # 检索方法
            "refused": retrieval_result.data.get("refused", False),  # 是否被拒绝
        }

        history_context = memory.get_context(user_id) if user_id else ""  # 获取对话历史上下文
        raw_history = memory.get_raw(user_id) if user_id else None  # 获取原始对话历史

        stream_prompt = f"""## 对话历史  # 构建流式提示词
{history_context if history_context else '（新会话）'}  # 对话历史或新会话标记

## 用户当前需求  # 用户需求区块
{user_query}  # 用户查询

## 调用Agent结果  # Agent 结果区块
- RiskAgent: {json.dumps(ctx['risk'], ensure_ascii=False)}  # 风险 Agent 结果
- RetrievalAgent: 方法={ctx['search_method']}, 拒绝={ctx['refused']}  # 检索 Agent 结果
- PortfolioAgent: {json.dumps(ctx['products'], ensure_ascii=False)}  # 组合 Agent 结果

## 要求  # 要求说明
请用自然的中文将上述结果整理成用户友好的回复。  # 自然语言整理要求
以"**投资建议报告**"开头，包含产品推荐表格和风险提示。"""  # 格式要求

        full_reply = ""  # 初始化完整回复字符串
        for chunk in self.call_llm_stream(stream_prompt, max_tokens=800, history=raw_history):  # 流式调用 LLM
            full_reply += chunk  # 累积完整回复
            yield f"data: {json.dumps({'type': 'chunk', 'content': chunk}, ensure_ascii=False)}\n\n"  # 发送 SSE 流式块

        # 记录记忆
        if user_id:  # 如果有用户 ID
            memory.add(user_id, "user", user_query)  # 保存用户消息
            memory.add(user_id, "assistant", full_reply[:500])  # 截断保存助手回复

        # 发送完成信号
        logger.info("Orchestrator.run_stream completed", total_latency_ms=(time.time() - t0) * 1000)
        yield f"data: {json.dumps({'type': 'done', 'total_latency_ms': (time.time() - t0) * 1000}, ensure_ascii=False)}\n\n"  # 发送 SSE 完成事件
