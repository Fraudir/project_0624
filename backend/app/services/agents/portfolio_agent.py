"""组合顾问 Agent — 组合构建 + 比例优化 + 建议生成"""  # 模块文档字符串：组合顾问 Agent
import json  # 导入 JSON 处理库
import time  # 导入时间处理库
from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装

PORTFOLIO_SYSTEM_PROMPT = """你是投资组合顾问Agent，负责为用户构建个性化的投资组合方案。  # 定义 PortfolioAgent 系统提示词（多行字符串）

## 你的能力  # 能力说明
1. 根据风险等级确定股/债/货基准比例  # 风险等级到基准比例的映射
2. 从候选产品中选择最优组合（考虑风险分散、收益互补）  # 最优组合选择
3. 计算每只产品的配置比例（不得超过基准比例约束）  # 配置比例计算
4. 预测组合的预期收益区间  # 预期收益预测
5. 给出每只产品的推荐理由  # 推荐理由

## 约束规则  # 约束规则说明
- 保守型: 股票类0% 债券类≤20% 货币类≥60%  # 保守型约束
- 稳健型: 股票类≤10% 债券类≤50% 货币类≥25%  # 稳健型约束
- 平衡型: 股票类≤40% 债券类≤40% 货币类≥10%  # 平衡型约束
- 进取型: 股票类≤65% 债券类≤20% 货币类≥5%  # 进取型约束
- 激进型: 股票类≤85% 债券类≤5% 货币类0%  # 激进型约束

## 输出格式（JSON）  # 输出格式说明
{  # JSON 输出模板
  "portfolio_name": "组合名称",  # 组合名称
  "total_allocation": 100000,  # 总配置金额
  "holdings": [  # 持仓列表
    {  # 单个持仓
      "product_code": "000001",  # 产品代码
      "product_name": "名称",  # 产品名称
      "product_type": "fund|wealth_product",  # 产品类型
      "allocation_ratio": 30,  # 配置比例（百分比）
      "allocation_amount": 30000,  # 配置金额
      "reason": "推荐理由（结合用户需求）",  # 推荐理由
      "risk_note": "风险提示"  # 风险提示
    }  # 单个持仓结束
  ],  # 持仓列表结束
  "expected_return": {"low": 3.5, "high": 8.2},  # 预期收益区间
  "risk_metrics": {"volatility": "中等", "max_drawdown_estimate": "-15%"},  # 风险指标
  "summary": "组合总结",  # 组合总结
  "risk_warning": "投资有风险，入市需谨慎。预期收益基于历史数据，不代表未来表现。"  # 风险警告
}  # JSON 模板结束
"""  # 系统提示词结束


class PortfolioAgent(BaseAgent):  # 定义 PortfolioAgent 类，继承自 BaseAgent
    def __init__(self):  # 构造函数
        super().__init__(name="PortfolioAgent", system_prompt=PORTFOLIO_SYSTEM_PROMPT)  # 调用父类构造函数

    def run(self, user_query: str, risk_level: str, allocation: dict,  # 运行方法：接收查询、风险等级、配置比例
            products: list[dict], investment_amount: float | None = None,  # 产品列表和可选投资金额
            **kwargs) -> AgentResult:  # 额外参数，返回 AgentResult
        """执行组合构建"""  # 组合构建方法文档字符串
        t0 = time.time()  # 记录开始时间

        if not products:  # 如果产品列表为空
            return self.ok({  # 返回空推荐结果
                "portfolio_name": "暂无推荐",  # 组合名称
                "holdings": [],  # 空持仓列表
                "summary": "未找到匹配的产品，建议扩大搜索条件或咨询理财经理。",  # 总结说明
                "risk_warning": "投资有风险，入市需谨慎。",  # 风险警告
            })

        # 构建产品描述
        product_desc = "\n".join(  # 用换行符拼接产品描述
            f"[{p.get('product_code','')}] {p.get('product_name','')} "  # 产品代码和名称
            f"类型:{p.get('type','')} 风险:{p.get('risk_level','')} "  # 产品类型和风险等级
            f"配置:{p.get('allocation_ratio','')}%"  # 预分配比例
            for p in products[:5]  # 遍历前 5 个产品
        )

        prompt = f"""## 用户需求  # 构建 LLM 提示词
{user_query}  # 用户查询

## 风险等级  # 风险等级区块
{risk_level}  # 风险等级

## 基准配置约束  # 配置约束区块
股票类≤{allocation.get('stock',40)}% / 债券类≤{allocation.get('bond',40)}% / 货币类≥{allocation.get('money',10)}%  # 各类资产比例约束

## 候选产品（已按相关性排序）  # 候选产品区块
{product_desc}  # 产品描述

## 投资金额  # 投资金额区块
{investment_amount or '未指定'}  # 投资金额或未指定

请根据以上信息构建投资组合方案（JSON格式）。"""  # 指令

        llm_output = self.call_llm(prompt, temperature=0.3, max_tokens=1200,  # 调用 LLM 生成组合方案
                                   response_format="json_object")  # 要求 JSON 格式输出

        try:  # 开始异常捕获
            data = json.loads(llm_output)  # 解析 LLM 返回的 JSON
        except json.JSONDecodeError:  # 捕获 JSON 解析错误
            # 规则兜底：均分配置
            n = min(len(products), 5)  # 最多取 5 个产品
            holdings = []  # 初始化持仓列表
            for i, p in enumerate(products[:n]):  # 遍历前 n 个产品
                ratio = 100 // n if i < n - 1 else 100 - (100 // n) * (n - 1)  # 均分配置比例，最后一个补齐
                holdings.append({  # 添加持仓到列表
                    "product_code": p.get("product_code", ""),  # 产品代码
                    "product_name": p.get("product_name", ""),  # 产品名称
                    "product_type": p.get("type", "fund"),  # 产品类型
                    "allocation_ratio": ratio,  # 配置比例
                    "allocation_amount": (investment_amount or 100000) * ratio // 100,  # 计算配置金额
                    "reason": "基于检索相关性推荐",  # 推荐理由
                    "risk_note": "投资有风险",  # 风险提示
                })
            data = {  # 构建兜底数据字典
                "portfolio_name": "智能推荐组合",  # 组合名称
                "holdings": holdings,  # 持仓列表
                "expected_return": {"low": 3.0, "high": 7.0},  # 预期收益区间
                "summary": "基于AI检索结果自动构建的组合方案",  # 总结
                "risk_warning": "投资有风险，入市需谨慎。预期收益基于历史数据，不代表未来表现。",  # 风险警告
            }

        # 注入金额
        if investment_amount:  # 如果指定了投资金额
            for h in data.get("holdings", []):  # 遍历所有持仓
                h["allocation_amount"] = int(investment_amount * h.get("allocation_ratio", 0) / 100)  # 重新计算配置金额

        return self.ok(data, latency_ms=(time.time() - t0) * 1000)  # 返回成功结果
