<template>
  <div class="page-wrap">
    <h3 style="margin-bottom:16px">📚 投资者教育</h3>
    <p style="color:#909399;margin-bottom:20px">理财知识、投资技巧、风险教育 — 帮助您成为更理性的投资者</p>

    <el-row :gutter="16">
      <el-col :span="8" v-for="a in articles" :key="a.id" style="margin-bottom:16px">
        <el-card shadow="hover" class="edu-card" @click="$router.push(`/news/${a.id}`)">
          <div class="edu-icon">{{ icons[a.category] || '📖' }}</div>
          <div class="edu-title">{{ a.title }}</div>
          <div class="edu-summary">{{ a.summary?.slice(0,60) }}...</div>
          <div class="edu-meta">{{ a.created_at?.slice(0,10) }} · 👁 {{ a.view_count }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="!loading && articles.length===0" description="暂无投教内容" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { articleApi } from '@/api/articles'

const loading = ref(false)
const articles = ref([])
const icons = { education:'🎓', market:'📊', fund:'💰', policy:'📜' }

onMounted(async () => {
  loading.value = true
  try {
    const res = await articleApi.list({ category: 'education', page_size: 9 })
    articles.value = res.data.items
  } finally { loading.value = false }
})
</script>

<style scoped>
.page-wrap { max-width: 1000px; margin: 0 auto; }
.edu-card { cursor: pointer; text-align: center; }
.edu-icon { font-size: 40px; margin-bottom: 12px; }
.edu-title { font-size: 16px; font-weight: 600; margin-bottom: 8px; }
.edu-summary { font-size: 13px; color: #909399; margin-bottom: 8px; }
.edu-meta { font-size: 12px; color: #c0c4cc; }
</style>
