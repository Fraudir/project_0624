"""多 Agent 架构"""  # 模块文档字符串：多 Agent 架构
from app.services.agents.base import BaseAgent, AgentResult  # 从 base 模块导入 Agent 基类和结果封装
from app.services.agents.risk_agent import RiskAgent  # 从 risk_agent 模块导入风险测评 Agent
from app.services.agents.retrieval_agent import RetrievalAgent  # 从 retrieval_agent 模块导入产品检索 Agent
from app.services.agents.portfolio_agent import PortfolioAgent  # 从 portfolio_agent 模块导入组合构建 Agent
from app.services.agents.diagnosis_agent import DiagnosisAgent  # 从 diagnosis_agent 模块导入持仓诊断 Agent
from app.services.agents.orchestrator import Orchestrator  # 从 orchestrator 模块导入总控编排器

__all__ = [  # 定义模块公开接口列表
    "BaseAgent", "AgentResult",  # 基类和结果类
    "RiskAgent", "RetrievalAgent", "PortfolioAgent", "DiagnosisAgent",  # 各专业 Agent
    "Orchestrator",  # 总控编排器
]
