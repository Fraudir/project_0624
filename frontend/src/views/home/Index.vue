<template>
  <div class="home-page">
    <el-row :gutter="20">
      <el-col :span="6" v-for="card in cards" :key="card.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>📈 资产趋势</template>
          <div class="chart-placeholder">图表将在数据可视化阶段实现</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>📊 快速入口</template>
          <el-button type="primary" size="large" style="width:100%;margin-bottom:12px" @click="$router.push('/advisor')">
            智能投顾咨询
          </el-button>
          <el-button size="large" style="width:100%;margin-bottom:12px" @click="$router.push('/advisor/risk-test')">
            风险偏好测评
          </el-button>
          <el-button size="large" style="width:100%" @click="$router.push('/funds')">
            浏览基金产品
          </el-button>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
const cards = [
  { label: '总资产（元）', value: '--' },
  { label: '累计收益（元）', value: '--' },
  { label: '昨日收益（元）', value: '--' },
  { label: '持仓产品（个）', value: '--' },
]
</script>

<style scoped>
.stat-card { text-align: center; }
.stat-value { font-size: 24px; font-weight: bold; color: #303133; }
.stat-label { font-size: 13px; color: #909399; margin-top: 8px; }
.chart-placeholder {
  height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
  background: #fafafa;
  border-radius: 8px;
}
</style>
