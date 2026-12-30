<template>
  <div class="report-center-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>报表中心</h2>
        <p>提供提货异常统计、每日完成报表、司机提成结算以及阶段作业明细查询与导出。</p>
      </div>
      <div class="header-actions">
        <button class="btn btn-primary" @click="handleExportCurrentExcel">
          导出 Excel
        </button>
      </div>
    </div>

    <!-- 4 大报表标签页切换 -->
    <div class="report-tabs-nav">
      <button :class="{ active: currentTab === 'exceptions' }" @click="switchReportTab('exceptions')">
        提货异常明细
      </button>
      <button :class="{ active: currentTab === 'completion' }" @click="switchReportTab('completion')">
        提货完成报表
      </button>
      <button :class="{ active: currentTab === 'commission' }" @click="switchReportTab('commission')">
        司机提成报表
      </button>
      <button :class="{ active: currentTab === 'period' }" @click="switchReportTab('period')">
        阶段作业明细
      </button>
    </div>

    <!-- 报表 1: 提货异常明细单汇总 -->
    <div v-if="currentTab === 'exceptions'" class="report-panel card">
      <div class="panel-header">
        <div class="panel-title">
          <strong>提货异常明细汇总</strong>
          <span class="subtext">统计拒领退回、扫码不齐、任务终结等异常订单</span>
        </div>
        <div class="date-picker-wrap">
          <input type="date" v-model="exceptionDate" class="form-input" @change="fetchDailyExceptions" />
          <button class="btn btn-sm" @click="fetchDailyExceptions">查询</button>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="140">运单编号</th>
              <th>发货客户</th>
              <th>提货厂区详细地址</th>
              <th width="100">品类/吨位</th>
              <th width="120">承运司机</th>
              <th width="110">业务状态</th>
              <th>异常说明 / 终结原因</th>
              <th width="150">异常发生时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="dailyExceptions.length === 0">
              <td colspan="8" class="text-center empty-cell">今日暂无提货异常明细记录</td>
            </tr>
            <tr v-for="item in dailyExceptions" :key="item.task_id">
              <td class="font-mono font-bold text-primary">{{ item.waybill_no }}</td>
              <td class="font-medium">{{ item.shipper_name }}</td>
              <td>{{ item.pickup_address }}</td>
              <td>
                <span class="badge badge-slate">{{ item.packaging_category }}</span>
                <span class="font-mono text-xs">{{ item.weight_tons }}T</span>
              </td>
              <td>{{ item.assigned_driver }}</td>
              <td>
                <span class="badge" :class="item.status === 'FINALIZED' ? 'badge-amber' : 'badge-red'">
                  {{ item.status === 'FINALIZED' ? '已任务终结' : (item.status === 'REMOVED' ? '调度池剔除' : '异常退回') }}
                </span>
              </td>
              <td>
                <div class="text-danger font-medium">{{ item.exception_reason }}</div>
                <div v-if="item.finalized_reason" class="text-slate-500 text-xs">{{ item.finalized_reason }}</div>
              </td>
              <td class="font-mono text-xs text-slate-500">{{ item.updated_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 报表 2: 9.B 当日提货完成报表 -->
    <div v-else-if="currentTab === 'completion'" class="report-panel card">
      <div class="panel-header">
        <div class="panel-title">
          <strong>当日提货完成日报汇总</strong>
          <span class="subtext">统计已正常扫码消单完结的运单量、总出货吨位、总体积及对应发放司机佣金</span>
        </div>
        <div class="date-picker-wrap">
          <input type="date" v-model="completionDate" class="form-input" @change="fetchDailyCompletion" />
          <button class="btn btn-sm" @click="fetchDailyCompletion">查询</button>
        </div>
      </div>

      <!-- 汇总卡片 -->
      <div class="kpi-grid">
        <div class="kpi-card">
          <span>完成提货总单量</span>
          <strong class="green">{{ completionSummary.total_orders || 0 }} <small>票</small></strong>
        </div>
        <div class="kpi-card">
          <span>提货完成总吨位</span>
          <strong class="blue">{{ completionSummary.total_weight_tons || 0 }} <small>T</small></strong>
        </div>
        <div class="kpi-card">
          <span>提货完成总体积</span>
          <strong>{{ completionSummary.total_volume_cbm || 0 }} <small>m³</small></strong>
        </div>
        <div class="kpi-card">
          <span>提成结算发放总额</span>
          <strong class="green">¥ {{ (completionSummary.total_commission_paid || 0).toFixed(2) }}</strong>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="140">运单编号</th>
              <th>发货客户</th>
              <th>提货厂区地址</th>
              <th width="110">品类</th>
              <th width="130">重量 / 体积</th>
              <th width="130">提货司机</th>
              <th width="150">完成提货时间</th>
              <th>作业状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="completionItems.length === 0">
              <td colspan="8" class="text-center empty-cell">今日暂无提货完成数据</td>
            </tr>
            <tr v-for="item in completionItems" :key="item.waybill_no">
              <td class="font-mono font-bold text-primary">{{ item.waybill_no }}</td>
              <td class="font-medium">{{ item.shipper_name }}</td>
              <td>{{ item.pickup_address }}</td>
              <td><span class="badge badge-blue">{{ item.packaging_category }}</span></td>
              <td class="font-mono">{{ item.weight_tons }} T / {{ item.volume_cbm }} m³</td>
              <td><strong>{{ item.driver_name }}</strong></td>
              <td class="font-mono text-xs">{{ item.completed_at }}</td>
              <td><span class="badge badge-green">提货完结</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 报表 3: 9.C 司机提成报表 -->
    <div v-else-if="currentTab === 'commission'" class="report-panel card">
      <div class="panel-header">
        <div class="panel-title">
          <strong>司机半提成综合报表</strong>
          <span class="subtext">按司机汇总单量、总吨位与半提成金额明细 (木/纸/托/床 × 大/中/小标准)</span>
        </div>
        <div class="date-picker-wrap">
          <select v-model="driverCommissionFilter" class="form-input" @change="fetchDriverCommission">
            <option value="ALL">全部司机汇总</option>
            <option value="D01">王师傅 (D01)</option>
            <option value="D02">李师傅 (D02)</option>
            <option value="D03">王建国 (D03)</option>
            <option value="D04">赵志敏 (D04)</option>
          </select>
          <button class="btn btn-sm" @click="fetchDriverCommission">刷新账单</button>
        </div>
      </div>

      <!-- 司机卡片 -->
      <div class="driver-summary-cards">
        <div v-for="ds in driverSummaryList" :key="ds.driver_id" class="driver-card">
          <div class="dc-name">{{ ds.driver_name }} ({{ ds.driver_id }})</div>
          <div class="dc-metrics">
            <div>
              <span>结算单量</span>
              <b>{{ ds.order_count }} 单</b>
            </div>
            <div>
              <span>总承运吨位</span>
              <b>{{ ds.total_tonnage }} T</b>
            </div>
            <div>
              <span>提成总收入</span>
              <b class="text-green">¥ {{ ds.total_commission.toFixed(2) }}</b>
            </div>
          </div>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="80">流水号</th>
              <th width="120">司机姓名</th>
              <th width="140">运单编号</th>
              <th>服务货主</th>
              <th width="140">包装与客户规模</th>
              <th width="100">承运重量</th>
              <th width="110">单价 (元)</th>
              <th width="120">结算提成</th>
              <th width="150">入账时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in commissionDetails" :key="item.id">
              <td class="font-mono text-xs">{{ item.id }}</td>
              <td class="font-bold text-primary">{{ item.driver_name }}</td>
              <td class="font-mono font-bold">{{ item.waybill_no }}</td>
              <td>{{ item.shipper_name }}</td>
              <td><span class="badge badge-purple">{{ item.packaging_category }}</span></td>
              <td class="font-mono">{{ item.weight_tons }} T</td>
              <td class="font-mono">¥{{ item.rate_per_ton }}</td>
              <td class="font-mono font-bold text-green">+¥{{ item.total_commission.toFixed(2) }}</td>
              <td class="font-mono text-xs text-slate-500">{{ item.settled_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 报表 4: 9.D 阶段时间内作业明细调取 -->
    <div v-else-if="currentTab === 'period'" class="report-panel card">
      <div class="panel-header">
        <div class="panel-title">
          <strong>阶段时间内作业明细清单</strong>
          <span class="subtext">支持跨日期范围调取全部作业状态 (待调度、已派工、提货完结、任务终结、调度池删减)</span>
        </div>
        <div class="header-tools">
          <button class="btn btn-success" @click="handleExportCurrentExcel">
            导出 Excel 明细表
          </button>
        </div>
      </div>

      <!-- 筛选栏 -->
      <div class="period-filter-row">
        <div class="pf-item">
          <label>起始日期</label>
          <input type="date" v-model="periodStartDate" class="form-input" />
        </div>
        <div class="pf-item">
          <label>截止日期</label>
          <input type="date" v-model="periodEndDate" class="form-input" />
        </div>
        <div class="pf-item">
          <label>作业状态</label>
          <select v-model="periodStatus" class="form-input">
            <option value="ALL">全部状态</option>
            <option value="COMPLETED">提货完结 (COMPLETED)</option>
            <option value="PENDING">待调度池 (PENDING)</option>
            <option value="DISPATCHED">已派工待接 (DISPATCHED)</option>
            <option value="FINALIZED">任务终结 (FINALIZED)</option>
            <option value="REMOVED">调度删减 (REMOVED)</option>
          </select>
        </div>
        <div class="pf-item flex-1">
          <label>快速关键字检索</label>
          <input type="text" v-model="periodSearch" placeholder="搜索单号、发货人、提货地址、承运司机..." class="form-input" />
        </div>
        <div class="pf-item">
          <label>&nbsp;</label>
          <button class="btn btn-primary" @click="fetchPeriodDetails">调取作业明细</button>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="140">运单号</th>
              <th>发货客户</th>
              <th>提货厂区详细地址</th>
              <th width="100">品类</th>
              <th width="120">重量/体积</th>
              <th width="120">承运司机</th>
              <th width="100">作业状态</th>
              <th width="110">来源方式</th>
              <th>业务记录 / 终结原因</th>
              <th width="140">更新时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="periodRecords.length === 0">
              <td colspan="10" class="text-center empty-cell">未检索到阶段作业数据，请调整时间段后点击“调取作业明细”</td>
            </tr>
            <tr v-for="r in periodRecords" :key="r.task_id">
              <td class="font-mono font-bold text-primary">{{ r.waybill_no }}</td>
              <td class="font-medium">{{ r.shipper_name }}</td>
              <td>{{ r.pickup_address }}</td>
              <td><span class="badge badge-slate">{{ r.packaging_category }}</span></td>
              <td class="font-mono text-xs">{{ r.weight_tons }}T / {{ r.volume_cbm }}m³</td>
              <td><strong>{{ r.assigned_driver }}</strong></td>
              <td>
                <span class="badge" :class="statusBadgeClass(r.status)">
                  {{ statusText(r.status) }}
                </span>
              </td>
              <td><span class="badge badge-slate">{{ r.source_type }}</span></td>
              <td>
                <div class="text-sm">{{ r.exception_reason || '-' }}</div>
                <div v-if="r.finalized_reason" class="text-amber text-xs font-semibold">{{ r.finalized_reason }}</div>
              </td>
              <td class="font-mono text-xs text-slate-500">{{ r.updated_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const currentTab = ref('exceptions')

// 9.A
const exceptionDate = ref(new Date().toISOString().slice(0, 10))
const dailyExceptions = ref([])

// 9.B
const completionDate = ref(new Date().toISOString().slice(0, 10))
const completionSummary = ref({})
const completionItems = ref([])

// 9.C
const driverCommissionFilter = ref('ALL')
const driverSummaryList = ref([])
const commissionDetails = ref([])

// 9.D
const periodStartDate = ref(new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10))
const periodEndDate = ref(new Date().toISOString().slice(0, 10))
const periodStatus = ref('ALL')
const periodSearch = ref('')
const periodRecords = ref([])

function switchReportTab(tabKey) {
  currentTab.value = tabKey
  if (tabKey === 'exceptions') fetchDailyExceptions()
  if (tabKey === 'completion') fetchDailyCompletion()
  if (tabKey === 'commission') fetchDriverCommission()
  if (tabKey === 'period') fetchPeriodDetails()
}

async function fetchDailyExceptions() {
  try {
    const res = await api.get(`/api/v1/reports/daily-exceptions?date=${exceptionDate.value}`)
    dailyExceptions.value = res.data || []
  } catch (err) {
    toast.show('获取异常汇总失败: ' + err.message, 'error')
  }
}

async function fetchDailyCompletion() {
  try {
    const res = await api.get(`/api/v1/reports/daily-completion?date=${completionDate.value}`)
    completionSummary.value = res.summary || {}
    completionItems.value = res.data || []
  } catch (err) {
    toast.show('获取完成日报失败: ' + err.message, 'error')
  }
}

async function fetchDriverCommission() {
  try {
    const res = await api.get(`/api/v1/reports/driver-commission?driver_id=${driverCommissionFilter.value}`)
    driverSummaryList.value = res.driver_summary || []
    commissionDetails.value = res.details || []
  } catch (err) {
    toast.show('获取提成报表失败: ' + err.message, 'error')
  }
}

async function fetchPeriodDetails() {
  try {
    const query = new URLSearchParams()
    if (periodStartDate.value) query.append('start_date', periodStartDate.value)
    if (periodEndDate.value) query.append('end_date', periodEndDate.value)
    if (periodStatus.value !== 'ALL') query.append('status', periodStatus.value)
    if (periodSearch.value) query.append('search', periodSearch.value)

    const res = await api.get(`/api/v1/reports/period-details?${query.toString()}`)
    periodRecords.value = res.data || []
  } catch (err) {
    toast.show('调取作业明细失败: ' + err.message, 'error')
  }
}

function handleExportCurrentExcel() {
  const query = new URLSearchParams()
  if (periodStartDate.value) query.append('start_date', periodStartDate.value)
  if (periodEndDate.value) query.append('end_date', periodEndDate.value)
  if (periodStatus.value !== 'ALL') query.append('status', periodStatus.value)

  const downloadUrl = `/api/v1/reports/period-details/export?${query.toString()}`
  window.open(downloadUrl, '_blank')
  toast.show('正在生成并下载作业明细 Excel 报表...', 'info')
}

function statusBadgeClass(status) {
  switch (status) {
    case 'COMPLETED': return 'badge-green'
    case 'DISPATCHED': return 'badge-blue'
    case 'PENDING': return 'badge-amber'
    case 'FINALIZED': return 'badge-purple'
    case 'REMOVED': return 'badge-red'
    default: return 'badge-slate'
  }
}

function statusText(status) {
  const map = {
    'COMPLETED': '提货完结',
    'DISPATCHED': '已派工',
    'PENDING': '待调度',
    'FINALIZED': '任务终结',
    'REMOVED': '调度删减'
  }
  return map[status] || status
}

onMounted(() => {
  fetchDailyExceptions()
})
</script>

<style scoped>
.report-center-container {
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

.report-tabs-nav {
  display: flex;
  gap: 8px;
  background: #ffffff;
  padding: 8px 12px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--slate-200);
  box-shadow: var(--shadow-subtle);
}

.report-tabs-nav button {
  padding: 8px 16px;
  border: none;
  background: none;
  font-size: 13px;
  font-weight: 600;
  color: var(--slate-600);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}

.report-tabs-nav button.active {
  background: var(--primary);
  color: #ffffff;
}

.report-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 16px;
  box-shadow: var(--shadow-subtle);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--slate-200);
}

.panel-title {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.panel-title strong {
  font-size: 15px;
  color: var(--slate-900);
}

.panel-title .subtext {
  font-size: 12px;
  color: var(--slate-500);
}

.date-picker-wrap {
  display: flex;
  gap: 8px;
  align-items: center;
}

.form-input {
  padding: 6px 10px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  background: #ffffff;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.kpi-card {
  background: var(--slate-50);
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  text-align: center;
}

.kpi-card span {
  display: block;
  font-size: 11px;
  color: var(--slate-500);
}

.kpi-card strong {
  display: block;
  font-size: 20px;
  margin-top: 4px;
}

.driver-summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.driver-card {
  background: #f8fafc;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-md);
  padding: 12px;
}

.dc-name {
  font-weight: 700;
  font-size: 13.5px;
  color: var(--primary);
  margin-bottom: 6px;
}

.dc-metrics {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--slate-600);
}

.period-filter-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  background: var(--slate-50);
  padding: 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--slate-200);
}

.pf-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pf-item label {
  font-size: 11px;
  font-weight: 600;
  color: var(--slate-600);
}

.flex-1 {
  flex: 1;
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

.green { color: #059669; }
.blue { color: var(--primary); }
</style>

