<template>
  <div class="cockpit-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>运营看板</h2>
        <p>全网货量发运监控、车队满载率及干支线流向分析。</p>
      </div>
    </div>

    <!-- 顶栏 KPI 卡片 -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-title">今日全网完成发运量</div>
        <div class="kpi-val">
          <span class="num">1,248.6</span>
          <span class="unit">吨</span>
        </div>
        <div class="kpi-trend text-green">+8.4% 较昨日</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-title">干支线准时履约交付率 (SLA)</div>
        <div class="kpi-val">
          <span class="num text-blue">99.4%</span>
        </div>
        <div class="kpi-trend">全天无重大超时预警</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-title">当日综合运营利润总额</div>
        <div class="kpi-val">
          <span class="num text-green">¥48,650</span>
        </div>
        <div class="kpi-trend">纸箱毛利率 24.2% · 木架 18.5%</div>
      </div>

      <div class="kpi-card">
        <div class="kpi-title">干线车队综合重载满载率</div>
        <div class="kpi-val">
          <span class="num">92.8%</span>
        </div>
        <div class="kpi-trend text-green">-4.2% 空驶率</div>
      </div>
    </div>

    <!-- 图表与流向总览 -->
    <div class="charts-grid">
      <div class="chart-panel">
        <div class="panel-header">
          <span class="panel-title">主要货运线路发运流向</span>
          <span class="badge badge-blue">实时流向</span>
        </div>
        <div class="flow-list">
          <div class="flow-item">
            <span class="flow-route">郑州航空港枢纽 → 洛阳涧西分拨中心</span>
            <span class="font-mono font-bold">420.5 吨 (34车次)</span>
          </div>
          <div class="flow-item">
            <span class="flow-route">开封祥符现代物流园 → 新乡原阳综合转运仓</span>
            <span class="font-mono font-bold">312.0 吨 (26车次)</span>
          </div>
          <div class="flow-item">
            <span class="flow-route">焦作温县工业区 → 许昌长葛物流中心</span>
            <span class="font-mono font-bold">288.4 吨 (22车次)</span>
          </div>
          <div class="flow-item">
            <span class="flow-route">郑州经开区物流港 → 南阳卧龙转运站</span>
            <span class="font-mono font-bold">227.7 吨 (18车次)</span>
          </div>
        </div>
      </div>

      <div class="chart-panel">
        <div class="panel-header">
          <span class="panel-title">品类吨位计提构成占比</span>
          <span class="badge badge-slate">张三纸箱 vs 某某木架</span>
        </div>
        <div class="category-bars">
          <div class="bar-group">
            <div class="bar-label-row">
              <span>瓦楞纸箱包装 (张三物流 32元/吨)</span>
              <span class="font-mono font-bold">58.5% (730.4 T)</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width: 58.5%; background: var(--primary);"></div>
            </div>
          </div>

          <div class="bar-group">
            <div class="bar-label-row">
              <span>精密设备木架包装 (某某木架 22元/吨)</span>
              <span class="font-mono font-bold">34.2% (427.0 T)</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width: 34.2%; background: var(--warning);"></div>
            </div>
          </div>

          <div class="bar-group">
            <div class="bar-label-row">
              <span>生鲜冷链及其他零担快运</span>
              <span class="font-mono font-bold">7.3% (91.2 T)</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width: 7.3%; background: var(--success);"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.cockpit-container {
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

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.kpi-card {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  padding: 18px;
  box-shadow: var(--shadow-subtle);
}

.kpi-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--slate-600);
  margin-bottom: 8px;
}

.kpi-val {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.num {
  font-size: 26px;
  font-weight: 800;
  font-family: 'JetBrains Mono', monospace;
  color: var(--slate-900);
}

.unit {
  font-size: 12px;
  color: var(--slate-500);
  font-weight: 600;
}

.text-blue { color: var(--primary); }
.text-green { color: var(--success); }

.kpi-trend {
  font-size: 11px;
  color: var(--slate-500);
  margin-top: 6px;
}

.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.chart-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-subtle);
  padding: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 18px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--slate-100);
}

.panel-title {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--slate-900);
}

.flow-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.flow-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: var(--slate-50);
  border-radius: var(--radius-md);
  font-size: 12.5px;
}

.flow-route {
  color: var(--slate-700);
  font-weight: 500;
}

.category-bars {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.bar-label-row {
  display: flex;
  justify-content: space-between;
  font-size: 12.5px;
  margin-bottom: 6px;
  color: var(--slate-700);
}

.bar-track {
  width: 100%;
  height: 8px;
  background: var(--slate-100);
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}
</style>
