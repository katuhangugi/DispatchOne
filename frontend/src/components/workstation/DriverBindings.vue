<template>
  <div class="driver-bindings-page">
    <div class="card header-card">
      <div class="header-info">
        <h2>司机规则</h2>
        <p>配置客户或提货地址与承运司机的对应关系，派工时优先匹配。</p>
      </div>
      <div class="header-action">
        <button class="btn btn-primary" @click="openCreateModal">
          新增规则
        </button>
      </div>
    </div>

    <!-- 筛选过滤 -->
    <div class="card filter-card">
      <div class="filters-row">
        <div class="filter-item">
          <label>规则关联维度</label>
          <select v-model="filterType" class="form-input" @change="fetchRules">
            <option value="ALL">全部关联规则</option>
            <option value="ADDRESS">按提货地址关联</option>
            <option value="CUSTOMER">按客户名称关联</option>
          </select>
        </div>
        <div class="filter-item flex-1">
          <label>搜索客户/地址关键字或司机姓名</label>
          <input
            type="text"
            v-model="searchKeyword"
            placeholder="搜索目标客户、地址或司机姓名..."
            class="form-input"
            @input="fetchRules"
          />
        </div>
        <div class="filter-item">
          <label>&nbsp;</label>
          <button class="btn" @click="fetchRules">刷新</button>
        </div>
      </div>
    </div>

    <!-- 规则列表 -->
    <div class="card table-card">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="120">规则类型</th>
              <th>绑定关联目标 (客户或提货厂区地址)</th>
              <th width="160">专属指派司机</th>
              <th width="140">承运车牌</th>
              <th width="130">联系电话</th>
              <th width="90">规则状态</th>
              <th>业务备注</th>
              <th width="140">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="rules.length === 0">
              <td colspan="8" class="text-center empty-cell">
                暂无配置的司机绑定规则，点击上方“+ 新增司机绑定规则”进行添加
              </td>
            </tr>
            <tr v-for="rule in rules" :key="rule.id">
              <td>
                <span class="badge" :class="rule.rule_type === 'ADDRESS' ? 'badge-blue' : 'badge-purple'">
                  {{ rule.rule_type === 'ADDRESS' ? '按提货地址' : '按客户名称' }}
                </span>
              </td>
              <td>
                <div class="target-name font-bold">{{ rule.target_key }}</div>
                <div class="subtext" v-if="rule.rule_type === 'ADDRESS'">匹配包含此提货地址的运单</div>
                <div class="subtext" v-else>匹配发货客户包含此名称的运单</div>
              </td>
              <td>
                <div class="font-medium text-primary">{{ rule.driver_name }}</div>
                <div class="subtext font-mono">ID: {{ rule.driver_id }}</div>
              </td>
              <td class="font-mono">{{ rule.vehicle_plate || '默认车牌' }}</td>
              <td class="font-mono">{{ rule.contact_phone || '未留电话' }}</td>
              <td>
                <span class="status-chip" :class="rule.is_active ? 'active' : 'disabled'">
                  {{ rule.is_active ? '生效中' : '已停用' }}
                </span>
              </td>
              <td class="text-sm text-slate-500">{{ rule.remark || '-' }}</td>
              <td>
                <div class="action-buttons">
                  <button class="btn btn-xs btn-outline" @click="editRule(rule)">编辑</button>
                  <button class="btn btn-xs btn-danger" @click="deleteRule(rule.id)">删除</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 弹窗: 新增/编辑规则 -->
    <div class="modal-overlay" v-if="showModal" @click.self="showModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>{{ editingId ? '编辑司机绑定规则' : '新增司机绑定规则' }}</h3>
          <button class="close-btn" @click="showModal = false">×</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>绑定关联维度 (必选)</label>
            <div class="radio-group">
              <label class="radio-label">
                <input type="radio" value="ADDRESS" v-model="ruleForm.rule_type" />
                <span>按提货地址关联 (适合固定工厂/仓库提货)</span>
              </label>
              <label class="radio-label">
                <input type="radio" value="CUSTOMER" v-model="ruleForm.rule_type" />
                <span>按客户关联 (适合特定重点VIP货主)</span>
              </label>
            </div>
          </div>

          <div class="form-group">
            <label>关联目标关键字 (客户名称 或 提货地址名称)</label>
            <input
              type="text"
              v-model="ruleForm.target_key"
              placeholder="例如：逸云设备厂、十八里河木材园、执意工厂"
              class="form-input"
            />
          </div>

          <div class="form-row">
            <div class="form-group flex-1">
              <label>选择绑定司机</label>
              <select v-model="ruleForm.driver_id" class="form-input" @change="onDriverSelect">
                <option value="">-- 选择系统司机 --</option>
                <option v-for="d in driverList" :key="d.id" :value="d.id">
                  {{ d.name }} ({{ d.plate }})
                </option>
              </select>
            </div>
            <div class="form-group flex-1">
              <label>司机姓名</label>
              <input type="text" v-model="ruleForm.driver_name" class="form-input" />
            </div>
          </div>

          <div class="form-row">
            <div class="form-group flex-1">
              <label>专属承运车牌</label>
              <input type="text" v-model="ruleForm.vehicle_plate" placeholder="豫A·88F21" class="form-input" />
            </div>
            <div class="form-group flex-1">
              <label>司机联系手机</label>
              <input type="text" v-model="ruleForm.contact_phone" placeholder="13800000000" class="form-input" />
            </div>
          </div>

          <div class="form-group">
            <label>规则备注说明</label>
            <input type="text" v-model="ruleForm.remark" placeholder="如：每日上午10点前定点提货" class="form-input" />
          </div>

          <div class="form-group checkbox-group">
            <input type="checkbox" id="ruleActive" v-model="ruleForm.is_active" />
            <label for="ruleActive">立即启用此绑定规则</label>
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn" @click="showModal = false">取消</button>
          <button class="btn btn-primary" @click="submitRule" :disabled="!ruleForm.target_key || !ruleForm.driver_id">
            保存规则
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const rules = ref([])
const filterType = ref('ALL')
const searchKeyword = ref('')
const showModal = ref(false)
const editingId = ref(null)

const driverList = [
  { id: 'D01', name: '王师傅', plate: '豫A·88F21', phone: '13800138001' },
  { id: 'D02', name: '李师傅', plate: '豫A·55K90', phone: '13800138002' },
  { id: 'D03', name: '王建国', plate: '豫A·33D76', phone: '13800138003' },
  { id: 'D04', name: '赵志敏', plate: '豫A·91E44', phone: '13800138004' }
]

const ruleForm = reactive({
  rule_type: 'ADDRESS',
  target_key: '',
  driver_id: '',
  driver_name: '',
  vehicle_plate: '',
  contact_phone: '',
  is_active: true,
  remark: ''
})

async function fetchRules() {
  try {
    const query = new URLSearchParams()
    if (filterType.value !== 'ALL') query.append('rule_type', filterType.value)
    if (searchKeyword.value) query.append('search', searchKeyword.value)

    const res = await api.get(`/api/v1/ops/driver-bindings?${query.toString()}`)
    rules.value = res.data || []
  } catch (err) {
    toast.show('获取司机规则失败: ' + err.message, 'error')
  }
}

function openCreateModal() {
  editingId.value = null
  ruleForm.rule_type = 'ADDRESS'
  ruleForm.target_key = ''
  ruleForm.driver_id = ''
  ruleForm.driver_name = ''
  ruleForm.vehicle_plate = ''
  ruleForm.contact_phone = ''
  ruleForm.is_active = true
  ruleForm.remark = ''
  showModal.value = true
}

function editRule(rule) {
  editingId.value = rule.id
  ruleForm.rule_type = rule.rule_type
  ruleForm.target_key = rule.target_key
  ruleForm.driver_id = rule.driver_id
  ruleForm.driver_name = rule.driver_name
  ruleForm.vehicle_plate = rule.vehicle_plate
  ruleForm.contact_phone = rule.contact_phone
  ruleForm.is_active = rule.is_active
  ruleForm.remark = rule.remark || ''
  showModal.value = true
}

function onDriverSelect() {
  const d = driverList.find(item => item.id === ruleForm.driver_id)
  if (d) {
    ruleForm.driver_name = d.name
    ruleForm.vehicle_plate = d.plate
    ruleForm.contact_phone = d.phone
  }
}

async function submitRule() {
  try {
    if (editingId.value) {
      await api.put(`/api/v1/ops/driver-bindings/${editingId.value}`, ruleForm)
      toast.show('司机管理规则已更新', 'success')
    } else {
      await api.post('/api/v1/ops/driver-bindings', ruleForm)
      toast.show('司机管理规则已创建', 'success')
    }
    showModal.value = false
    fetchRules()
  } catch (err) {
    toast.show('保存规则失败: ' + err.message, 'error')
  }
}

async function deleteRule(id) {
  if (!confirm('确定删除该司机绑定规则吗？')) return
  try {
    await api.delete(`/api/v1/ops/driver-bindings/${id}`)
    toast.show('规则已删除', 'success')
    fetchRules()
  } catch (err) {
    toast.show('删除失败: ' + err.message, 'error')
  }
}

onMounted(() => {
  fetchRules()
})
</script>

<style scoped>
.driver-bindings-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
}

.card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 16px;
  box-shadow: var(--shadow-subtle);
}

.header-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-info h2 {
  font-size: 18px;
  font-weight: 700;
  color: var(--slate-900);
}

.header-info p {
  font-size: 12.5px;
  color: var(--slate-500);
  margin-top: 4px;
}

.filters-row {
  display: flex;
  gap: 16px;
  align-items: flex-end;
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.filter-item label {
  font-size: 11px;
  font-weight: 600;
  color: var(--slate-600);
}

.form-input {
  padding: 6px 10px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-sm);
  font-size: 13px;
  outline: none;
  background: #ffffff;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.data-table th, .data-table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid var(--slate-200);
}

.data-table th {
  background: var(--slate-50);
  font-weight: 600;
  color: var(--slate-700);
}

.subtext {
  font-size: 11px;
  color: var(--slate-500);
}

.status-chip {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
}

.status-chip.active {
  background: #dcfce7;
  color: #166534;
}

.status-chip.disabled {
  background: #f1f5f9;
  color: #64748b;
}

.action-buttons {
  display: flex;
  gap: 6px;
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
  width: 500px;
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

.radio-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 4px;
}

.radio-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  cursor: pointer;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.form-row {
  display: flex;
  gap: 12px;
}

.flex-1 {
  flex: 1;
}

.checkbox-group {
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.modal-footer {
  padding: 12px 18px;
  background: var(--slate-50);
  border-top: 1px solid var(--slate-200);
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.btn-xs {
  padding: 2px 6px;
  font-size: 11px;
}
</style>

