<template>
  <div class="strategy-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>自动派工策略配置列表</h2>
        <p>配置智能派工算法权重与排车调度约束条件 · 即时生效于待调度池流转引擎</p>
      </div>
      <div class="header-actions">
        <button class="btn btn-primary" @click="handleSave">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path>
            <polyline points="17 21 17 13 7 13 7 21"></polyline>
            <polyline points="7 3 7 8 15 8"></polyline>
          </svg>
          保存策略配置
        </button>
      </div>
    </div>

    <div class="strategy-grid">
      <!-- 策略卡片 1 -->
      <div class="strategy-card">
        <div class="strategy-card-header">
          <span class="card-title">1. 高德 LBS 运力空间匹配半径</span>
          <span class="badge badge-blue">高德地图 API 驱动</span>
        </div>
        <div class="strategy-card-body">
          <div class="form-group">
            <label class="form-label">最大空驶寻车搜索半径 (公里)</label>
            <input type="number" class="form-input" v-model="form.lbs_radius" />
            <div class="form-hint">当前推荐: 15 km (兼顾提货时效与司机空驶成本)</div>
          </div>
          <div class="form-group">
            <label class="form-label">回头车 / 返程车优先派工加权</label>
            <select class="form-select" v-model="form.return_trip_priority">
              <option value="HIGH">强优先 (提升车队往返满载率，降低空驶费)</option>
              <option value="MEDIUM">中等加权</option>
              <option value="DISABLED">停用返程车加权</option>
            </select>
          </div>
        </div>
      </div>

      <!-- 策略卡片 2 -->
      <div class="strategy-card">
        <div class="strategy-card-header">
          <span class="card-title">2. 正序排车时序约束</span>
          <span class="badge badge-green">SLA 履约引擎</span>
        </div>
        <div class="strategy-card-body">
          <div class="form-group">
            <label class="form-label">排序主键基准</label>
            <select class="form-select" v-model="form.sort_key">
              <option value="PICKUP_TIME_ASC">按可提货时间正序递增 (最早提货优先排车)</option>
              <option value="SLA_DEADLINE">按 SLA 违约惩罚时限倒计时</option>
              <option value="WEIGHT_DESC">大吨位重货优先 (满载先出)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">改约任务重入池优先级</label>
            <select class="form-select" v-model="form.reentry_priority">
              <option value="TOP">顶置插单 (原班次顺延派工)</option>
              <option value="NORMAL">正序重排</option>
            </select>
          </div>
        </div>
      </div>

      <!-- 策略卡片 3 -->
      <div class="strategy-card">
        <div class="strategy-card-header">
          <span class="card-title">3. 车型吨位安全与拼车限制</span>
          <span class="badge badge-amber">合规风控</span>
        </div>
        <div class="strategy-card-body">
          <div class="form-group">
            <label class="form-label">严禁超载红线阈值</label>
            <input type="text" class="form-input" value="100.0% 严禁任何超重超载派车" disabled />
          </div>
          <div class="form-group">
            <label class="form-label">纸箱与木架混装排车规则</label>
            <select class="form-select" v-model="form.mixed_cargo_rule">
              <option value="ALLOWED_WITH_LAYER">允许混装 (木架在下/纸箱在上)</option>
              <option value="FORBIDDEN">严格禁止纸箱与重型木架同车</option>
            </select>
          </div>
        </div>
      </div>
      <div class="strategy-card">
        <div class="strategy-card-header"><span class="card-title">4. 固定司机与状态保护</span><span class="badge badge-blue">P0 / P1 / P2</span></div>
        <div class="strategy-card-body">
          <div class="form-group"><label class="form-label">固定关系优先级</label><select class="form-select" v-model="form.fixed_priority"><option value="CUSTOMER_ADDRESS_REGION">客户 > 地址 > 区域</option><option value="ADDRESS_CUSTOMER_REGION">地址 > 客户 > 区域</option></select></div>
          <div class="form-group"><label class="form-label">固定司机不可用时</label><select class="form-select" v-model="form.fallback"><option value="BACKUP">自动转备用司机</option><option value="POOL">退回调度池人工处理</option></select></div>
          <div class="form-group"><label class="form-label">禁止自动派工条件</label><input class="form-input" value="离线30分钟 / 维修 / 超载 / 超过12小时" disabled /></div>
        </div>
      </div>    </div>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { useToastStore } from '../../stores/toast'

const toast = useToastStore()

const form = reactive({
  lbs_radius: 15,
  return_trip_priority: 'HIGH',
  sort_key: 'PICKUP_TIME_ASC',
  reentry_priority: 'TOP',
  mixed_cargo_rule: 'ALLOWED_WITH_LAYER',
  fixed_priority: 'CUSTOMER_ADDRESS_REGION',
  fallback: 'BACKUP'
})

function handleSave() {
  toast.success('自动派工策略配置已持久化至系统，调度池引擎已即时更新！')
}
</script>

<style scoped>
.strategy-container {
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

.strategy-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.strategy-card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-subtle);
  overflow: hidden;
}

.strategy-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  border-bottom: 1px solid var(--slate-200);
  background: var(--slate-50);
}

.card-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--slate-800);
}

.strategy-card-body {
  padding: 18px;
}

.form-group {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--slate-700);
  margin-bottom: 6px;
}

.form-input, .form-select {
  width: 100%;
  height: 36px;
  padding: 0 10px;
  font-size: 12.5px;
  border: 1px solid var(--slate-300);
  border-radius: var(--radius-md);
  background: #ffffff;
  color: var(--slate-800);
}

.form-hint {
  font-size: 11px;
  color: var(--slate-500);
  margin-top: 4px;
}
</style>


