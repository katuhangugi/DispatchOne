<template>
  <div class="settlement-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>对账审核</h2>
        <p>审核客户月度与周期对账单，核对运单吨位与结算金额。</p>
      </div>
      <div class="header-actions">
        <button class="btn btn-primary" @click="handleBatchAudit">
          批量审核
        </button>
      </div>
    </div>

    <div class="card-table-panel">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>账单流水编号</th>
              <th>货主企业名称</th>
              <th>对账结算周期</th>
              <th>总托运票数</th>
              <th>计提结算吨位</th>
              <th>应收结算总额</th>
              <th>核账状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in settlements" :key="s.id">
              <td class="font-mono text-xs font-semibold">{{ s.id }}</td>
              <td class="font-medium">{{ s.customer }}</td>
              <td class="font-mono text-xs">{{ s.period }}</td>
              <td class="font-mono">{{ s.orders }} 票</td>
              <td class="font-mono font-bold">{{ s.weight }} T</td>
              <td class="font-mono font-bold" style="color: var(--primary);">¥{{ s.amount }}</td>
              <td>
                <span class="badge" :class="s.status === '待财务审核' ? 'badge-amber' : 'badge-green'">
                  {{ s.status }}
                </span>
              </td>
              <td>
                <button v-if="s.status === '待财务审核'" class="btn btn-primary" style="padding: 2px 8px; font-size: 11px;" @click="audit(s)">
                  审核通过
                </button>
                <span v-else class="text-xs text-slate-500 font-medium">已核销归档</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const settlements = ref([
  { id: 'SETT20261001', customer: '张三物流实业 (纸箱专线)', period: '2026-10-01 ~ 2026-10-15', orders: 142, weight: 890.5, amount: '28,496.00', status: '待财务审核' },
  { id: 'SETT20261002', customer: '某某木架精工制造', period: '2026-10-01 ~ 2026-10-15', orders: 86, weight: 640.2, amount: '14,084.40', status: '待财务审核' },
  { id: 'SETT20260902', customer: '顺心捷达快运网络', period: '2026-09-16 ~ 2026-09-30', orders: 310, weight: 1980.0, amount: '63,360.00', status: '已审核通过' }
])

function audit(s) {
  s.status = '已审核通过'
  toast.success(`账单 ${s.id} 审核完毕，已触发银企直联核销流水！`)
}

function handleBatchAudit() {
  settlements.value.forEach(s => s.status = '已审核通过')
  toast.success('所有待审核对账单已全部批量核准通过！')
}
</script>

<style scoped>
.settlement-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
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

.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-subtle);
  overflow: hidden;
}
</style>
