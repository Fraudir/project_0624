<template>
  <div class="page-wrap">
    <el-page-header @back="$router.push('/advisor')" title="投资建议报告" />

    <el-card shadow="never" style="margin-top:20px" v-loading="loading">
      <template #header>
        <div class="report-header">
          <span>📊 智能投顾建议</span>
          <el-tag type="warning">仅供参考</el-tag>
        </div>
      </template>

      <el-empty v-if="!report.advice && !loading" description="暂无报告数据">
        <el-button type="primary" @click="$router.push('/advisor')">去智能投顾</el-button>
      </el-empty>

      <div v-if="report.advice" class="report-content">
        <!-- LLM 分析 -->
        <div class="advice-section">
          <div v-html="formatAdvice(report.advice)"></div>
        </div>

        <!-- 推荐产品列表 -->
        <el-divider />
        <h4>推荐产品</h4>
        <el-table :data="report.recommendations || []" stripe style="margin-top:12px">
          <el-table-column prop="product_code" label="代码" width="100" />
          <el-table-column prop="product_name" label="产品名称" min-width="180" />
          <el-table-column label="配置比例" width="100">
            <template #default="{row}">{{ row.allocation_ratio }}%</template>
          </el-table-column>
          <el-table-column prop="reason" label="推荐理由" min-width="200" />
        </el-table>

        <!-- 搜索信息 -->
        <el-divider />
        <el-descriptions :column="2" size="small" border>
          <el-descriptions-item label="查询改写">{{ report.search_result?.rewritten_query || query }}</el-descriptions-item>
          <el-descriptions-item label="检索产品数">
            {{ (report.search_result?.funds_count || 0) + (report.search_result?.products_count || 0) }}个
          </el-descriptions-item>
          <el-descriptions-item label="匹配质量">
            <el-tag :type="(report.search_result?.top_score||0) > 0.3 ? 'success' : 'warning'" size="small">
              {{ ((report.search_result?.top_score || 0) * 100).toFixed(0) }}%
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <RiskDisclaimer style="margin-top:20px" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { advisorApi } from '@/api/advisor'
import RiskDisclaimer from '@/components/RiskDisclaimer.vue'

const route = useRoute()
const loading = ref(false)
const report = ref({})
const query = ref('')

function formatAdvice(text) {
  if (!text) return ''
  return text.replace(/\n/g, '<br>').replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
}

onMounted(async () => {
  loading.value = true
  try {
    // 从 URL query 或 store 获取，这里先用历史记录第一条
    const res = await advisorApi.history({ page_size: 1 })
    const items = res.data?.items || []
    if (items.length > 0) {
      report.value = {
        advice: items[0].agent_analysis,
        search_result: {},
        recommendations: [],
      }
      query.value = items[0].user_query || ''
    }
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-wrap { max-width: 900px; margin: 0 auto; }
.report-header { display: flex; justify-content: space-between; align-items: center; }
.advice-section { line-height: 1.8; }
</style>
