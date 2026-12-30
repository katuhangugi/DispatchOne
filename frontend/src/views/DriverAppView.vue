<template>
  <div class="driver-app-shell">
    <div class="driver-phone">
      <!-- 手机顶部标题 -->
      <header class="driver-header">
        <div class="driver-header-main">
          <span class="eyebrow">司机工作台</span>
          <h1>{{ currentDriver.name }} ({{ currentDriver.plate }})</h1>
        </div>
        <div class="driver-switch-box">
          <select v-model="selectedDriverId" @change="loadDriverData" class="driver-select">
            <option value="D01">王师傅 (豫A·88F21)</option>
            <option value="D02">李师傅 (豫A·55K90)</option>
            <option value="D03">王建国 (豫A·33D76)</option>
            <option value="D04">赵志敏 (豫A·91E44)</option>
          </select>
        </div>
      </header>

      <!-- 标签栏切换 -->
      <div class="driver-tabs">
        <button :class="{ active: currentTab === 'groups' }" @click="currentTab = 'groups'">
          提货任务 ({{ taskGroups.length }})
        </button>
        <button :class="{ active: currentTab === 'earnings' }" @click="currentTab = 'earnings'">
          提成流水
        </button>
      </div>

      <div class="sync-toolbar">
        <div><span class="sync-dot" :class="{ loading: isLoading, error: loadError }"></span><strong>{{ loadError ? '连接异常' : '实时任务' }}</strong><small v-if="lastLoadedAt"> · {{ lastLoadedAt }}</small></div>
        <div class="sync-actions"><button class="priority-filter" :class="{ active: showPriorityOnly }" @click="showPriorityOnly = !showPriorityOnly">优先任务</button><button class="refresh-btn" :disabled="isLoading" @click="loadDriverData">{{ isLoading ? '同步中...' : '刷新' }}</button></div>
      </div>
      <main class="driver-content">
        <!-- 标签 1: 需求 7.B 按地址呈现作业任务卡片 -->
        <section v-if="currentTab === 'groups'" class="groups-section">
          <!-- 总体统计 -->
          <div class="today-overview-card">
            <div class="ov-item">
              <span>待提货地址</span>
              <strong>{{ taskGroups.length }}</strong>
            </div>
            <div class="ov-item">
              <span>总单量</span>
              <strong>{{ totalOrders }} <small>单</small></strong>
            </div>
            <div class="ov-item">
              <span>总吨位</span>
              <strong>{{ totalTons }} <small>T</small></strong>
            </div>
            <div class="ov-item">
              <span>总体积</span>
              <strong>{{ totalVolume }} <small>m³</small></strong>
            </div>
          </div>

          <!-- 任务地址卡片列表: 严格符合需求示例 -->
          <!-- 逸云设备厂 35单 0.5T 4m³ [领取] [拒绝] -->
          <div class="group-cards-list">
            <div v-if="loadError" class="empty-hint-card error-hint">&#26242;&#26102;&#26080;&#27861;&#21152;&#36733;&#20219;&#21153;&#65292;&#35831;&#26816;&#26597;&#32593;&#32476;&#21518;&#21047;&#26032;&#12290;</div>
            <div v-else-if="visibleTaskGroups.length === 0" class="empty-hint-card">
              当前暂无指派给您的待提货地址任务，调度中心派工后将自动呈现在此。
            </div>

            <article
              v-for="group in visibleTaskGroups"
              :key="group.address"
              class="address-task-card"
              :class="{ 'card-overdue': group.is_overdue_30m, 'card-confirmed': group.confirm_status === 'CONFIRMED' }"
            >
              <!-- 卡片头部: 状态与倒计时 -->
              <div class="card-meta-row">
                <span class="factory-pill">{{ group.shipper_name || '提货点' }}</span>
                <div class="timer-box">
                  <span v-if="group.is_priority" class="badge badge-priority">优先任务</span>
                  <span v-if="group.confirm_status === 'CONFIRMED'" class="badge badge-green">
                    已接单
                  </span>
                  <span v-else-if="group.is_overdue_30m" class="badge badge-red pulse">
                    超过30分钟未接单，已通知调度
                  </span>
                  <span v-else class="badge badge-amber">
                    剩余确认时间: {{ group.minutes_left }} 分钟
                  </span>
                </div>
              </div>

              <!-- 地址与数量规范格式 -->
              <h3 class="address-title">{{ group.address }}</h3>

              <!-- 需求核心呈现：35单  0.5T  4m³ -->
              <div class="metrics-row">
                <div class="metric-pill count-pill">
                  <span class="num">{{ group.order_count }}</span>
                  <span class="unit">单</span>
                </div>
                <div class="metric-pill weight-pill">
                  <span class="num">{{ group.total_weight_tons }}</span>
                  <span class="unit">吨</span>
                </div>
                <div class="metric-pill volume-pill">
                  <span class="num">{{ group.total_volume_cbm }}</span>
                  <span class="unit">m³</span>
                </div>
              </div>

              <!-- 操作按钮行: 领取 / 拒绝 / 进场扫码消单 -->
              <div class="card-actions-row">
                <template v-if="group.confirm_status !== 'CONFIRMED'">
                  <button class="btn btn-receive" @click="handleConfirmGroup(group)">
                    领取任务
                  </button>
                  <button class="btn btn-reject" @click="openRejectModal(group)">
                    拒绝
                  </button>
                </template>
                <template v-else>
                  <button class="btn btn-enter-pickup" @click="openPickupExecutionModal(group)">
                    扫码揽收 ({{ group.order_count }} 单)
                  </button>
                </template>
              </div>
            </article>
          </div>
        </section>

        <!-- 标签 2: 司机提成与流水 -->
        <section v-else class="earnings-section">
          <div class="earnings-hero">
            <span>今日实时揽收提成</span>
            <strong>¥ {{ earnings.today_earnings.toFixed(2) }}</strong>
            <small>已成功销账 {{ earnings.completed_waybills }} 票运单 · {{ earnings.total_tonnage }} 吨</small>
          </div>

          <div class="rate-matrix-card">
            <h4>司机半提成核算标准 (按日出货量与包装品类)</h4>
            <table class="mini-matrix-table">
              <thead>
                <tr>
                  <th>品类</th>
                  <th>大客户(&gt;500KG)</th>
                  <th>中客户(100-500KG)</th>
                  <th>小客户(0-100KG)</th>
                </tr>
              </thead>
              <tbody>
                <tr><td>木架</td><td>22 元</td><td>45 元</td><td>85 元</td></tr>
                <tr><td>纸箱</td><td>16 元</td><td>32 元</td><td>64 元</td></tr>
                <tr><td>托盘</td><td>6 元</td><td>14 元</td><td>24 元</td></tr>
                <tr><td>床垫</td><td>9 元</td><td>18 元</td><td>36 元</td></tr>
              </tbody>
            </table>
          </div>

          <div class="recent-ledger-card">
            <h4>最新计提销账流水</h4>
            <div v-if="earnings.recent_ledger && earnings.recent_ledger.length > 0" class="ledger-list">
              <div v-for="item in earnings.recent_ledger" :key="item.id" class="ledger-row">
                <div>
                  <strong>{{ item.waybill_no }} ({{ item.category }})</strong>
                  <div class="subtext">{{ item.shipper }} · {{ item.tonnage }}T @ {{ item.rate }}元 · {{ item.time }}</div>
                </div>
                <div class="earn-val">+¥{{ item.amount.toFixed(2) }}</div>
              </div>
            </div>
            <div v-else class="empty-cell text-center">暂无流水记录</div>
          </div>
        </section>
      </main>

      <!-- 弹窗: 拒领任务确认 -->
      <div class="modal-overlay" v-if="showRejectModal" @click.self="showRejectModal = false">
        <div class="modal-box">
          <div class="modal-header">
            <h3>拒领提货任务</h3>
            <button class="close-btn" @click="showRejectModal = false">×</button>
          </div>
          <div class="modal-body">
            <div class="notice-info">
              拒领后该地址的 <strong>{{ targetGroup?.order_count }}</strong> 票运单将立即返回调度池，并标注为“司机拒领”特殊标记单优先重新调度。
            </div>
            <div class="form-group">
              <label>拒领原因 (必选)</label>
              <select v-model="rejectReason" class="form-input">
                <option value="车辆装载空间已满，无法容纳">车辆装载空间已满，无法容纳</option>
                <option value="车辆突发机械故障需检修">车辆突发机械故障需检修</option>
                <option value="与当前行驶路线方向冲突无法及时到达">与当前行驶路线方向冲突无法及时到达</option>
                <option value="恶劣天气或道路封闭限制通行">恶劣天气或道路封闭限制通行</option>
              </select>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn" @click="showRejectModal = false">取消</button>
            <button class="btn btn-danger" @click="submitRejectGroup">确认拒领并退回任务池</button>
          </div>
        </div>
      </div>

      <!-- 弹窗: 需求 7.E & 7.F 现场提货扫码消单与任务终结工作台 -->
      <div class="modal-overlay modal-full" v-if="showPickupModal" @click.self="showPickupModal = false">
        <div class="pickup-sheet">
          <div class="pickup-header">
            <div>
              <h3>{{ targetGroup?.shipper_name }} · 现场提货扫码</h3>
              <p>{{ targetGroup?.address }}</p>
            </div>
            <button class="close-btn" @click="showPickupModal = false">×</button>
          </div>

          <!-- 需求 7.E 扫码消单实时汇总 (单量, 重量, 体积) -->
          <div class="live-scan-summary">
            <div class="sum-box">
              <span>已扫码揽收</span>
              <strong class="green">{{ scannedWaybills.length }} <small>单</small></strong>
            </div>
            <div class="sum-box">
              <span>已揽总重</span>
              <strong class="blue">{{ scannedWeightTons.toFixed(2) }} <small>T</small></strong>
            </div>
            <div class="sum-box">
              <span>已揽体积</span>
              <strong>{{ scannedVolumeCbm.toFixed(1) }} <small>m³</small></strong>
            </div>
            <div class="sum-box">
              <span>未扫码待处理</span>
              <strong class="amber">{{ unpickedWaybills.length }} <small>单</small></strong>
            </div>
          </div>

          <!-- 模拟快捷扫码录入框 -->
          <div class="scan-input-bar">
            <input
              type="text"
              v-model="scanInput"
              placeholder="输入或扫码录入运单号..."
              class="scan-input"
              @keyup.enter="handleScanManual"
            />
            <button class="btn btn-primary" @click="handleScanManual">
              确认录入
            </button>
            <button class="btn btn-outline" @click="handleScanAll">
              全选揽收
            </button>
          </div>

          <!-- 运单列表明细 -->
          <div class="waybills-list-container">
            <div
              v-for="wb in targetGroup?.waybills"
              :key="wb.waybill_no"
              class="waybill-item-row"
              :class="{ 'scanned': isWaybillScanned(wb.waybill_no) }"
            >
              <div class="wb-info">
                <span class="font-mono font-bold">{{ wb.waybill_no }}</span>
                <span class="badge" :class="wb.packaging_category.includes('木') ? 'badge-amber' : 'badge-blue'">
                  {{ wb.packaging_category }}
                </span>
                <span class="font-mono text-sm">{{ wb.weight_tons }}T / {{ wb.volume_cbm }}m³</span>
              </div>

              <div class="wb-action">
                <span v-if="isWaybillScanned(wb.waybill_no)" class="scanned-tag">
                  已揽收
                </span>
                <button v-else class="btn btn-xs btn-outline" @click="scanSingle(wb.waybill_no)">
                  扫码
                </button>
              </div>
            </div>
          </div>

          <!-- 揽收结束决策区 -->
          <div class="pickup-finish-section">
            <div v-if="unpickedWaybills.length > 0" class="unpicked-alert-box">
              <div class="alert-title">
                尚有 <strong>{{ unpickedWaybills.length }}</strong> 票运单未扫码揽收
              </div>
              <div class="unpicked-modes">
                <label class="mode-label">
                  <input type="radio" value="RETURN_EXCEPTION" v-model="unpickedAction" />
                  <span>异常退回（货物未备齐/破损，退回调度池）</span>
                </label>
                <label class="mode-label">
                  <input type="radio" value="FINALIZE" v-model="unpickedAction" />
                  <span class="font-bold text-amber">任务终结（客户已自行发运，不再返回任务池）</span>
                </label>
              </div>
              <input
                type="text"
                v-model="unpickedRemark"
                placeholder="填写处理原因，如：客户已自行装车发运剩余单件..."
                class="form-input"
              />
            </div>

            <div class="finish-btn-row">
              <button class="btn btn-primary btn-lg" @click="submitBatchScanFinish">
                完成揽收并提交结算
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api/client'
import { useToastStore } from '../stores/toast'

const toast = useToastStore()

const currentTab = ref('groups')
const selectedDriverId = ref('D01')
const taskGroups = ref([])
const isLoading = ref(false)
const loadError = ref(false)
const lastLoadedAt = ref('')
const showPriorityOnly = ref(false)
const earnings = ref({ today_earnings: 0, monthly_earnings: 0, total_tonnage: 0, completed_waybills: 0, rate_benchmarks: [], recent_ledger: [] })

const driverMap = {
  'D01': { name: '王师傅', plate: '豫A·88F21' },
  'D02': { name: '李师傅', plate: '豫A·55K90' },
  'D03': { name: '王建国', plate: '豫A·33D76' },
  'D04': { name: '赵志敏', plate: '豫A·91E44' }
}

const currentDriver = computed(() => driverMap[selectedDriverId.value] || { name: '司机', plate: '豫A·88F21' })

const totalOrders = computed(() => taskGroups.value.reduce((acc, g) => acc + g.order_count, 0))
const totalTons = computed(() => taskGroups.value.reduce((acc, g) => acc + g.total_weight_tons, 0).toFixed(2))
const totalVolume = computed(() => taskGroups.value.reduce((acc, g) => acc + g.total_volume_cbm, 0).toFixed(1))
const visibleTaskGroups = computed(() => showPriorityOnly.value
  ? taskGroups.value.filter(g => g.is_priority || g.is_overdue_30m)
  : taskGroups.value)

const showRejectModal = ref(false)
const targetGroup = ref(null)
const rejectReason = ref('车辆装载空间已满，无法容纳')

const showPickupModal = ref(false)
const scannedWaybills = ref([])
const scanInput = ref('')
const unpickedAction = ref('FINALIZE')
const unpickedRemark = ref('客户已自行发运装车未完，批量终结')

const scannedWeightTons = computed(() => {
  if (!targetGroup.value) return 0
  return targetGroup.value.waybills
    .filter(wb => scannedWaybills.value.includes(wb.waybill_no))
    .reduce((acc, wb) => acc + (wb.weight_tons || 0), 0)
})

const scannedVolumeCbm = computed(() => {
  if (!targetGroup.value) return 0
  return targetGroup.value.waybills
    .filter(wb => scannedWaybills.value.includes(wb.waybill_no))
    .reduce((acc, wb) => acc + (wb.volume_cbm || 0), 0)
})

const unpickedWaybills = computed(() => {
  if (!targetGroup.value) return []
  return targetGroup.value.waybills.filter(wb => !scannedWaybills.value.includes(wb.waybill_no))
})

async function loadDriverData() {
  isLoading.value = true
  loadError.value = false
  try {
    const res = await api.get(`/api/v1/driver/grouped-tasks?driver_id=${selectedDriverId.value}`)
    taskGroups.value = res.groups || []
    const earnRes = await api.get(`/api/v1/driver/earnings?driver_id=${selectedDriverId.value}`)
    earnings.value = earnRes
    lastLoadedAt.value = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } catch (err) {
    console.error('加载司机数据失败', err)
    loadError.value = true
  } finally {
    isLoading.value = false
  }
}

async function handleConfirmGroup(group) {
  try {
    const res = await api.post('/api/v1/driver/tasks/confirm-group', {
      driver_id: selectedDriverId.value,
      address: group.address
    })
    toast.show(res.message, 'success')
    loadDriverData()
  } catch (err) {
    toast.show('接单失败: ' + err.message, 'error')
  }
}

function openRejectModal(group) {
  targetGroup.value = group
  showRejectModal.value = true
}

async function submitRejectGroup() {
  try {
    const res = await api.post('/api/v1/driver/tasks/reject-group', {
      driver_id: selectedDriverId.value,
      address: targetGroup.value.address,
      reject_reason: rejectReason.value
    })
    toast.show(res.message, 'success')
    showRejectModal.value = false
    loadDriverData()
  } catch (err) {
    toast.show('拒领失败: ' + err.message, 'error')
  }
}

function openPickupExecutionModal(group) {
  targetGroup.value = group
  scannedWaybills.value = []
  scanInput.value = ''
  unpickedAction.value = 'FINALIZE'
  unpickedRemark.value = '客户已自行发运装车未完，批量终结'
  showPickupModal.value = true
}

function isWaybillScanned(wNo) {
  return scannedWaybills.value.includes(wNo)
}

function scanSingle(wNo) {
  if (!scannedWaybills.value.includes(wNo)) {
    scannedWaybills.value.push(wNo)
  }
}

function handleScanManual() {
  const code = scanInput.value.trim()
  if (!code) return
  const matched = targetGroup.value?.waybills.find(wb => wb.waybill_no.toUpperCase() === code.toUpperCase())
  if (matched) {
    scanSingle(matched.waybill_no)
    toast.show(`已扫码揽收: ${matched.waybill_no}`, 'success')
  } else {
    toast.show(`未在当前地址找到运单 ${code}`, 'error')
  }
  scanInput.value = ''
}

function handleScanAll() {
  if (targetGroup.value) {
    scannedWaybills.value = targetGroup.value.waybills.map(wb => wb.waybill_no)
    toast.show(`已一键扫码本地址全部 ${scannedWaybills.value.length} 票运单！`, 'success')
  }
}

async function submitBatchScanFinish() {
  if (scannedWaybills.value.length === 0 && unpickedWaybills.value.length === 0) {
    toast.show('暂无可结算运单', 'error')
    return
  }

  const unpickedItems = unpickedWaybills.value.map(wb => ({
    waybill_no: wb.waybill_no,
    reason: unpickedRemark.value
  }))

  const payload = {
    driver_id: selectedDriverId.value,
    driver_name: currentDriver.value.name,
    pickup_address: targetGroup.value.address,
    shipper_name: targetGroup.value.shipper_name,
    picked_waybills: scannedWaybills.value,
    unpicked_exceptions: unpickedAction.value === 'RETURN_EXCEPTION' ? unpickedItems : [],
    finalized_waybills: unpickedAction.value === 'FINALIZE' ? unpickedItems : []
  }

  try {
    const res = await api.post('/api/v1/driver/pickup/batch-scan-finish', payload)
    toast.show(res.message, 'success')
    showPickupModal.value = false
    loadDriverData()
  } catch (err) {
    toast.show('提货完结失败: ' + err.message, 'error')
  }
}

onMounted(() => {
  loadDriverData()
})
</script>

<style scoped>
.driver-app-shell {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  padding: 16px;
  background: #0f172a;
}

.driver-phone {
  width: 100%;
  max-width: 480px;
  min-height: calc(100vh - 32px);
  background: #f8fafc;
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.4);
  display: flex;
  flex-direction: column;
}

.driver-header {
  padding: 16px 20px;
  background: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
}

.eyebrow {
  font-size: 11px;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
}

.driver-header h1 {
  font-size: 18px;
  margin-top: 2px;
  color: #0f172a;
}

.driver-select {
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid #cbd5e1;
  font-size: 12px;
  background: #ffffff;
}

.driver-tabs {
  display: flex;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
}

.driver-tabs button {
  flex: 1;
  padding: 12px;
  border: none;
  background: none;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 2px solid transparent;
  cursor: pointer;
}

.driver-tabs button.active {
  color: #2563eb;
  border-bottom-color: #2563eb;
}

.driver-content {
  flex: 1;
  padding: 14px;
  overflow-y: auto;
}

.sync-toolbar { display:flex; justify-content:space-between; align-items:center; gap:8px; padding:9px 14px; background:#f8fafc; border-bottom:1px solid #e2e8f0; color:#334155; font-size:12px; }
.sync-toolbar small { color:#94a3b8; }
.sync-actions { display:flex; align-items:center; gap:6px; }
.sync-dot { display:inline-block; width:7px; height:7px; margin-right:5px; border-radius:50%; background:#22c55e; }
.sync-dot.loading { background:#f59e0b; }
.sync-dot.error { background:#ef4444; }
.priority-filter, .refresh-btn { border:1px solid #cbd5e1; border-radius:7px; padding:5px 8px; background:#fff; color:#475569; font-size:11px; cursor:pointer; }
.priority-filter.active { border-color:#f59e0b; background:#fffbeb; color:#b45309; }
.refresh-btn:disabled { opacity:.6; cursor:wait; }
.badge-priority { margin-right:4px; background:#fef3c7; color:#b45309; }
.error-hint { color:#b91c1c; background:#fef2f2; border-color:#fecaca; }

.today-overview-card {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  background: #ffffff;
  border-radius: 12px;
  padding: 12px;
  border: 1px solid #e2e8f0;
  margin-bottom: 14px;
  text-align: center;
}

.ov-item span {
  display: block;
  font-size: 11px;
  color: #64748b;
}

.ov-item strong {
  display: block;
  font-size: 16px;
  color: #0f172a;
  margin-top: 2px;
}

.address-task-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px;
  margin-bottom: 12px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.04);
}

.address-task-card.card-overdue {
  border-color: #ef4444;
  background: #fef2f2;
}

.address-task-card.card-confirmed {
  border-left: 4px solid #10b981;
}

.card-meta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.factory-pill {
  font-size: 12px;
  font-weight: bold;
  color: #1e40af;
  background: #dbeafe;
  padding: 2px 8px;
  border-radius: 4px;
}

.address-title {
  font-size: 15px;
  color: #1e293b;
  margin: 6px 0 10px;
}

.metrics-row {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.metric-pill {
  flex: 1;
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 4px;
  padding: 6px 4px;
  border-radius: 8px;
  background: #f1f5f9;
}

.metric-pill .num {
  font-size: 16px;
  font-weight: 800;
  color: #0f172a;
}

.metric-pill .unit {
  font-size: 11px;
  color: #64748b;
}

.card-actions-row {
  display: flex;
  gap: 10px;
}

.btn-receive {
  flex: 2;
  background: #2563eb;
  color: #ffffff;
  padding: 10px;
  font-weight: 700;
  font-size: 13px;
  border-radius: 8px;
}

.btn-reject {
  flex: 1;
  background: #f1f5f9;
  color: #ef4444;
  border: 1px solid #fca5a5;
  padding: 10px;
  font-size: 13px;
  border-radius: 8px;
}

.btn-enter-pickup {
  width: 100%;
  background: #059669;
  color: #ffffff;
  padding: 11px;
  font-size: 14px;
  font-weight: 700;
  border-radius: 8px;
}

.earnings-hero {
  background: #0f172a;
  color: #ffffff;
  padding: 18px;
  border-radius: 14px;
  margin-bottom: 14px;
}

.earnings-hero strong {
  display: block;
  font-size: 28px;
  color: #38bdf8;
  margin: 6px 0;
}

.mini-matrix-table {
  width: 100%;
  font-size: 11.5px;
  border-collapse: collapse;
  margin-top: 8px;
}

.mini-matrix-table th, .mini-matrix-table td {
  padding: 6px 8px;
  border: 1px solid #e2e8f0;
  text-align: center;
}

.rate-matrix-card, .recent-ledger-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 14px;
  border: 1px solid #e2e8f0;
  margin-bottom: 12px;
}

.rate-matrix-card h4, .recent-ledger-card h4 {
  font-size: 13px;
  margin-bottom: 8px;
}

.ledger-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ledger-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f1f5f9;
  font-size: 12px;
}

.earn-val {
  color: #059669;
  font-weight: bold;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-box {
  background: #ffffff;
  border-radius: 16px;
  width: 400px;
  max-width: 90vw;
  padding: 16px;
}

.modal-full {
  align-items: flex-end;
}

.pickup-sheet {
  background: #ffffff;
  width: 100%;
  max-width: 480px;
  border-radius: 20px 20px 0 0;
  padding: 16px 16px 28px;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow-y: auto;
}

.pickup-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 8px;
}

.pickup-header h3 {
  font-size: 16px;
}

.pickup-header p {
  font-size: 12px;
  color: #64748b;
}

.live-scan-summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  background: #f8fafc;
  border-radius: 10px;
  padding: 8px;
  text-align: center;
}

.sum-box span {
  display: block;
  font-size: 10.5px;
  color: #64748b;
}

.sum-box strong {
  font-size: 14px;
}

.scan-input-bar {
  display: flex;
  gap: 6px;
}

.scan-input {
  flex: 1;
  padding: 8px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 13px;
}

.waybills-list-container {
  max-height: 220px;
  overflow-y: auto;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 6px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.waybill-item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px;
  background: #f8fafc;
  border-radius: 6px;
}

.waybill-item-row.scanned {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
}

.wb-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.scanned-tag {
  color: #059669;
  font-size: 11.5px;
  font-weight: bold;
}

.unpicked-alert-box {
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 8px;
  padding: 10px;
  margin-top: 8px;
}

.alert-title {
  font-size: 12.5px;
  color: #b45309;
  margin-bottom: 6px;
}

.unpicked-modes {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 8px;
}

.mode-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  cursor: pointer;
}

.finish-btn-row {
  margin-top: 10px;
}

.btn-lg {
  width: 100%;
  padding: 12px;
  font-size: 15px;
  font-weight: 700;
  border-radius: 8px;
}
</style>
