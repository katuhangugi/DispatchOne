<template>
  <div class="vehicle-container"><div class="view-header"><div class="view-header-title"><h2>车辆监控</h2><p>监控车辆实时定位与在线运行状态。</p></div><button class="btn" @click="refresh">刷新位置</button></div><div class="stats-grid"><div class="mini-card"><span>在线</span><b class="green">{{ online }}</b></div><div class="mini-card"><span>执行任务</span><b>{{ active }}</b></div><div class="mini-card"><span>离线 / 维修</span><b class="orange">{{ vehicles.length-online }}</b></div></div><div class="map-panel"><img v-if="mapImageUrl" class="amap-image" :src="mapImageUrl" alt="高德实时车辆地图"><div v-else class="map-grid"><span v-for="n in 20" :key="n"></span></div><div class="map-label">实时位置地图 · {{ online }} 在线 · GPS 最近同步 {{ lastSync }}</div><div v-for="item in vehicles" :key="item.plate" class="vehicle-pin" :style="{left:item.x+'%',top:item.y+'%'}">● {{ item.plate }}</div></div><div class="card-table-panel"><div class="table-container"><table class="data-table"><thead><tr><th>车辆</th><th>司机</th><th>状态</th><th>当前位置</th><th>剩余载重</th><th>最后上报</th></tr></thead><tbody><tr v-for="item in vehicles" :key="item.plate"><td><b>{{ item.plate }}</b><br><small>{{ item.type }}</small></td><td>{{ item.driver }}</td><td><span class="badge" :class="item.status==='在线'?'badge-green':item.status==='维修'?'badge-amber':'badge-slate'">{{ item.status }}</span></td><td>{{ item.location }}</td><td>{{ item.remaining }} 吨 / {{ item.capacity }} 吨</td><td>{{ item.updated }}</td></tr></tbody></table></div></div></div>
</template>
<script setup>
import { computed, ref, onMounted } from 'vue'
import { api } from '../../api/client'
const lastSync = ref('刚刚')
const vehicles = ref([])
const mapKey = import.meta.env.VITE_AMAP_JS_KEY || ''
const mapImageUrl = computed(() => {
  if (!mapKey || !vehicles.value.length) return ''
  const center = vehicles.value[0]
  const markers = vehicles.value.map(x => `${x.lng},${x.lat}`).join('|')
  return `https://restapi.amap.com/v3/staticmap?location=${center.lng},${center.lat}&zoom=11&size=750*300&markers=mid,0x2563FF,A:${markers}&key=${mapKey}`
})
const online = computed(() => vehicles.value.filter(x => x.status === '在线').length)
const active = computed(() => vehicles.value.filter(x => x.status === '在线' && x.remaining < x.capacity).length)
async function load() {
  try {
    const result = await api.get('/api/v1/ops/vehicles')
    vehicles.value = (result.vehicles || []).map((x, i) => ({ lng: Number(x.lng), lat: Number(x.lat), plate: x.driver_id, driver: x.driver_name || x.driver_id, type: '司机车辆', status: x.status === 'ONLINE' ? '在线' : '离线', location: `${Number(x.lat).toFixed(5)}, ${Number(x.lng).toFixed(5)}`, remaining: 0, capacity: 0, x: 20 + (i * 17) % 70, y: 25 + (i * 29) % 60, updated: '刚刚' }))
    lastSync.value = '刚刚'
  } catch (error) {}
}
async function refresh() { await load() }
onMounted(load)
</script>
<style scoped>
.vehicle-container{display:flex;flex-direction:column;gap:18px}.stats-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.mini-card{background:#fff;border:1px solid var(--slate-200);border-radius:10px;padding:14px}.mini-card span{display:block;color:var(--slate-500);font-size:12px}.mini-card b{font-size:24px}.green{color:#059669}.orange{color:#d97706}.map-panel{height:310px;position:relative;overflow:hidden;background:#eaf2f7;border:1px solid var(--slate-200);border-radius:12px}.map-grid{position:absolute;inset:0;display:grid;grid-template-columns:repeat(5,1fr);grid-template-rows:repeat(4,1fr)}.map-grid span{border:1px solid rgba(100,116,139,.12)}.map-label{position:absolute;left:14px;top:12px;background:#fff;padding:8px 10px;border-radius:6px;font-size:12px;color:var(--slate-600);box-shadow:0 2px 8px #0001}.amap-image{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.vehicle-pin{position:absolute;color:#2563eb;font-size:12px;font-weight:700;background:#fff;border-radius:20px;padding:5px 8px;box-shadow:0 2px 8px #0002}.card-table-panel{background:#fff;border:1px solid var(--slate-200);border-radius:12px;overflow:hidden}.data-table small{color:var(--slate-500);font-size:11px}
</style>



