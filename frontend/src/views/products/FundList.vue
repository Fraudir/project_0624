<template>
  <div class="page-wrap">
    <!-- 搜索栏 -->
    <el-card shadow="never" class="search-card">
      <el-form :inline="true" :model="query" @submit.prevent="handleSearch">
        <el-form-item>
          <el-input v-model="query.keyword" placeholder="搜索基金名称/代码" clearable style="width: 260px" @clear="fetchList">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.type" placeholder="基金类型" clearable style="width: 140px" @change="fetchList">
            <el-option label="股票型" value="stock" />
            <el-option label="债券型" value="bond" />
            <el-option label="混合型" value="hybrid" />
            <el-option label="货币型" value="money" />
            <el-option label="指数型" value="index" />
            <el-option label="QDII" value="qdii" />
            <el-option label="FOF" value="fof" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.risk_level" placeholder="风险等级" clearable style="width: 140px" @change="fetchList">
            <el-option label="低风险" value="low" />
            <el-option label="中低风险" value="medium_low" />
            <el-option label="中等风险" value="medium" />
            <el-option label="中高风险" value="medium_high" />
            <el-option label="高风险" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.sort_by" style="width: 140px" @change="fetchList">
            <el-option label="默认排序" value="created_at" />
            <el-option label="按净值" value="nav" />
            <el-option label="近1年收益" value="annual_return_1y" />
            <el-option label="基金规模" value="fund_size" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 基金列表 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col v-for="f in funds" :key="f.id" :span="8" style="margin-bottom: 16px">
        <el-card shadow="hover" class="fund-card" @click="$router.push(`/funds/${f.id}`)">
          <div class="fund-header">
            <span class="fund-name">{{ f.name }}</span>
            <el-tag :type="tagType(f.risk_level)" size="small">{{ riskLabel(f.risk_level) }}</el-tag>
          </div>
          <div class="fund-code">{{ f.code }} · {{ typeLabel(f.type) }}</div>
          <div class="fund-stats">
            <div class="stat-item">
              <div class="stat-val">{{ f.nav != null ? f.nav.toFixed(4) : '--' }}</div>
              <div class="stat-lbl">最新净值</div>
            </div>
            <div class="stat-item" :class="f.daily_return >= 0 ? 'up' : 'down'">
              <div class="stat-val">{{ f.daily_return != null ? (f.daily_return >= 0 ? '+' : '') + f.daily_return.toFixed(2) + '%' : '--' }}</div>
              <div class="stat-lbl">日涨跌</div>
            </div>
            <div class="stat-item" :class="(f.annual_return_1y || 0) >= 0 ? 'up' : 'down'">
              <div class="stat-val">{{ f.annual_return_1y != null ? (f.annual_return_1y >= 0 ? '+' : '') + f.annual_return_1y.toFixed(2) + '%' : '--' }}</div>
              <div class="stat-lbl">近1年收益</div>
            </div>
          </div>
          <div class="fund-footer">
            <span>{{ f.manager_name || '--' }}</span>
            <span>{{ f.fund_size != null ? f.fund_size.toFixed(1) + '亿' : '--' }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="!loading && funds.length === 0" description="暂无基金数据" />

    <!-- 分页 -->
    <div class="pagination-wrap" v-if="total > 0">
      <el-pagination
        v-model:current-page="query.page"
        :page-size="query.page_size"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="fetchList"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { fundApi } from '@/api/products'

const loading = ref(false)
const funds = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 15,
  keyword: '',
  type: '',
  risk_level: '',
  sort_by: 'created_at',
})

const typeMap = { stock:'股票型', bond:'债券型', hybrid:'混合型', money:'货币型', index:'指数型', qdii:'QDII', fof:'FOF' }
const riskMap = { low:'低风险', medium_low:'中低风险', medium:'中等风险', medium_high:'中高风险', high:'高风险' }
const tagMap = { low:'success', medium_low:'', medium:'warning', medium_high:'danger', high:'danger' }

function typeLabel(v) { return typeMap[v] || v }
function riskLabel(v) { return riskMap[v] || v }
function tagType(v) { return tagMap[v] || 'info' }

async function fetchList() {
  loading.value = true
  try {
    const params = { ...query }
    Object.keys(params).forEach(k => { if (!params[k]) delete params[k] })
    const res = await fundApi.list(params)
    funds.value = res.data.items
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
.fund-card { cursor: pointer; }
.fund-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.fund-name { font-size: 16px; font-weight: 600; }
.fund-code { color: #909399; font-size: 13px; margin-bottom: 12px; }
.fund-stats { display: flex; justify-content: space-between; margin-bottom: 12px; }
.stat-item { text-align: center; flex: 1; }
.stat-val { font-size: 18px; font-weight: bold; }
.stat-lbl { font-size: 12px; color: #909399; }
.up .stat-val { color: #e4393c; }
.down .stat-val { color: #1ca01c; }
.fund-footer { display: flex; justify-content: space-between; color: #909399; font-size: 12px; }
.pagination-wrap { margin-top: 20px; display: flex; justify-content: center; }
</style>
