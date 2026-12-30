<template>
  <div class="role-workspace-layout">
    <!-- 调度中心专属侧边栏 -->
    <aside class="role-sidebar">
      <div class="sidebar-header">
        <div class="sidebar-portal-icon dispatch-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect>
            <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path>
          </svg>
        </div>
        <div>
          <div class="sidebar-portal-title">干支线调度中心</div>
          <div class="sidebar-portal-subtitle">排车派工与运力流转</div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'dispatch_pool' }"
          @click="activeTab = 'dispatch_pool'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect>
              <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path>
            </svg>
            待调度池正序管理
          </span>
          <span class="nav-badge badge-red">{{ dispatchStore.totalPendingCount }}</span>
        </button>

        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'kefu' }"
          @click="activeTab = 'kefu'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
              <polyline points="14 2 14 8 20 8"></polyline>
              <line x1="16" y1="13" x2="8" y2="13"></line>
              <line x1="16" y1="17" x2="8" y2="17"></line>
            </svg>
            我的今日开单批次 · 按发货人/客户归组
          </span>
          <span class="nav-badge">18票</span>
        </button>

        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'excel' }"
          @click="activeTab = 'excel'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
              <polyline points="14 2 14 8 20 8"></polyline>
              <line x1="8" y1="13" x2="16" y2="13"></line>
              <line x1="8" y1="17" x2="16" y2="17"></line>
            </svg>
            Excel 批量排车导入
          </span>
          <span class="nav-badge badge-blue">导入</span>
        </button>

        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'strategy' }"
          @click="activeTab = 'strategy'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="3"></circle>
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
            </svg>
            自动派工策略配置
          </span>
        </button>
        <button class="sidebar-nav-item" :class="{ active: activeTab === 'customers' }" @click="activeTab = 'customers'"><span class="nav-label-box">▦ 客户 / 地址池</span><span class="nav-badge">基础资料</span></button>
        <button class="sidebar-nav-item" :class="{ active: activeTab === 'vehicles' }" @click="activeTab = 'vehicles'"><span class="nav-label-box">◉ 车辆监控</span><span class="nav-badge badge-blue">GPS</span></button>
        <button class="sidebar-nav-item" :class="{ active: activeTab === 'settlement_log' }" @click="activeTab = 'settlement_log'"><span class="nav-label-box">≡ 销账同步日志</span></button>      </nav>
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
import { useDispatchStore } from '../stores/dispatch'
import DispatchPool from '../components/workstation/DispatchPool.vue'
import WaybillGrouping from '../components/workstation/WaybillGrouping.vue'
import ExcelImport from '../components/workstation/ExcelImport.vue'
import StrategyConfig from '../components/workstation/StrategyConfig.vue'
import CustomerAddressPool from '../components/workstation/CustomerAddressPool.vue'
import VehicleMonitor from '../components/workstation/VehicleMonitor.vue'
import SettlementLog from '../components/workstation/SettlementLog.vue'

const dispatchStore = useDispatchStore()
const activeTab = ref('dispatch_pool')

const activeComponent = computed(() => {
  switch (activeTab.value) {
    case 'dispatch_pool': return DispatchPool
    case 'kefu': return WaybillGrouping
    case 'excel': return ExcelImport
    case 'strategy': return StrategyConfig
    case 'customers': return CustomerAddressPool
    case 'vehicles': return VehicleMonitor
    case 'settlement_log': return SettlementLog
    default: return DispatchPool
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

.dispatch-icon {
  background: #eff6ff;
  color: #1d4ed8;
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
  background: var(--primary);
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

.badge-red {
  background: var(--danger);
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


