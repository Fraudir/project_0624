<template>
  <div class="home-page">
    <!-- 资产概览卡片 -->
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">¥{{ fmt(summary.total_market_value) }}</div>
          <div class="stat-label">总资产</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :class="(summary.total_return||0)>=0?'up':'down'">
            {{ (summary.total_return||0)>=0?'+':'' }}¥{{ fmt(summary.total_return) }}
          </div>
          <div class="stat-label">累计收益</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :class="(summary.daily_return||0)>=0?'up':'down'">
            {{ (summary.daily_return||0)>=0?'+':'' }}¥{{ summary.daily_return||0 }}
          </div>
          <div class="stat-label">今日收益(估)</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ summary.holdings_count }}</div>
          <div class="stat-label">持仓产品</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <!-- 持仓列表 -->
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>📋 最新持仓</span>
              <el-button size="small" text @click="$router.push('/portfolio')">全部 &gt;</el-button>
            </div>
          </template>
          <el-table :data="holdings.slice(0,5)" stripe v-loading="loading" size="small">
            <el-table-column prop="product_name" label="产品" min-width="150" />
            <el-table-column label="持有金额" width="120">
              <template #default="{row}">¥{{ fmt(row.hold_amount) }}</template>
            </el-table-column>
            <el-table-column label="收益" width="110">
              <template #default="{row}">
                <span :class="(row.total_return||0)>=0?'up':'down'">
                  {{ (row.total_return||0)>=0?'+':'' }}¥{{ fmt(row.total_return) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="收益率" width="90">
              <template #default="{row}">
                <span :class="(row.return_rate||0)>=0?'up':'down'">
                  {{ row.return_rate!=null?(row.return_rate>=0?'+':'')+row.return_rate+'%':'--' }}
                </span>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!loading && holdings.length===0" description="暂无持仓数据" :image-size="60" />
        </el-card>
      </el-col>

      <!-- 快速入口 -->
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>📊 快速入口</template>
          <el-button type="primary" size="large" style="width:100%;margin-bottom:12px" @click="$router.push('/advisor')">
            智能投顾咨询
          </el-button>
          <el-button size="large" style="width:100%;margin-bottom:12px" @click="$router.push('/advisor/risk-test')">
            风险偏好测评
          </el-button>
          <el-button size="large" style="width:100%;margin-bottom:12px" @click="$router.push('/funds')">
            浏览基金产品
          </el-button>
          <el-button size="large" style="width:100%" @click="$router.push('/portfolio')">
            管理我的持仓
          </el-button>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { portfolioApi } from '@/api/portfolio'

const loading = ref(false)
const holdings = ref([])
const summary = ref({ total_market_value:0, total_return:0, daily_return:0, holdings_count:0 })

function fmt(v) {
  return v != null ? Number(v).toLocaleString('zh-CN', {minimumFractionDigits:2,maximumFractionDigits:2}) : '0.00'
}

onMounted(async () => {
  loading.value = true
  try {
    const res = await portfolioApi.list()
    summary.value = res.data.summary
    holdings.value = res.data.holdings
  } catch { /* 未登录或无数据 */ }
  finally { loading.value = false }
})
</script>

<style scoped>
.stat-card { text-align: center; }
.stat-value { font-size: 24px; font-weight: bold; color: #303133; }
.stat-label { font-size: 13px; color: #909399; margin-top: 8px; }
.up { color: #e4393c; }
.down { color: #1ca01c; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>
