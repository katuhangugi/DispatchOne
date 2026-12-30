import { createRouter, createWebHashHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import AdminView from '../views/AdminView.vue'
import DriverAppView from '../views/DriverAppView.vue'

const routes = [
  {
    path: '/driver',
    name: 'DriverApp',
    component: DriverAppView,
    meta: { public: true, title: '司机工作台 — DispatchOne' }
  },
  {
    path: '/',
    redirect: () => {
      const token = localStorage.getItem('token')
      const user = JSON.parse(localStorage.getItem('user') || 'null')
      if (!token || !user) return '/login'
      return '/admin'
    }
  },
  {
    path: '/login',
    name: 'Login',
    component: LoginView,
    meta: { public: true, title: '管理员登录 — DispatchOne 智慧物流管理中台' }
  },
  {
    path: '/register',
    redirect: '/login'
  },
  // 统一管理员工作空间：全功能都在 Admin 下
  {
    path: '/admin',
    name: 'Admin',
    component: AdminView,
    meta: {
      requiresAuth: true,
      title: 'DispatchOne 管理控制台'
    }
  },
  // 兼容旧路径，直接映射到统一管理控制台对应模块
  {
    path: '/dispatch',
    redirect: () => ({ path: '/admin', query: { tab: 'dispatch_pool' } })
  },
  {
    path: '/finance',
    redirect: () => ({ path: '/admin', query: { tab: 'commission' } })
  },
  {
    path: '/management',
    redirect: () => ({ path: '/admin', query: { tab: 'mgmt_cockpit' } })
  },
  {
    path: '/workstation',
    redirect: () => '/admin'
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/admin'
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  if (to.meta.title) {
    document.title = to.meta.title
  }

  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')

  // 必须登录的受保护路由
  if (to.meta.requiresAuth) {
    if (!token || !user) {
      return next({ name: 'Login' })
    }
    return next()
  }

  // 已登录用户访问登录页直接导向管理员控制台
  if (to.name === 'Login' && token && user) {
    return next('/admin')
  }

  next()
})

export default router
