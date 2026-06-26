<template>
  <el-container class="main-layout">
    <!-- 侧边栏 -->
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <span class="logo-icon">🏦</span>
        <span class="logo-text">智能理财顾问</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
      >
        <el-menu-item index="/">
          <el-icon><HomeFilled /></el-icon>
          <span>资产首页</span>
        </el-menu-item>
        <el-menu-item index="/advisor">
          <el-icon><ChatDotRound /></el-icon>
          <span>智能投顾</span>
        </el-menu-item>
        <el-menu-item index="/advisor/risk-test">
          <el-icon><Checked /></el-icon>
          <span>风险测评</span>
        </el-menu-item>
        <el-sub-menu index="products">
          <template #title>
            <el-icon><Goods /></el-icon>
            <span>产品超市</span>
          </template>
          <el-menu-item index="/funds">基金产品</el-menu-item>
          <el-menu-item index="/products">理财产品</el-menu-item>
        </el-sub-menu>
        <el-menu-item index="/portfolio">
          <el-icon><Wallet /></el-icon>
          <span>我的持仓</span>
        </el-menu-item>
        <el-menu-item index="/transactions">
          <el-icon><List /></el-icon>
          <span>交易记录</span>
        </el-menu-item>
        <el-menu-item index="/news">
          <el-icon><Reading /></el-icon>
          <span>市场资讯</span>
        </el-menu-item>
        <el-menu-item index="/news/education">
          <el-icon><Notebook /></el-icon>
          <span>投资者教育</span>
        </el-menu-item>
        <el-menu-item index="/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <span>数据看板</span>
        </el-menu-item>
        <el-sub-menu v-if="userStore.role === 'admin'" index="admin-group">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>后台管理</span>
          </template>
          <el-menu-item index="/admin">产品管理</el-menu-item>
          <el-menu-item index="/admin/news">资讯管理</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <!-- 主内容区 -->
    <el-container>
      <el-header class="topbar">
        <div class="topbar-left">
          <span class="welcome">欢迎，{{ userStore.userInfo?.username || '用户' }}</span>
        </div>
        <div class="topbar-right">
          <el-tag v-if="userStore.role" :type="roleTagType" size="small">
            {{ roleLabel }}
          </el-tag>
          <el-dropdown @command="handleCommand">
            <span class="user-dropdown">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="username">{{ userStore.userInfo?.username }}</span>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

const roleTagType = computed(() => {
  const map = { admin: 'danger', advisor: 'warning', investor: 'success' }
  return map[userStore.role] || 'info'
})

const roleLabel = computed(() => {
  const map = { admin: '管理员', advisor: '理财经理', investor: '投资者' }
  return map[userStore.role] || '用户'
})

function handleCommand(cmd) {
  if (cmd === 'logout') {
    userStore.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}
</script>

<style scoped>
.main-layout {
  min-height: 100vh;
}
.sidebar {
  background-color: #304156;
  overflow-y: auto;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid rgba(255,255,255,0.1);
}
.logo-icon {
  font-size: 24px;
  margin-right: 8px;
}
.logo-text {
  color: #fff;
  font-size: 16px;
  font-weight: bold;
}
.sidebar .el-menu {
  border-right: none;
}
.topbar {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e6e6e6;
  padding: 0 20px;
  height: 60px;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user-dropdown {
  display: flex;
  align-items: center;
  cursor: pointer;
  gap: 8px;
}
.main-content {
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}
</style>
