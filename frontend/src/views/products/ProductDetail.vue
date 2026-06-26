<template>
  <div class="page-wrap">
    <el-page-header @back="$router.push('/products')" :title="product.name || '产品详情'" />

    <el-card shadow="never" style="margin-top: 20px" v-loading="loading">
      <template #header>
        <div class="card-header">
          <span class="title">{{ product.name }}</span>
          <el-tag :type="riskTag(product.risk_level)">{{ product.risk_level }}</el-tag>
        </div>
      </template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="产品代码">{{ product.code }}</el-descriptions-item>
        <el-descriptions-item label="发行机构">{{ product.issuer }}</el-descriptions-item>
        <el-descriptions-item label="产品类型">{{ typeLabel(product.type) }}</el-descriptions-item>
        <el-descriptions-item label="风险等级">{{ product.risk_level }}</el-descriptions-item>
        <el-descriptions-item label="投资期限">{{ product.term_days ? product.term_days+'天' : '灵活期限' }}</el-descriptions-item>
        <el-descriptions-item label="起购金额">¥{{ product.min_amount?.toLocaleString() || '--' }}</el-descriptions-item>
        <el-descriptions-item label="预期收益">
          <template v-if="product.expected_return_low != null">
            {{ product.expected_return_low }}% ~ {{ product.expected_return_high }}%
          </template>
          <span v-else>业绩比较基准详见说明书</span>
        </el-descriptions-item>
        <el-descriptions-item label="是否保本">{{ product.guarantee_principal ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="是否可提前赎回">{{ product.early_redemption ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="赎回规则">{{ product.redemption_rule || '到期自动赎回' }}</el-descriptions-item>
        <el-descriptions-item label="产品状态">
          <el-tag :type="product.status==='available'?'success':'info'">{{ statusLabel(product.status) }}</el-tag>
        </el-descriptions-item>
      </el-descriptions>
      <div style="margin-top:16px; color:#606266" v-if="product.description">{{ product.description }}</div>
    </el-card>

    <RiskDisclaimer style="margin-top: 20px" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { productApi } from '@/api/products'
import RiskDisclaimer from '@/components/RiskDisclaimer.vue'

const route = useRoute()
const loading = ref(false)
const product = ref({})

const typeMap = { fixed_income:'固定收益类', structured:'结构性', net_value:'净值型', deposit:'存款类', insurance:'保险理财' }
function typeLabel(v) { return typeMap[v] || v }
function riskTag(v) { return { R1:'success', R2:'', R3:'warning', R4:'danger', R5:'danger' }[v] || 'info' }
function statusLabel(v) { return v==='available'?'在售':v==='sold_out'?'已售罄':'已到期' }

onMounted(async () => {
  loading.value = true
  try { const res = await productApi.get(route.params.id); product.value = res.data }
  finally { loading.value = false }
})
</script>

<style scoped>
.page-wrap { max-width: 900px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.title { font-size: 20px; font-weight: 600; }
</style>
