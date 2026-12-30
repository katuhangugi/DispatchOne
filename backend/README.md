# DispatchOne 后端服务 (Python / FastAPI + PostgreSQL)

DispatchOne V2.4 智能调度与计提核算系统服务端。

---

## 核心实现特性

1. **待调度池管理与删减端口 (需求 1)**
   - `DELETE /api/v1/dispatch-pool/tasks/{id}`: 针对异常单号、录错单、客户临时取消，从调度池中彻底剔除该任务。
   - `POST /api/v1/dispatch-pool/batch-remove`: 批量移出调度池。
   - `GET /api/v1/dispatch-pool/tasks`: 强制按 **`available_pickup_time` (可提货时间)** 升序排列，解决重复调度问题。
   - `PUT /api/v1/dispatch-pool/tasks/{id}/reschedule`: 调整提货日期，自动重新排队。

2. **订单任务 Excel 表格导入 (需求 2)**
   - `POST /api/v1/orders/import-excel`: 上传 `.xlsx` / `.xls` / `.csv` 文件，自动解析校验，异步调用高德地图地理编码 API 获取经纬度，一键入库至待调度池。
   - `GET /api/v1/orders/template`: 自动导出标准 Excel 导入模板文件。

3. **客户/品类单吨计提算法引擎 (杨老师计提需求)**
   - `GET /api/v1/commission/rules` & `POST /api/v1/commission/rules`: 配置客户与地址对应的包装品类及单吨提成价格（例如张三物流 32元/吨、某某木架 22元/吨）。
   - `GET /api/v1/commission/monthly-summary`: 财务月度汇总报表（按司机聚合统计提货票数、总吨数、均价与应发总提成）。
   - `GET /api/v1/commission/ledger`: 实时结算流水记录。

4. **司机端取派全流程闭环接口**
   - `POST /api/v1/driver/pickup/partial-finish`: 提货现场同一地址多票联动执行。已扫码单号即时入账计提；未提取单号填报异常原因与改约时间，自动退回后台调度池。
   - `POST /api/v1/driver/delivery/sign-off`: 派货签收拍照留痕（正常签收 / 异常完结）。

---

## 快速启动

### 方式 A：本地直接运行 (含 PostgreSQL / SQLite 自适应)

```bash
cd backend

# 1. 安装依赖
pip install -r requirements.txt

# 2. (可选) 配置 PostgreSQL 数据库连接，默认：
# export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/dispatchone"
# 若未安装 PostgreSQL，服务会自动降级为本地 SQLite 数据库 (dispatchone_dev.db)，零配置即可启动！

# 3. 启动 FastAPI 服务
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

启动后访问 Swagger API 交互文档：
- **API 接口文档**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc 文档**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

### 方式 B：Docker Compose 一键启动 (PostgreSQL + FastAPI)

```bash
cd backend
docker compose up -d
```
