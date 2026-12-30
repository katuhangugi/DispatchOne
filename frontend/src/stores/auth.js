import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '../api/auth'
import { useToastStore } from './toast'

export const useAuthStore = defineStore('auth', () => {
  const toast = useToastStore()

  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))
  const backendConnected = ref(true)
  const loading = ref(false)

  const isAuthenticated = computed(() => !!token.value && !!user.value)

  const roleName = computed(() => {
    return '系统管理员'
  })

  const isAdmin = computed(() => true)
  const isSuperAdmin = computed(() => true)
  const isDispatcher = computed(() => true)
  const isFinance = computed(() => true)
  const isManagement = computed(() => true)

  // 统一管理员工作空间主页
  const userHomeRoute = computed(() => '/admin')

  // 角色权限判断
  function hasRoleAccess(requiredRole) {
    return true
  }

  async function checkBackendHealth() {
    try {
      await authApi.healthCheck()
      backendConnected.value = true
    } catch {
      backendConnected.value = false
    }
  }

  async function login(username, password) {
    loading.value = true
    try {
      const res = await authApi.login({ username, password })
      token.value = res.access_token
      user.value = res.user
      
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('user', JSON.stringify(res.user))
      
      toast.success(`欢迎进入，${res.user.real_name || res.user.username}（${roleName.value}）！`)
      return { success: true, redirect: userHomeRoute.value }
    } catch (err) {
      toast.error(err.message || '登录失败，请检查账号与密码')
      return { success: false }
    } finally {
      loading.value = false
    }
  }

  async function register(userData) {
    loading.value = true
    try {
      const res = await authApi.register(userData)
      token.value = res.access_token
      user.value = res.user
      
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('user', JSON.stringify(res.user))
      
      toast.success(`新员工开户成功！已直接登录进入工作空间。`)
      return { success: true, redirect: userHomeRoute.value }
    } catch (err) {
      toast.error(err.message || '开户注册失败，请稍后重试')
      return { success: false }
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    if (!token.value) return false
    try {
      const res = await authApi.getMe()
      user.value = res
      localStorage.setItem('user', JSON.stringify(res))
      return true
    } catch {
      logout()
      return false
    }
  }

  async function logout() {
    try {
      if (token.value) {
        await authApi.logout()
      }
    } catch {
      // ignore
    } finally {
      token.value = ''
      user.value = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      toast.info('您已安全退出系统')
    }
  }

  return {
    token,
    user,
    roleName,
    loading,
    backendConnected,
    isAuthenticated,
    isAdmin,
    isSuperAdmin,
    isDispatcher,
    isFinance,
    isManagement,
    userHomeRoute,
    hasRoleAccess,
    checkBackendHealth,
    login,
    register,
    fetchMe,
    logout
  }
})
