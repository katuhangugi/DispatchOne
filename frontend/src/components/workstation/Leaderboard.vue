<template>
  <div class="leaderboard-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>人效排行</h2>
        <p>统计司机承运趟次、交付吨位与履约评价指标。</p>
      </div>
    </div>

    <div class="card-table-panel">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width: 60px; text-align: center;">排名</th>
              <th>承运司机姓名</th>
              <th>车牌号 / 车型</th>
              <th>本月完成趟次</th>
              <th>累计承运总吨位</th>
              <th>准时交付率 (SLA)</th>
              <th>安全驾驶无事故里程</th>
              <th>服务综合评分</th>
              <th>荣誉激励</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(d, idx) in drivers" :key="d.plate">
              <td style="text-align: center;">
                <span class="rank-badge" :class="'rank-' + (idx + 1)">{{ idx + 1 }}</span>
              </td>
              <td class="font-medium font-semibold">{{ d.name }}</td>
              <td>
                <span class="font-mono">{{ d.plate }}</span>
                <span class="text-xs text-slate-500" style="margin-left: 6px;">{{ d.type }}</span>
              </td>
              <td class="font-mono">{{ d.trips }} 趟</td>
              <td class="font-mono font-bold" style="color: var(--primary);">{{ d.tons }} T</td>
              <td class="font-mono font-bold text-green">{{ d.sla }}</td>
              <td class="font-mono">{{ d.km }} km</td>
              <td>
                <span style="color: #f59e0b; font-weight: 700;">{{ d.score }} 分</span>
              </td>
              <td>
                <span class="badge" :class="idx === 0 ? 'badge-amber' : (idx === 1 ? 'badge-blue' : 'badge-green')">
                  {{ d.award }}
                </span>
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

const drivers = ref([
  { name: '王建国', plate: '豫A·88921', type: '9.6米高栏厢车', trips: 46, tons: 382.4, sla: '100.0%', km: '9,820', score: '4.98', award: '月度金牌车长' },
  { name: '李德胜', plate: '豫B·66512', type: '13米重型半挂', trips: 38, tons: 512.0, sla: '99.5%', km: '11,400', score: '4.95', award: '大吨位攻坚标兵' },
  { name: '赵志强', plate: '豫E·99381', type: '9.6米冷藏专运', trips: 42, tons: 310.8, sla: '99.2%', km: '8,650', score: '4.92', award: '准时交付先锋' },
  { name: '刘振华', plate: '豫C·31288', type: '6.8米自卸高栏', trips: 35, tons: 245.0, sla: '98.8%', km: '7,200', score: '4.89', award: '优秀服务标兵' }
])
</script>

<style scoped>
.leaderboard-container {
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

.rank-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  font-size: 11.5px;
  font-weight: 700;
  background: var(--slate-100);
  color: var(--slate-700);
}

.rank-1 { background: #fef3c7; color: #b45309; border: 1px solid #fde68a; }
.rank-2 { background: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd; }
.rank-3 { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }

.text-green { color: var(--success); }
</style>
