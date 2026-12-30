<template>
  <header v-if="showHeader" class="main-navbar">
    <!-- 左侧品牌 Logo -->
    <div class="nav-left">
      <router-link :to="authStore.userHomeRoute" class="brand-lockup" title="DispatchOne 智能全域物流调度中台">
        <img :src="logoImg" alt="DispatchOne Logo" class="brand-logo-img" />
      </router-link>
    </div>

    <!-- 右侧登录员工简洁卡与安全退出 -->
    <div class="nav-right">
      <div class="user-profile-badge">
        <div class="user-avatar theme-admin">
          {{ avatarInitial }}
        </div>
        <div class="user-meta">
          <span class="user-name">{{ authStore.user?.real_name || authStore.user?.username || '系统管理员' }}</span>
          <span class="user-role-label">{{ authStore.roleName }}</span>
        </div>
      </div>

      <button class="nav-logout-btn" @click="handleLogout" title="退出安全登录">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path>
          <polyline points="16 17 21 12 16 7"></polyline>
          <line x1="21" y1="12" x2="9" y2="12"></line>
        </svg>
        <span>安全退出</span>
      </button>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import logoImg from '../../assets/dispatchone_logo.png'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

// 仅在已登录的业务页面展示顶栏（登录与开户页不展示任何调试杂质）
const showHeader = computed(() => {
  return route.name !== 'Login' && authStore.isAuthenticated
})

const avatarInitial = computed(() => {
  const name = authStore.user?.real_name || authStore.user?.username || '管'
  return name.slice(-1)
})

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.main-navbar {
  height: 58px;
  background: #ffffff;
  border-bottom: 1px solid var(--slate-200);
  padding: 0 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.04);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: center;
}

.brand-lockup {
  display: flex;
  align-items: center;
  text-decoration: none;
  cursor: pointer;
  transition: opacity 0.15s ease;
}

.brand-lockup:hover {
  opacity: 0.9;
}

.brand-logo-img {
  height: 38px;
  width: auto;
  max-width: 220px;
  object-fit: contain;
  display: block;
}

/* 右侧员工卡片 */
.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-profile-badge {
  display: flex;
  align-items: center;
  gap: 9px;
  background: #f8fafc;
  padding: 4px 12px 4px 5px;
  border-radius: 24px;
  border: 1px solid var(--slate-200);
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 700;
}

.user-avatar.theme-admin {
  background: #0f172a;
}

.user-meta {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--slate-800);
  line-height: 1.2;
}

.user-role-label {
  font-size: 11px;
  color: var(--slate-500);
  line-height: 1.2;
}

.nav-logout-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--slate-600);
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-md);
  background: #ffffff;
  cursor: pointer;
  transition: all 0.15s ease;
}

.nav-logout-btn:hover {
  background: #fef2f2;
  border-color: #fecaca;
  color: #dc2626;
}
</style>
