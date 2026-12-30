<template>
  <div class="audit-log-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>操作日志</h2>
        <p>记录系统关键操作与登录访问日志。</p>
      </div>
    </div>

    <div class="card-table-panel">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>日志流水号</th>
              <th>操作人员 (工号)</th>
              <th>所属部门</th>
              <th>操作业务类型</th>
              <th>操作详情与参数快照</th>
              <th>IP 地址</th>
              <th>记录时间戳</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in logs" :key="log.id">
              <td class="font-mono text-xs font-semibold">{{ log.id }}</td>
              <td class="font-medium">{{ log.operator }}</td>
              <td>{{ log.department }}</td>
              <td>
                <span class="badge" :class="getBadgeClass(log.type)">{{ log.type }}</span>
              </td>
              <td style="font-size: 12px; color: var(--slate-700);">{{ log.detail }}</td>
              <td class="font-mono text-xs">{{ log.ip }}</td>
              <td class="font-mono text-xs">{{ log.timestamp }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const logs = ref([
  { id: 'LOG202610180901', operator: '王调度 (dispatcher_wang)', department: '干支线调度中心', type: '排车派工', detail: '执行高德 LBS 批量智能排车 4 票，派发给豫A·88921等车次', ip: '192.168.1.108', timestamp: '2026-10-18 09:35:12' },
  { id: 'LOG202610180845', operator: '李财务 (finance_li)', department: '财务结算中心', type: '对账审核', detail: '核准张三物流实业纸箱专线半月结对账单 ¥28,496.00', ip: '192.168.1.112', timestamp: '2026-10-18 08:45:20' },
  { id: 'LOG202610180800', operator: '超管 (superadmin)', department: '信息技术部', type: '账号登录', detail: '超级管理员通过工号口令成功登录中台生产环境', ip: '127.0.0.1', timestamp: '2026-10-18 08:00:01' }
])

function getBadgeClass(type) {
  switch (type) {
    case '排车派工': return 'badge-blue'
    case '对账审核': return 'badge-green'
    case '账号登录': return 'badge-slate'
    default: return 'badge-amber'
  }
}
</script>

<style scoped>
.audit-log-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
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
