<template>
  <div class="client-area-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>地址管理</h2>
        <p>维护客户提货地址库与专属司机绑定关系。</p>
      </div>
      <button class="btn btn-primary" @click="openNew">新增地址</button>
    </div>

    <div class="stats-grid">
      <div class="mini-card">
        <span>总地址数</span>
        <b>{{ customers.length }}</b>
      </div>
      <div class="mini-card">
        <span>已绑定司机</span>
        <b class="blue">{{ boundDriverCount }}</b>
      </div>
      <div class="mini-card">
        <span>已定位</span>
        <b class="green">{{ locatedCount }}</b>
      </div>
    </div>

    <div class="card-table-panel">
      <div class="toolbar">
        <input v-model="query" class="input" placeholder="按客户名/别名/详细地址/联系人/绑定司机搜索..." />
        <select v-model="filter" class="select">
          <option value="all">全部地址</option>
          <option value="driver_bound">已绑定专属司机</option>
          <option value="located">已定位有效</option>
          <option value="pending">待定位</option>
        </select>
        <button class="btn" @click="loadAddresses">刷新</button>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="160">寄件人 / 客户名称</th>
              <th width="140">厂区/分部别名</th>
              <th>详细提货地址</th>
              <th width="150">现场联系人</th>
              <th width="150">绑定专属司机</th>
              <th width="140">经纬度定位</th>
              <th width="120">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="filtered.length === 0">
              <td colspan="7" class="text-center empty-cell">暂无匹配的客户地址记录</td>
            </tr>
            <tr v-for="item in filtered" :key="item.id">
              <td>
                <div class="font-bold text-primary">{{ item.customer }}</div>
                <div class="subtext">客户编码: {{ item.customer_code || 'CUS-DEFAULT' }}</div>
              </td>
              <td>
                <span class="alias-pill">{{ item.alias || '默认地址' }}</span>
              </td>
              <td>
                <div class="font-medium">{{ item.address }}</div>
              </td>
              <td>
                <div>{{ item.contact || '现场负责人' }}</div>
                <div class="subtext font-mono">{{ item.phone || '-' }}</div>
              </td>
              <td>
                <div v-if="item.driver_name" class="driver-bound-tag">
                  <strong>{{ item.driver_name }}</strong>
                </div>
                <span v-else class="text-slate-400 text-xs">未绑定司机</span>
              </td>
              <td>
                <span class="badge" :class="item.located ? 'badge-green' : 'badge-amber'">
                  {{ item.located ? `${item.lng.toFixed(4)}, ${item.lat.toFixed(4)}` : '待定位' }}
                </span>
              </td>
              <td>
                <div class="actions">
                  <button class="btn btn-xs btn-outline" @click="edit(item)">编辑</button>
                  <button class="btn btn-xs btn-danger" @click="deleteAddress(item.id)">删除</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 弹窗: 编辑/新增 -->
    <div v-if="editing" class="modal-backdrop" @click.self="editing = null">
      <div class="modal-card">
        <div class="modal-head">
          <h3>{{ editing.id ? '编辑客户地址与司机绑定' : '新增客户提货地址 (一客多址)' }}</h3>
          <button @click="editing = null">×</button>
        </div>

        <div class="form-row">
          <label class="flex-1">
            发货人 / 客户名称 (必填)
            <input v-model="editing.customer" class="input" placeholder="例如：逸云设备厂" />
          </label>
          <label class="flex-1">
            地址别名 (一客多址标识)
            <input v-model="editing.alias" class="input" placeholder="如：一厂提货处、二号库、新厂区" />
          </label>
        </div>

        <label>
          详细提货地址 (高德自动解析经纬度)
          <input v-model="editing.address" class="input" placeholder="例如：郑州市高新技术开发区红叶路28号" />
        </label>

        <div class="form-row">
          <label class="flex-1">
            现场提货联系人
            <input v-model="editing.contact" class="input" placeholder="如：张主管" />
          </label>
          <label class="flex-1">
            联系手机
            <input v-model="editing.phone" class="input" placeholder="如：13800000000" />
          </label>
        </div>

        <div class="form-row">
          <label class="flex-1">
            绑定提货司机 (选填，自动派工时调用)
            <select v-model="editing.driver_id" class="input" @change="onDriverChange">
              <option value="">-- 不绑定固定司机 --</option>
              <option v-for="d in driverList" :key="d.id" :value="d.id">
                {{ d.name }} ({{ d.plate }})
              </option>
            </select>
          </label>
          <label class="flex-1">
            专属司机姓名
            <input v-model="editing.driver_name" class="input" placeholder="如：王师傅" />
          </label>
        </div>

        <label class="check">
          <input type="checkbox" v-model="editing.geocode" />
          自动调用高德 LBS API 解析最新定位坐标 (lng/lat)
        </label>

        <div class="modal-actions">
          <button class="btn" @click="editing = null">取消</button>
          <button class="btn btn-primary" @click="save">保存客户地址</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()
const query = ref('')
const filter = ref('all')
const editing = ref(null)
const customers = ref([])

const driverList = [
  { id: 'D01', name: '王师傅', plate: '豫A·88F21' },
  { id: 'D02', name: '李师傅', plate: '豫A·55K90' },
  { id: 'D03', name: '王建国', plate: '豫A·33D76' },
  { id: 'D04', name: '赵志敏', plate: '豫A·91E44' }
]

const mapAddress = x => ({
  id: x.id,
  customer_code: x.customer_code,
  customer: x.customer_name,
  alias: x.alias || '默认地址',
  address: x.address,
  contact: x.contact_name || '',
  phone: x.contact_phone || '',
  driver_id: x.driver_id || '',
  driver_name: x.driver_name || '',
  lng: x.lng,
  lat: x.lat,
  located: x.geocode_status === 'RESOLVED'
})

const locatedCount = computed(() => customers.value.filter(x => x.located).length)
const boundDriverCount = computed(() => customers.value.filter(x => x.driver_id).length)

const filtered = computed(() => {
  return customers.value.filter(x => {
    const q = query.value.trim().toLowerCase()
    const matchesQuery = !q || [x.customer, x.alias, x.address, x.contact, x.driver_name].join(' ').toLowerCase().includes(q)
    if (!matchesQuery) return false

    if (filter.value === 'driver_bound') return !!x.driver_id
    if (filter.value === 'located') return x.located
    if (filter.value === 'pending') return !x.located
    return true
  })
})

async function loadAddresses() {
  try {
    const result = await api.get('/api/v1/ops/customers/addresses')
    customers.value = (result.addresses || []).map(mapAddress)
  } catch (error) {
    toast.show('客户地址接口暂不可用: ' + error.message, 'error')
  }
}

function openNew() {
  editing.value = {
    id: '',
    customer_code: '',
    customer: '',
    alias: '厂区1',
    address: '',
    contact: '',
    phone: '',
    driver_id: '',
    driver_name: '',
    geocode: true,
    located: false
  }
}

function edit(item) {
  editing.value = { ...item, geocode: true }
}

function onDriverChange() {
  const d = driverList.find(x => x.id === editing.value.driver_id)
  if (d) {
    editing.value.driver_name = d.name
  } else {
    editing.value.driver_name = ''
  }
}

async function save() {
  if (!editing.value.customer || !editing.value.address) {
    toast.show('请填写发货客户名称与详细地址', 'error')
    return
  }

  try {
    const payload = {
      customer_name: editing.value.customer,
      alias: editing.value.alias,
      address: editing.value.address,
      contact_name: editing.value.contact,
      contact_phone: editing.value.phone,
      driver_id: editing.value.driver_id || null,
      driver_name: editing.value.driver_name || null,
      city: '郑州',
      geocode: editing.value.geocode
    }

    if (editing.value.id && editing.value.id.startsWith('ADDR-')) {
      await api.put(`/api/v1/ops/customers/addresses/${editing.value.id}`, payload)
      toast.show('客户地址与司机绑定更新成功', 'success')
    } else {
      await api.post('/api/v1/ops/customers/addresses', payload)
      toast.show('客户地址添加成功 (已支持一客多址)', 'success')
    }

    editing.value = null
    loadAddresses()
  } catch (error) {
    toast.show(error.message || '地址保存失败', 'error')
  }
}

async function deleteAddress(id) {
  if (!confirm('确定删除该提货地址吗？')) return
  try {
    await api.delete(`/api/v1/ops/customers/addresses/${id}`)
    toast.show('地址已删除', 'success')
    loadAddresses()
  } catch (err) {
    toast.show('删除失败: ' + err.message, 'error')
  }
}

onMounted(loadAddresses)
</script>

<style scoped>
.client-area-container {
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

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}

.mini-card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 14px 18px;
  box-shadow: var(--shadow-subtle);
}

.mini-card span {
  display: block;
  color: var(--slate-500);
  font-size: 12px;
}

.mini-card b {
  font-size: 22px;
  margin-top: 4px;
  display: inline-block;
}

.green { color: #059669; }
.blue { color: var(--primary); }

.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-subtle);
}

.toolbar {
  display: flex;
  gap: 10px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--slate-200);
  background: var(--slate-50);
}

.input, .select {
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
  background: #ffffff;
  font-size: 13px;
}

.toolbar .input {
  flex: 1;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.data-table th, .data-table td {
  padding: 10px 14px;
  text-align: left;
  border-bottom: 1px solid var(--slate-200);
}

.data-table th {
  background: #f8fafc;
  color: var(--slate-700);
  font-weight: 600;
}

.alias-pill {
  background: #eff6ff;
  color: var(--primary);
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11.5px;
  font-weight: 500;
}

.driver-bound-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
}

.subtext {
  font-size: 11px;
  color: var(--slate-500);
}

.actions {
  display: flex;
  gap: 6px;
}

.modal-backdrop {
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
  padding: 20px;
  width: min(580px, calc(100vw - 32px));
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
}

.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--slate-200);
  padding-bottom: 10px;
}

.modal-head button {
  border: none;
  background: none;
  font-size: 22px;
  cursor: pointer;
}

.modal-card label {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 12px;
  color: var(--slate-700);
  font-weight: 500;
}

.form-row {
  display: flex;
  gap: 12px;
}

.flex-1 {
  flex: 1;
}

.check {
  flex-direction: row !important;
  align-items: center;
  gap: 8px !important;
  cursor: pointer;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 8px;
}

.btn-xs {
  padding: 2px 6px;
  font-size: 11px;
}
</style>
