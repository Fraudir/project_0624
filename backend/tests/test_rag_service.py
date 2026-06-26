"""RAG 服务 — 纯函数测试（不依赖 LLM API / DB）"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.rag_service import (
    extract_metadata_filters,
    should_refuse,
    _bm25_score,
    _deduplicate_items,
)


class TestExtractMetadataFilters:
    """元数据提取"""

    def test_risk_low(self):
        f = extract_metadata_filters("低风险保本理财")
        assert "risk_levels" in f
        assert "low" in f["risk_levels"]

    def test_risk_high(self):
        f = extract_metadata_filters("高风险高收益")
        assert "high" in f["risk_levels"]

    def test_type_bond(self):
        f = extract_metadata_filters("债券基金推荐")
        assert "types" in f
        assert "bond" in f["types"]

    def test_type_multiple(self):
        f = extract_metadata_filters("债券和股票哪个好")
        assert "types" in f
        assert "bond" in f["types"]
        assert "stock" in f["types"]

    def test_amount_wan(self):
        f = extract_metadata_filters("我有10万闲钱")
        assert f["amount_hint"] == 100000

    def test_amount_multiple(self):
        """只取第一个金额"""
        f = extract_metadata_filters("10万和20万")
        assert f["amount_hint"] == 100000

    def test_term_year(self):
        f = extract_metadata_filters("投资3年")
        assert f["max_term_days"] == 3 * 365

    def test_term_month(self):
        f = extract_metadata_filters("6个月期限")
        assert f["max_term_days"] == 6 * 30

    def test_no_match(self):
        f = extract_metadata_filters("今天天气不错")
        assert f == {}


class TestShouldRefuse:
    """拒答检测"""

    def test_empty_scores(self):
        assert should_refuse([]) is True

    def test_low_scores(self):
        assert should_refuse([0.1, 0.2, 0.3]) is True

    def test_high_score(self):
        assert should_refuse([0.3, 0.6, 0.2]) is False

    def test_exact_threshold(self):
        assert should_refuse([0.5]) is False  # >= 0.5 不拒绝

    def test_below_threshold(self):
        assert should_refuse([0.49]) is True


class TestBM25Score:
    """BM25 打分"""

    def test_exact_match(self):
        score = _bm25_score("低风险 债券 基金", ["低风险", "债券"])
        assert score > 0

    def test_no_match(self):
        score = _bm25_score("abc xyz", ["低风险", "债券"])
        assert score == 0

    def test_partial_match(self):
        score_full = _bm25_score("低风险 债券 基金", ["低风险", "债券"])
        score_partial = _bm25_score("低风险 债券 基金", ["低风险"])
        assert score_full > score_partial  # 匹配两个词 > 匹配一个词

    def test_tf_boost(self):
        """词频越高分数越高"""
        score_once = _bm25_score("债券", ["债券"])
        score_twice = _bm25_score("债券 债券", ["债券"])
        assert score_twice > score_once


class TestDeduplicate:
    """去重合并"""

    def test_dedup_same_id(self):
        items = [
            {"id": 1, "_rerank_score": 0.3, "_detail": {"type": "fund"}},
            {"id": 1, "_rerank_score": 0.8, "_detail": {"type": "fund"}},
        ]
        result = _deduplicate_items(items)
        assert len(result) == 1
        assert result[0]["_rerank_score"] == 0.8  # 保留高分

    def test_dedup_different_ids(self):
        items = [
            {"id": 1, "_rerank_score": 0.3, "_detail": {"type": "fund"}},
            {"id": 2, "_rerank_score": 0.8, "_detail": {"type": "fund"}},
        ]
        result = _deduplicate_items(items)
        assert len(result) == 2

    def test_dedup_sorted_desc(self):
        items = [
            {"id": 1, "_rerank_score": 0.3, "_detail": {"type": "fund"}},
            {"id": 2, "_rerank_score": 0.9, "_detail": {"type": "fund"}},
            {"id": 3, "_rerank_score": 0.5, "_detail": {"type": "fund"}},
        ]
        result = _deduplicate_items(items)
        assert result[0]["id"] == 2  # 最高分排第一
        assert result[2]["id"] == 1  # 最低分排最后
