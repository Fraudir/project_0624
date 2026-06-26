# 评估服务模块文档字符串：描述P2-4 A/B评估框架，用于RAG检索质量评测
"""P2-4: A/B 评估框架 — RAG 检索质量评测"""

# 从RAG服务模块导入增强搜索函数作为默认的搜索实现
from app.services.rag_service import enhanced_search

# 定义标准测试用例集：每个用例包含查询文本、期望匹配的产品代码和描述
# 标准测试集：每项包含 query + 期望匹配的产品代码
TEST_CASES = [
    # 测试用例1：低风险保本理财查询，期望匹配货币基金和R2理财产品
    {"query": "低风险保本理财", "expect_codes": ["000003", "WP001"], "desc": "货币基金+R2理财"},
    # 测试用例2：养老长期投资查询，期望匹配FOF养老基金
    {"query": "养老长期投资", "expect_codes": ["000007"], "desc": "FOF养老基金"},
    # 测试用例3：债券稳健收益查询，期望匹配债券基金
    {"query": "债券稳健收益", "expect_codes": ["000002"], "desc": "债券基金"},
    # 测试用例4：医疗健康主题查询，期望匹配医疗混合基金
    {"query": "医疗健康主题基金", "expect_codes": ["000004"], "desc": "医疗混合基金"},
    # 测试用例5：基金经理名称查询，期望匹配华夏基金产品
    {"query": "华夏基金经理", "expect_codes": ["000001"], "desc": "华夏基金"},
    # 测试用例6：股票型高收益查询，期望匹配股票型基金
    {"query": "股票型高收益", "expect_codes": ["000008"], "desc": "股票型基金"},
    # 测试用例7：固定收益R2中低风险查询，期望匹配债券和R2理财产品
    {"query": "固定收益R2中低风险", "expect_codes": ["000002", "WP001"], "desc": "债券+R2"},
    # 测试用例8：短期灵活理财查询，期望匹配货币基金和短期理财产品
    {"query": "短期灵活理财", "expect_codes": ["000003", "WP001"], "desc": "货币+短期理财"},
]


# 定义Recall@K和MRR评估函数，计算检索系统的召回率和平均倒数排名
def evaluate_recall(search_func=enhanced_search, top_k: int = 5) -> dict:
    # 函数文档字符串：说明评估Recall@K和MRR两项指标的含义和计算方式
    """
    评估 Recall@K 和 MRR
    Recall@K: 期望产品在 Top-K 结果中的命中率
    MRR: Mean Reciprocal Rank — 第一个期望结果排名的倒数均值
    """
    # 初始化各测试用例的详细结果列表
    results = []
    # 初始化总命中数计数器
    total_hits = 0
    # 初始化总MRR累加器
    total_mrr = 0.0

    # 遍历每个测试用例
    for tc in TEST_CASES:
        # 调用搜索函数获取该测试用例的检索结果
        r = search_func(tc["query"], top_k=top_k)
        # 从检索结果的基金列表中提取产品代码列表
        fund_codes = [f.get("_detail", {}).get("code", "") for f in r["funds"]]
        # 从检索结果的理财产品列表中提取产品代码列表
        product_codes = [p.get("_detail", {}).get("code", "") for p in r["products"]]
        # 合并基金代码和理财产品代码为统一代码列表
        all_codes = fund_codes + product_codes
        # 获取该测试用例期望匹配的产品代码列表
        expect = tc["expect_codes"]

        # 计算Recall@K：统计期望代码中出现在Top-K结果中的数量
        # Recall@K
        hits = [c for c in expect if c in all_codes[:top_k]]
        # 计算命中数量
        hit_count = len(hits)
        # 累加命中数到总命中数计数器
        total_hits += hit_count

        # 计算MRR：找出期望代码中在结果列表中排名最靠前的位置
        # MRR
        best_rank = min(
            # 生成器表达式：计算每个期望代码在结果列表中的排名（从1开始）
            (all_codes.index(c) + 1 for c in expect if c in all_codes),
            # 如果没有任何期望代码出现，默认值为0
            default=0,
        )
        # 计算该用例的倒数排名分数（1/排名），排名为0则分数为0
        mrr = 1.0 / best_rank if best_rank > 0 else 0.0
        # 累加MRR到总MRR累加器
        total_mrr += mrr

        # 将当前测试用例的评估详情追加到结果列表
        results.append({
            # 测试查询文本
            "query": tc["query"],
            # 测试用例描述
            "desc": tc["desc"],
            # 期望匹配的产品代码列表
            "expect": expect,
            # 实际检索到的Top-K产品代码列表
            "got": all_codes[:top_k],
            # 命中的产品代码列表
            "hits": hits,
            # 命中数量
            "hit_count": hit_count,
            # 四舍五入保留4位小数的MRR值
            "mrr": round(mrr, 4),
        })

    # 计算总体评估指标
    # 测试用例总数
    n = len(TEST_CASES)
    # 计算Recall@K：总命中数 / 所有测试用例期望代码总数 * 100%（保留1位小数）
    recall_at_k = round(total_hits / sum(len(tc["expect_codes"]) for tc in TEST_CASES) * 100, 1)
    # 计算平均MRR：总MRR / 测试用例数（保留4位小数）
    avg_mrr = round(total_mrr / n, 4)

    # 返回评估结果字典
    return {
        # 测试用例总数
        "test_count": n,
        # Recall@K百分比（含%符号）
        "recall_at_k": f"{recall_at_k}%",
        # 平均MRR分数
        "mrr": avg_mrr,
        # 各测试用例的详细评估结果
        "details": results,
    }


# 定义A/B对比函数，比较开启和关闭P2优化后的搜索结果差异
def compare_ab(query: str) -> dict:
    # 函数文档字符串：说明A/B对比功能，比较基线搜索和全流程搜索的差异
    """A/B 对比：开启/关闭 P2 优化的搜索结果差异"""
    # 执行基线搜索（关闭所有P2优化：不多查询、不过滤标签、不缓存）
    r_baseline = enhanced_search(query, top_k=5, use_multi_query=False, use_tag_filter=False, use_cache=False)
    # 执行全流程搜索（开启所有P2优化）
    r_full = enhanced_search(query, top_k=5, use_multi_query=True, use_tag_filter=True, use_cache=True)

    # 提取基线搜索结果的基金代码列表 + 理财产品代码列表并合并
    baseline_codes = [f.get("_detail",{}).get("code","") for f in r_baseline["funds"]] + \
                     [p.get("_detail",{}).get("code","") for p in r_baseline["products"]]
    # 提取全流程搜索结果的基金+理财产品代码列表并合并
    full_codes = [f.get("_detail",{}).get("code","") for f in r_full["funds"]] + \
                 [p.get("_detail",{}).get("code","") for p in r_full["products"]]

    # 计算全流程搜索中新增的产品代码（基线搜索中不存在的）
    diff = [c for c in full_codes if c not in baseline_codes]

    # 返回A/B对比结果字典
    return {
        # 查询文本
        "query": query,
        # 基线搜索的方法标签和产品代码
        "baseline": {"method": r_baseline["search_method"], "codes": baseline_codes},
        # 全流程搜索的方法标签和产品代码
        "full_pipeline": {"method": r_full["search_method"], "codes": full_codes},
        # P2优化带来的新增产品代码列表
        "new_items": diff,
        # P2优化改进说明：有新增产品则显示增量数量，否则显示无变化
        "improvement": f"+{len(diff)} new items from P2 optimizations" if diff else "no change",
    }
