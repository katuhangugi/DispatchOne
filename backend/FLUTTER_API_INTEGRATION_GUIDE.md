# DispatchOne V2.4 - Flutter 移动端开发对接规范与 API 文档

本规范基于 DispatchOne V2.4 业务架构与原型需求编写，供 **Flutter 跨平台移动 App 研发团队** 对接使用。
后端已全面支持 Android、iOS 移动客户端调用，支持本地开发与正式部署环境。

---

## 1. 基础服务信息

- **API 基础地址 (本地调试)**: `http://127.0.0.1:8001` 或局域网 `http://<局域网IP>:8001`
- **Swagger 交互文档**: `http://127.0.0.1:8001/docs`
- **数据交互格式**: `application/json` (Excel上传采用 `multipart/form-data`)
- **跨域与跨端**: 全局已开启 CORS 中间件，允许任何 Mobile Header

---

## 2. 司机端 App (Flutter) 核心对接接口

### 2.1 任务列表与在途行程 (`GET /api/v1/driver/tasks`)
- **说明**: 司机登录后进入首页或行程页，拉取当前指派的车次任务 (提货 / 派送)。
- **请求参数**:
  - `driver_id` (Query, 默认 `D01`)
- **响应示例**:
```json
{
  "code": 200,
  "driver_id": "D01",
  "total_tasks": 3,
  "total_tonnage": 2.4,
  "tasks": [
    {
      "task_id": "T-SXJD015",
      "waybill_no": "SXJD015",
      "type": "PICKUP",
      "shipper_name": "张三物流",
      "contact_phone": "138-0013-8000",
      "pickup_address": "经三路15号 鑫苑广场",
      "lng": 113.691234,
      "lat": 34.795412,
      "packaging_category": "纸箱",
      "weight_tons": 0.8,
      "rate_per_ton": 32.0,
      "expected_commission": 25.6,
      "appointment_time": "2026-10-18 10:30",
      "status": "DISPATCHED"
    }
  ]
}
```

---

### 2.2 现场提货联动与异常退回 (`POST /api/v1/driver/pickup/partial-finish`)
- **说明**: 司机到达提货现场同一地址执行多票任务：
  1. 扫描运单条码成功项：即刻调用计提引擎结算运费，计入司机流水账户；
  2. 未提取成功的运单：填写异常原因并改约时间，自动退回后台调度池。
- **请求 Payload**:
```json
{
  "driver_id": "D01",
  "driver_name": "王师傅 (豫A·88F21)",
  "shipper_name": "张三物流",
  "pickup_address": "经三路15号 鑫苑广场",
  "picked_items": [
    {
      "waybill_no": "SXJD015",
      "weight_tons": 0.8,
      "packaging_category": "纸箱"
    }
  ],
  "unpicked_items": [
    {
      "waybill_no": "SXJD016",
      "weight_tons": 0.8,
      "packaging_category": "纸箱"
    }
  ],
  "exception_reason": "仓库货物未生产完，客户改约明日08:30提货",
  "rescheduled_pickup_time": "2026-10-19T08:30:00"
}
```
- **响应示例**:
```json
{
  "status": "SUCCESS",
  "message": "提货完结: 1 票成功销账 (+¥25.60)，1 票退回调度池改约",
  "total_earned": 25.6,
  "settled_items": [
    {
      "waybill_no": "SXJD015",
      "weight_tons": 0.8,
      "rate_per_ton": 32.0,
      "earned": 25.6
    }
  ],
  "returned_pool_count": 1,
  "rescheduled_pickup_time": "2026-10-19T08:30:00"
}
```

---

### 2.3 派货送达签收与电子回单留痕 (`POST /api/v1/driver/delivery/sign-off`)
- **说明**: 司机将货物送达客户仓库或商超门店后的签收完结留痕。
- **请求 Payload**:
```json
{
  "driver_id": "D01",
  "driver_name": "王师傅",
  "waybill_no": "SXJD020",
  "store_name": "大张超市 (师范店)",
  "sign_type": "正常签收",
  "exception_reason": null,
  "photo_urls": ["https://oss.example.com/pod_sign_001.jpg"]
}
```
- **响应示例**:
```json
{
  "status": "SUCCESS",
  "waybill_no": "SXJD020",
  "store_name": "大张超市 (师范店)",
  "sign_type": "正常签收",
  "exception_reason": null,
  "message": "运单 [SXJD020] 已按 [正常签收] 成功完结留痕并归档"
}
```

---

### 2.4 司机实时提成中心与明细查询 (`GET /api/v1/driver/earnings`)
- **说明**: 司机端“我的”页面与“计提钱包”使用，实时展示当月总提成、总吨数与流水清单。
- **请求参数**: `driver_id` (Query, 如 `D01`)
- **响应示例**:
```json
{
  "code": 200,
  "driver_id": "D01",
  "today_earnings": 51.2,
  "monthly_earnings": 18420.0,
  "total_tonnage": 24.8,
  "completed_waybills": 14,
  "rate_benchmarks": [
    {"packaging": "纸箱 (Carton)", "rate": "32.00 元/吨"},
    {"packaging": "木架 (Wood Frame)", "rate": "22.00 元/吨"},
    {"packaging": "托盘 (Pallet)", "rate": "25.00 元/吨"}
  ],
  "recent_ledger": [
    {
      "id": 1,
      "waybill_no": "SXJD011",
      "shipper": "张三物流",
      "category": "纸箱",
      "tonnage": 0.8,
      "rate": 32.0,
      "amount": 25.6,
      "time": "10:35:10"
    }
  ]
}
```

---

### 2.5 高德 GPS 位置实时上报 (`POST /api/v1/driver/location`)
- **说明**: Flutter App 在后台或前台定时（建议 15~30 秒）上报 GPS 坐标供后台大屏监控。
- **请求 Payload**:
```json
{
  "driver_id": "D01",
  "driver_name": "王师傅",
  "lng": 113.691234,
  "lat": 34.795412,
  "speed_kmh": 45.2
}
```

---

## 3. 货主发货端 App (Flutter) 接口

### 3.1 货主在线预约发货 (`POST /api/v1/system/customer/orders`)
- **说明**: 货主手机在线快速填写发货信息并一键预约提货。
- **请求 Payload**:
```json
{
  "shipper_name": "张三物流 (洛阳高新仓)",
  "shipper_phone": "139-0013-8000",
  "pickup_address": "洛阳市经开区太康东路88号智能装备园A区1号门",
  "destination_city": "郑州市中牟仓",
  "goods_name": "精密机械轴承",
  "packaging_category": "纸箱",
  "weight_kg": 850.0,
  "volume_cbm": 2.2,
  "appointment_time": "2026-10-18 14:30",
  "notes": "厂区限高 3.8米，请安排厢货"
}
```

---

### 3.2 货主在途实时追踪 (`GET /api/v1/system/customer/orders`)
- **说明**: 查询货主名下的所有运单、当前承运司机姓名、车牌号、以及车辆实时经纬度与预计到达时间 (ETA)。

---

## 4. 后台调度中台与管理系统对接端口

| 模块名称 | API 路径 | 请求方式 | 功能描述 |
| :--- | :--- | :---: | :--- |
| **调度池任务列表** | `/api/v1/dispatch-pool/tasks` | `GET` | 强制按可提货时间正序排列展示待派任务 |
| **删减移出调度池** | `/api/v1/dispatch-pool/tasks/{id}` | `DELETE` | 彻底剔除异常/作废运单 |
| **批量移出调度池** | `/api/v1/dispatch-pool/batch-remove` | `POST` | 批量勾选剔除 |
| **改期二次排班** | `/api/v1/dispatch-pool/tasks/{id}/reschedule` | `PUT` | 调整提货日期自动重新排队 |
| **智能策略自动派工** | `/api/v1/dispatch-pool/auto-dispatch` | `POST` | 执行 P0固定 ➜ P1区域 ➜ P2就近 规则引擎派单 |
| **开单归组批量转入** | `/api/v1/orders/save-to-pool` | `POST` | 客服开单归组直存入池并调用高德编码 |
| **Excel 表格批量导入**| `/api/v1/orders/import-excel` | `POST` | 解析 .xlsx/.csv 文件并批量编码入池 |
| **标准Excel模板下载** | `/api/v1/orders/template` | `GET` | 动态流式输出标准导入模板 |
| **单吨计提规则配置** | `/api/v1/commission/rules` | `GET` / `POST` / `PUT` | 维护客户品类单吨价格 (纸箱32/木架22) |
| **财务结算审计核准** | `/api/v1/system/settlement` | `GET` / `POST` | 司机运费对账单审核与批量入账放款 |
| **高管经营驾驶舱** | `/api/v1/system/management/metrics` | `GET` | 汇总吞吐吨位、运费毛利与SLA履约率 |
| **系统 RBAC 用户权限** | `/api/v1/system/users` | `GET` / `POST` | 超管、高管、调度、财务 4大角色权限管理 |
| **安全操作审计日志** | `/api/v1/system/audit-logs` | `GET` | 记录删单、派车、核准放款等敏感操作痕迹 |

---

## 5. 建议 Flutter 客户端项目结构

```
lib/
├── core/
│   ├── network/
│   │   ├── api_client.dart       // Dio / Http 客户端配置与拦截器
│   │   └── api_endpoints.dart    // 对应上述 API URL 常量定义
│   ├── theme/                    // DispatchOne 蓝/白/深色视觉规范
│   └── utils/
├── models/
│   ├── driver_task.dart          // 对应 TaskResponse
│   ├── earnings_summary.dart     // 对应 DriverEarningsResponse
│   └── customer_order.dart       // 对应 CustomerOrderRequest
├── providers/ / blocs/           // 状态管理 (Riverpod / Bloc / Provider)
│   ├── task_provider.dart
│   ├── location_provider.dart
│   └── earnings_provider.dart
└── screens/
    ├── home/                     // 司机待出车与实时派单提醒
    ├── pickup/                   // 现场提货与扫码销账 (支持扫码枪/相机扫码)
    ├── delivery/                 // 派货送达拍照与电子回单签收
    ├── earnings/                 // 提成钱包 (纸箱32/木架22单吨明细展示)
    └── tracking/                 // 货主端高德地图实时追踪
```
