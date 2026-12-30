<template>
  <div class="role-workspace-layout">
    <!-- 财务结算中心专属侧边栏 -->
    <aside class="role-sidebar">
      <div class="sidebar-header">
        <div class="sidebar-portal-icon finance-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="1" x2="12" y2="23"></line>
            <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>
          </svg>
        </div>
        <div>
          <div class="sidebar-portal-title">财务结算中心</div>
          <div class="sidebar-portal-subtitle">运费计提与对账核销</div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'commission' }"
          @click="activeTab = 'commission'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="12" y1="1" x2="12" y2="23"></line>
              <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>
            </svg>
            司机计提单价与流水
          </span>
          <span class="nav-badge badge-green">纸箱32/木架22</span>
        </button>

        <button
          class="sidebar-nav-item"
          :class="{ active: activeTab === 'settlement' }"
          @click="activeTab = 'settlement'"
        >
          <span class="nav-label-box">
            <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
              <polyline points="22 4 12 14.01 9 11.01"></polyline>
            </svg>
            客户月结对账单审核
          </span>
          <span class="nav-badge badge-amber">待核销</span>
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
import CommissionLedger from '../components/workstation/CommissionLedger.vue'
import SettlementAudit from '../components/workstation/SettlementAudit.vue'

const activeTab = ref('commission')

const activeComponent = computed(() => {
  switch (activeTab.value) {
    case 'commission': return CommissionLedger
    case 'settlement': return SettlementAudit
    default: return CommissionLedger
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

.finance-icon {
  background: #ecfdf5;
  color: #059669;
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
  background: #059669;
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

.badge-green {
  background: var(--success);
  color: #ffffff;
}

.badge-amber {
  background: var(--warning);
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
