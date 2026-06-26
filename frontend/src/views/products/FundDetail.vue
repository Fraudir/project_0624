<template>
  <div class="page-wrap">
    <el-page-header @back="$router.push('/funds')" :title="fund.name || '基金详情'" />

    <el-row :gutter="20" style="margin-top: 20px" v-loading="loading">
      <!-- 基本信息 -->
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span class="title">{{ fund.name }}</span>
              <el-tag :type="riskTag(fund.risk_level)">{{ riskLabel(fund.risk_level) }}</el-tag>
            </div>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="基金代码">{{ fund.code }}</el-descriptions-item>
            <el-descriptions-item label="基金类型">{{ typeLabel(fund.type) }}</el-descriptions-item>
            <el-descriptions-item label="最新净值">{{ fund.nav != null ? fund.nav.toFixed(4) : '--' }}</el-descriptions-item>
            <el-descriptions-item label="累计净值">{{ fund.accumulated_nav != null ? fund.accumulated_nav.toFixed(4) : '--' }}</el-descriptions-item>
            <el-descriptions-item label="日涨跌幅">
              <span :class="(fund.daily_return||0)>=0?'up':'down'">{{ fund.daily_return != null ? (fund.daily_return>=0?'+':'')+fund.daily_return.toFixed(2)+'%' : '--' }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="近1年收益">
              <span :class="(fund.annual_return_1y||0)>=0?'up':'down'">{{ fund.annual_return_1y != null ? (fund.annual_return_1y>=0?'+':'')+fund.annual_return_1y.toFixed(2)+'%' : '--' }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="近3年收益">{{ fund.annual_return_3y != null ? fund.annual_return_3y.toFixed(2)+'%' : '--' }}</el-descriptions-item>
            <el-descriptions-item label="最大回撤">{{ fund.max_drawdown != null ? fund.max_drawdown.toFixed(2)+'%' : '--' }}</el-descriptions-item>
            <el-descriptions-item label="基金规模">{{ fund.fund_size != null ? fund.fund_size.toFixed(1)+'亿元' : '--' }}</el-descriptions-item>
            <el-descriptions-item label="基金经理">{{ fund.manager_name || '--' }} <span v-if="fund.manager_tenure">({{ fund.manager_tenure }})</span></el-descriptions-item>
            <el-descriptions-item label="管理费率">{{ fund.management_fee != null ? fund.management_fee.toFixed(2)+'%' : '--' }}</el-descriptions-item>
            <el-descriptions-item label="起购金额">{{ fund.min_subscription != null ? '¥'+fund.min_subscription.toLocaleString() : '--' }}</el-descriptions-item>
            <el-descriptions-item label="申购状态">{{ statusLabel(fund.subscription_status) }}</el-descriptions-item>
            <el-descriptions-item label="赎回规则" :span="2">{{ fund.redemption_rule || 'T+1到账' }}</el-descriptions-item>
          </el-descriptions>
          <div style="margin-top:16px" v-if="fund.tags?.length">
            <el-tag v-for="tag in fund.tags" :key="tag" style="margin-right:8px">{{ tag }}</el-tag>
          </div>
          <div style="margin-top:16px; color:#606266" v-if="fund.description">{{ fund.description }}</div>
        </el-card>
      </el-col>

      <!-- 侧边栏 -->
      <el-col :span="8">
        <el-card shadow="never">
          <template #header>快速操作</template>
          <el-button type="primary" style="width:100%;margin-bottom:12px" disabled>加入自选</el-button>
          <el-button style="width:100%" disabled>模拟申购</el-button>
        </el-card>
      </el-col>
    </el-row>

    <RiskDisclaimer style="margin-top: 20px" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { fundApi } from '@/api/products'
import RiskDisclaimer from '@/components/RiskDisclaimer.vue'

const route = useRoute()
const loading = ref(false)
const fund = ref({})

const typeMap = { stock:'股票型', bond:'债券型', hybrid:'混合型', money:'货币型', index:'指数型', qdii:'QDII', fof:'FOF' }
const riskMap = { low:'低风险', medium_low:'中低风险', medium:'中等风险', medium_high:'中高风险', high:'高风险' }
const riskTagMap = { low:'success', medium_low:'', medium:'warning', medium_high:'danger', high:'danger' }

function typeLabel(v) { return typeMap[v] || v }
function riskLabel(v) { return riskMap[v] || v }
function riskTag(v) { return riskTagMap[v] || 'info' }
function statusLabel(v) { return v==='open'?'开放申购':v==='restricted'?'限制申购':'暂停申购' }

onMounted(async () => {
  loading.value = true
  try { const res = await fundApi.get(route.params.id); fund.value = res.data }
  finally { loading.value = false }
})
</script>

<style scoped>
.page-wrap { max-width: 1000px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.title { font-size: 20px; font-weight: 600; }
.up { color: #e4393c; }
.down { color: #1ca01c; }
</style>
