"""风险测评服务 — 纯函数测试（零外部依赖）"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.risk_service import calculate_score, get_risk_level, get_questions


class TestCalculateScore:
    """5 维度评分计算"""

    def test_max_score_all_D(self):
        """全部选 D（最高分选项）→ 应得满分 100"""
        answers = [
            {"question_id": 1, "answer": "D"},
            {"question_id": 2, "answer": "D"},
            {"question_id": 3, "answer": "D"},
            {"question_id": 4, "answer": "D"},
            {"question_id": 5, "answer": "D"},
        ]
        score = calculate_score(answers)
        # D选项: 20+20+30+15+15 = 100
        assert score == 100, f"Expected 100, got {score}"

    def test_min_score_all_A(self):
        """全部选 A（最低分选项）→ 应得最低分"""
        answers = [
            {"question_id": 1, "answer": "A"},
            {"question_id": 2, "answer": "A"},
            {"question_id": 3, "answer": "A"},
            {"question_id": 4, "answer": "A"},
            {"question_id": 5, "answer": "A"},
        ]
        score = calculate_score(answers)
        # A选项: 5+0+0+3+0 = 8
        assert score == 8, f"Expected 8, got {score}"

    def test_mixed_answers(self):
        """混合答案 → 中等分数"""
        answers = [
            {"question_id": 1, "answer": "C"},  # 15
            {"question_id": 2, "answer": "C"},  # 12
            {"question_id": 3, "answer": "C"},  # 18
            {"question_id": 4, "answer": "B"},  # 8
            {"question_id": 5, "answer": "C"},  # 10
        ]
        score = calculate_score(answers)
        # 15+12+18+8+10 = 63
        assert score == 63, f"Expected 63, got {score}"

    def test_score_capped_at_100(self):
        """分数不应超过 100"""
        huge = [{"question_id": 1, "answer": "D"}] * 10
        score = calculate_score(huge)
        assert score <= 100

    def test_empty_answers(self):
        """空答案列表 → 0 分"""
        assert calculate_score([]) == 0

    def test_unknown_question(self):
        """不存在的题号 → 不影响总分"""
        answers = [{"question_id": 999, "answer": "D"}]
        assert calculate_score(answers) == 0


class TestGetRiskLevel:
    """风险等级判定"""

    def test_conservative(self):
        result = get_risk_level(10)
        assert result["risk_level"] == "conservative"
        assert result["risk_label"] == "保守型"

    def test_balanced(self):
        result = get_risk_level(50)
        assert result["risk_level"] == "balanced"
        assert result["risk_label"] == "平衡型"

    def test_aggressive(self):
        result = get_risk_level(90)
        assert result["risk_level"] == "aggressive"
        assert result["risk_label"] == "激进型"

    def test_allocation_keys(self):
        """每个等级都返回完整的建议配置"""
        for score in [10, 30, 50, 70, 90]:
            result = get_risk_level(score)
            alloc = result["suggested_allocation"]
            for key in ["stock", "bond", "money", "other"]:
                assert key in alloc, f"Missing {key} in allocation"
            assert sum(alloc.values()) == 100

    def test_boundary_score_0(self):
        """边界值 0 → conservative"""
        assert get_risk_level(0)["risk_level"] == "conservative"

    def test_boundary_score_100(self):
        """边界值 100 → aggressive"""
        assert get_risk_level(100)["risk_level"] == "aggressive"


class TestGetQuestions:
    """测评题目"""

    def test_has_5_questions(self):
        questions = get_questions()
        assert len(questions) == 5

    def test_each_has_4_options(self):
        for q in get_questions():
            assert len(q["options"]) == 4

    def test_each_has_dimension(self):
        for q in get_questions():
            assert q["dimension"] in ["age_horizon", "experience", "risk_tolerance",
                                       "return_expectation", "liquidity_need"]
