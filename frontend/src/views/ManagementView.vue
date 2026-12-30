<template>
  <div class="role-workspace-layout">
    <!-- 经营管理层专属侧边栏 -->
    <aside class="role-sidebar">
      <div class="sidebar-header">
        <div class="sidebar-portal-icon mgmt-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="7" height="9"></rect>
            <rect x="14" y="3" width="7" height="5"></rect>
            <rect x="14" y="12" width="7" height="9"></rect>
            <rect x="3" y="16" width="7" height="5"></rect>
          </svg>
        </div>
        <div>
          <div class="sidebar-portal-title">运营总经办</div>
          <div class="sidebar-portal-subtitle">经营决策与效能总控</div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'mgmt_cockpit' }"
          @click="activeTab = 'mgmt_cockpit'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="3" width="7" height="9"></rect>
              <rect x="14" y="3" width="7" height="5"></rect>
              <rect x="14" y="12" width="7" height="9"></rect>
              <rect x="3" y="16" width="7" height="5"></rect>
            </svg>
            高管总控驾驶舱
          </span>
          <span class="nav-badge badge-blue">KPI</span>
        </button>

        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'leaderboard' }"
          @click="activeTab = 'leaderboard'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"></path>
              <path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"></path>
              <path d="M4 22h16"></path>
              <path d="M10 14.66V17c0 .55-.45 1-1 1H7c-.55 0-1-.45-1-1v-2.34"></path>
              <path d="M14 14.66V17c0 .55.45 1 1 1h2c.55 0 1-.45 1-1v-2.34"></path>
              <path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"></path>
            </svg>
            车队人效排行榜
          </span>
        </button>
      </nav>
    </aside>

    <!-- 主工作区内容 -->
    <main class="role-main-content">
      <transition name="fade-fast" mode="out-in">
        <component :is="activeComponent" />
      </transition>
    </main>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import Cockpit from '../components/workstation/Cockpit.vue'
import Leaderboard from '../components/workstation/Leaderboard.vue'

const activeTab = ref('mgmt_cockpit')

const activeComponent = computed(() => {
  switch (activeTab.value) {
    case 'mgmt_cockpit': return Cockpit
    case 'leaderboard': return Leaderboard
    default: return Cockpit
  }
})
</script>

<style scoped>
.role-workspace-layout {
  display: flex;
  min-height: calc(100vh - 56px);
  background: var(--slate-100);
}

.role-sidebar {
  width: 240px;
  background: #ffffff;
  border-right: 1px solid var(--slate-200);
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px 16px;
  border-bottom: 1px solid var(--slate-100);
  margin-bottom: 12px;
}

.sidebar-portal-icon {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.mgmt-icon {
  background: #fef3c7;
  color: #d97706;
}

.sidebar-portal-title {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--slate-900);
}

.sidebar-portal-subtitle {
  font-size: 11px;
  color: var(--slate-500);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sidebar-nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  color: var(--slate-700);
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s ease;
  text-align: left;
}

.sidebar-nav-item:hover {
  background: var(--slate-100);
  color: var(--slate-900);
}

.sidebar-nav-item.active {
  background: #d97706;
  color: #ffffff;
}

.nav-label-box {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nav-svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.nav-badge {
  font-size: 10.5px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--slate-100);
  color: var(--slate-600);
}

.sidebar-nav-item.active .nav-badge {
  background: rgba(255, 255, 255, 0.2);
  color: #ffffff;
}

.badge-blue {
  background: var(--primary);
  color: #ffffff;
}

.role-main-content {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
}

.fade-fast-enter-active,
.fade-fast-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.fade-fast-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.fade-fast-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
