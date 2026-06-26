<template>
  <div class="page-wrap">
    <el-page-header @back="$router.push('/news')" title="返回资讯列表" />

    <el-card shadow="never" style="margin-top:20px" v-loading="loading">
      <template #header>
        <div>
          <h2>{{ article.title }}</h2>
          <div class="article-meta">
            <el-tag :type="catTag(article.category)" size="small">{{ catLabel(article.category) }}</el-tag>
            <span>{{ article.source || '智能理财顾问' }}</span>
            <span>{{ article.created_at?.slice(0,10) }}</span>
            <span>👁 {{ article.view_count }}</span>
          </div>
        </div>
      </template>
      <div class="article-content" v-html="formatContent(article.content)"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { articleApi } from '@/api/articles'

const route = useRoute()
const loading = ref(false)
const article = ref({})

const catMap = { market:'市场分析', fund:'基金动态', education:'投资者教育', policy:'政策解读' }
const tagMap = { market:'', fund:'success', education:'warning', policy:'danger' }

function catLabel(v) { return catMap[v] || v }
function catTag(v) { return tagMap[v] || 'info' }
function formatContent(text) {
  return (text || '').replace(/\n/g, '<br>')
}

onMounted(async () => {
  loading.value = true
  try {
    const res = await articleApi.get(route.params.id)
    article.value = res.data
  } finally { loading.value = false }
})
</script>

<style scoped>
.page-wrap { max-width: 900px; margin: 0 auto; }
.article-meta { display: flex; gap: 16px; margin-top: 12px; color: #909399; font-size: 13px; }
.article-content { line-height: 2; font-size: 16px; color: #303133; padding: 16px 0; }
</style>
