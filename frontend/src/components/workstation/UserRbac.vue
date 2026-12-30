<template>
  <div class="user-rbac-container">
    <!-- 顶部标题与管理员控制提示 -->
    <div class="view-header">
      <div class="view-header-title">
        <h2>用户管理</h2>
        <p>管理系统管理员账号与权限配置。</p>
      </div>
      <div class="header-action-group">
        <button class="btn btn-secondary" @click="fetchUsers" :disabled="loading">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="23 4 23 10 17 10"></polyline>
            <polyline points="1 20 1 14 7 14"></polyline>
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
          </svg>
          刷新
        </button>
        <button class="btn btn-primary" @click="openCreateModal">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          添加用户
        </button>
      </div>
    </div>

    <!-- 统计看板 -->
    <div class="rbac-stats-grid">
      <div class="stat-card" :class="{ active: statusFilter === 'ALL' }" @click="statusFilter = 'ALL'">
        <div class="stat-meta">
          <span class="stat-label">总用户数</span>
          <span class="stat-num">{{ users.length }}</span>
        </div>
        <div class="stat-tag tag-all">全部</div>
      </div>

      <div class="stat-card" :class="{ active: statusFilter === 'ACTIVE' }" @click="statusFilter = 'ACTIVE'">
        <div class="stat-meta">
          <span class="stat-label">正常状态</span>
          <span class="stat-num text-green">{{ activeCount }}</span>
        </div>
        <div class="stat-tag tag-finance">启用</div>
      </div>

      <div class="stat-card" :class="{ active: statusFilter === 'DISABLED' }" @click="statusFilter = 'DISABLED'">
        <div class="stat-meta">
          <span class="stat-label">已禁用</span>
          <span class="stat-num text-red">{{ disabledCount }}</span>
        </div>
        <div class="stat-tag tag-super">停用</div>
      </div>
    </div>

    <!-- 用户管理表格面板 -->
    <div class="card-table-panel">
      <div class="table-toolbar">
        <div class="toolbar-left">
          <div class="search-input-box">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="11" cy="11" r="8"></circle>
              <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
            <input
              v-model="searchKeyword"
              type="text"
              class="search-input"
              placeholder="搜索工号、真实姓名、联系电话、所属部门..."
            />
            <button v-if="searchKeyword" class="search-clear-btn" @click="searchKeyword = ''">×</button>
          </div>

          <select v-model="statusFilter" class="filter-select">
            <option value="ALL">全部状态 ({{ users.length }})</option>
            <option value="ACTIVE">正常启用 ({{ activeCount }})</option>
            <option value="DISABLED">已冻结 ({{ disabledCount }})</option>
          </select>
        </div>

        <div class="toolbar-right">
          <span class="filter-summary">共筛选出 <strong>{{ filteredUsers.length }}</strong> 位管理员</span>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width: 130px;">登录工号</th>
              <th style="width: 120px;">真实姓名</th>
              <th style="width: 140px;">所属部门</th>
              <th style="width: 160px;">角色权限级别</th>
              <th style="width: 130px;">联系电话</th>
              <th style="width: 110px;">账户状态</th>
              <th style="width: 150px;">开户创建时间</th>
              <th style="width: 180px; text-align: center;">管理操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="filteredUsers.length === 0">
              <td colspan="8" class="empty-cell">
                <div class="empty-state">
                  <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="1.5">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="8" y1="12" x2="16" y2="12"></line>
                  </svg>
                  <span>未查询到匹配的系统管理员数据</span>
                </div>
              </td>
            </tr>

            <tr v-for="u in filteredUsers" :key="u.id || u.username" class="user-row">
              <td class="font-mono font-semibold">
                <span class="user-pill">{{ u.username }}</span>
              </td>
              <td class="font-medium text-slate-900">{{ u.real_name }}</td>
              <td class="text-slate-600">{{ u.department || '中台管理部' }}</td>
              <td>
                <span class="badge badge-purple admin-badge">
                  系统管理员
                </span>
              </td>
              <td class="font-mono text-xs text-slate-600">{{ u.phone || '-' }}</td>
              <td>
                <button
                  class="status-toggle-pill"
                  :class="u.status === 'DISABLED' ? 'status-disabled' : 'status-active'"
                  @click="toggleUserStatus(u)"
                  title="点击切换账号启用/停用状态"
                >
                  <span class="status-dot"></span>
                  {{ u.status === 'DISABLED' ? '已冻结' : '正常启用' }}
                </button>
              </td>
              <td class="font-mono text-xs text-slate-500">{{ u.created_at || '系统内置' }}</td>
              <td class="actions-cell">
                <div class="action-buttons-group">
                  <button class="action-link" @click="openEditModal(u)" title="编辑详细信息">
                    编辑
                  </button>
                  <span class="action-sep">|</span>
                  <button class="action-link" @click="openResetPwdModal(u)" title="重置登录密码">
                    改密
                  </button>
                  <span class="action-sep">|</span>
                  <button class="action-link link-danger" @click="confirmDeleteUser(u)" title="注销并删除此管理员账号">
                    注销删除
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 弹窗 1: 开设新管理员账号 Modal -->
    <div v-if="showCreateModal" class="modal-backdrop" @click.self="showCreateModal = false">
      <div class="modal-dialog">
        <div class="modal-header">
          <div>
            <h3 class="modal-title">开设新系统管理员账号</h3>
            <p class="modal-subtitle">新开设账号将默认拥有调度、财务、运营与系统总控全量管理权限</p>
          </div>
          <button class="modal-close-btn" @click="showCreateModal = false">×</button>
        </div>

        <form @submit.prevent="submitCreateUser" class="modal-body">
          <div class="form-row-2">
            <div class="form-item">
              <label class="form-label required">登录工号 / 账号名</label>
              <input
                v-model="createForm.username"
                type="text"
                class="modal-input"
                placeholder="例如: admin_02"
                required
              />
              <span class="form-tip">用于登录系统，唯一不可重复</span>
            </div>

            <div class="form-item">
              <label class="form-label required">管理员真实姓名</label>
              <input
                v-model="createForm.real_name"
                type="text"
                class="modal-input"
                placeholder="例如: 王晓华"
                required
              />
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-item">
              <label class="form-label">所属部门</label>
              <select v-model="createForm.department" class="modal-input">
                <option value="中台管理部">中台管理部</option>
                <option value="干支线调度中心">干支线调度中心</option>
                <option value="财务结算中心">财务结算中心</option>
                <option value="运营总经办">运营总经办</option>
                <option value="信息技术部">信息技术部</option>
              </select>
            </div>

            <div class="form-item">
              <label class="form-label">初始登录口令密码</label>
              <input
                v-model="createForm.password"
                type="text"
                class="modal-input"
                placeholder="默认: admin123"
              />
              <span class="form-tip">初始口令建议 6 位以上，默认 admin123</span>
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-item">
              <label class="form-label">联系电话 (手机号)</label>
              <input
                v-model="createForm.phone"
                type="text"
                class="modal-input"
                placeholder="例如: 13800000008"
              />
            </div>

            <div class="form-item">
              <label class="form-label">电子邮箱</label>
              <input
                v-model="createForm.email"
                type="email"
                class="modal-input"
                placeholder="例如: admin@dispatchone.internal"
              />
            </div>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" @click="showCreateModal = false">取消</button>
            <button type="submit" class="btn btn-primary" :disabled="submitLoading">
              {{ submitLoading ? '开户创建中...' : '确认开设管理员' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 弹窗 2: 编辑管理员信息 Modal -->
    <div v-if="showEditModal" class="modal-backdrop" @click.self="showEditModal = false">
      <div class="modal-dialog">
        <div class="modal-header">
          <div>
            <h3 class="modal-title">编辑管理员资料</h3>
            <p class="modal-subtitle">工号: <strong class="font-mono text-slate-800">{{ editingUser.username }}</strong></p>
          </div>
          <button class="modal-close-btn" @click="showEditModal = false">×</button>
        </div>

        <form @submit.prevent="submitEditUser" class="modal-body">
          <div class="form-row-2">
            <div class="form-item">
              <label class="form-label required">真实姓名</label>
              <input v-model="editForm.real_name" type="text" class="modal-input" required />
            </div>

            <div class="form-item">
              <label class="form-label">所属部门</label>
              <select v-model="editForm.department" class="modal-input">
                <option value="中台管理部">中台管理部</option>
                <option value="干支线调度中心">干支线调度中心</option>
                <option value="财务结算中心">财务结算中心</option>
                <option value="运营总经办">运营总经办</option>
                <option value="信息技术部">信息技术部</option>
              </select>
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-item">
              <label class="form-label">账号状态</label>
              <select v-model="editForm.status" class="modal-input">
                <option value="ACTIVE">正常启用 (ACTIVE)</option>
                <option value="DISABLED">冻结停用 (DISABLED)</option>
              </select>
            </div>

            <div class="form-item">
              <label class="form-label">联系电话</label>
              <input v-model="editForm.phone" type="text" class="modal-input" />
            </div>
          </div>

          <div class="form-item">
            <label class="form-label">电子邮箱</label>
            <input v-model="editForm.email" type="email" class="modal-input" />
          </div>

          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" @click="showEditModal = false">取消</button>
            <button type="submit" class="btn btn-primary" :disabled="submitLoading">
              {{ submitLoading ? '保存中...' : '保存更改' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 弹窗 3: 重置密码 Modal -->
    <div v-if="showResetPwdModal" class="modal-backdrop" @click.self="showResetPwdModal = false">
      <div class="modal-dialog modal-dialog-sm">
        <div class="modal-header">
          <div>
            <h3 class="modal-title">重置管理员密码</h3>
            <p class="modal-subtitle">正在重置账号: <strong class="font-mono text-slate-800">{{ pwdTargetUser.username }}</strong> ({{ pwdTargetUser.real_name }})</p>
          </div>
          <button class="modal-close-btn" @click="showResetPwdModal = false">×</button>
        </div>

        <form @submit.prevent="submitResetPwd" class="modal-body">
          <div class="form-item">
            <label class="form-label required">输入新登录密码</label>
            <input
              v-model="newPassword"
              type="text"
              class="modal-input"
              placeholder="至少 6 位安全口令"
              required
            />
          </div>

          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" @click="showResetPwdModal = false">取消</button>
            <button type="submit" class="btn btn-primary" :disabled="submitLoading">
              {{ submitLoading ? '重置中...' : '确认重置' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { systemApi } from '../../api/system'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const loading = ref(false)
const submitLoading = ref(false)
const searchKeyword = ref('')
const statusFilter = ref('ALL')

const users = ref([
  { id: 'USR-001', username: 'admin', real_name: '系统管理员', department: '中台管理部', role: 'ADMIN', phone: '13800000001', email: 'admin@dispatchone.internal', status: 'ACTIVE', created_at: '2026-10-18 00:00' },
  { id: 'USR-002', username: 'superadmin', real_name: '超级管理员', department: '信息技术部', role: 'ADMIN', phone: '13800000002', email: 'root@dispatchone.internal', status: 'ACTIVE', created_at: '2026-10-18 00:00' }
])

const activeCount = computed(() => users.value.filter(u => u.status !== 'DISABLED').length)
const disabledCount = computed(() => users.value.filter(u => u.status === 'DISABLED').length)

// 模态框状态
const showCreateModal = ref(false)
const createForm = reactive({
  username: '',
  real_name: '',
  department: '中台管理部',
  password: 'admin123',
  phone: '',
  email: ''
})

const showEditModal = ref(false)
const editingUser = ref({})
const editForm = reactive({
  id: '',
  real_name: '',
  department: '',
  phone: '',
  email: '',
  status: 'ACTIVE'
})

const showResetPwdModal = ref(false)
const pwdTargetUser = ref({})
const newPassword = ref('admin123')

// 过滤列表
const filteredUsers = computed(() => {
  return users.value.filter(u => {
    // 状态过滤
    if (statusFilter.value !== 'ALL') {
      const matchStatus = statusFilter.value === 'DISABLED' ? u.status === 'DISABLED' : u.status !== 'DISABLED'
      if (!matchStatus) return false
    }
    // 关键词搜索
    if (searchKeyword.value.trim()) {
      const q = searchKeyword.value.trim().toLowerCase()
      const inUsername = (u.username || '').toLowerCase().includes(q)
      const inRealName = (u.real_name || '').toLowerCase().includes(q)
      const inPhone = (u.phone || '').includes(q)
      const inDept = (u.department || '').toLowerCase().includes(q)
      if (!inUsername && !inRealName && !inPhone && !inDept) return false
    }
    return true
  })
})

async function fetchUsers() {
  loading.value = true
  try {
    const res = await systemApi.getUsers()
    const list = res?.data || res
    if (Array.isArray(list) && list.length > 0) {
      users.value = list
      toast.success('已实时同步最新管理员列表')
    }
  } catch (err) {
    console.error('Fetch users error:', err)
  } finally {
    loading.value = false
  }
}

// 快速切换账号冻结状态
async function toggleUserStatus(user) {
  const nextStatus = user.status === 'DISABLED' ? 'ACTIVE' : 'DISABLED'
  const prevStatus = user.status
  user.status = nextStatus

  try {
    await systemApi.updateUser(user.id || user.username, { status: nextStatus })
    toast.success(`管理员 [${user.username}] 状态已调整为: ${nextStatus === 'ACTIVE' ? '正常启用' : '已冻结'}`)
  } catch (err) {
    user.status = prevStatus
    toast.error(err.message || '调整账号状态失败')
  }
}

// 打开开户弹窗
function openCreateModal() {
  createForm.username = ''
  createForm.real_name = ''
  createForm.department = '中台管理部'
  createForm.password = 'admin123'
  createForm.phone = ''
  createForm.email = ''
  showCreateModal.value = true
}

// 提交开设管理员
async function submitCreateUser() {
  if (!createForm.username.trim() || !createForm.real_name.trim()) {
    toast.error('工号和姓名均为必填项')
    return
  }

  submitLoading.value = true
  try {
    const payload = {
      username: createForm.username.trim(),
      real_name: createForm.real_name.trim(),
      role: 'ADMIN',
      department: createForm.department,
      password: createForm.password.trim() || 'admin123',
      phone: createForm.phone.trim(),
      email: createForm.email.trim()
    }
    const res = await systemApi.createUser(payload)
    const newUser = res?.data || payload
    users.value.unshift(newUser)
    showCreateModal.value = false
    toast.success(`新管理员 [${payload.username}] 开设成功！拥有系统全部管理权限`)
  } catch (err) {
    toast.error(err.message || '开设账号失败，请检查工号是否已被占用')
  } finally {
    submitLoading.value = false
  }
}

// 打开编辑资料弹窗
function openEditModal(u) {
  editingUser.value = u
  editForm.id = u.id || u.username
  editForm.real_name = u.real_name
  editForm.department = u.department || '中台管理部'
  editForm.phone = u.phone || ''
  editForm.email = u.email || ''
  editForm.status = u.status || 'ACTIVE'
  showEditModal.value = true
}

// 提交编辑
async function submitEditUser() {
  submitLoading.value = true
  try {
    const payload = {
      real_name: editForm.real_name.trim(),
      role: 'ADMIN',
      department: editForm.department,
      phone: editForm.phone.trim(),
      email: editForm.email.trim(),
      status: editForm.status
    }
    await systemApi.updateUser(editForm.id, payload)
    
    // 更新本地
    const target = users.value.find(x => (x.id || x.username) === editForm.id)
    if (target) {
      Object.assign(target, payload)
    }

    showEditModal.value = false
    toast.success('管理员资料已更新成功')
  } catch (err) {
    toast.error(err.message || '更新信息失败')
  } finally {
    submitLoading.value = false
  }
}

// 打开重置密码弹窗
function openResetPwdModal(u) {
  pwdTargetUser.value = u
  newPassword.value = 'admin123'
  showResetPwdModal.value = true
}

// 提交重置密码
async function submitResetPwd() {
  if (!newPassword.value.trim() || newPassword.value.trim().length < 6) {
    toast.error('口令密码长度至少为 6 位')
    return
  }

  submitLoading.value = true
  try {
    await systemApi.updateUser(pwdTargetUser.value.id || pwdTargetUser.value.username, {
      password: newPassword.value.trim()
    })
    showResetPwdModal.value = false
    toast.success(`管理员 [${pwdTargetUser.value.username}] 登录口令已重置为: ${newPassword.value.trim()}`)
  } catch (err) {
    toast.error(err.message || '重置口令失败')
  } finally {
    submitLoading.value = false
  }
}

// 删除管理员账号
async function confirmDeleteUser(u) {
  if (users.value.length <= 1) {
    toast.error('系统中必须至少保留一个管理员账号，不可全部删除！')
    return
  }

  if (!confirm(`确认注销并删除管理员账号 [${u.username}] (${u.real_name}) 吗？此操作将记录至审计日志！`)) {
    return
  }

  try {
    await systemApi.deleteUser(u.id || u.username)
    users.value = users.value.filter(x => (x.id || x.username) !== (u.id || u.username))
    toast.success(`管理员账号 [${u.username}] 已成功注销删除`)
  } catch (err) {
    toast.error(err.message || '注销用户失败')
  }
}

onMounted(() => {
  fetchUsers()
})
</script>

<style scoped>
.user-rbac-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 顶部 Header */
.view-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.header-badge-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.view-header-title h2 {
  font-size: 20px;
  font-weight: 700;
  color: var(--slate-900);
  letter-spacing: -0.3px;
}

.view-header-title p {
  font-size: 13px;
  color: var(--slate-500);
  margin-top: 4px;
}

.header-action-group {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* 统计看板 */
.rbac-stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}

.stat-card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 14px 16px;
  cursor: pointer;
  transition: all 0.15s ease;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.stat-card:hover {
  border-color: var(--primary);
  transform: translateY(-1px);
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
}

.stat-card.active {
  border-color: var(--primary);
  background: #f8fafc;
  box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.12);
}

.stat-label {
  display: block;
  font-size: 11.5px;
  color: var(--slate-500);
  font-weight: 600;
}

.stat-num {
  font-size: 22px;
  font-weight: 800;
  color: var(--slate-900);
  font-family: 'JetBrains Mono', monospace;
  margin-top: 2px;
  display: block;
}

.text-red { color: #dc2626; }
.text-green { color: #16a34a; }

.stat-tag {
  display: inline-block;
  align-self: flex-start;
  margin-top: 8px;
  font-size: 10.5px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 4px;
}

.tag-all { background: #f1f5f9; color: #475569; }
.tag-super { background: #fee2e2; color: #991b1b; }
.tag-finance { background: #dcfce7; color: #166534; }

/* 表格面板 */
.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

.table-toolbar {
  padding: 14px 18px;
  border-bottom: 1px solid var(--slate-200);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fafafa;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-input-box {
  position: relative;
  width: 320px;
}

.search-icon {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  width: 14px;
  height: 14px;
  color: var(--slate-400);
}

.search-input {
  width: 100%;
  padding: 7px 28px 7px 32px;
  font-size: 13px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-md);
  outline: none;
  background: #ffffff;
  transition: border-color 0.15s ease;
}

.search-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.1);
}

.search-clear-btn {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  background: transparent;
  border: none;
  color: var(--slate-400);
  cursor: pointer;
  font-size: 14px;
}

.filter-select {
  padding: 7px 12px;
  font-size: 13px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-md);
  background: #ffffff;
  color: var(--slate-700);
  outline: none;
  cursor: pointer;
}

.filter-summary {
  font-size: 12.5px;
  color: var(--slate-500);
}

.table-container {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 13px;
}

.data-table thead th {
  background: var(--slate-50);
  color: var(--slate-600);
  font-weight: 600;
  padding: 10px 16px;
  border-bottom: 1px solid var(--slate-200);
  font-size: 12px;
  white-space: nowrap;
}

.data-table tbody td {
  padding: 12px 16px;
  border-bottom: 1px solid var(--slate-100);
  color: var(--slate-800);
  vertical-align: middle;
}

.user-row:hover {
  background: #f8fafc;
}

.user-pill {
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  color: var(--slate-800);
  border: 1px solid var(--slate-200);
}

.admin-badge {
  font-size: 12px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.badge-purple {
  background: #ede9fe;
  color: #6d28d9;
  border: 1px solid #ddd6fe;
}

.badge-amber {
  background: #fef3c7;
  color: #92400e;
}

.status-toggle-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 11.5px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: all 0.15s ease;
}

.status-active {
  background: #ecfdf5;
  color: #065f46;
}

.status-disabled {
  background: #fef2f2;
  color: #991b1b;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.actions-cell {
  text-align: center;
}

.action-buttons-group {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.action-link {
  background: none;
  border: none;
  color: var(--primary);
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  padding: 0;
  transition: color 0.15s ease;
}

.action-link:hover {
  color: #1e40af;
  text-decoration: underline;
}

.link-danger {
  color: #ef4444;
}

.link-danger:hover {
  color: #b91c1c;
}

.action-sep {
  color: var(--slate-300);
  font-size: 11px;
}

.empty-cell {
  padding: 60px 16px;
  text-align: center;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: var(--slate-400);
  font-size: 13px;
}

/* 按钮通用 */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: var(--radius-md);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.15s ease;
}

.btn-primary {
  background: var(--primary);
  color: #ffffff;
}

.btn-primary:hover:not(:disabled) {
  background: #1e40af;
}

.btn-secondary {
  background: #ffffff;
  color: var(--slate-700);
  border: 1px solid var(--slate-300);
}

.btn-secondary:hover:not(:disabled) {
  background: var(--slate-50);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 弹窗样式 */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.6);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

.modal-dialog {
  background: #ffffff;
  border-radius: var(--radius-xl);
  width: 100%;
  max-width: 580px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.2);
  overflow: hidden;
  animation: modal-pop 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}

.modal-dialog-sm {
  max-width: 420px;
}

@keyframes modal-pop {
  from { opacity: 0; transform: scale(0.96) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}

.modal-header {
  padding: 18px 24px;
  border-bottom: 1px solid var(--slate-100);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.modal-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--slate-900);
}

.modal-subtitle {
  font-size: 12px;
  color: var(--slate-500);
  margin-top: 3px;
}

.modal-close-btn {
  background: transparent;
  border: none;
  font-size: 20px;
  color: var(--slate-400);
  cursor: pointer;
  line-height: 1;
}

.modal-close-btn:hover {
  color: var(--slate-700);
}

.modal-body {
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.form-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--slate-700);
}

.form-label.required::after {
  content: ' *';
  color: #ef4444;
}

.modal-input {
  padding: 8px 12px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-md);
  font-size: 13px;
  color: var(--slate-900);
  outline: none;
  background: #ffffff;
  transition: border-color 0.15s ease;
}

.modal-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.1);
}

.form-tip {
  font-size: 11px;
  color: var(--slate-400);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 8px;
  border-top: 1px solid var(--slate-100);
}
</style>
