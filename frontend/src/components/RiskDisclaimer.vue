<template>
  <el-alert
    type="warning"
    :title="title"
    :description="description"
    show-icon
    :closable="false"
    class="risk-disclaimer"
  />
</template>

<script setup>
defineProps({
  title: {
    type: String,
    default: '⚠️ 风险提示',
  },
  description: {
    type: String,
    default: '投资有风险，入市需谨慎。本系统提供的投资建议仅供参考，不构成投资承诺。预期收益基于历史数据测算，不代表未来表现。请在投资前仔细阅读产品说明书和风险揭示书。',
  },
})
</script>

<style scoped>
.risk-disclaimer {
  margin: 16px 0;
  border-left: 4px solid #E6A23C;
}
</style>
