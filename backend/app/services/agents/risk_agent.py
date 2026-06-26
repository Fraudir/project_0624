"""风险测评 Agent — 评分/等级判定/基准配置"""  # 模块文档字符串：风险测评 Agent
import time  # 导入时间处理库
from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装

RISK_SYSTEM_PROMPT = """你是风险评估Agent，负责评估投资者的风险偏好。  # 定义 RiskAgent 系统提示词（多行字符串）

## 你的能力  # 能力说明
1. 根据5维度问卷计算风险评分（0-100）  # 五维度问卷评分
2. 判定风险等级：conservative/moderate/balanced/growth/aggressive  # 五等级判定
3. 给出建议的资产配置比例  # 资产配置建议
4. 用通俗语言解释风险等级含义  # 风险等级解释

## 输出格式（JSON）  # 输出格式说明
{  # JSON 输出模板
  "risk_level": "balanced",  # 风险等级字段（英文键）
  "risk_label": "平衡型",  # 风险等级标签（中文）
  "score": 55,  # 评分字段
  "explanation": "您的风险承受能力中等...",  # 风险解读
  "suggested_allocation": {"stock": 40, "bond": 40, "money": 10, "other": 10}  # 建议配置比例
}  # JSON 模板结束

## 风险等级对照  # 风险等级对照表
- conservative(保守型 0-20): 保本为主, 股票0% 债券20% 货币60% 其他20%  # 保守型配置
- moderate(稳健型 21-40): 稳健增值, 股票10% 债券50% 货币25% 其他15%  # 稳健型配置
- balanced(平衡型 41-60): 均衡配置, 股票40% 债券40% 货币10% 其他10%  # 平衡型配置
- growth(进取型 61-80): 追求收益, 股票65% 债券20% 货币5% 其他10%  # 进取型配置
- aggressive(激进型 81-100): 高风险高收益, 股票85% 债券5% 货币0% 其他10%  # 激进型配置
"""  # 系统提示词结束


class RiskAgent(BaseAgent):  # 定义 RiskAgent 类，继承自 BaseAgent
    def __init__(self):  # 构造函数
        super().__init__(name="RiskAgent", system_prompt=RISK_SYSTEM_PROMPT)  # 调用父类构造函数，设置名称和提示词

    def run(self, answers: list | None = None, user_profile: dict | None = None,  # 运行方法：接收可选问卷答案和用户画像
            **kwargs) -> AgentResult:  # 接收额外关键字参数，返回 AgentResult
        """执行风险评估"""  # 风险评估方法文档字符串
        t0 = time.time()  # 记录开始时间

        # 如果有问卷答案，用内置引擎计算（更快更准确）
        if answers:  # 如果提供了问卷答案
            from app.services.risk_service import calculate_score, get_risk_level  # 从风险服务导入评分和等级函数
            score = calculate_score(answers)  # 调用内置引擎计算评分
            result = get_risk_level(score)  # 根据评分获取风险等级
            return self.ok(result, latency_ms=(time.time() - t0) * 1000)  # 返回成功结果

        # 否则用 LLM 根据用户画像推断
        if user_profile:  # 如果提供了用户画像
            prompt = f"根据以下用户信息推断风险偏好:\n{user_profile}"  # 构建提示词
            llm_output = self.call_llm(prompt, response_format="json_object")  # 调用 LLM 推断（要求 JSON 输出）
            import json  # 导入 JSON 库（延迟导入）
            try:  # 开始异常捕获
                data = json.loads(llm_output)  # 解析 LLM 返回的 JSON
                return self.ok(data, latency_ms=(time.time() - t0) * 1000)  # 返回成功结果
            except json.JSONDecodeError:  # 捕获 JSON 解析错误
                # 回退
                return self.ok({  # 返回默认平衡型结果
                    "risk_level": "balanced", "risk_label": "平衡型",  # 默认风险等级和标签
                    "score": 50, "explanation": "默认平衡型",  # 默认评分和说明
                    "suggested_allocation": {"stock": 40, "bond": 40, "money": 10, "other": 10},  # 默认平衡配置
                })

        return self.ok({  # 无任何输入时返回默认结果
            "risk_level": "balanced", "risk_label": "平衡型", "score": 50,  # 默认风险等级、标签、评分
            "explanation": "未测评，使用默认平衡型",  # 说明未测评
            "suggested_allocation": {"stock": 40, "bond": 40, "money": 10, "other": 10},  # 默认平衡配置比例
        })
