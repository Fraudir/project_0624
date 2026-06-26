# 风险评估服务模块文档字符串：描述5维度评分系统
"""风险评估服务 — 5维度评分"""
# 从风险画像模型模块导入RiskLevel枚举类
from app.models.risk_profile import RiskLevel

# 定义5个评估维度的权重分配常量
# 5维度权重
WEIGHTS = {
    # 年龄与投资期限维度权重：20%
    "age_horizon": 0.20,      # 年龄与投资期限
    # 投资经验维度权重：20%
    "experience": 0.20,        # 投资经验
    # 风险承受能力维度权重：30%（最高权重，最核心维度）
    "risk_tolerance": 0.30,    # 风险承受能力
    # 收益预期维度权重：15%
    "return_expectation": 0.15, # 收益预期
    # 流动性需求维度权重：15%
    "liquidity_need": 0.15,    # 流动性需求
}

# 定义风险等级映射表，包含5个风险等级及其详细配置
# 风险等级映射
LEVEL_MAP = {
    # 保守型风险等级：以保本为首要目标
    "conservative": {
        # 中文标签名称
        "label": "保守型",
        # 分数区间：0-20分
        "range": (0, 20),
        # 风险等级描述说明
        "desc": "以保本为首要目标，接受极低波动，适合配置货币基金、存款类产品。",
        # 建议的资产配置比例：股票0%、债券20%、货币60%、其他20%
        "allocation": {"stock": 0, "bond": 20, "money": 60, "other": 20},
    },
    # 稳健型风险等级：稳健增值为主
    "moderate": {
        # 中文标签名称
        "label": "稳健型",
        # 分数区间：21-40分
        "range": (21, 40),
        # 风险等级描述说明
        "desc": "稳健增值为主，可接受轻微波动，适合配置债券基金+R2银行理财。",
        # 建议的资产配置比例：股票10%、债券50%、货币25%、其他15%
        "allocation": {"stock": 10, "bond": 50, "money": 25, "other": 15},
    },
    # 平衡型风险等级：兼顾收益与风险
    "balanced": {
        # 中文标签名称
        "label": "平衡型",
        # 分数区间：41-60分
        "range": (41, 60),
        # 风险等级描述说明
        "desc": "兼顾收益与风险，可接受中等波动，适合股债均衡配置。",
        # 建议的资产配置比例：股票40%、债券40%、货币10%、其他10%
        "allocation": {"stock": 40, "bond": 40, "money": 10, "other": 10},
    },
    # 进取型风险等级：追求较高收益
    "growth": {
        # 中文标签名称
        "label": "进取型",
        # 分数区间：61-80分
        "range": (61, 80),
        # 风险等级描述说明
        "desc": "追求较高收益，可接受较大波动，适合偏股型配置。",
        # 建议的资产配置比例：股票65%、债券20%、货币5%、其他10%
        "allocation": {"stock": 65, "bond": 20, "money": 5, "other": 10},
    },
    # 激进型风险等级：追求最高收益
    "aggressive": {
        # 中文标签名称
        "label": "激进型",
        # 分数区间：81-100分
        "range": (81, 100),
        # 风险等级描述说明
        "desc": "追求最高收益，接受大幅波动，适合高比例股票+QDII配置。",
        # 建议的资产配置比例：股票85%、债券5%、货币0%、其他10%
        "allocation": {"stock": 85, "bond": 5, "money": 0, "other": 10},
    },
}

# 定义5道标准风险测评题目列表
# 5个标准测评题
QUESTIONS = [
    # 第1题：评估投资期限维度
    {
        # 题目编号
        "id": 1,
        # 所属评估维度
        "dimension": "age_horizon",
        # 题目文本
        "text": "您的预期投资期限是？",
        # 选项列表
        "options": [
            # 选项A：1年以内，分值5分
            {"value": "A", "label": "1年以内", "score": 5},
            # 选项B：1-3年，分值10分
            {"value": "B", "label": "1-3年", "score": 10},
            # 选项C：3-5年，分值15分
            {"value": "C", "label": "3-5年", "score": 15},
            # 选项D：5年以上，分值20分
            {"value": "D", "label": "5年以上", "score": 20},
        ],
    },
    # 第2题：评估投资经验维度
    {
        # 题目编号
        "id": 2,
        # 所属评估维度
        "dimension": "experience",
        # 题目文本
        "text": "您的投资经验如何？",
        # 选项列表
        "options": [
            # 选项A：完全没有投资经验，分值0分
            {"value": "A", "label": "完全没有", "score": 0},
            # 选项B：买过货币基金/存款，分值5分
            {"value": "B", "label": "买过货币基金/存款", "score": 5},
            # 选项C：买过基金/理财，分值12分
            {"value": "C", "label": "买过基金/理财", "score": 12},
            # 选项D：买过股票/期货，分值20分
            {"value": "D", "label": "买过股票/期货", "score": 20},
        ],
    },
    # 第3题：评估风险承受能力维度（核心维度，分值最高）
    {
        # 题目编号
        "id": 3,
        # 所属评估维度
        "dimension": "risk_tolerance",
        # 题目文本
        "text": "您能接受的最大投资亏损是多少？",
        # 选项列表
        "options": [
            # 选项A：不能接受任何亏损，分值0分
            {"value": "A", "label": "不能接受任何亏损", "score": 0},
            # 选项B：亏损5%以内，分值8分
            {"value": "B", "label": "-5%以内", "score": 8},
            # 选项C：亏损10%~20%，分值18分
            {"value": "C", "label": "-10%~-20%", "score": 18},
            # 选项D：亏损20%以上也可以，分值30分
            {"value": "D", "label": "-20%以上也可以", "score": 30},
        ],
    },
    # 第4题：评估收益预期维度
    {
        # 题目编号
        "id": 4,
        # 所属评估维度
        "dimension": "return_expectation",
        # 题目文本
        "text": "您的年化收益预期是？",
        # 选项列表
        "options": [
            # 选项A：跑赢通胀即可（2-3%），分值3分
            {"value": "A", "label": "跑赢通胀就行(2-3%)", "score": 3},
            # 选项B：4-6%收益率，分值8分
            {"value": "B", "label": "4-6%", "score": 8},
            # 选项C：6-10%收益率，分值12分
            {"value": "C", "label": "6-10%", "score": 12},
            # 选项D：10%以上收益率，分值15分
            {"value": "D", "label": "10%以上", "score": 15},
        ],
    },
    # 第5题：评估流动性需求维度
    {
        # 题目编号
        "id": 5,
        # 所属评估维度
        "dimension": "liquidity_need",
        # 题目文本
        "text": "未来1年您需要动用这笔资金吗？",
        # 选项列表
        "options": [
            # 选项A：很可能需要用，分值0分
            {"value": "A", "label": "很可能需要用", "score": 0},
            # 选项B：可能用一小部分，分值5分
            {"value": "B", "label": "可能用一小部分", "score": 5},
            # 选项C：大概率不需要，分值10分
            {"value": "C", "label": "大概率不需要", "score": 10},
            # 选项D：完全不需要，分值15分
            {"value": "D", "label": "完全不需要", "score": 15},
        ],
    },
]


# 定义计算风险测评总分的函数
def calculate_score(answers: list[dict]) -> int:
    # 函数文档字符串：说明根据用户答案计算0-100分的总分
    """根据答案计算总分(0-100)"""
    # 初始化总分变量为0
    total = 0
    # 遍历用户的每个答案
    for ans in answers:
        # 获取题目ID（兼容question_id和questionId两种字段名）
        qid = ans.get("question_id", ans.get("questionId", 0))
        # 获取用户选择的选项（转为大写以统一匹配）
        choice = ans.get("answer", "").upper()
        # 在题目列表中查找匹配的题目（使用生成器表达式配合next）
        question = next((q for q in QUESTIONS if q["id"] == qid), None)
        # 如果找到了对应的题目
        if question:
            # 在题目选项中查找匹配的选项
            option = next((o for o in question["options"] if o["value"] == choice), None)
            # 如果找到了匹配的选项
            if option:
                # 将选项的分数累加到总分
                total += option["score"]
    # 返回总分（上限为100分）
    return min(total, 100)


# 定义根据分数获取风险等级信息的函数
def get_risk_level(score: int) -> dict:
    # 函数文档字符串：说明根据测评分数返回对应的风险等级详细信息
    """根据分数返回风险等级信息"""
    # 遍历LEVEL_MAP中的每个风险等级及其配置信息
    for level, info in LEVEL_MAP.items():
        # 解包分数区间的下限和上限
        low, high = info["range"]
        # 检查用户分数是否落在当前等级的区间内
        if low <= score <= high:
            # 返回匹配的风险等级完整信息字典
            return {
                # 风险等级枚举键名
                "risk_level": level,
                # 风险等级中文标签
                "risk_label": info["label"],
                # 用户测评得分
                "score": score,
                # 风险等级描述说明
                "description": info["desc"],
                # 建议的资产配置比例
                "suggested_allocation": info["allocation"],
            }
    # 兜底处理：如果分数不匹配任何区间（理论上不会发生），默认返回平衡型
    # fallback
    return {
        # 默认风险等级：平衡型
        "risk_level": "balanced",
        # 平衡型中文标签
        "risk_label": "平衡型",
        # 用户测评得分
        "score": score,
        # 平衡型等级描述
        "description": LEVEL_MAP["balanced"]["desc"],
        # 平衡型建议的资产配置比例
        "suggested_allocation": LEVEL_MAP["balanced"]["allocation"],
    }


# 定义获取测评题目列表的函数（返回不含分数的题目，供前端展示）
def get_questions() -> list[dict]:
    # 函数文档字符串：说明获取测评题目列表，返回不含分数的题目数据
    """获取测评题目（不含分数）"""
    # 初始化结果列表
    result = []
    # 遍历QUESTIONS中的每道题目
    for q in QUESTIONS:
        # 将题目信息（不含选项分数）追加到结果列表中
        result.append({
            # 题目编号
            "id": q["id"],
            # 所属评估维度
            "dimension": q["dimension"],
            # 题目文本
            "text": q["text"],
            # 选项列表（仅包含value和label，移除score字段）
            "options": [{"value": o["value"], "label": o["label"]} for o in q["options"]],
        })
    # 返回不含分数的题目列表
    return result
