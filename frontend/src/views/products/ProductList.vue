<template>
  <div class="page-wrap">
    <!-- 搜索栏 -->
    <el-card shadow="never" class="search-card">
      <el-form :inline="true" :model="query" @submit.prevent="handleSearch">
        <el-form-item>
          <el-input v-model="query.keyword" placeholder="搜索产品名称/代码" clearable style="width: 260px" @clear="fetchList">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.type" placeholder="产品类型" clearable style="width: 150px" @change="fetchList">
            <el-option label="固定收益类" value="fixed_income" />
            <el-option label="结构性" value="structured" />
            <el-option label="净值型" value="net_value" />
            <el-option label="存款类" value="deposit" />
            <el-option label="保险理财" value="insurance" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.risk_level" placeholder="风险等级" clearable style="width: 120px" @change="fetchList">
            <el-option label="R1 低风险" value="R1" />
            <el-option label="R2 中低风险" value="R2" />
            <el-option label="R3 中等风险" value="R3" />
            <el-option label="R4 中高风险" value="R4" />
            <el-option label="R5 高风险" value="R5" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 产品表格 -->
    <el-card shadow="never" style="margin-top: 16px">
      <el-table :data="products" stripe v-loading="loading" style="width: 100%">
        <el-table-column prop="code" label="代码" width="110" />
        <el-table-column prop="name" label="产品名称" min-width="180" />
        <el-table-column prop="issuer" label="发行机构" width="150" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">{{ typeLabel(row.type) }}</template>
        </el-table-column>
        <el-table-column label="风险" width="80">
          <template #default="{ row }">
            <el-tag :type="riskTag(row.risk_level)" size="small">{{ row.risk_level }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="期限" width="100">
          <template #default="{ row }">{{ row.term_days ? row.term_days + '天' : '灵活' }}</template>
        </el-table-column>
        <el-table-column label="预期收益" width="140">
          <template #default="{ row }">
            <span v-if="row.expected_return_low != null">
              {{ row.expected_return_low }}% ~ {{ row.expected_return_high }}%
            </span>
            <span v-else>--</span>
          </template>
        </el-table-column>
        <el-table-column label="起购金额" width="110">
          <template #default="{ row }">{{ row.min_amount ? '¥' + row.min_amount.toLocaleString() : '--' }}</template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'available' ? 'success' : 'info'" size="small">
              {{ row.status === 'available' ? '在售' : row.status === 'sold_out' ? '售罄' : '到期' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap" v-if="total > 0">
        <el-pagination
          v-model:current-page="query.page"
          :page-size="query.page_size"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="fetchList"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { productApi } from '@/api/products'

const loading = ref(false)
const products = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 20,
  keyword: '',
  type: '',
  risk_level: '',
  status: 'available',
})

const typeMap = { fixed_income:'固定收益', structured:'结构性', net_value:'净值型', deposit:'存款类', insurance:'保险理财' }
function typeLabel(v) { return typeMap[v] || v }
function riskTag(v) { return { R1:'success', R2:'', R3:'warning', R4:'danger', R5:'danger' }[v] || 'info' }

async function fetchList() {
  loading.value = true
  try {
    const params = { ...query }
    Object.keys(params).forEach(k => { if (!params[k]) delete params[k] })
    const res = await productApi.list(params)
    products.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  query.page = 1
  fetchList()
}

onMounted(fetchList)
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.pagination-wrap { margin-top: 16px; display: flex; justify-content: center; }
</style>
