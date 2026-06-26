<template>
  <div class="page-wrap">
    <!-- 资产总览卡片 -->
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">¥{{ fmt(summary.total_market_value) }}</div>
          <div class="stat-label">总资产</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :class="summary.total_return >= 0 ? 'up' : 'down'">
            {{ summary.total_return >= 0 ? '+' : '' }}¥{{ fmt(summary.total_return) }}
          </div>
          <div class="stat-label">累计收益</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :class="summary.daily_return >= 0 ? 'up' : 'down'">
            {{ summary.daily_return >= 0 ? '+' : '' }}¥{{ summary.daily_return }}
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

    <!-- 持仓列表 -->
    <el-card shadow="never" style="margin-top:20px">
      <template #header>
        <div class="card-header">
          <span>📋 我的持仓</span>
          <el-button type="primary" size="small" @click="showAddDialog">+ 添加持仓</el-button>
        </div>
      </template>
      <el-table :data="holdings" stripe v-loading="loading">
        <el-table-column prop="product_code" label="代码" width="100" />
        <el-table-column prop="product_name" label="产品名称" min-width="160" />
        <el-table-column label="类型" width="90">
          <template #default="{row}">{{ row.product_type === 'fund' ? '基金' : '理财' }}</template>
        </el-table-column>
        <el-table-column label="持有金额" width="120">
          <template #default="{row}">¥{{ fmt(row.hold_amount) }}</template>
        </el-table-column>
        <el-table-column label="成本" width="110">
          <template #default="{row}">¥{{ fmt(row.cost_amount) }}</template>
        </el-table-column>
        <el-table-column label="市值" width="110">
          <template #default="{row}">¥{{ fmt(row.market_value) }}</template>
        </el-table-column>
        <el-table-column label="收益" width="110">
          <template #default="{row}">
            <span :class="(row.total_return||0) >= 0 ? 'up' : 'down'">
              {{ (row.total_return||0) >= 0 ? '+' : '' }}¥{{ fmt(row.total_return) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="收益率" width="90">
          <template #default="{row}">
            <span :class="(row.return_rate||0) >= 0 ? 'up' : 'down'">
              {{ row.return_rate != null ? (row.return_rate>=0?'+':'')+row.return_rate+'%' : '--' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{row}">
            <el-button size="small" type="danger" link @click="deleteHolding(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && holdings.length === 0" description="暂无持仓">
        <el-button type="primary" @click="showAddDialog">添加第一笔持仓</el-button>
      </el-empty>
    </el-card>

    <!-- 添加持仓弹窗 -->
    <el-dialog v-model="dialog" title="添加持仓" width="480px">
      <el-form :model="form" label-position="right" label-width="90px">
        <el-form-item label="产品类型">
          <el-radio-group v-model="form.product_type">
            <el-radio value="fund">基金</el-radio>
            <el-radio value="wealth_product">理财产品</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="产品代码"><el-input v-model="form.product_code" /></el-form-item>
        <el-form-item label="产品名称"><el-input v-model="form.product_name" /></el-form-item>
        <el-form-item label="持有金额"><el-input-number v-model="form.hold_amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="成本金额"><el-input-number v-model="form.cost_amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="持有份额"><el-input-number v-model="form.hold_shares" :min="0" :precision="4" style="width:100%" /></el-form-item>
        <el-form-item label="当前净值"><el-input-number v-model="form.current_nav" :min="0" :precision="4" style="width:100%" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog=false">取消</el-button>
        <el-button type="primary" @click="addHolding" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { portfolioApi } from '@/api/portfolio'

const loading = ref(false), saving = ref(false), dialog = ref(false)
const holdings = ref([])
const summary = ref({ total_market_value:0, total_cost:0, total_return:0, daily_return:0, holdings_count:0 })

const form = reactive({ product_type:'fund', product_code:'', product_name:'', hold_amount:0, cost_amount:0, hold_shares:null, current_nav:null, market_value:0 })

function fmt(v) { return v != null ? Number(v).toLocaleString('zh-CN', {minimumFractionDigits:2,maximumFractionDigits:2}) : '0.00' }

async function fetchData() {
  loading.value = true
  try {
    const res = await portfolioApi.list()
    summary.value = res.data.summary
    holdings.value = res.data.holdings
  } finally { loading.value = false }
}

function showAddDialog() {
  Object.keys(form).forEach(k => form[k] = k === 'product_type' ? 'fund' : k === 'hold_amount' ? 0 : null)
  dialog.value = true
}

async function addHolding() {
  saving.value = true
  try {
    await portfolioApi.create({ ...form, market_value: form.hold_amount, product_id: 0 })
    ElMessage.success('添加成功')
    dialog.value = false
    fetchData()
  } finally { saving.value = false }
}

async function deleteHolding(row) {
  await ElMessageBox.confirm(`确认删除「${row.product_name}」?`, '删除确认', { type: 'warning' })
  await portfolioApi.delete(row.id)
  ElMessage.success('已删除')
  fetchData()
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.stat-card { text-align: center; }
.stat-value { font-size: 24px; font-weight: bold; }
.stat-label { font-size: 13px; color: #909399; margin-top: 8px; }
.up { color: #e4393c; }
.down { color: #1ca01c; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>
