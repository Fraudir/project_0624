<template>
  <div class="page-wrap">
    <!-- 资产概览卡片 -->
    <el-row :gutter="20">
      <el-col :span="6" v-for="c in cards" :key="c.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :class="c.color">{{ c.icon }} {{ c.value }}</div>
          <div class="stat-label">{{ c.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区 -->
    <el-row :gutter="20" style="margin-top:20px">
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>📈 资产趋势</template>
          <div ref="trendChart" style="height:340px"></div>
          <el-empty v-if="!hasData" description="暂无持仓数据" :image-size="60" />
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="hover">
          <template #header>🍩 资产配置</template>
          <div ref="pieChart" style="height:340px"></div>
          <el-empty v-if="!hasData" description="暂无持仓数据" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:20px">
      <el-col :span="14">
        <el-card shadow="hover">
          <template #header>🎯 风险雷达</template>
          <div ref="radarChart" style="height:300px"></div>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="hover">
          <template #header>📊 活动概览</template>
          <div class="activity-box">
            <div class="act-item">
              <span class="act-num">{{ activity.advice_count }}</span>
              <span class="act-lbl">投顾咨询次数</span>
            </div>
            <div class="act-item">
              <span class="act-num">{{ activity.transaction_count }}</span>
              <span class="act-lbl">交易记录数</span>
            </div>
            <div class="act-item">
              <span class="act-num">{{ asset.holdings_count }}</span>
              <span class="act-lbl">持仓产品数</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import request from '@/api/index'

const trendChart = ref(null)
const pieChart = ref(null)
const radarChart = ref(null)

const asset = ref({ total_asset:0, total_return:0, return_rate:0, daily_return:0, holdings_count:0 })
const trendData = ref([])
const allocationData = ref([])
const radarData = ref([])
const activity = ref({ advice_count:0, transaction_count:0 })

const hasData = computed(() => asset.value.holdings_count > 0)

const cards = computed(() => [
  { label:'总资产(元)', value:'¥'+fmt(asset.value.total_asset), icon:'💰', color:'' },
  { label:'累计收益(元)', value:(asset.value.total_return>=0?'+':'')+'¥'+fmt(asset.value.total_return), icon:'📈', color:asset.value.total_return>=0?'up':'down' },
  { label:'今日收益(估)', value:'¥'+asset.value.daily_return, icon:'💵', color:'up' },
  { label:'持仓产品', value:asset.value.holdings_count, icon:'📦', color:'' },
])

function fmt(v) { return v!=null ? Number(v).toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2}) : '0.00' }

function initCharts() {
  if (!hasData.value) return

  // 趋势图
  if (trendChart.value) {
    const chart = echarts.init(trendChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left:50, right:20, top:20, bottom:30 },
      xAxis: { type: 'category', data: trendData.value.map(d=>d.date) },
      yAxis: { type: 'value' },
      series: [{
        data: trendData.value.map(d=>d.value),
        type: 'line',
        smooth: true,
        areaStyle: { color: 'rgba(64,158,255,0.15)' },
        itemStyle: { color: '#409EFF' },
      }]
    })
  }

  // 饼图
  if (pieChart.value && allocationData.value.length) {
    const chart = echarts.init(pieChart.value)
    const colors = ['#409EFF','#67C23A','#E6A23C','#F56C6C','#909399']
    chart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
      series: [{
        type: 'pie',
        radius: ['45%','75%'],
        data: allocationData.value.map((d,i)=>({...d, itemStyle:{color:colors[i%5]}})),
        label: { formatter: '{b}\n{d}%' },
      }]
    })
  }

  // 雷达图
  if (radarChart.value && radarData.value.length) {
    const chart = echarts.init(radarChart.value)
    chart.setOption({
      radar: {
        indicator: radarData.value.map(d=>({name:d.name, max:d.max})),
        shape: 'polygon',
        splitArea: { areaStyle: { color: ['rgba(64,158,255,0.05)','rgba(64,158,255,0.1)']} },
      },
      series: [{
        type: 'radar',
        data: [{ value: radarData.value.map(d=>d.value), name: '风险分布', areaStyle: { color: 'rgba(64,158,255,0.2)' } }],
      }]
    })
  }
}

onMounted(async () => {
  try {
    const res = await request.get('/dashboard/overview')
    const d = res.data
    asset.value = d.asset_overview
    trendData.value = d.trend_data
    allocationData.value = d.allocation_chart
    radarData.value = d.risk_radar
    activity.value = d.activity
  } catch { /* not logged in / no data */ }
  nextTick(initCharts)
})
</script>

<style scoped>
.page-wrap { max-width: 1200px; margin: 0 auto; }
.stat-card { text-align: center; }
.stat-value { font-size: 22px; font-weight: bold; }
.stat-label { font-size: 13px; color: #909399; margin-top: 8px; }
.up { color: #e4393c; }
.down { color: #1ca01c; }
.activity-box { display: flex; justify-content: space-around; padding: 20px 0; }
.act-item { text-align: center; }
.act-num { font-size: 28px; font-weight: bold; color: #409EFF; display: block; }
.act-lbl { font-size: 13px; color: #909399; margin-top: 8px; }
</style>
