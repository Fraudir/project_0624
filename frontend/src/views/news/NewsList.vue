<template>
  <div class="page-wrap">
    <!-- 分类标签 -->
    <el-card shadow="never" class="search-card">
      <el-radio-group v-model="query.category" @change="fetchList">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="market">市场分析</el-radio-button>
        <el-radio-button value="fund">基金动态</el-radio-button>
        <el-radio-button value="education">投资者教育</el-radio-button>
        <el-radio-button value="policy">政策解读</el-radio-button>
        <el-radio-button value="notice">通知公告</el-radio-button>
      </el-radio-group>
      <el-input v-model="query.keyword" placeholder="搜索文章" clearable style="width:240px;margin-left:16px" @clear="fetchList" @keydown.enter="fetchList">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
    </el-card>

    <!-- 推荐文章 -->
    <div v-if="!query.category && !query.keyword && featured.length > 0" style="margin-top:16px">
      <h4 style="margin-bottom:12px">📌 推荐阅读</h4>
      <el-row :gutter="16">
        <el-col v-for="a in featured" :key="a.id" :span="8">
          <el-card shadow="hover" class="featured-card" @click="$router.push(`/news/${a.id}`)">
            <el-tag :type="catTag(a.category)" size="small">{{ catLabel(a.category) }}</el-tag>
            <div class="fc-title">{{ a.title }}</div>
            <div class="fc-summary">{{ a.summary?.slice(0,80) }}...</div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 文章列表 -->
    <el-card shadow="never" style="margin-top:16px">
      <div v-for="a in articles" :key="a.id" class="article-item" @click="$router.push(`/news/${a.id}`)">
        <div class="ai-left">
          <div class="ai-title">{{ a.title }}</div>
          <div class="ai-meta">
            <el-tag :type="catTag(a.category)" size="small">{{ catLabel(a.category) }}</el-tag>
            <span class="meta-text">{{ a.source || '智能理财顾问' }}</span>
            <span class="meta-text">{{ a.created_at?.slice(0,10) }}</span>
            <span class="meta-text">👁 {{ a.view_count }}</span>
          </div>
        </div>
      </div>
      <el-empty v-if="!loading && articles.length === 0" description="暂无文章" />
      <el-pagination v-if="total>0" v-model:current-page="query.page" :page-size="query.page_size" :total="total"
        layout="total, prev, pager, next" @current-change="fetchList" style="margin-top:16px;justify-content:center" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { articleApi } from '@/api/articles'

const loading = ref(false)
const articles = ref([])
const featured = ref([])
const total = ref(0)

const query = reactive({ page: 1, page_size: 15, category: '', keyword: '' })

const catMap = { market:'市场分析', fund:'基金动态', education:'投资者教育', policy:'政策解读', notice:'通知公告' }
const tagMap = { market:'', fund:'success', education:'warning', policy:'danger', notice:'info' }

function catLabel(v) { return catMap[v] || v }
function catTag(v) { return tagMap[v] || 'info' }

async function fetchList() {
  loading.value = true
  try {
    const params = {}
    if (query.category) params.category = query.category
    if (query.keyword) params.keyword = query.keyword
    params.page = query.page
    params.page_size = query.page_size

    const res = await articleApi.list(params)
    articles.value = res.data.items
    total.value = res.data.total

    // 加载推荐文章（仅第一页无筛选时）
    if (query.page === 1 && !query.category && !query.keyword) {
      const fres = await articleApi.list({ is_featured: true, page_size: 3 })
      featured.value = fres.data.items
    }
  } finally { loading.value = false }
}

onMounted(fetchList)
</script>

<style scoped>
.page-wrap { max-width: 1000px; margin: 0 auto; }
.article-item { padding: 16px 0; border-bottom: 1px solid #f0f0f0; cursor: pointer; }
.article-item:hover { background: #fafafa; }
.ai-title { font-size: 16px; font-weight: 600; color: #303133; margin-bottom: 8px; }
.ai-meta { display: flex; align-items: center; gap: 12px; }
.meta-text { font-size: 12px; color: #909399; }
.featured-card { cursor: pointer; height: 140px; }
.fc-title { font-size: 16px; font-weight: 600; margin: 10px 0 6px; }
.fc-summary { font-size: 13px; color: #909399; line-height: 1.5; }
</style>
