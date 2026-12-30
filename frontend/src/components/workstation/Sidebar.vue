<template>
  <aside class="sidebar-panel">
    <!-- 业务调度模块 -->
    <template v-if="authStore.isDispatcher">
      <div class="menu-category-title">业务调度工作台</div>
      
      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'dispatch_pool' }"
        @click="$emit('select-tab', 'dispatch_pool')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect>
            <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path>
          </svg>
          待调度池管理
        </span>
        <span class="menu-badge-tag badge-danger-count">{{ dispatchStore.totalPendingCount }}</span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'kefu' }"
        @click="$emit('select-tab', 'kefu')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
            <polyline points="14 2 14 8 20 8"></polyline>
            <line x1="16" y1="13" x2="8" y2="13"></line>
            <line x1="16" y1="17" x2="8" y2="17"></line>
          </svg>
          我的今日开单批次 · 按发货人/客户归组
        </span>
        <span class="menu-badge-tag">18票</span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'excel' }"
        @click="$emit('select-tab', 'excel')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
            <polyline points="14 2 14 8 20 8"></polyline>
            <line x1="8" y1="13" x2="16" y2="13"></line>
            <line x1="8" y1="17" x2="16" y2="17"></line>
          </svg>
          Excel 批量导入
        </span>
        <span class="menu-badge-tag badge-primary-tag">导入</span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'strategy' }"
        @click="$emit('select-tab', 'strategy')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="3"></circle>
            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
          </svg>
          自动派工策略配置
        </span>
      </button>
    </template>

      <button class="sidebar-menu-btn" :class="{ active: currentTab === 'customers' }" @click="$emit('select-tab', 'customers')">
        <span class="left-label">▦ 客户 / 地址池</span><span class="menu-badge-tag badge-warning-tag">基础资料</span>
      </button>
      <button class="sidebar-menu-btn" :class="{ active: currentTab === 'vehicles' }" @click="$emit('select-tab', 'vehicles')">
        <span class="left-label">◉ 车辆监控</span><span class="menu-badge-tag badge-success-tag">GPS</span>
      </button>
      <button class="sidebar-menu-btn" :class="{ active: currentTab === 'settlement_log' }" @click="$emit('select-tab', 'settlement_log')">
        <span class="left-label">≡ 销账同步日志</span>
      </button>
    </template>
    <!-- 财务核算中心 -->
    <template v-if="authStore.isFinance">
      <div class="menu-category-title">财务核算中心</div>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'commission' }"
        @click="$emit('select-tab', 'commission')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="1" x2="12" y2="23"></line>
            <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path>
          </svg>
          司机计提单价与流水
        </span>
        <span class="menu-badge-tag badge-success-tag">纸箱32/木架22</span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'settlement' }"
        @click="$emit('select-tab', 'settlement')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
            <polyline points="22 4 12 14.01 9 11.01"></polyline>
          </svg>
          对账单审核结算
        </span>
        <span class="menu-badge-tag badge-warning-tag">待核销</span>
      </button>
    </template>

    <!-- 经营管理高管驾驶舱 -->
    <template v-if="authStore.isManagement">
      <div class="menu-category-title">经营决策层</div>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'mgmt_cockpit' }"
        @click="$emit('select-tab', 'mgmt_cockpit')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="7" height="9"></rect>
            <rect x="14" y="3" width="7" height="5"></rect>
            <rect x="14" y="12" width="7" height="9"></rect>
            <rect x="3" y="16" width="7" height="5"></rect>
          </svg>
          高管总控驾驶舱
        </span>
        <span class="menu-badge-tag badge-primary-tag">KPI</span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'leaderboard' }"
        @click="$emit('select-tab', 'leaderboard')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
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
    </template>

    <!-- 超级管理员权限与安全审计 -->
    <template v-if="authStore.isSuperAdmin">
      <div class="menu-category-title">安全管理与权限矩阵</div>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'user_rbac' }"
        @click="$emit('select-tab', 'user_rbac')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
            <circle cx="9" cy="7" r="4"></circle>
            <path d="M23 21v-2a4 4 0 0 0-3-3.87"></path>
            <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
          </svg>
          用户与权限矩阵
        </span>
      </button>

      <button
        class="sidebar-menu-btn"
        :class="{ active: currentTab === 'audit_log' }"
        @click="$emit('select-tab', 'audit_log')"
      >
        <span class="left-label">
          <svg class="menu-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
          </svg>
          全局安全审计日志
        </span>
      </button>
    </template>

    <!-- 底部快速测试身份切换卡 -->
    <div class="quick-switch-box">
      <div class="quick-switch-title">快速测试身份切换:</div>
      <div class="quick-switch-grid">
        <button class="switch-chip-btn" @click="quickSwitch('superadmin', 'admin123')">超管</button>
        <button class="switch-chip-btn" @click="quickSwitch('dispatcher_wang', 'admin123')">调度</button>
        <button class="switch-chip-btn" @click="quickSwitch('finance_li', 'admin123')">财务</button>
        <button class="switch-chip-btn" @click="quickSwitch('manager_zhao', 'admin123')">高管</button>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { useAuthStore } from '../../stores/auth'
import { useDispatchStore } from '../../stores/dispatch'

defineProps({
  currentTab: {
    type: String,
    default: 'dispatch_pool'
  }
})

const emit = defineEmits(['select-tab'])

const authStore = useAuthStore()
const dispatchStore = useDispatchStore()

async function quickSwitch(u, p) {
  await authStore.login(u, p)
}
</script>

<style scoped>
.sidebar-panel {
  width: 240px;
  background: #ffffff;
  border-right: 1px solid var(--slate-200);
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex-shrink: 0;
  min-height: calc(100vh - 86px);
}

.menu-category-title {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--slate-400);
  padding: 12px 10px 6px;
  letter-spacing: 0.5px;
}

.sidebar-menu-btn {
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
}

.sidebar-menu-btn:hover {
  background: var(--slate-100);
  color: var(--slate-900);
}

.sidebar-menu-btn.active {
  background: var(--primary);
  color: #ffffff;
}

.left-label {
  display: flex;
  align-items: center;
  gap: 10px;
}

.menu-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.menu-badge-tag {
  font-size: 10.5px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--slate-100);
  color: var(--slate-600);
}

.sidebar-menu-btn.active .menu-badge-tag {
  background: rgba(255, 255, 255, 0.2);
  color: #ffffff;
}

.badge-danger-count {
  background: var(--danger);
  color: #ffffff;
}

.badge-primary-tag {
  background: var(--primary);
  color: #ffffff;
}

.badge-success-tag {
  background: var(--success);
  color: #ffffff;
}

.badge-warning-tag {
  background: var(--warning);
  color: #ffffff;
}

.quick-switch-box {
  margin-top: auto;
  padding: 10px;
  background: #1e293b;
  border-radius: var(--radius-md);
  font-size: 11px;
  color: #94a3b8;
}

.quick-switch-title {
  font-weight: 600;
  color: #e2e8f0;
  margin-bottom: 6px;
}

.quick-switch-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
}

.switch-chip-btn {
  padding: 4px 6px;
  font-size: 10.5px;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: var(--radius-sm);
  color: #cbd5e1;
  text-align: center;
  transition: all 0.15s ease;
}

.switch-chip-btn:hover {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}
</style>

