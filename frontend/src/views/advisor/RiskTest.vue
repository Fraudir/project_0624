<template>
  <div class="page-wrap">
    <h3 style="margin-bottom:16px">📋 风险偏好测评</h3>

    <!-- 测评题目 -->
    <el-card shadow="never" v-if="!completed">
      <el-steps :active="currentStep" finish-status="success" align-center style="margin-bottom:30px">
        <el-step v-for="i in questions.length" :key="i" :title="`第${i}题`" />
      </el-steps>

      <div v-if="questions.length > 0" class="question-card">
        <div class="q-number">Q{{ currentStep + 1 }} / {{ questions.length }}</div>
        <div class="q-text">{{ questions[currentStep].text }}</div>
        <el-radio-group v-model="answers[currentStep]" class="q-options">
          <el-radio v-for="opt in questions[currentStep].options" :key="opt.value" :value="opt.value" border>
            {{ opt.label }}
          </el-radio>
        </el-radio-group>
        <div class="q-actions">
          <el-button v-if="currentStep > 0" @click="currentStep--">上一题</el-button>
          <el-button type="primary" @click="nextStep" :disabled="!answers[currentStep]">
            {{ currentStep < questions.length - 1 ? '下一题' : '提交测评' }}
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 测评结果 -->
    <el-card shadow="never" v-else v-loading="submitting">
      <el-result :icon="resultIcon" :title="result.risk_label">
        <template #sub-title>
          <p>您的风险测评得分：<strong>{{ result.score }}</strong> / 100</p>
          <p style="color:#606266;margin-top:8px">{{ result.description }}</p>
        </template>
        <template #extra>
          <el-descriptions :column="2" border style="margin-bottom:16px">
            <el-descriptions-item label="股票类">{{ result.suggested_allocation?.stock || 0 }}%</el-descriptions-item>
            <el-descriptions-item label="债券类">{{ result.suggested_allocation?.bond || 0 }}%</el-descriptions-item>
            <el-descriptions-item label="货币类">{{ result.suggested_allocation?.money || 0 }}%</el-descriptions-item>
            <el-descriptions-item label="其他">{{ result.suggested_allocation?.other || 0 }}%</el-descriptions-item>
          </el-descriptions>
          <el-button type="primary" @click="$router.push('/advisor')">去智能投顾</el-button>
          <el-button @click="retry">重新测评</el-button>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { advisorApi } from '@/api/advisor'

const questions = ref([])
const answers = ref([])
const currentStep = ref(0)
const completed = ref(false)
const submitting = ref(false)
const result = ref({})

const resultIcon = computed(() => {
  const level = result.value.risk_level
  if (level === 'conservative' || level === 'moderate') return 'success'
  if (level === 'balanced') return 'warning'
  return 'error'
})

function nextStep() {
  if (currentStep.value < questions.value.length - 1) {
    currentStep.value++
  } else {
    submit()
  }
}

async function submit() {
  submitting.value = true
  try {
    const payload = {
      answers: answers.value.map((ans, i) => ({
        question_id: questions.value[i].id,
        answer: ans,
      })),
    }
    const res = await advisorApi.submitRiskAssessment(payload)
    result.value = res.data
    completed.value = true
    ElMessage.success('测评完成')
  } catch {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

function retry() {
  completed.value = false
  currentStep.value = 0
  answers.value = questions.value.map(() => '')
}

onMounted(async () => {
  // 先检查是否已有测评
  try {
    const res = await advisorApi.getRiskProfile()
    if (res.data) {
      result.value = res.data
      completed.value = true
      return
    }
  } catch { /* 未测评 */ }

  const res = await advisorApi.getRiskQuestions()
  questions.value = res.data
  answers.value = questions.value.map(() => '')
})
</script>

<style scoped>
.page-wrap { max-width: 700px; margin: 0 auto; }
.question-card { padding: 20px 0; }
.q-number { color: #909399; font-size: 14px; margin-bottom: 12px; }
.q-text { font-size: 20px; font-weight: 600; margin-bottom: 24px; color: #303133; }
.q-options { display: flex; flex-direction: column; gap: 12px; }
.q-options .el-radio { margin-right: 0; padding: 12px 16px; width: 100%; }
.q-actions { margin-top: 24px; display: flex; justify-content: flex-end; gap: 12px; }
</style>
