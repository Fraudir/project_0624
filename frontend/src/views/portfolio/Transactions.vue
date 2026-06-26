<template>
  <div class="page-wrap">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>📒 交易记录</span>
          <el-button type="primary" size="small" @click="showDialog">+ 记录交易</el-button>
        </div>
      </template>
      <el-table :data="items" stripe v-loading="loading">
        <el-table-column prop="trade_time" label="时间" width="160">
          <template #default="{row}">{{ row.trade_time?.slice(0,16) }}</template>
        </el-table-column>
        <el-table-column label="类型" width="80">
          <template #default="{row}">
            <el-tag :type="typeTag(row.type)" size="small">{{ typeLabel(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="product_code" label="代码" width="100" />
        <el-table-column prop="product_name" label="产品" min-width="160" />
        <el-table-column label="金额" width="120">
          <template #default="{row}">¥{{ fmt(row.amount) }}</template>
        </el-table-column>
        <el-table-column prop="nav_at_transaction" label="交易净值" width="100" />
        <el-table-column label="状态" width="80">
          <template #default="{row}">
            <el-tag :type="row.status==='confirmed'?'success':'warning'" size="small">
              {{ row.status==='confirmed'?'已确认':row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remarks" label="备注" min-width="150" />
      </el-table>
      <el-pagination v-if="total>0" v-model:current-page="page" :page-size="20" :total="total"
        layout="total, prev, pager, next" @current-change="fetchData" style="margin-top:16px;justify-content:center" />
    </el-card>

    <!-- 记录交易弹窗 -->
    <el-dialog v-model="dialog" title="记录交易" width="460px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="交易类型">
          <el-select v-model="form.type" style="width:100%">
            <el-option label="申购" value="subscribe" />
            <el-option label="赎回" value="redeem" />
            <el-option label="分红" value="dividend" />
            <el-option label="转换" value="transfer" />
            <el-option label="结息" value="interest" />
          </el-select>
        </el-form-item>
        <el-form-item label="产品类型">
          <el-radio-group v-model="form.product_type">
            <el-radio value="fund">基金</el-radio>
            <el-radio value="wealth_product">理财</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="产品代码"><el-input v-model="form.product_code" /></el-form-item>
        <el-form-item label="产品名称"><el-input v-model="form.product_name" /></el-form-item>
        <el-form-item label="金额"><el-input-number v-model="form.amount" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item label="交易净值"><el-input-number v-model="form.nav_at_transaction" :min="0" :precision="4" style="width:100%" /></el-form-item>
        <el-form-item label="交易时间"><el-input v-model="form.trade_time" placeholder="2026-06-26T10:00:00" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.remarks" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog=false">取消</el-button>
        <el-button type="primary" @click="submitTx" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { transactionApi } from '@/api/portfolio'

const loading = ref(false), saving = ref(false), dialog = ref(false)
const items = ref([]), total = ref(0), page = ref(1)

const form = reactive({ type:'subscribe', product_type:'fund', product_code:'', product_name:'', amount:0, nav_at_transaction:null, trade_time:'', remarks:'' })

const typeMap = { subscribe:'申购', redeem:'赎回', dividend:'分红', transfer:'转换', interest:'结息' }
const tagMap = { subscribe:'success', redeem:'danger', dividend:'warning', transfer:'info', interest:'' }

function typeLabel(v) { return typeMap[v] || v }
function typeTag(v) { return tagMap[v] || 'info' }
function fmt(v) { return v != null ? Number(v).toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2}) : '0.00' }

async function fetchData() {
  loading.value = true
  try {
    const res = await transactionApi.list({ page: page.value, page_size: 20 })
    items.value = res.data.items
    total.value = res.data.total
  } finally { loading.value = false }
}

function showDialog() {
  Object.keys(form).forEach(k => form[k] = k === 'type' ? 'subscribe' : k === 'product_type' ? 'fund' : null)
  form.trade_time = new Date().toISOString().slice(0,16)
  dialog.value = true
}

async function submitTx() {
  saving.value = true
  try {
    await transactionApi.create({ ...form })
    ElMessage.success('记录成功')
    dialog.value = false
    fetchData()
  } finally { saving.value = false }
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>
