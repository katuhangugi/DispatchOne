<template>
  <div class="order-capture-page">
    <!-- 多账号管理卡片区 -->
    <div class="card header-shunxin-card">
      <div class="shunxin-header-top">
        <div class="header-title">
          <strong>顺心捷达账号管理</strong>
          <span class="badge badge-blue">{{ shunxinAccounts.length }} 个账号</span>
          <span class="badge badge-green" v-if="activeCount > 0">{{ activeCount }} 活跃</span>
        </div>
        <div class="header-actions">
          <button class="btn btn-sm btn-success" @click="syncAllAccounts" :disabled="loadingSync">
            全部同步
          </button>
          <button class="btn btn-sm btn-primary" @click="openAddAccount">
            添加账号
          </button>
        </div>
      </div>
      <div class="accounts-grid">
        <div v-for="acc in shunxinAccounts" :key="acc.id" class="account-card"
             :class="'status-' + acc.session_status">
          <div class="account-header">
            <span class="status-dot" :class="statusDotClass(acc)"></span>
            <strong>{{ acc.label }}</strong>
            <span class="badge" :class="statusBadgeClass(acc)">{{ statusText(acc) }}</span>
            <span class="badge badge-slate" v-if="acc.is_self_operated">自营</span>
            <span class="badge badge-purple" v-else>加盟</span>
          </div>
          <div class="account-stores">
            <span class="store-tag" v-for="store in (acc.sub_stores || [])" :key="store">{{ store }}</span>
            <span v-if="!acc.sub_stores || acc.sub_stores.length === 0" class="text-muted">暂无子店铺</span>
          </div>
          <div class="account-meta">
            <span v-if="acc.last_sync_time">最后同步: {{ formatTime(acc.last_sync_time) }}</span>
            <span v-else class="text-muted">尚未同步</span>
          </div>
          <div class="account-actions">
            <button v-if="acc.session_status === 'CONNECTED_ACTIVE'" class="btn btn-xs btn-primary"
                    @click="syncSingleAccount(acc.id)">同步数据</button>
            <button v-if="acc.session_status === 'CONNECTED_ACTIVE'" class="btn btn-xs btn-outline"
                    @click="initiateScan(acc.id)" title="重新扫码授权刷新令牌">重新扫码</button>

            <button v-if="acc.session_status === 'PENDING_SCAN'" class="btn btn-xs btn-warning"
                    @click="initiateScan(acc.id)">扫码登录</button>
            <button v-if="acc.session_status === 'PENDING_SCAN'" class="btn btn-xs btn-success"
                    @click="confirmScan(acc.id)">确认已扫</button>

            <button v-if="acc.session_status !== 'CONNECTED_ACTIVE' && acc.session_status !== 'PENDING_SCAN'" class="btn btn-xs btn-warning"
                    @click="initiateScan(acc.id)">扫码登录</button>

            <button class="btn btn-xs btn-outline" @click="editAccount(acc)">配置</button>
            <button class="btn btn-xs btn-danger-outline" @click="deleteAccount(acc.id)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选面板: 预开单条件筛选 -->
    <div class="card filter-card">
      <div class="card-header">
        <div class="card-title">
          <strong>预开单筛选</strong>
          <span class="subtitle">未激活订单池</span>
        </div>
        <div class="header-tools">
          <button class="btn btn-sm" @click="resetFilters">重置</button>
          <button class="btn btn-sm btn-primary" @click="fetchPreOrders" :disabled="loadingOrders">
            查询
          </button>
        </div>
      </div>

      <div class="filters-grid">
        <div class="filter-item">
          <label>来源账号</label>
          <select v-model="filters.account_id" class="form-input">
            <option value="">全部账号</option>
            <option v-for="acc in shunxinAccounts" :key="acc.id" :value="acc.id">{{ acc.label }}</option>
          </select>
        </div>
        <div class="filter-item">
          <label>开单日期 (YYYY-MM-DD)</label>
          <input type="date" v-model="filters.date" class="form-input" />
        </div>
        <div class="filter-item">
          <label>时段起始</label>
          <input type="time" v-model="filters.start_time" class="form-input" />
        </div>
        <div class="filter-item">
          <label>时段截止</label>
          <input type="time" v-model="filters.end_time" class="form-input" />
        </div>
        <div class="filter-item">
          <label>二级店铺 / 网点名称</label>
          <input type="text" v-model="filters.branch_name" placeholder="如：未来路一分店" class="form-input" />
        </div>
        <div class="filter-item">
          <label>客户名称</label>
          <input type="text" v-model="filters.customer_name" placeholder="如：逸云设备厂" class="form-input" />
        </div>
        <div class="filter-item">
          <label>开单人</label>
          <input type="text" v-model="filters.biller_name" placeholder="如：张丽" class="form-input" />
        </div>
        <div class="filter-item">
          <label>订单激活状态</label>
          <select v-model="filters.status" class="form-input">
            <option value="UNACTIVATED">未激活 (待抓取)</option>
            <option value="CAPTURED">已抓取入池</option>
            <option value="ALL">全部预开单</option>
          </select>
        </div>
      </div>
    </div>

    <!-- 地址补录面板 -->
    <div class="card address-action-panel">
      <div class="card-header">
        <div class="card-title">
          <strong>地址补录</strong>
          <span class="subtitle">针对未补齐提货地址的订单进行快速补全</span>
        </div>
        <div class="panel-buttons">
          <button class="btn btn-outline-success" @click="handleAutoFillAddress" :disabled="selectedWaybills.length === 0 && !filters.customer_name">
            规则自动补录
          </button>
          <button class="btn btn-warning" @click="openManualBatchModal" :disabled="selectedWaybills.length === 0 && !filters.customer_name && !filters.biller_name">
            批量手动补录 (已选 {{ selectedWaybills.length }} 票)
          </button>
        </div>
      </div>
    </div>

    <!-- 订单列表与一键抓取 -->
    <div class="card table-card">
      <div class="table-toolbar">
        <div class="toolbar-left">
          <input type="checkbox" :checked="isAllSelected" @change="toggleSelectAll" id="selectAllPre" />
          <label for="selectAllPre" class="cursor-pointer">全选当前 (共 {{ preOrders.length }} 票)</label>
          <span class="badge badge-blue" v-if="selectedWaybills.length > 0">已选 {{ selectedWaybills.length }} 票</span>
        </div>
        <div class="toolbar-right">
          <button class="btn btn-success" @click="handleBatchCapture" :disabled="selectedWaybills.length === 0 || loadingCapture">
            批量抓取入池 ({{ selectedWaybills.length }})
          </button>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="40" style="text-align: center;">选</th>
              <th>运单号</th>
              <th>开单时间</th>
              <th>来源账号</th>
              <th>二级店铺网点</th>
              <th>客户名称</th>
              <th>开单人</th>
              <th>提货地址状态</th>
              <th>包装品类</th>
              <th>重量/体积</th>
              <th>订单状态</th>
              <th>快捷操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="preOrders.length === 0">
              <td colspan="12" class="text-center empty-cell">
                暂无符合筛选条件的订单数据
              </td>
            </tr>
            <tr v-for="order in preOrders" :key="order.id" :class="{ 'row-no-address': !order.has_address }">
              <td style="text-align: center;">
                <input type="checkbox" :value="order.waybill_no" v-model="selectedWaybills" />
              </td>
              <td class="font-mono font-bold">{{ order.waybill_no }}</td>
              <td class="font-mono text-sm">{{ order.order_date }} {{ order.order_time }}</td>
              <td><span class="badge badge-slate" v-if="order.account_label">{{ order.account_label }}</span><span v-else class="text-muted">-</span></td>
              <td>{{ order.branch_name }}</td>
              <td class="font-medium">{{ order.customer_name }}</td>
              <td><span class="biller-tag">{{ order.biller_name }}</span></td>
              <td>
                <div v-if="order.has_address" class="address-text">
                  <span class="badge badge-green">已补齐</span>
                  <span>{{ order.pickup_address }}</span>
                </div>
                <div v-else class="address-text-missing">
                  <span class="badge badge-red">待补录地址</span>
                  <button class="btn btn-link btn-xs" @click="openSingleAddressFill(order)">补录</button>
                </div>
              </td>
              <td><span class="badge badge-slate">{{ order.packaging_category }}</span></td>
              <td class="font-mono text-sm">
                <strong>{{ order.weight_tons || (order.weight_kg / 1000).toFixed(2) }}</strong> T / {{ order.volume_cbm }} m³
              </td>
              <td>
                <span class="badge" :class="order.status === 'UNACTIVATED' ? 'badge-amber' : 'badge-green'">
                  {{ order.status === 'UNACTIVATED' ? '未激活' : '已抓取' }}
                </span>
              </td>
              <td>
                <button
                  class="btn btn-xs btn-primary"
                  @click="captureSingle(order.waybill_no)"
                  :disabled="order.status === 'CAPTURED'"
                >
                  {{ order.status === 'CAPTURED' ? '已入池' : '抓取入池' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 弹窗: 手工批量补录指定地址 -->
    <div class="modal-overlay" v-if="showManualBatchModal" @click.self="showManualBatchModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>批量补录提货地址</h3>
          <button class="close-btn" @click="showManualBatchModal = false">×</button>
        </div>
        <div class="modal-body">
          <div class="notice-info">
            将为已选 <strong>{{ selectedWaybills.length }}</strong> 票订单统一补录提货地址，系统将自动调用高德 LBS 获取经纬度。
          </div>
          <div class="form-group">
            <label>从常用客户地址库中选择：</label>
            <select v-model="batchAddressForm.selectedAddressId" class="form-input" @change="onPresetAddressSelect">
              <option value="">-- 选择已有地址库快速填充 --</option>
              <option v-for="addr in presetAddresses" :key="addr.id" :value="addr.id">
                [{{ addr.customer_name }}] {{ addr.alias }} - {{ addr.address }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>详细提货地址 (必填)</label>
            <input type="text" v-model="batchAddressForm.targetAddress" placeholder="如：郑州市高新技术开发区红叶路28号" class="form-input" />
          </div>
          <div class="form-row">
            <div class="form-group flex-1">
              <label>现场联系人</label>
              <input type="text" v-model="batchAddressForm.targetContact" placeholder="如：李主管" class="form-input" />
            </div>
            <div class="form-group flex-1">
              <label>联系电话</label>
              <input type="text" v-model="batchAddressForm.targetPhone" placeholder="如：13800000000" class="form-input" />
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn" @click="showManualBatchModal = false">取消</button>
          <button class="btn btn-primary" @click="submitBatchManualAddress" :disabled="!batchAddressForm.targetAddress">
            确认批量补录
          </button>
        </div>
      </div>
    </div>

    <!-- 弹窗: 添加/编辑账号 -->
    <div class="modal-overlay" v-if="showAccountModal" @click.self="showAccountModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>{{ editingAccount ? '编辑账号' : '添加顺心捷达账号' }}</h3>
          <button class="close-btn" @click="showAccountModal = false">×</button>
        </div>
        <div class="modal-body">
          <div class="notice-info">
            每个账号对应一个独立的顺心系统登录身份，扫码认证后即可自动拉取该账号下所有子店铺的订单数据。
          </div>
          <div class="form-group">
            <label>账号名称/标签</label>
            <input type="text" v-model="accountForm.label" placeholder="如：账号四 (新合作)" class="form-input" />
          </div>
          <div class="form-group">
            <label>子店铺 (逗号分隔)</label>
            <input type="text" v-model="accountForm.sub_stores" placeholder="如：顺心某某路营业部, 顺心某某区分拨" class="form-input" />
          </div>
          <div class="form-group checkbox-group">
            <input type="checkbox" id="selfOperated" v-model="accountForm.is_self_operated" />
            <label for="selfOperated">自营账号 (非加盟)</label>
          </div>
          <div class="form-group">
            <label>AppKey</label>
            <input type="text" v-model="accountForm.app_key" class="form-input" />
          </div>
          <div class="form-group">
            <label>AppSecret</label>
            <input type="password" v-model="accountForm.app_secret" class="form-input" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn" @click="showAccountModal = false">取消</button>
          <button class="btn btn-primary" @click="saveAccount" :disabled="!accountForm.label">
            {{ editingAccount ? '保存修改' : '创建账号' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 弹窗: QR 扫码登录 -->
    <div class="modal-overlay" v-if="showScanModal" @click.self="closeScanModal">
      <div class="modal-card" style="max-width: 440px;">
        <div class="modal-header">
          <div style="text-align: left;">
            <h3 style="margin: 0; font-size: 16px;">顺心捷达账号扫码授权</h3>
            <span style="font-size: 12px; color: var(--slate-500);">{{ scanModalAccount?.label }} ({{ scanModalAccount?.id }})</span>
          </div>
          <button class="close-btn" @click="closeScanModal">×</button>
        </div>
        <div class="modal-body" style="text-align: center;">
          <div style="display: flex; align-items: center; justify-content: center; gap: 8px; margin-bottom: 12px; font-size: 13px;">
            <span class="status-dot pending"></span>
            <span style="color: var(--amber-600); font-weight: 500;">等待手机扫码授权中...</span>
          </div>

          <div style="display: flex; justify-content: center; margin-bottom: 14px;">
            <div style="padding: 12px; background: #fff; border: 1px solid var(--slate-200); border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05);">
              <img
                :src="scanModalAccount?.qr_code_image || (`https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(scanModalAccount?.login_url || '')}`)"
                alt="扫码登录二维码"
                style="display: block; border-radius: 4px;"
                width="200"
                height="200"
              />
            </div>
          </div>

          <div style="background: var(--slate-50); border: 1px solid var(--slate-200); border-radius: 8px; padding: 10px 14px; text-align: left; font-size: 12px; margin-bottom: 14px; color: var(--slate-600); line-height: 1.6;">
            <div><strong>账号模式：</strong>{{ scanModalAccount?.is_self_operated ? '自营总账号' : '加盟合作账号' }}</div>
            <div v-if="scanModalAccount?.sub_stores && scanModalAccount.sub_stores.length > 0">
              <strong>涵盖网点：</strong>{{ scanModalAccount.sub_stores.join('、') }}
            </div>
            <div style="margin-top: 4px; color: var(--slate-500);">
              请使用顺心捷达 APP 或掌上顺心小程序，扫描上方二维码完成登录授权。
            </div>
          </div>

          <div style="display: flex; justify-content: center; gap: 10px;">
            <button class="btn btn-sm btn-outline" @click="initiateScan(scanModalAccount?.id)">刷新二维码</button>
            <button class="btn btn-sm btn-success" @click="confirmScan(scanModalAccount?.id)">确认已完成扫码</button>
          </div>
        </div>
        <div class="modal-footer" style="justify-content: flex-end;">
          <button class="btn btn-sm" @click="closeScanModal">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

// ---- Multi-account state ----
const shunxinAccounts = ref([])
const loadingSync = ref(false)
const showAccountModal = ref(false)
const showScanModal = ref(false)
const scanModalAccount = ref(null)
const editingAccount = ref(null)
const accountForm = reactive({
  label: '',
  sub_stores: '',
  is_self_operated: true,
  app_key: 'sx-jm-portal',
  app_secret: 'Sx@123456789'
})

const activeCount = computed(() => shunxinAccounts.value.filter(a => a.session_status === 'CONNECTED_ACTIVE').length)

function statusDotClass(acc) {
  return acc.session_status === 'CONNECTED_ACTIVE' ? 'online' : acc.session_status === 'PENDING_SCAN' ? 'pending' : 'offline'
}
function statusBadgeClass(acc) {
  return acc.session_status === 'CONNECTED_ACTIVE' ? 'badge-green' : acc.session_status === 'PENDING_SCAN' ? 'badge-amber' : 'badge-red'
}
function statusText(acc) {
  return acc.session_status === 'CONNECTED_ACTIVE' ? '已连接' : acc.session_status === 'PENDING_SCAN' ? '待扫码' : '已过期'
}
function formatTime(isoStr) {
  if (!isoStr) return '-'
  try { return new Date(isoStr).toLocaleString('zh-CN') } catch { return isoStr }
}

async function fetchShunxinAccounts() {
  try {
    const res = await api.get('/api/v1/orders/shunxin-accounts')
    shunxinAccounts.value = res.data || []
  } catch (err) {
    toast.show('获取账号列表失败: ' + err.message, 'error')
  }
}

async function syncAllAccounts() {
  loadingSync.value = true
  try {
    const res = await api.post('/api/v1/orders/sync-from-shunxin', {
      date: filters.date,
      branch_name: filters.branch_name,
      customer_name: filters.customer_name
    })
    toast.show(res.message || '已成功同步所有活跃账号！', 'success')
    fetchPreOrders()
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('全部同步失败: ' + err.message, 'error')
  } finally {
    loadingSync.value = false
  }
}

async function syncSingleAccount(accountId) {
  loadingSync.value = true
  try {
    const res = await api.post('/api/v1/orders/sync-from-shunxin', {
      date: filters.date,
      account_id: accountId
    })
    toast.show(res.message || '单账号同步成功！', 'success')
    fetchPreOrders()
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('同步失败: ' + err.message, 'error')
  } finally {
    loadingSync.value = false
  }
}

async function initiateScan(accountId) {
  try {
    const res = await api.post(`/api/v1/orders/shunxin-accounts/${accountId}/initiate-scan`)
    const acc = shunxinAccounts.value.find(a => a.id === accountId)
    scanModalAccount.value = {
      id: accountId,
      label: acc?.label || accountId,
      sub_stores: acc?.sub_stores || [],
      is_self_operated: acc?.is_self_operated ?? true,
      login_url: res.login_url || 'https://login.sxjdfreight.com/login-web/index.html',
      qr_code_image: res.qr_code_image || ''
    }
    showScanModal.value = true
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('发起扫码失败: ' + err.message, 'error')
  }
}

function closeScanModal() {
  showScanModal.value = false
  scanModalAccount.value = null
}

async function confirmScan(accountId) {
  try {
    const res = await api.post(`/api/v1/orders/shunxin-accounts/${accountId}/confirm-scan`)
    toast.show(res.message || '扫码确认成功，账号已激活！', 'success')
    showScanModal.value = false
    scanModalAccount.value = null
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('确认扫码失败: ' + err.message, 'error')
  }
}

function openAddAccount() {
  editingAccount.value = null
  accountForm.label = ''
  accountForm.sub_stores = ''
  accountForm.is_self_operated = true
  accountForm.app_key = 'sx-jm-portal'
  accountForm.app_secret = 'Sx@123456789'
  showAccountModal.value = true
}

function editAccount(acc) {
  editingAccount.value = acc
  accountForm.label = acc.label
  accountForm.sub_stores = (acc.sub_stores || []).join(', ')
  accountForm.is_self_operated = acc.is_self_operated
  accountForm.app_key = acc.app_key || 'sx-jm-portal'
  accountForm.app_secret = 'Sx@123456789'
  showAccountModal.value = true
}

async function saveAccount() {
  try {
    const stores = accountForm.sub_stores
      ? accountForm.sub_stores.split(',').map(s => s.trim()).filter(Boolean)
      : []
    const res = await api.post('/api/v1/orders/shunxin-accounts', {
      label: accountForm.label,
      sub_stores: stores,
      is_self_operated: accountForm.is_self_operated,
      app_key: accountForm.app_key,
      app_secret: accountForm.app_secret
    })
    toast.show(res.message || '账号已保存', 'success')
    showAccountModal.value = false
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('保存账号失败: ' + err.message, 'error')
  }
}

async function deleteAccount(accountId) {
  if (!confirm('确认删除该顺心账号？')) return
  try {
    const res = await api.delete(`/api/v1/orders/shunxin-accounts/${accountId}`)
    toast.show(res.message || '账号已删除', 'success')
    fetchShunxinAccounts()
  } catch (err) {
    toast.show('删除失败: ' + err.message, 'error')
  }
}

// ---- Filters & Pre-orders (unchanged logic) ----
const filters = reactive({
  date: new Date().toISOString().slice(0, 10),
  start_time: '',
  end_time: '',
  branch_name: '',
  customer_name: '',
  biller_name: '',
  account_id: '',
  status: 'UNACTIVATED'
})

const preOrders = ref([])
const selectedWaybills = ref([])
const loadingOrders = ref(false)
const loadingCapture = ref(false)

const showManualBatchModal = ref(false)
const presetAddresses = ref([])
const batchAddressForm = reactive({
  selectedAddressId: '',
  targetAddress: '',
  targetContact: '',
  targetPhone: ''
})

const isAllSelected = computed(() => {
  return preOrders.value.length > 0 && selectedWaybills.value.length === preOrders.value.length
})

function toggleSelectAll() {
  if (isAllSelected.value) {
    selectedWaybills.value = []
  } else {
    selectedWaybills.value = preOrders.value.map(o => o.waybill_no)
  }
}

async function fetchPreOrders() {
  loadingOrders.value = true
  try {
    const query = new URLSearchParams()
    if (filters.date) query.append('date', filters.date)
    if (filters.start_time) query.append('start_time', filters.start_time)
    if (filters.end_time) query.append('end_time', filters.end_time)
    if (filters.branch_name) query.append('branch_name', filters.branch_name)
    if (filters.customer_name) query.append('customer_name', filters.customer_name)
    if (filters.biller_name) query.append('biller_name', filters.biller_name)
    if (filters.account_id) query.append('account_id', filters.account_id)
    if (filters.status) query.append('status', filters.status)

    const res = await api.get(`/api/v1/orders/pre-orders?${query.toString()}`)
    preOrders.value = res.data || []
    selectedWaybills.value = []
  } catch (err) {
    toast.show('检索预开单失败: ' + err.message, 'error')
  } finally {
    loadingOrders.value = false
  }
}

function resetFilters() {
  filters.date = new Date().toISOString().slice(0, 10)
  filters.start_time = ''
  filters.end_time = ''
  filters.branch_name = ''
  filters.customer_name = ''
  filters.biller_name = ''
  filters.account_id = ''
  filters.status = 'UNACTIVATED'
  fetchPreOrders()
}

async function handleBatchCapture() {
  if (selectedWaybills.value.length === 0) return
  loadingCapture.value = true
  try {
    const res = await api.post('/api/v1/orders/batch-capture', {
      waybill_nos: selectedWaybills.value
    })
    toast.show(res.message || `成功高速抓取 ${selectedWaybills.value.length} 票预开单！`, 'success')
    fetchPreOrders()
  } catch (err) {
    toast.show('抓取失败: ' + err.message, 'error')
  } finally {
    loadingCapture.value = false
  }
}

async function captureSingle(waybillNo) {
  loadingCapture.value = true
  try {
    await api.post('/api/v1/orders/batch-capture', { waybill_nos: [waybillNo] })
    toast.show(`运单 ${waybillNo} 成功抓取入池！`, 'success')
    fetchPreOrders()
  } catch (err) {
    toast.show('抓取失败: ' + err.message, 'error')
  } finally {
    loadingCapture.value = false
  }
}

async function handleAutoFillAddress() {
  try {
    const res = await api.post('/api/v1/orders/batch-fill-address', {
      mode: 'AUTO',
      waybill_nos: selectedWaybills.value.length > 0 ? selectedWaybills.value : null,
      customer_name: filters.customer_name || null
    })
    toast.show(res.message, 'success')
    fetchPreOrders()
  } catch (err) {
    toast.show('自动补录地址失败: ' + err.message, 'error')
  }
}

async function fetchPresetAddresses() {
  try {
    const res = await api.get('/api/v1/ops/customers/addresses')
    presetAddresses.value = res.addresses || []
  } catch (e) {
    console.error(e)
  }
}

function openManualBatchModal() {
  fetchPresetAddresses()
  batchAddressForm.selectedAddressId = ''
  batchAddressForm.targetAddress = ''
  batchAddressForm.targetContact = ''
  batchAddressForm.targetPhone = ''
  showManualBatchModal.value = true
}

function openSingleAddressFill(order) {
  selectedWaybills.value = [order.waybill_no]
  openManualBatchModal()
}

function onPresetAddressSelect() {
  const matched = presetAddresses.value.find(a => a.id === batchAddressForm.selectedAddressId)
  if (matched) {
    batchAddressForm.targetAddress = matched.address
    batchAddressForm.targetContact = matched.contact_name || ''
    batchAddressForm.targetPhone = matched.contact_phone || ''
  }
}

async function submitBatchManualAddress() {
  try {
    const res = await api.post('/api/v1/orders/batch-fill-address', {
      mode: 'MANUAL_BATCH',
      waybill_nos: selectedWaybills.value.length > 0 ? selectedWaybills.value : null,
      customer_name: filters.customer_name || null,
      biller_name: filters.biller_name || null,
      target_address: batchAddressForm.targetAddress,
      target_contact: batchAddressForm.targetContact,
      target_phone: batchAddressForm.targetPhone
    })
    toast.show(res.message, 'success')
    showManualBatchModal.value = false
    fetchPreOrders()
  } catch (err) {
    toast.show('批量补录失败: ' + err.message, 'error')
  }
}

onMounted(() => {
  fetchShunxinAccounts()
  fetchPreOrders()
})
</script>

<style scoped>
.order-capture-page {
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

.header-shunxin-card {
  background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
  border-left: 4px solid var(--primary);
}

.shunxin-header-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

/* Account cards grid */
.accounts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 12px;
  margin-top: 12px;
}

.account-card {
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 12px;
  background: #fff;
  transition: box-shadow 0.15s;
}

.account-card:hover {
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.account-card.status-CONNECTED_ACTIVE {
  border-left: 4px solid #10b981;
}

.account-card.status-PENDING_SCAN {
  border-left: 4px solid #f59e0b;
}

.account-card.status-EXPIRED {
  border-left: 4px solid #ef4444;
}

.account-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.account-stores {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-bottom: 6px;
}

.store-tag {
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  color: var(--slate-700);
}

.account-meta {
  font-size: 11px;
  color: var(--slate-500);
  margin-bottom: 8px;
}

.account-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
}

.status-dot.online { background: #10b981; }
.status-dot.pending { background: #f59e0b; }
.status-dot.offline { background: #ef4444; }

.btn-danger-outline {
  background: #fff;
  color: #ef4444;
  border: 1px solid #fca5a5;
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  cursor: pointer;
}

.btn-danger-outline:hover {
  background: #fef2f2;
}

.badge-purple {
  background: #f3e8ff;
  color: #7c3aed;
}

.text-muted {
  color: var(--slate-400);
  font-size: 11px;
}

/* Filter card */
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-title .subtitle {
  font-size: 12px;
  color: var(--slate-500);
  font-weight: normal;
  margin-left: 6px;
}

.filters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 12px;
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

.form-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.1);
}

.address-action-panel {
  background: #faf5ff;
  border-color: #e9d5ff;
}

.panel-buttons {
  display: flex;
  gap: 10px;
}

.table-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--slate-200);
  margin-bottom: 8px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.table-container {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.data-table th, .data-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--slate-200);
}

.data-table th {
  background: var(--slate-50);
  color: var(--slate-700);
  font-weight: 600;
  white-space: nowrap;
}

.row-no-address {
  background: #fffbeb;
}

.address-text {
  display: flex;
  align-items: center;
  gap: 6px;
}

.address-text-missing {
  display: flex;
  align-items: center;
  gap: 6px;
}

.biller-tag {
  background: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
  color: var(--slate-700);
}

/* Modals */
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
  width: 520px;
  max-width: 90vw;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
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

.btn-outline-success {
  background: #ecfdf5;
  color: #059669;
  border: 1px solid #a7f3d0;
}

.btn-outline-success:hover {
  background: #d1fae5;
}

.btn-xs {
  padding: 2px 6px;
  font-size: 11px;
}
</style>
