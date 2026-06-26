<template>
  <div class="page-wrap">
    <el-tabs v-model="tab" type="border-card">
      <!-- 基金管理 -->
      <el-tab-pane label="基金管理" name="funds">
        <div class="toolbar">
          <el-button type="primary" @click="openFundDialog()">新增基金</el-button>
        </div>
        <el-table :data="funds" stripe v-loading="loading" style="margin-top: 12px">
          <el-table-column prop="code" label="代码" width="100" />
          <el-table-column prop="name" label="名称" min-width="160" />
          <el-table-column label="类型" width="90"><template #default="{row}">{{ typeLabel(row.type) }}</template></el-table-column>
          <el-table-column label="风险" width="80">
            <template #default="{row}"><el-tag :type="riskTag(row.risk_level)" size="small">{{ row.risk_level }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="nav" label="净值" width="100" />
          <el-table-column label="近1年收益" width="100">
            <template #default="{row}">{{ row.annual_return_1y != null ? row.annual_return_1y + '%' : '--' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{row}">
              <el-button size="small" type="primary" link @click="openFundDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" link @click="deleteFund(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="fundTotal>0" v-model:current-page="fundPage" :page-size="15" :total="fundTotal"
          layout="total, prev, pager, next" @current-change="fetchFunds" style="margin-top:16px;justify-content:center" />
      </el-tab-pane>

      <!-- 理财产品管理 -->
      <el-tab-pane label="理财产品管理" name="products">
        <div class="toolbar">
          <el-button type="primary" @click="openProductDialog()">新增理财产品</el-button>
        </div>
        <el-table :data="products" stripe v-loading="loading2" style="margin-top: 12px">
          <el-table-column prop="code" label="代码" width="100" />
          <el-table-column prop="name" label="名称" min-width="160" />
          <el-table-column prop="issuer" label="发行机构" width="140" />
          <el-table-column label="类型" width="90"><template #default="{row}">{{ pTypeLabel(row.type) }}</template></el-table-column>
          <el-table-column label="风险" width="80">
            <template #default="{row}"><el-tag :type="riskTag(row.risk_level)" size="small">{{ row.risk_level }}</el-tag></template>
          </el-table-column>
          <el-table-column label="状态" width="80">
            <template #default="{row}"><el-tag :type="row.status==='available'?'success':'info'" size="small">{{ row.status }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{row}">
              <el-button size="small" type="primary" link @click="openProductDialog(row)">编辑</el-button>
              <el-button size="small" type="danger" link @click="deleteProduct(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-if="prodTotal>0" v-model:current-page="prodPage" :page-size="15" :total="prodTotal"
          layout="total, prev, pager, next" @current-change="fetchProducts" style="margin-top:16px;justify-content:center" />
      </el-tab-pane>
    </el-tabs>

    <!-- 基金编辑弹窗 -->
    <el-dialog v-model="fundDialog" :title="editingFund?.id ? '编辑基金' : '新增基金'" width="600px">
      <el-form :model="fundForm" label-position="right" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="基金代码"><el-input v-model="fundForm.code" :disabled="!!editingFund?.id" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="基金名称"><el-input v-model="fundForm.name" /></el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="基金类型">
              <el-select v-model="fundForm.type" style="width:100%">
                <el-option v-for="(v,k) in typeMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="风险等级">
              <el-select v-model="fundForm.risk_level" style="width:100%">
                <el-option v-for="(v,k) in riskMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="净值"><el-input-number v-model="fundForm.nav" :precision="4" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="日涨跌%"><el-input-number v-model="fundForm.daily_return" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="近1年%"><el-input-number v-model="fundForm.annual_return_1y" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="基金经理"><el-input v-model="fundForm.manager_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="管理费%"><el-input-number v-model="fundForm.management_fee" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="描述"><el-input v-model="fundForm.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="fundDialog = false">取消</el-button>
        <el-button type="primary" @click="saveFund" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 理财产品编辑弹窗 -->
    <el-dialog v-model="prodDialog" :title="editingProduct?.id ? '编辑理财产品' : '新增理财产品'" width="600px">
      <el-form :model="prodForm" label-position="right" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="产品代码"><el-input v-model="prodForm.code" :disabled="!!editingProduct?.id" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="产品名称"><el-input v-model="prodForm.name" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="发行机构"><el-input v-model="prodForm.issuer" /></el-form-item></el-col>
          <el-col :span="12">
            <el-form-item label="产品类型">
              <el-select v-model="prodForm.type" style="width:100%">
                <el-option v-for="(v,k) in pTypeMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="风险等级">
            <el-select v-model="prodForm.risk_level" style="width:100%">
              <el-option v-for="l in ['R1','R2','R3','R4','R5']" :key="l" :label="l" :value="l" /></el-select>
          </el-form-item></el-col>
          <el-col :span="8"><el-form-item label="期限(天)"><el-input-number v-model="prodForm.term_days" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="起购金额"><el-input-number v-model="prodForm.min_amount" :min="1" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="预期收益下限%"><el-input-number v-model="prodForm.expected_return_low" :precision="2" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="预期收益上限%"><el-input-number v-model="prodForm.expected_return_high" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="描述"><el-input v-model="prodForm.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="prodDialog = false">取消</el-button>
        <el-button type="primary" @click="saveProduct" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fundApi, productApi } from '@/api/products'

const tab = ref('funds')
const loading = ref(false), loading2 = ref(false)
const saving = ref(false)

// === 基金 ===
const funds = ref([]), fundTotal = ref(0), fundPage = ref(1)
const fundDialog = ref(false), editingFund = ref(null)
const fundForm = reactive({ code:'', name:'', type:'hybrid', risk_level:'medium', nav:null, daily_return:null, annual_return_1y:null, manager_name:'', management_fee:null, description:'' })

const typeMap = { stock:'股票型', bond:'债券型', hybrid:'混合型', money:'货币型', index:'指数型', qdii:'QDII', fof:'FOF' }
const riskMap = { low:'低风险', medium_low:'中低风险', medium:'中等风险', medium_high:'中高风险', high:'高风险' }

function typeLabel(v) { return typeMap[v] || v }
function riskTag(v) { return { low:'success', medium_low:'', medium:'warning', medium_high:'danger', high:'danger' }[v] || 'info' }

async function fetchFunds() {
  loading.value = true
  try {
    const res = await fundApi.list({ page: fundPage.value, page_size: 15 })
    funds.value = res.data.items; fundTotal.value = res.data.total
  } finally { loading.value = false }
}

function openFundDialog(row) {
  editingFund.value = row || null
  if (row) Object.assign(fundForm, row)
  else Object.keys(fundForm).forEach(k => fundForm[k] = k === 'type' ? 'hybrid' : k === 'risk_level' ? 'medium' : null)
  fundDialog.value = true
}

async function saveFund() {
  saving.value = true
  try {
    const data = { ...fundForm }
    if (editingFund.value?.id) {
      await fundApi.update(editingFund.value.id, data)
      ElMessage.success('更新成功')
    } else {
      await fundApi.create(data)
      ElMessage.success('创建成功')
    }
    fundDialog.value = false
    fetchFunds()
  } catch { /* error handled by interceptor */ }
  finally { saving.value = false }
}

async function deleteFund(row) {
  await ElMessageBox.confirm(`确认删除基金「${row.name}」?`, '删除确认', { type: 'warning' })
  await fundApi.delete(row.id)
  ElMessage.success('删除成功')
  fetchFunds()
}

// === 理财产品 ===
const products = ref([]), prodTotal = ref(0), prodPage = ref(1)
const prodDialog = ref(false), editingProduct = ref(null)
const prodForm = reactive({ code:'', name:'', issuer:'', type:'fixed_income', risk_level:'R2', term_days:null, min_amount:10000, expected_return_low:null, expected_return_high:null, description:'' })

const pTypeMap = { fixed_income:'固定收益', structured:'结构性', net_value:'净值型', deposit:'存款类', insurance:'保险理财' }
function pTypeLabel(v) { return pTypeMap[v] || v }

async function fetchProducts() {
  loading2.value = true
  try {
    const res = await productApi.list({ page: prodPage.value, page_size: 15, status: 'all' })
    products.value = res.data.items; prodTotal.value = res.data.total
  } finally { loading2.value = false }
}

function openProductDialog(row) {
  editingProduct.value = row || null
  if (row) Object.assign(prodForm, row)
  else Object.keys(prodForm).forEach(k => prodForm[k] = null)
  prodDialog.value = true
}

async function saveProduct() {
  saving.value = true
  try {
    const data = { ...prodForm }
    if (editingProduct.value?.id) {
      await productApi.update(editingProduct.value.id, data)
      ElMessage.success('更新成功')
    } else {
      await productApi.create(data)
      ElMessage.success('创建成功')
    }
    prodDialog.value = false
    fetchProducts()
  } catch { /* handled */ }
  finally { saving.value = false }
}

async function deleteProduct(row) {
  await ElMessageBox.confirm(`确认删除产品「${row.name}」?`, '删除确认', { type: 'warning' })
  await productApi.delete(row.id)
  ElMessage.success('删除成功')
  fetchProducts()
}

onMounted(() => { fetchFunds(); fetchProducts() })
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.toolbar { margin-bottom: 8px; }
</style>
