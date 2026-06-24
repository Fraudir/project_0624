import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { title: '登录', guest: true }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/Register.vue'),
    meta: { title: '注册', guest: true }
  },
  {
    path: '/',
    component: () => import('@/views/home/Home.vue'),
    children: [
      {
        path: '',
        name: 'Home',
        component: () => import('@/views/home/Index.vue'),
        meta: { title: '资产首页', requiresAuth: true }
      },
      {
        path: 'advisor',
        name: 'Advisor',
        component: () => import('@/views/advisor/AdvisorChat.vue'),
        meta: { title: '智能投顾', requiresAuth: true }
      },
      {
        path: 'advisor/risk-test',
        name: 'RiskTest',
        component: () => import('@/views/advisor/RiskTest.vue'),
        meta: { title: '风险测评', requiresAuth: true }
      },
      {
        path: 'funds',
        name: 'FundList',
        component: () => import('@/views/products/FundList.vue'),
        meta: { title: '基金超市' }
      },
      {
        path: 'products',
        name: 'ProductList',
        component: () => import('@/views/products/ProductList.vue'),
        meta: { title: '理财产品' }
      },
      {
        path: 'portfolio',
        name: 'Portfolio',
        component: () => import('@/views/portfolio/Holdings.vue'),
        meta: { title: '我的持仓', requiresAuth: true }
      },
      {
        path: 'transactions',
        name: 'Transactions',
        component: () => import('@/views/portfolio/Transactions.vue'),
        meta: { title: '交易记录', requiresAuth: true }
      },
      {
        path: 'news',
        name: 'NewsList',
        component: () => import('@/views/news/NewsList.vue'),
        meta: { title: '市场资讯' }
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/Dashboard.vue'),
        meta: { title: '数据看板', requiresAuth: true }
      },
      {
        path: 'admin',
        name: 'Admin',
        component: () => import('@/views/admin/ProductManage.vue'),
        meta: { title: '后台管理', requiresAuth: true, requiresAdmin: true }
      },
    ]
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next) => {
  document.title = to.meta.title ? `${to.meta.title} - 智能理财顾问` : '智能理财顾问'

  const userStore = useUserStore()

  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else if (to.meta.guest && userStore.isLoggedIn) {
    next({ name: 'Home' })
  } else if (to.meta.requiresAdmin && userStore.userInfo?.role !== 'admin') {
    next({ name: 'Home' })
  } else {
    next()
  }
})

export default router
