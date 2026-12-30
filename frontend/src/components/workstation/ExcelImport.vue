<template>
  <div class="excel-container">
    <div class="view-header">
      <div class="view-header-title">
        <h2>Excel 导入</h2>
        <p>批量导入外部 Excel 运单数据并解析存入调度池。</p>
      </div>
    </div>

    <!-- 拖拽上传区域 -->
    <div class="upload-dropzone" @click="fileInput.click()" @dragover.prevent @drop.prevent="onDrop">
      <div class="upload-icon-circle">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
          <polyline points="17 8 12 3 7 8"></polyline>
          <line x1="12" y1="3" x2="12" y2="15"></line>
        </svg>
      </div>
      <div class="upload-main-text">{{ uploading ? "正在解析并入池..." : "点击或将排单 Excel 文件拖拽至此处" }}</div>
      <div class="upload-sub-text">支持标准表头：运单号、发货客户、始发地、目的地、品类(纸箱/木架)、重量(吨)、体积(方)、提货时间</div>
      <div class="upload-badge-row">
        <span class="badge badge-slate">支持 .xlsx / .xls / .csv</span>
        <span class="badge badge-blue">单次最高支持 5,000 行并发清洗</span>
      </div>
    </div>

    <!-- 导入预览历史 -->
    <div class="card-table-panel">
      <div class="card-header-bar">
        <span class="section-heading">近期 Excel 批量导入作业历史</span>
      </div>
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>批次流水号</th>
              <th>导入文件名</th>
              <th>解析总单数</th>
              <th>成功入池</th>
              <th>异常剔除</th>
              <th>操作人员</th>
              <th>导入时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="b in batches" :key="b.id">
              <td class="font-mono text-xs font-semibold">{{ b.id }}</td>
              <td class="font-medium">{{ b.file }}</td>
              <td class="font-mono font-bold">{{ b.total }} 票</td>
              <td class="font-mono text-green font-bold">{{ b.success }} 票</td>
              <td class="font-mono text-amber">{{ b.failed }} 票</td>
              <td>{{ b.operator }}</td>
              <td class="font-mono text-xs">{{ b.time }}</td>
              <td>
                <button class="btn" style="padding: 2px 8px; font-size: 11px;" @click="handleViewDetail(b)">
                  查看明细
                </button>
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
import { dispatchApi } from '../../api/dispatch'
import { useToastStore } from '../../stores/toast'
const toast=useToastStore(), fileInput=ref(null), uploading=ref(false), batches=ref([])
function onDrop(e){const f=e.dataTransfer.files?.[0];if(f) upload(f)}
function onFileChange(e){const f=e.target.files?.[0];if(f) upload(f);e.target.value=''}
async function upload(file){if(!/\.(xlsx|xls|csv)$/i.test(file.name)){toast.warning('仅支持 .xlsx、.xls 或 .csv 文件');return}uploading.value=true;try{const fd=new FormData();fd.append('file',file);const r=await dispatchApi.importOrderFile(fd);batches.value.unshift({id:`IMP${Date.now()}`,file:file.name,total:r.imported_count,success:r.imported_count,failed:0,operator:'当前用户',time:new Date().toLocaleString()});toast.success(r.message||'导入成功')}catch(e){toast.error(e.message)}finally{uploading.value=false}}
function handleViewDetail(b){toast.info(`批次 ${b.id}：成功入池 ${b.success} 票`)}
</script>

<style scoped>
.excel-container {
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

.upload-dropzone {
  background: #ffffff;
  border: 2px dashed var(--slate-300);
  border-radius: var(--radius-xl);
  padding: 40px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s ease;
}

.upload-dropzone:hover {
  border-color: var(--primary);
  background: var(--primary-light);
}

.upload-icon-circle {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 14px;
}

.upload-main-text {
  font-size: 14px;
  font-weight: 600;
  color: var(--slate-800);
}

.upload-sub-text {
  font-size: 12px;
  color: var(--slate-500);
  margin-top: 6px;
  text-align: center;
}

.upload-badge-row {
  display: flex;
  gap: 8px;
  margin-top: 14px;
}

.card-table-panel {
  background: #ffffff;
  border: 1px solid var(--slate-200);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-subtle);
  overflow: hidden;
}

.card-header-bar {
  padding: 14px 20px;
  border-bottom: 1px solid var(--slate-200);
}

.section-heading {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--slate-900);
}

.text-green { color: var(--success); }
.text-amber { color: var(--warning); }
</style>
