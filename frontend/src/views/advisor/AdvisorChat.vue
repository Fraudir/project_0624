<template>
  <div class="page-placeholder">
    <el-result icon="info" title="智能投顾" sub-title="将在第三阶段实现">
      <template #extra>
        <el-button type="primary" @click="$router.push('/advisor/risk-test')">先去风险测评</el-button>
      </template>
    </el-result>
  </div>
</template>
