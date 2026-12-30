<template>
  <div class="role-workspace-layout">
    <!-- 管理员专属全功能中台侧边栏 -->
    <aside class="role-sidebar">
      <div class="sidebar-header">
        <div class="sidebar-portal-icon admin-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
          </svg>
        </div>
        <div>
          <div class="sidebar-portal-title">DispatchOne</div>
          <div class="sidebar-portal-subtitle">业务控制台</div>
        </div>
      </div>

      <div class="sidebar-scrollable-nav">
        <!-- 分组 1: 调度作业 -->
        <div class="menu-category-block">
          <div class="menu-category-header">调度管理</div>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'order_capture' }"
            @click="switchTab('order_capture')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
              订单抓取
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'dispatch_pool' }"
            @click="switchTab('dispatch_pool')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect>
                <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path>
              </svg>
              调度派工
            </span>
            <span class="nav-badge badge-red" v-if="dispatchStore.totalPendingCount > 0">{{ dispatchStore.totalPendingCount }}</span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'driver_bindings' }"
            @click="switchTab('driver_bindings')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
                <circle cx="8.5" cy="7" r="4"></circle>
                <line x1="20" y1="8" x2="20" y2="14"></line>
                <line x1="23" y1="11" x2="17" y2="11"></line>
              </svg>
              司机规则
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'customers' }"
            @click="switchTab('customers')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                <circle cx="12" cy="10" r="3"></circle>
              </svg>
              地址管理
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'kefu' }"
            @click="switchTab('kefu')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14 2 14 8 20 8"></polyline>
                <line x1="16" y1="13" x2="8" y2="13"></line>
                <line x1="16" y1="17" x2="8" y2="17"></line>
              </svg>
              开单归组
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'excel' }"
            @click="switchTab('excel')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14 2 14 8 20 8"></polyline>
                <line x1="8" y1="13" x2="16" y2="13"></line>
                <line x1="8" y1="17" x2="16" y2="17"></line>
              </svg>
              Excel 导入
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'vehicles' }"
            @click="switchTab('vehicles')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="1" y="3" width="15" height="13"></rect>
                <polygon points="16 8 20 8 23 11 23 16 16 16 16 8"></polygon>
                <circle cx="5.5" cy="18.5" r="2.5"></circle>
                <circle cx="18.5" cy="18.5" r="2.5"></circle>
              </svg>
              车辆监控
            </span>
          </button>
        </div>

        <!-- 分组 2: 财务与报表 -->
        <div class="menu-category-block">
          <div class="menu-category-header">财务报表</div>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'commission' }"
            @click="switchTab('commission')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="12" y1="1" x2="12" y2="23"></line>
                <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>
              </svg>
              提成管理
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'report_center' }"
            @click="switchTab('report_center')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="18" y1="20" x2="18" y2="10"></line>
                <line x1="12" y1="20" x2="12" y2="4"></line>
                <line x1="6" y1="20" x2="6" y2="14"></line>
              </svg>
              报表中心
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'settlement' }"
            @click="switchTab('settlement')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                <polyline points="22 4 12 14.01 9 11.01"></polyline>
              </svg>
              对账审核
            </span>
          </button>
        </div>

        <!-- 分组 3: 运营统计 -->
        <div class="menu-category-block">
          <div class="menu-category-header">运营统计</div>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'mgmt_cockpit' }"
            @click="switchTab('mgmt_cockpit')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="3" width="7" height="9"></rect>
                <rect x="14" y="3" width="7" height="5"></rect>
                <rect x="14" y="12" width="7" height="9"></rect>
                <rect x="3" y="16" width="7" height="5"></rect>
              </svg>
              运营看板
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'leaderboard' }"
            @click="switchTab('leaderboard')"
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
              人效排行
            </span>
          </button>
        </div>

        <!-- 分组 4: 系统配置 -->
        <div class="menu-category-block">
          <div class="menu-category-header">系统设置</div>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'admin_users' }"
            @click="switchTab('admin_users')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
                <circle cx="9" cy="7" r="4"></circle>
                <path d="M23 21v-2a4 4 0 0 0-3-3.87"></path>
                <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
              </svg>
              用户管理
            </span>
          </button>

          <button
            class="sidebar-nav-item"
            :class="{ active: activeTab === 'audit_log' }"
            @click="switchTab('audit_log')"
          >
            <span class="nav-label-box">
              <svg class="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
              </svg>
              操作日志
            </span>
          </button>
        </div>
      </div>
    </aside>

    <!-- 主工作区内容：全部业务视图在此无缝载入 -->
    <main class="role-main-content">
      <transition name="fade-fast" mode="out-in">
        <component :is="activeComponent" />
      </transition>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDispatchStore } from '../stores/dispatch'

import OrderCapture from '../components/workstation/OrderCapture.vue'
import DispatchPool from '../components/workstation/DispatchPool.vue'
import DriverBindings from '../components/workstation/DriverBindings.vue'
import ReportCenter from '../components/workstation/ReportCenter.vue'
import WaybillGrouping from '../components/workstation/WaybillGrouping.vue'
import ExcelImport from '../components/workstation/ExcelImport.vue'
import StrategyConfig from '../components/workstation/StrategyConfig.vue'
import CustomerAddressPool from '../components/workstation/CustomerAddressPool.vue'
import VehicleMonitor from '../components/workstation/VehicleMonitor.vue'
import SettlementLog from '../components/workstation/SettlementLog.vue'
import CommissionLedger from '../components/workstation/CommissionLedger.vue'
import SettlementAudit from '../components/workstation/SettlementAudit.vue'
import Cockpit from '../components/workstation/Cockpit.vue'
import Leaderboard from '../components/workstation/Leaderboard.vue'
import UserRbac from '../components/workstation/UserRbac.vue'
import AuditLog from '../components/workstation/AuditLog.vue'
const route = useRoute()
const router = useRouter()
const dispatchStore = useDispatchStore()

const requestedTab = route.query.tab
if (requestedTab === 'driver_terminal') {
  router.replace('/driver')
}
const activeTab = ref(requestedTab === 'driver_terminal' ? 'order_capture' : (requestedTab || 'order_capture'))

watch(() => route.query.tab, (newTab) => {
  if (newTab === 'driver_terminal') {
    router.replace('/driver')
    return
  }
  if (newTab) {
    activeTab.value = newTab
  }
})

function switchTab(tabKey) {
  if (tabKey === 'driver_terminal') {
    router.push('/driver')
    return
  }
  activeTab.value = tabKey
  router.replace({ query: { ...route.query, tab: tabKey } })
}

const activeComponent = computed(() => {
  switch (activeTab.value) {
    case 'order_capture': return OrderCapture
    case 'dispatch_pool': return DispatchPool
    case 'driver_bindings': return DriverBindings
    case 'report_center': return ReportCenter
    case 'kefu': return WaybillGrouping
    case 'excel': return ExcelImport
    case 'strategy': return StrategyConfig
    case 'customers': return CustomerAddressPool
    case 'vehicles': return VehicleMonitor
    case 'settlement_log': return SettlementLog
    case 'commission': return CommissionLedger
    case 'settlement': return SettlementAudit
    case 'mgmt_cockpit': return Cockpit
    case 'leaderboard': return Leaderboard
    case 'admin_users':
    case 'user_rbac': return UserRbac
    case 'audit_log': return AuditLog
    default: return OrderCapture
  }
})

onMounted(() => {
  if (route.query.tab === 'driver_terminal') {
    router.replace('/driver')
  } else if (route.query.tab) {
    activeTab.value = route.query.tab
  }
})
</script>

<style scoped>
.role-workspace-layout {
  display: flex;
  min-height: calc(100vh - 58px);
  background: var(--slate-100);
}

.role-sidebar {
  width: 260px;
  background: #ffffff;
  border-right: 1px solid var(--slate-200);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  height: calc(100vh - 58px);
  position: sticky;
  top: 58px;
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 18px;
  border-bottom: 1px solid var(--slate-100);
  background: #fafafa;
}

.sidebar-portal-icon {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.admin-icon {
  background: #1e293b;
  color: #38bdf8;
}

.sidebar-portal-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--slate-900);
}

.sidebar-portal-subtitle {
  font-size: 11px;
  color: var(--slate-500);
}

.sidebar-scrollable-nav {
  flex: 1;
  overflow-y: auto;
  padding: 12px 10px 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.menu-category-block {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.menu-category-header {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--slate-400);
  padding: 4px 10px 6px;
  letter-spacing: 0.5px;
}

.sidebar-nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: var(--radius-md);
  color: var(--slate-700);
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s ease;
  text-align: left;
  border: none;
  background: transparent;
  cursor: pointer;
}

.sidebar-nav-item:hover {
  background: var(--slate-100);
  color: var(--slate-900);
}

.sidebar-nav-item.active {
  background: #0f172a;
  color: #ffffff;
  font-weight: 600;
}

.sidebar-nav-item.active .nav-badge {
  background: rgba(255, 255, 255, 0.2);
  color: #ffffff;
}

.nav-label-box {
  display: flex;
  align-items: center;
  gap: 9px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.nav-svg {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}

.nav-emoji {
  font-size: 13px;
  line-height: 1;
}

.nav-badge {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 10px;
  background: var(--slate-100);
  color: var(--slate-600);
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
  white-space: nowrap;
}

.badge-red {
  background: #fee2e2;
  color: #dc2626;
}

.badge-blue {
  background: #dbeafe;
  color: #1e40af;
}

.badge-green {
  background: #dcfce7;
  color: #166534;
}

.badge-amber {
  background: #fef3c7;
  color: #b45309;
}

.badge-purple {
  background: #ede9fe;
  color: #6d28d9;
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
