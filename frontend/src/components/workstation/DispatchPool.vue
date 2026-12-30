<template>
  <div class="dispatch-pool-container">
    <!-- 顶部标题与说明 -->
    <div class="view-header">
      <div class="view-header-title">
        <h2>调度派工</h2>
        <p>管理待派工订单，支持按规则自动派工或按地址批量指定司机。</p>
      </div>
      <div class="header-main-actions">
        <button class="btn btn-outline" @click="fetchTasks" :disabled="loading">
          刷新
        </button>
        <button class="btn btn-primary" @click="handleAutoDispatch" :disabled="loading">
          自动派工
        </button>
        <button class="btn btn-success" @click="openBatchDispatchModal" :disabled="selectedTaskIds.length === 0">
          批量派工 ({{ selectedTaskIds.length }})
        </button>
      </div>
    </div>

    <!-- 核心统计概览卡片 -->
    <div class="stats-overview-grid">
      <div class="stat-card">
        <div class="stat-title">待调度订单</div>
        <div class="stat-val-row">
          <span class="stat-number">{{ stats.total_pending }}</span>
          <span class="stat-unit">票</span>
        </div>
        <div class="stat-badge-chip">
          <span class="status-dot-sm"></span>
          <span>按提货时间排序</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-title">待运总吨位</div>
        <div class="stat-val-row">
          <span class="stat-number font-mono">{{ stats.total_weight_tons }}</span>
          <span class="stat-unit">T</span>
        </div>
        <div class="stat-subtext">含预开单与退回单</div>
      </div>

      <div class="stat-card stat-highlight">
        <div class="stat-title">优先标记订单</div>
        <div class="stat-val-row">
          <span class="stat-number text-amber">{{ stats.flagged_count }}</span>
          <span class="stat-unit">票</span>
        </div>
        <div class="stat-subtext">异常退回或加急单优先排派</div>
      </div>
    </div>

    <!-- 筛选工具条 -->
    <div class="card filter-bar">
      <div class="filter-inputs">
        <div class="filter-group">
          <label>提货地址筛选</label>
          <input
            type="text"
            v-model="addressFilter"
            placeholder="按提货地址筛选..."
            class="form-input"
            @input="fetchTasks"
          />
        </div>

        <div class="filter-group">
          <label>关键词检索</label>
          <input
            type="text"
            v-model="searchKeyword"
            placeholder="搜索运单号、发货人..."
            class="form-input"
            @input="fetchTasks"
          />
        </div>

        <div class="filter-group">
          <label>状态筛选</label>
          <div class="filter-toggles">
            <label class="toggle-label">
              <input type="checkbox" v-model="onlyFlagged" @change="fetchTasks" />
              <span>仅显示优先单</span>
            </label>
            <select v-model="statusFilter" class="form-input" @change="fetchTasks">
              <option value="PENDING">待调度</option>
              <option value="DISPATCHED">已派工待确认</option>
              <option value="ALL">全部状态</option>
            </select>
          </div>
        </div>
      </div>

      <div class="filter-actions">
        <button class="btn btn-danger btn-sm" @click="handleBatchDelete" :disabled="selectedTaskIds.length === 0">
          批量移除 ({{ selectedTaskIds.length }})
        </button>
      </div>
    </div>

    <!-- 数据表格卡片 -->
    <div class="card-table-panel">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="40" style="text-align: center;">
                <input
                  type="checkbox"
                  :checked="isAllSelected"
                  @change="toggleSelectAll"
                />
              </th>
              <th width="120">优先标记</th>
              <th>运单编号</th>
              <th>发货客户</th>
              <th>提货详细地址</th>
              <th width="90">包装品类</th>
              <th width="120">货物重量/体积</th>
              <th width="140">可提货时间 (正序)</th>
              <th width="150">承运司机 / 规则状态</th>
              <th width="170">调度作业操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="tasks.length === 0">
              <td colspan="10" class="text-center empty-cell">
                待调度池暂无符合条件的订单任务
              </td>
            </tr>
            <tr
              v-for="task in tasks"
              :key="task.id"
              :class="{ 'row-flagged': task.is_priority_flagged }"
            >
              <td style="text-align: center;">
                <input
                  type="checkbox"
                  :value="task.id"
                  v-model="selectedTaskIds"
                />
              </td>
              <td>
                <button
                  class="btn-flag"
                  :class="{ active: task.is_priority_flagged }"
                  @click="togglePriority(task)"
                  title="点击切换优先标记"
                >
                  {{ task.is_priority_flagged ? '优先' : '普通' }}
                </button>
              </td>
              <td class="font-mono font-bold text-primary">{{ task.waybill_no }}</td>
              <td class="font-medium">{{ task.shipper_name }}</td>
              <td>
                <div class="address-text">{{ task.pickup_address }}</div>
                <div class="subtext" v-if="task.exception_reason">备注: {{ task.exception_reason }}</div>
              </td>
              <td>
                <span class="badge" :class="task.packaging_category.includes('木') ? 'badge-amber' : 'badge-blue'">
                  {{ task.packaging_category }}
                </span>
              </td>
              <td class="font-mono text-sm">
                <strong>{{ task.weight_tons }}</strong> T
                <span class="subtext">/ {{ task.volume_cbm || 1.0 }}m³</span>
              </td>
              <td class="font-mono text-xs">
                {{ formatTime(task.available_pickup_time) }}
              </td>
              <td>
                <div v-if="task.assigned_driver_name" class="driver-assigned">
                  <strong>{{ task.assigned_driver_name }}</strong>
                  <span class="status-badge" :class="task.driver_confirm_status === 'CONFIRMED' ? 'confirmed' : 'pending'">
                    {{ task.driver_confirm_status === 'CONFIRMED' ? '已接单' : '待确认' }}
                  </span>
                </div>
                <div v-else class="text-slate-400 text-xs">待派工</div>
              </td>
              <td>
                <div class="row-actions">
                  <button class="btn btn-xs btn-primary" @click="openSingleDispatch(task)">
                    派工
                  </button>
                  <button class="btn btn-xs btn-danger" @click="deleteSingleTask(task.id)">
                    移除
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 弹窗: 批量指定司机派工 -->
    <div class="modal-overlay" v-if="showDispatchModal" @click.self="showDispatchModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>批量指定司机派工 ({{ targetTaskIds.length }} 票)</h3>
          <button class="close-btn" @click="showDispatchModal = false">×</button>
        </div>
        <div class="modal-body">
          <div class="notice-info">
            派工后系统将立即推送至对应司机移动端/小程序，并启动 <strong>30分钟接单确认倒计时</strong>。超过30分钟未接单将向调度台预警。
          </div>
          <div class="form-group">
            <label>选择承运司机 (运力)</label>
            <select v-model="selectedDriverId" class="form-input" @change="onDriverSelect">
              <option value="">-- 选择指派司机 --</option>
              <option v-for="d in driverList" :key="d.id" :value="d.id">
                {{ d.name }} ({{ d.plate }}) - {{ d.phone }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>司机姓名备注</label>
            <input type="text" v-model="selectedDriverName" class="form-input" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn" @click="showDispatchModal = false">取消</button>
          <button class="btn btn-primary" @click="submitBatchDispatch" :disabled="!selectedDriverId">
            确认下发派工
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const tasks = ref([])
const selectedTaskIds = ref([])
const loading = ref(false)

const stats = ref({
  total_pending: 0,
  flagged_count: 0,
  total_weight_tons: 0.0
})

const addressFilter = ref('')
const searchKeyword = ref('')
const onlyFlagged = ref(false)
const statusFilter = ref('PENDING')

const showDispatchModal = ref(false)
const targetTaskIds = ref([])
const selectedDriverId = ref('')
const selectedDriverName = ref('')

const driverList = [
  { id: 'D01', name: '王师傅', plate: '豫A·88F21', phone: '13800138001' },
  { id: 'D02', name: '李师傅', plate: '豫A·55K90', phone: '13800138002' },
  { id: 'D03', name: '王建国', plate: '豫A·33D76', phone: '13800138003' },
  { id: 'D04', name: '赵志敏', plate: '豫A·91E44', phone: '13800138004' }
]

const isAllSelected = computed(() => {
  return tasks.value.length > 0 && selectedTaskIds.value.length === tasks.value.length
})

function toggleSelectAll() {
  if (isAllSelected.value) {
    selectedTaskIds.value = []
  } else {
    selectedTaskIds.value = tasks.value.map(t => t.id)
  }
}

function formatTime(dtStr) {
  if (!dtStr) return '-'
  try {
    return dtStr.replace('T', ' ').slice(0, 16)
  } catch {
    return dtStr
  }
}

async function fetchStats() {
  try {
    const res = await api.get('/api/v1/dispatch-pool/stats')
    if (res.data) {
      stats.value = res.data
    }
  } catch (err) {
    console.error(err)
  }
}

async function fetchTasks() {
  loading.value = true
  try {
    const query = new URLSearchParams()
    query.append('status', statusFilter.value)
    if (addressFilter.value) query.append('address_filter', addressFilter.value)
    if (searchKeyword.value) query.append('search', searchKeyword.value)
    if (onlyFlagged.value) query.append('only_flagged', 'true')

    const res = await api.get(`/api/v1/dispatch-pool/tasks?${query.toString()}`)
    tasks.value = res || []
    selectedTaskIds.value = []
    fetchStats()
  } catch (err) {
    toast.show('获取调度池任务失败: ' + err.message, 'error')
  } finally {
    loading.value = false
  }
}

async function handleAutoDispatch() {
  loading.value = true
  try {
    const res = await api.post('/api/v1/dispatch-pool/auto-dispatch', {
      use_rules: true,
      prioritize_flagged: true
    })
    toast.show(res.message || `成功智能规则派单 ${res.dispatched_count} 票！`, 'success')
    fetchTasks()
  } catch (err) {
    toast.show('自动派工失败: ' + err.message, 'error')
  } finally {
    loading.value = false
  }
}

async function togglePriority(task) {
  try {
    const res = await api.post(`/api/v1/dispatch-pool/tasks/${task.id}/toggle-priority`)
    task.is_priority_flagged = res.is_priority_flagged
    toast.show(res.message, 'success')
    fetchStats()
  } catch (err) {
    toast.show('标记失败: ' + err.message, 'error')
  }
}

function openBatchDispatchModal() {
  targetTaskIds.value = [...selectedTaskIds.value]
  selectedDriverId.value = 'D01'
  selectedDriverName.value = '王师傅 (豫A·88F21)'
  showDispatchModal.value = true
}

function openSingleDispatch(task) {
  targetTaskIds.value = [task.id]
  selectedDriverId.value = 'D01'
  selectedDriverName.value = '王师傅 (豫A·88F21)'
  showDispatchModal.value = true
}

function onDriverSelect() {
  const d = driverList.find(x => x.id === selectedDriverId.value)
  if (d) {
    selectedDriverName.value = `${d.name} (${d.plate})`
  }
}

async function submitBatchDispatch() {
  try {
    const res = await api.post('/api/v1/dispatch-pool/batch-dispatch', {
      task_ids: targetTaskIds.value,
      driver_id: selectedDriverId.value,
      driver_name: selectedDriverName.value
    })
    toast.show(res.message, 'success')
    showDispatchModal.value = false
    fetchTasks()
  } catch (err) {
    toast.show('派工失败: ' + err.message, 'error')
  }
}

async function deleteSingleTask(id) {
  if (!confirm('确定将该运单从待调度池删减移出吗？')) return
  try {
    await api.delete(`/api/v1/dispatch-pool/tasks/${id}`)
    toast.show('已从调度池删减移出', 'success')
    fetchTasks()
  } catch (err) {
    toast.show('删减失败: ' + err.message, 'error')
  }
}

async function handleBatchDelete() {
  if (!confirm(`确定批量删减移出已选的 ${selectedTaskIds.value.length} 个任务吗？`)) return
  try {
    const res = await api.post('/api/v1/dispatch-pool/batch-remove', {
      task_ids: selectedTaskIds.value
    })
    toast.show(res.message, 'success')
    fetchTasks()
  } catch (err) {
    toast.show('批量删减失败: ' + err.message, 'error')
  }
}

onMounted(() => {
  fetchTasks()
})
</script>

<style scoped>
.dispatch-pool-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.view-header-title h2 {
  font-size: 18px;
  font-weight: 700;
  color: var(--slate-900);
}

.view-header-title p {
  font-size: 12.5px;
  color: var(--slate-500);
  margin-top: 3px;
}

.header-main-actions {
  display: flex;
  gap: 10px;
}

.stats-overview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}

.stat-card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 14px 18px;
  box-shadow: var(--shadow-subtle);
}

.stat-card.stat-highlight {
  border-left: 4px solid #f59e0b;
}

.stat-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--slate-600);
}

.stat-val-row {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin-top: 6px;
}

.stat-number {
  font-size: 26px;
  font-weight: 800;
  color: var(--slate-900);
}

.stat-unit {
  font-size: 13px;
  color: var(--slate-500);
}

.stat-badge-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: #059669;
  margin-top: 4px;
}

.status-dot-sm {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
}

.stat-subtext {
  font-size: 11px;
  color: var(--slate-400);
  margin-top: 4px;
}

.filter-bar {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 12px 16px;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.filter-inputs {
  display: flex;
  gap: 14px;
  flex: 1;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
}

.filter-group label {
  font-size: 11px;
  font-weight: 600;
  color: var(--slate-600);
}

.form-input {
  padding: 6px 10px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  outline: none;
}

.filter-toggles {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toggle-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #b45309;
  font-weight: 600;
  cursor: pointer;
}

.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-subtle);
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.data-table th, .data-table td {
  padding: 9px 12px;
  text-align: left;
  border-bottom: 1px solid var(--slate-200);
}

.data-table th {
  background: #f8fafc;
  color: var(--slate-700);
  font-weight: 600;
}

.row-flagged {
  background: #fffbeb !important;
}

.btn-flag {
  border: 1px solid var(--slate-300);
  background: #ffffff;
  border-radius: 12px;
  padding: 2px 8px;
  font-size: 11px;
  cursor: pointer;
  color: var(--slate-600);
}

.btn-flag.active {
  background: #fef3c7;
  border-color: #f59e0b;
  color: #b45309;
  font-weight: bold;
}

.address-text {
  font-size: 12.5px;
}

.subtext {
  font-size: 11px;
  color: var(--slate-500);
}

.driver-assigned {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.status-badge {
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 4px;
  display: inline-block;
  width: fit-content;
}

.status-badge.confirmed {
  background: #dcfce7;
  color: #166534;
}

.status-badge.pending {
  background: #fef3c7;
  color: #92400e;
}

.row-actions {
  display: flex;
  gap: 6px;
}

.btn-xs {
  padding: 2px 6px;
  font-size: 11px;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-card {
  background: #ffffff;
  border-radius: var(--radius-lg);
  width: 480px;
  max-width: 90vw;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.modal-header {
  padding: 14px 18px;
  border-bottom: 1px solid var(--slate-200);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.modal-body {
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.notice-info {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: var(--radius-sm);
  padding: 10px 12px;
  font-size: 12px;
  color: #1e40af;
}

.modal-footer {
  padding: 12px 18px;
  background: var(--slate-50);
  border-top: 1px solid var(--slate-200);
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
