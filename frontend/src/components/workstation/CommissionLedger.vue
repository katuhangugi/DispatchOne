<template>
  <div class="commission-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>提成管理</h2>
        <p>依据客户规模（大/中/小）与包装类型执行阶梯提成标准，司机扫码揽收后自动生成结算流水。</p>
      </div>
      <div class="header-actions">
        <button class="btn btn-outline" @click="fetchLedgers">
          刷新
        </button>
      </div>
    </div>

    <!-- 提成规则参考矩阵面板 -->
    <div class="card matrix-card">
      <div class="matrix-header">
        <div class="matrix-title">
          <strong>提成计费标准</strong>
        </div>
        <div class="tiers-summary">
          <span class="tier-pill small">小客户: 0-100KG (月0-3T)</span>
          <span class="tier-pill medium">中客户: 100-500KG (月3-15T)</span>
          <span class="tier-pill large">大客户: 500KG以上 (月15T以上)</span>
        </div>
      </div>

      <div class="matrix-table-wrap">
        <table class="matrix-table">
          <thead>
            <tr>
              <th width="120">包装品类</th>
              <th>大客户标准 (出货量&gt;500KG)</th>
              <th>中客户标准 (出货量100-500KG)</th>
              <th>小客户标准 (出货量0-100KG)</th>
              <th>计提适用货物说明</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td class="font-bold category-name">木 (木架包装)</td>
              <td class="rate-val"><strong>22</strong> 元/单位</td>
              <td class="rate-val"><strong>45</strong> 元/单位</td>
              <td class="rate-val highlight"><strong>85</strong> 元/单位</td>
              <td class="desc">实木木架、框架箱、重型设备保护木箱</td>
            </tr>
            <tr>
              <td class="font-bold category-name">纸 (瓦楞纸箱)</td>
              <td class="rate-val"><strong>16</strong> 元/单位</td>
              <td class="rate-val"><strong>32</strong> 元/单位</td>
              <td class="rate-val highlight"><strong>64</strong> 元/单位</td>
              <td class="desc">通用瓦楞纸箱、电商零散纸装货件</td>
            </tr>
            <tr>
              <td class="font-bold category-name">托 (托盘货物)</td>
              <td class="rate-val"><strong>6</strong> 元/单位</td>
              <td class="rate-val"><strong>14</strong> 元/单位</td>
              <td class="rate-val highlight"><strong>24</strong> 元/单位</td>
              <td class="desc">川字/田字塑料及木质叉车底托标准件</td>
            </tr>
            <tr>
              <td class="font-bold category-name">床 (床垫/软体)</td>
              <td class="rate-val"><strong>9</strong> 元/单位</td>
              <td class="rate-val"><strong>18</strong> 元/单位</td>
              <td class="rate-val highlight"><strong>36</strong> 元/单位</td>
              <td class="desc">弹簧床垫、海绵床垫、软体家具卷装</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 概览汇总指标卡 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-title">已结算运单提成总额</div>
        <div class="stat-val text-green">¥ {{ totalAmount.toFixed(2) }}</div>
        <div class="stat-desc">系统即时计提核销率 100%</div>
      </div>
      <div class="stat-card">
        <div class="stat-title">累计完成揽收吨位</div>
        <div class="stat-val font-mono">{{ totalTonnage.toFixed(2) }} <small>T</small></div>
        <div class="stat-desc">共计结算 {{ ledgers.length }} 票运单</div>
      </div>
      <div class="stat-card">
        <div class="stat-title">司机平均提成收益</div>
        <div class="stat-val font-mono text-primary">¥ {{ avgCommission.toFixed(2) }}</div>
        <div class="stat-desc">单票平均提成收入</div>
      </div>
    </div>

    <!-- 实时显示司机运单提成流水列表 -->
    <div class="card-table-panel">
      <div class="toolbar">
        <div class="toolbar-left">
          <span class="section-heading">提成结算明细</span>
        </div>
        <div class="toolbar-right">
          <select v-model="filterDriver" class="form-select" @change="fetchLedgers">
            <option value="ALL">全部司机</option>
            <option value="D01">王师傅 (D01)</option>
            <option value="D02">李师傅 (D02)</option>
            <option value="D03">王建国 (D03)</option>
            <option value="D04">赵志敏 (D04)</option>
          </select>
          <select v-model="filterPackaging" class="form-select" @change="fetchLedgers">
            <option value="ALL">全部包装品类</option>
            <option value="木">木架 (木)</option>
            <option value="纸">纸箱 (纸)</option>
            <option value="托">托盘 (托)</option>
            <option value="床">床垫 (床)</option>
          </select>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th width="70">流水号</th>
              <th width="110">承运司机</th>
              <th width="140">运单编号</th>
              <th>服务客户 / 提货厂区</th>
              <th width="130">包装品类与梯队</th>
              <th width="100">过磅净重</th>
              <th width="120">执行计提单价</th>
              <th width="130">提成到账金额</th>
              <th width="90">核销状态</th>
              <th width="150">结算销账时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="ledgers.length === 0">
              <td colspan="10" class="text-center empty-cell">暂无结算佣金流水</td>
            </tr>
            <tr v-for="item in ledgers" :key="item.id">
              <td class="font-mono text-xs">{{ item.id }}</td>
              <td class="font-bold text-primary">{{ item.driver_name }}</td>
              <td class="font-mono font-bold">{{ item.waybill_no }}</td>
              <td>{{ item.shipper_name }}</td>
              <td>
                <span class="badge" :class="item.packaging_category.includes('木') ? 'badge-amber' : 'badge-blue'">
                  {{ item.packaging_category }}
                </span>
              </td>
              <td class="font-mono font-bold">{{ item.weight_tons }} T</td>
              <td class="font-mono text-sm">¥{{ item.rate_per_ton }}</td>
              <td class="font-mono font-bold text-green text-base">
                +¥{{ item.total_commission.toFixed(2) }}
              </td>
              <td>
                <span class="badge badge-green">已到账</span>
              </td>
              <td class="font-mono text-xs text-slate-500">{{ item.settled_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../../api/client'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const ledgers = ref([])
const totalAmount = ref(0)
const totalTonnage = ref(0)
const filterDriver = ref('ALL')
const filterPackaging = ref('ALL')

const avgCommission = computed(() => {
  if (ledgers.value.length === 0) return 0
  return totalAmount.value / ledgers.value.length
})

async function fetchLedgers() {
  try {
    const query = new URLSearchParams()
    if (filterDriver.value !== 'ALL') query.append('driver_id', filterDriver.value)
    if (filterPackaging.value !== 'ALL') query.append('packaging', filterPackaging.value)

    const res = await api.get(`/api/v1/reports/driver-commission?${query.toString()}`)
    ledgers.value = res.details || []
    totalAmount.value = res.total_amount || 0
    totalTonnage.value = res.total_tonnage || 0
  } catch (err) {
    toast.show('获取提成数据失败: ' + err.message, 'error')
  }
}

onMounted(() => {
  fetchLedgers()
})
</script>

<style scoped>
.commission-container {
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

.card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 16px;
  box-shadow: var(--shadow-subtle);
}

.matrix-card {
  background: #ffffff;
  border-left: 4px solid var(--primary);
}

.matrix-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.matrix-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
}

.tiers-summary {
  display: flex;
  gap: 8px;
}

.tier-pill {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 12px;
  font-weight: 500;
}

.tier-pill.small { background: #fee2e2; color: #991b1b; }
.tier-pill.medium { background: #fef3c7; color: #92400e; }
.tier-pill.large { background: #dbeafe; color: #1e40af; }

.matrix-table-wrap {
  overflow-x: auto;
}

.matrix-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.matrix-table th, .matrix-table td {
  padding: 8px 12px;
  border: 1px solid var(--slate-200);
  text-align: left;
}

.matrix-table th {
  background: #f8fafc;
  color: var(--slate-700);
  font-weight: 600;
}

.category-name {
  color: #1e293b;
}

.rate-val {
  font-family: monospace;
}

.rate-val strong {
  font-size: 14px;
  color: #059669;
}

.rate-val.highlight strong {
  color: #b45309;
}

.desc {
  font-size: 11.5px;
  color: var(--slate-500);
}

.stats-grid {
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

.stat-title {
  font-size: 12px;
  color: var(--slate-500);
}

.stat-val {
  font-size: 24px;
  font-weight: 800;
  margin-top: 4px;
}

.stat-desc {
  font-size: 11px;
  color: var(--slate-400);
  margin-top: 4px;
}

.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-subtle);
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--slate-200);
  background: var(--slate-50);
}

.toolbar-right {
  display: flex;
  gap: 10px;
}

.form-select {
  padding: 6px 10px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  background: #ffffff;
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
</style>
