<template>
  <div class="page-wrap">
    <h3 style="margin-bottom:16px">📊 基金产品对比</h3>
    <el-card shadow="never">
      <el-form :inline="true">
        <el-form-item label="选择基金">
          <el-select v-model="selected" multiple filterable placeholder="搜索并选择基金" style="width: 500px" @change="handleCompare">
            <el-option v-for="f in allFunds" :key="f.id" :label="`${f.code} ${f.name}`" :value="f.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleCompare" :disabled="selected.length < 2">开始对比</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" style="margin-top: 16px" v-if="compared.length >= 2">
      <el-table :data="rows" border stripe style="width:100%">
        <el-table-column prop="label" label="指标" width="120" fixed />
        <el-table-column v-for="f in compared" :key="f.id" :label="f.name" min-width="160">
          <template #default="{row}">
            <span :class="row.highlight ? getHighlight(row.key, f) : ''">{{ f[row.key] != null ? formatVal(row.key, f[row.key]) : '--' }}</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { fundApi } from '@/api/products'

const allFunds = ref([])
const selected = ref([])
const compared = ref([])

const rows = [
  { label: '基金代码', key: 'code' },
  { label: '基金类型', key: 'type', format: true },
  { label: '风险等级', key: 'risk_level', format: true },
  { label: '最新净值', key: 'nav', highlight: true },
  { label: '日涨跌幅(%)', key: 'daily_return', highlight: true },
  { label: '近1年收益(%)', key: 'annual_return_1y', highlight: true },
  { label: '近3年收益(%)', key: 'annual_return_3y', highlight: true },
  { label: '最大回撤(%)', key: 'max_drawdown', highlight: true },
  { label: '基金规模(亿)', key: 'fund_size' },
  { label: '基金经理', key: 'manager_name' },
  { label: '管理费率(%)', key: 'management_fee' },
  { label: '申购状态', key: 'subscription_status', format: true },
]

const typeMap = { stock:'股票型', bond:'债券型', hybrid:'混合型', money:'货币型', index:'指数型', qdii:'QDII', fof:'FOF' }
const statusMap = { open:'开放', restricted:'限制', closed:'暂停' }

function formatVal(key, val) {
  if (key === 'type') return typeMap[val] || val
  if (key === 'risk_level') return val
  if (key === 'subscription_status') return statusMap[val] || val
  if (val != null && !Number.isNaN(Number(val))) return Number(val).toFixed(2)
  return val
}

function getHighlight(key, fund) {
  if (key === 'daily_return' || key === 'annual_return_1y' || key === 'annual_return_3y') {
    return Number(fund[key]) >= 0 ? 'up' : 'down'
  }
  return ''
}

async function handleCompare() {
  const res = await Promise.all(selected.value.map(id => fundApi.get(id)))
  compared.value = res.map(r => r.data)
}

onMounted(async () => {
  const res = await fundApi.list({ page_size: 100 })
  allFunds.value = res.data.items
})
</script>

<style scoped>
.page-wrap { max-width: 1100px; margin: 0 auto; }
.up { color: #e4393c; font-weight: bold; }
.down { color: #1ca01c; font-weight: bold; }
</style>
