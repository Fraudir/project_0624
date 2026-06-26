<template>
  <div class="page-wrap">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">+ 新增文章</el-button>
    </div>
    <el-table :data="articles" stripe v-loading="loading" style="margin-top:12px">
      <el-table-column prop="title" label="标题" min-width="200" />
      <el-table-column label="分类" width="100">
        <template #default="{row}"><el-tag :type="tagMap[row.category]" size="small">{{ catMap[row.category] }}</el-tag></template>
      </el-table-column>
      <el-table-column label="推荐" width="60">
        <template #default="{row}">{{ row.is_featured ? '⭐' : '-' }}</template>
      </el-table-column>
      <el-table-column prop="view_count" label="浏览" width="70" />
      <el-table-column label="时间" width="110">
        <template #default="{row}">{{ row.created_at?.slice(0,10) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{row}">
          <el-button size="small" type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button size="small" type="danger" link @click="delArticle(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-if="total>0" v-model:current-page="page" :page-size="15" :total="total"
      layout="total, prev, pager, next" @current-change="fetchList" style="margin-top:16px;justify-content:center" />

    <!-- 编辑弹窗 -->
    <el-dialog v-model="dialog" :title="editing?.id ? '编辑文章' : '新增文章'" width="700px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="摘要"><el-input v-model="form.summary" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="内容"><el-input v-model="form.content" type="textarea" :rows="6" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="分类">
              <el-select v-model="form.category" style="width:100%">
                <el-option v-for="(v,k) in catMap" :key="k" :label="v" :value="k" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源"><el-input v-model="form.source" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="推荐">
          <el-switch v-model="form.is_featured" active-text="推荐" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog=false">取消</el-button>
        <el-button type="primary" @click="saveArticle" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { articleApi } from '@/api/articles'

const loading = ref(false), saving = ref(false), dialog = ref(false), editing = ref(null)
const articles = ref([]), total = ref(0), page = ref(1)

const form = reactive({ title:'', content:'', summary:'', category:'market', source:'', is_featured:false })

const catMap = { market:'市场分析', fund:'基金动态', education:'投资者教育', policy:'政策解读', notice:'通知公告' }
const tagMap = { market:'', fund:'success', education:'warning', policy:'danger', notice:'info' }

async function fetchList() {
  loading.value = true
  try {
    const res = await articleApi.list({ page: page.value, page_size: 15 })
    articles.value = res.data.items; total.value = res.data.total
  } finally { loading.value = false }
}

function openDialog(row) {
  editing.value = row || null
  if (row) Object.assign(form, row)
  else Object.keys(form).forEach(k => form[k] = k==='category'?'market':k==='is_featured'?false:null)
  dialog.value = true
}

async function saveArticle() {
  saving.value = true
  try {
    if (editing.value?.id) {
      await articleApi.update(editing.value.id, form)
      ElMessage.success('更新成功')
    } else {
      await articleApi.create(form)
      ElMessage.success('创建成功')
    }
    dialog.value = false; fetchList()
  } finally { saving.value = false }
}

async function delArticle(row) {
  await ElMessageBox.confirm('确认删除？', '删除', { type: 'warning' })
  await articleApi.delete(row.id)
  ElMessage.success('已删除')
  fetchList()
}

onMounted(fetchList)
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.toolbar { margin-bottom: 8px; }
</style>
