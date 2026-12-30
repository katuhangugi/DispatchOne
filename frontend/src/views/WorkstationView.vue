<template>
  <div class="workstation-layout">
    <div class="workstation-body">
      <!-- 侧边栏导航 -->
      <Sidebar :current-tab="activeTab" @select-tab="handleSelectTab" />

      <!-- 主工作区内容 -->
      <main class="workstation-content">
        <transition name="fade-fast" mode="out-in">
          <component :is="currentTabComponent" />
        </transition>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import Sidebar from '../components/workstation/Sidebar.vue'
import DispatchPool from '../components/workstation/DispatchPool.vue'
import WaybillGrouping from '../components/workstation/WaybillGrouping.vue'
import ExcelImport from '../components/workstation/ExcelImport.vue'
import StrategyConfig from '../components/workstation/StrategyConfig.vue'
import CommissionLedger from '../components/workstation/CommissionLedger.vue'
import SettlementAudit from '../components/workstation/SettlementAudit.vue'
import Cockpit from '../components/workstation/Cockpit.vue'
import Leaderboard from '../components/workstation/Leaderboard.vue'
import UserRbac from '../components/workstation/UserRbac.vue'
import AuditLog from '../components/workstation/AuditLog.vue'
import CustomerAddressPool from '../components/workstation/CustomerAddressPool.vue'
import VehicleMonitor from '../components/workstation/VehicleMonitor.vue'
import SettlementLog from '../components/workstation/SettlementLog.vue

const activeTab = ref('dispatch_pool')

const currentTabComponent = computed(() => {
  switch (activeTab.value) {
    case 'dispatch_pool': return DispatchPool
    case 'kefu': return WaybillGrouping
    case 'excel': return ExcelImport
    case 'strategy': return StrategyConfig
    case 'commission': return CommissionLedger
    case 'settlement': return SettlementAudit
    case 'mgmt_cockpit': return Cockpit
    case 'leaderboard': return Leaderboard
    case 'user_rbac': return UserRbac
    case 'audit_log': return AuditLog
    case 'customers': return CustomerAddressPool
    case 'vehicles': return VehicleMonitor
    case 'settlement_log': return SettlementLog
    default: return DispatchPool
  }
})

function handleSelectTab(tab) {
  activeTab.value = tab
}
</script>

<style scoped>
.workstation-layout {
  min-height: calc(100vh - 86px);
  display: flex;
  flex-direction: column;
}

.workstation-body {
  display: flex;
  flex: 1;
}

.workstation-content {
  flex: 1;
  padding: 24px;
  background: var(--slate-100);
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

