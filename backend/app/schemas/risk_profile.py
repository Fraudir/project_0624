"""模式定义模块 - 风险测评 Pydantic 模型，包括风险问卷答案、评估结果和用户风险画像"""
from datetime import datetime  # 导入 datetime 类型，用于表示风险测评的时间戳

from pydantic import BaseModel, Field  # 从 Pydantic 导入 BaseModel（模型基类）和 Field（字段验证与约束）


class RiskAnswer(BaseModel):
    """单道风险测评题的答案模型，表示一道题目的回答"""
    question_id: int  # 题目编号（唯一标识某道风险测评题）
    answer: str  # 用户对该题目的答案内容（如选项 "A" 或具体答案文本）


class RiskAssessmentRequest(BaseModel):
    """风险测评提交请求模型，包含用户对全套风险问卷的全部答案"""
    answers: list[RiskAnswer] = Field(..., min_length=1)  # 答案列表，至少包含一道题目的回答，不可为空


class RiskAssessmentResponse(BaseModel):
    """风险测评结果响应模型，返回评分和对应的风险等级建议"""
    risk_level: str  # 评估得出的风险等级代码（如 "R3"、"medium" 等）
    risk_label: str  # 风险等级的中文标签（如 "稳健型"、"进取型"）
    score: int  # 风险测评总分（根据各题目选项的加权分值累加得出）
    description: str  # 风险等级对应的详细说明文本，解释该等级的含义和适用投资者类型
    suggested_allocation: dict  # 建议的资产配置比例，字典格式，例如 {"stock": 40, "bond": 40, "money": 10, "other": 10}


class RiskProfileResponse(BaseModel):
    """用户风险画像响应模型，保存用户最近一次风险测评的完整记录"""
    id: int  # 风险测评记录在数据库中的唯一标识 ID（主键）
    user_id: int  # 关联的用户 ID，标识该测评记录的所属用户
    risk_level: str  # 当前生效的风险等级代码
    score: int  # 最近一次测评的得分
    investment_horizon: str | None = None  # 用户的投资期限偏好（如 "1-3年"、"3-5年"），可选字段
    investment_goal: str | None = None  # 用户的投资目标描述（如 "资产增值"、"养老储蓄"），可选字段
    answers: dict | None = None  # 用户最近一次测评的全部答案快照，字典格式存储，可选字段
    tested_at: datetime | None = None  # 最近一次测评的完成时间，可选字段

    class Config:
        """Pydantic 模型配置类"""
        from_attributes = True  # 启用 ORM 模式，允许直接从 SQLAlchemy 模型实例构建 Pydantic 模型
