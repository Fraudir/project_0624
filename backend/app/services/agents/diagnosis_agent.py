"""持仓诊断 Agent — 集中度/重叠/偏离检测"""  # 模块文档字符串：持仓诊断 Agent
import json  # 导入 JSON 处理库
import time  # 导入时间处理库
from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装
from app.logger import get_logger

logger = get_logger(__name__)

DIAGNOSIS_SYSTEM_PROMPT = """你是持仓诊断Agent，负责分析用户现有持仓的健康状况。  # 定义 DiagnosisAgent 系统提示词（多行字符串）

## 你的能力  # 能力说明
1. 检测持仓集中度风险（单一产品/类型占比过高）  # 集中度检测
2. 检测产品重叠（多只基金持仓股票雷同）  # 重叠检测
3. 检测风险偏离（当前持仓组合 vs 用户风险等级的偏差）  # 风险偏离检测
4. 给出具体的调整建议  # 调整建议

## 诊断规则  # 诊断规则说明
- 单一产品占比 > 30% → 集中度预警  # 单一产品集中度规则
- 同类型产品占比 > 50% → 类型集中预警  # 类型集中度规则
- 股票型占比超出风险等级约束 → 风险偏离预警  # 风险偏离规则
- 持有3只以上同类基金 → 重叠预警  # 重叠预警规则

## 输出格式（JSON）  # 输出格式说明
{  # JSON 输出模板
  "overall_score": 72,  # 综合得分
  "issues": [  # 问题列表
    {"type": "concentration", "severity": "high|medium|low", "detail": "...", "suggestion": "..."}  # 单个问题：类型、严重程度、详情、建议
  ],  # 问题列表结束
  "risk_alignment": {"current": "growth", "target": "balanced", "deviation": "偏高"},  # 风险匹配信息
  "suggested_adjustments": ["建议减持...", "建议增配..."],  # 调整建议列表
  "summary": "总体诊断结论"  # 总体诊断结论
}  # JSON 模板结束
"""  # 系统提示词结束


class DiagnosisAgent(BaseAgent):  # 定义 DiagnosisAgent 类，继承自 BaseAgent
    def __init__(self):  # 构造函数
        super().__init__(name="DiagnosisAgent", system_prompt=DIAGNOSIS_SYSTEM_PROMPT)  # 调用父类构造函数

    def run(self, holdings: list[dict], risk_level: str | None = None,  # 运行方法：接收持仓列表和可选风险等级
            allocation: dict | None = None, **kwargs) -> AgentResult:  # 可选配置比例，返回 AgentResult
        """执行持仓诊断"""  # 持仓诊断方法文档字符串
        t0 = time.time()  # 记录开始时间

        if not holdings:  # 如果持仓列表为空
            return self.ok({  # 返回空持仓结果
                "overall_score": 100, "issues": [],  # 满分，无问题
                "summary": "暂无持仓记录",  # 总结
                "suggested_adjustments": [],  # 空调整建议
            })

        # 规则引擎：快速诊断（不依赖 LLM，更快更稳定）
        total = sum(float(h.get("market_value", h.get("hold_amount", 0)) or 0) for h in holdings)  # 计算持仓总市值
        issues = []  # 初始化问题列表
        overall_score = 100  # 初始化综合得分（满分）

        for h in holdings:  # 遍历所有持仓
            val = float(h.get("market_value", h.get("hold_amount", 0)) or 0)  # 获取持仓市值
            pct = val / total * 100 if total > 0 else 0  # 计算市值占比百分比
            if pct > 30:  # 如果占比超过 30%（集中度阈值）
                issues.append({  # 添加集中度问题
                    "type": "concentration", "severity": "high",  # 问题类型和严重程度
                    "detail": f"{h.get('product_name','')} 占比 {pct:.0f}%，超过30%警戒线",  # 问题详情
                    "suggestion": f"建议减持{h.get('product_name','')}至30%以下，分散到其他产品",  # 调整建议
                })
                overall_score -= 20  # 扣减 20 分

        # 类型集中度
        type_dist = {}  # 初始化类型分布字典
        for h in holdings:  # 遍历所有持仓
            ptype = h.get("product_type", "fund")  # 获取产品类型
            val = float(h.get("market_value", h.get("hold_amount", 0)) or 0)  # 获取持仓市值
            type_dist[ptype] = type_dist.get(ptype, 0) + val  # 累加类型市值
        for ptype, val in type_dist.items():  # 遍历各类型市值
            pct = val / total * 100 if total > 0 else 0  # 计算类型占比
            if pct > 50:  # 如果类型占比超过 50%
                issues.append({  # 添加类型集中度问题
                    "type": "type_concentration", "severity": "medium",  # 问题类型和严重程度
                    "detail": f"{ptype}类产品占比 {pct:.0f}%，超过50%",  # 问题详情
                    "suggestion": f"建议增配其他类型产品，降低{ptype}集中度",  # 调整建议
                })
                overall_score -= 15  # 扣减 15 分

        # 风险偏离检测
        risk_alignment = {"current": "未知", "target": risk_level or "未测评", "deviation": "无"}  # 初始化风险匹配信息
        if risk_level and allocation:  # 如果有风险等级和配置
            stock_ratio = type_dist.get("fund", 0) / total * 100 if total > 0 else 0  # 计算股票类占比
            max_stock = allocation.get("stock", 40)  # 获取股票类配置上限
            if stock_ratio > max_stock + 20:  # 如果超过上限 20%
                risk_alignment = {"current": "偏高", "target": risk_level, "deviation": "偏高"}  # 设置风险偏离信息
                issues.append({  # 添加风险偏离问题
                    "type": "risk_deviation", "severity": "high",  # 问题类型和严重程度
                    "detail": f"当前股票类占比~{stock_ratio:.0f}%，远超风险等级{risk_level}的建议上限{max_stock}%",  # 问题详情
                    "suggestion": "建议降低股票类持仓比例",  # 调整建议
                })
                overall_score -= 25  # 扣减 25 分

        # LLM 补充诊断（可选，提供更细致的分析）
        if len(holdings) >= 3:  # 如果持仓数量 >= 3
            holdings_desc = "\n".join(  # 构建持仓描述文本
                f"- {h.get('product_name','')} 金额:{h.get('hold_amount','')} 类型:{h.get('product_type','')}"  # 产品名称、金额、类型
                for h in holdings  # 遍历所有持仓
            )
            prompt = f"""## 用户持仓  # 构建 LLM 提示词
{holdings_desc}  # 持仓描述

## 持仓总市值  # 总市值区块
{total:.0f}元  # 格式化总市值

## 规则引擎已检测到的问题  # 已检测问题区块
{json.dumps(issues, ensure_ascii=False)}  # JSON 序列化问题列表

请基于以上信息给出持仓诊断的 summary 和 suggested_adjustments（JSON格式）。  # LLM 指令
如果规则引擎已检测出足够问题，直接引用即可。"""  # 提示规则引擎可用的说明
            llm_output = self.call_llm(prompt, max_tokens=500, response_format="json_object")  # 调用 LLM 补充诊断
            try:  # 开始异常捕获
                llm_data = json.loads(llm_output)  # 解析 LLM 返回的 JSON
                if llm_data.get("summary"):  # 如果 LLM 提供了总结
                    issues = llm_data.get("issues", issues)  # 使用 LLM 的问题列表（回退到规则引擎结果）
            except json.JSONDecodeError:  # 捕获 JSON 解析错误
                pass  # 静默忽略，使用规则引擎结果

        logger.info("DiagnosisAgent.run completed", overall_score=max(overall_score, 0), issue_count=len(issues))
        return self.ok({  # 返回诊断结果
            "overall_score": max(overall_score, 0),  # 综合得分（不低于 0）
            "issues": issues,  # 问题列表
            "risk_alignment": risk_alignment,  # 风险匹配信息
            "suggested_adjustments": [i.get("suggestion", "") for i in issues],  # 从问题中提取调整建议
            "summary": f"持仓诊断得分 {max(overall_score,0)}/100，共发现 {len(issues)} 个问题",  # 诊断总结
        }, latency_ms=(time.time() - t0) * 1000)  # 传入延迟，返回成功结果
