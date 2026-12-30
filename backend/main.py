import os
import logging
from datetime import datetime, timedelta
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from database import engine, Base, SessionLocal
from models import CommissionRule, DispatchPoolTask, DriverCommissionLedger, User, ShunxinAccount
from routers import dispatch_pool, orders, commission, driver, driver_account, operations, system_rbac, auth, reports

# 配置日志
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("dispatchone.main")

# 创建表结构
Base.metadata.create_all(bind=engine)

# 自动迁移：为已有表补充新增列（SQLAlchemy create_all 不会 ALTER TABLE）
def _migrate_add_columns():
    from sqlalchemy import text, inspect
    insp = inspect(engine)
    migrations = [
        ("pre_billed_orders", "account_id", "VARCHAR(64)"),
        ("pre_billed_orders", "account_label", "VARCHAR(128)"),
    ]
    with engine.connect() as conn:
        for table, col, col_type in migrations:
            if table in insp.get_table_names():
                existing = [c["name"] for c in insp.get_columns(table)]
                if col not in existing:
                    try:
                        conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {col} {col_type}'))
                        conn.commit()
                        logger.info(f"Migration: added {table}.{col} ({col_type})")
                    except Exception as e:
                        logger.warning(f"Migration skip {table}.{col}: {e}")

_migrate_add_columns()

app = FastAPI(
    title="DispatchOne 智能全域调度中台 (Enterprise RBAC 全栈版)",
    description="支持 Android/iOS 双端移动用户应用 + Super Admin/Management/Dispatcher/Finance 桌面级系统应用",
    version="2.4.2"
)

# 允许跨域（支持各种环境调用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 企业级安全防护响应头中间件
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = "geolocation=(self), microphone=()"
    return response

# 挂载业务API路由
app.include_router(auth.router)
app.include_router(dispatch_pool.router)
app.include_router(orders.router)
app.include_router(commission.router)
app.include_router(driver.router)
app.include_router(driver_account.router)
app.include_router(operations.router)
app.include_router(system_rbac.router)
app.include_router(reports.router)

@app.get("/api/v1/health")
def api_health():
    return {"status": "ok", "service": "DispatchOne Backend", "database": "PostgreSQL connected"}
# 前端文件根目录
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 挂载静态资源
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
proof_upload_dir = os.path.join(os.path.dirname(__file__), "uploads", "proof")
os.makedirs(proof_upload_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "uploads")), name="uploads")
assets_dir = os.path.join(FRONTEND_DIR, "assets")
if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

# 统一入口路由：根路径与核心业务视图直接提供【Vue 3 单页系统】
@app.get("/", response_class=FileResponse)
def serve_root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/login", response_class=FileResponse)
def serve_login():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/register")
def serve_register():
    return RedirectResponse(url="/login")

@app.get("/dispatch", response_class=FileResponse)
def serve_dispatch():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/finance", response_class=FileResponse)
def serve_finance():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/management", response_class=FileResponse)
def serve_management():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/workstation", response_class=FileResponse)
def serve_workstation():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/admin", response_class=FileResponse)
def serve_admin():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/app", response_class=FileResponse)
def serve_app():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/system", response_class=FileResponse)
def serve_system():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/driver", response_class=FileResponse)
def serve_driver():
    return FileResponse(os.path.join(FRONTEND_DIR, "最终版_司机APP原型.html"))

@app.get("/mobile", response_class=FileResponse)
def serve_mobile():
    return FileResponse(os.path.join(FRONTEND_DIR, "最终版_司机APP原型.html"))

@app.get("/architecture", response_class=FileResponse)
def serve_arch():
    return FileResponse(os.path.join(FRONTEND_DIR, "最终版_功能架构.html"))

@app.get("/strategy", response_class=FileResponse)
def serve_strategy():
    return FileResponse(os.path.join(FRONTEND_DIR, "最终版_派工策略.html"))

# 兼容直接通过 .html 文件名访问（例如 iframe 内部引用）
@app.get("/{filename}.html", response_class=FileResponse)
def serve_html_file(filename: str):
    filepath = os.path.join(FRONTEND_DIR, f"{filename}.html")
    if os.path.exists(filepath):
        return FileResponse(filepath)
    return HTMLResponse(f"<h1>404 Not Found: {filename}.html</h1>", status_code=404)

@app.on_event("startup")
def seed_initial_demo_data():
    """
    初始化内置演示数据（如果表为空）
    涵盖张三物流 32元/吨、某某木架 22元/吨等品类规则与演示任务
    """
    db = SessionLocal()
    try:
        # 1. 种子计提规则
        if db.query(CommissionRule).count() == 0:
            logger.info("Seeding initial commission rules...")
            sample_rules = [
                CommissionRule(target_name="张三物流", packaging_category="纸箱", volume_tier="月3T (小货量)", rate_per_ton=32.0, is_active=True),
                CommissionRule(target_name="某某木架", packaging_category="木架", volume_tier="月25T (大货量)", rate_per_ton=22.0, is_active=True),
                CommissionRule(target_name="通达五金", packaging_category="托盘", volume_tier="月15T (中货量)", rate_per_ton=25.0, is_active=True),
                CommissionRule(target_name="通用散单", packaging_category="杂货", volume_tier="散客零担", rate_per_ton=28.0, is_active=True),
            ]
            db.add_all(sample_rules)
            db.commit()

        # 2. 种子调度池任务
        if db.query(DispatchPoolTask).count() == 0:
            logger.info("Seeding initial dispatch pool tasks...")
            now = datetime.now()
            sample_tasks = [
                DispatchPoolTask(
                    id="P101",
                    waybill_no="SXJD015",
                    shipper_name="张三物流",
                    pickup_address="经三路15号 鑫苑广场",
                    pickup_lng=113.691234,
                    pickup_lat=34.795412,
                    packaging_category="纸箱",
                    weight_tons=0.8,
                    available_pickup_time=now + timedelta(hours=1),
                    source_type="顺心同步",
                    status="PENDING",
                    exception_reason="正常待派工"
                ),
                DispatchPoolTask(
                    id="P102",
                    waybill_no="SXJD016",
                    shipper_name="张三物流",
                    pickup_address="经三路15号 鑫苑广场",
                    pickup_lng=113.691234,
                    pickup_lat=34.795412,
                    packaging_category="纸箱",
                    weight_tons=0.8,
                    available_pickup_time=now + timedelta(hours=2),
                    source_type="顺心同步",
                    status="PENDING",
                    exception_reason="正常待派工"
                ),
                DispatchPoolTask(
                    id="P103",
                    waybill_no="SXJD018",
                    shipper_name="张三物流",
                    pickup_address="经三路15号 鑫苑广场",
                    pickup_lng=113.691234,
                    pickup_lat=34.795412,
                    packaging_category="纸箱",
                    weight_tons=0.8,
                    available_pickup_time=now + timedelta(days=1, hours=1),
                    source_type="司机APP异常退回",
                    status="PENDING",
                    exception_reason="司机扫码不齐退回: 仓库货未备齐，客户改约明日 08:30"
                ),
                DispatchPoolTask(
                    id="P104",
                    waybill_no="SXJD999",
                    shipper_name="测试废弃错单",
                    pickup_address="某未知作废地址",
                    pickup_lng=113.650000,
                    pickup_lat=34.750000,
                    packaging_category="杂货",
                    weight_tons=0.5,
                    available_pickup_time=now + timedelta(hours=4),
                    source_type="人工录错",
                    status="PENDING",
                    exception_reason="单号录错 / 客户取消待删减"
                )
            ]
            db.add_all(sample_tasks)
            db.commit()

        # 3. 种子司机提成流水
        if db.query(DriverCommissionLedger).count() == 0:
            sample_ledgers = [
                DriverCommissionLedger(driver_id="D01", driver_name="王师傅", waybill_no="SXJD011", shipper_name="张三物流", packaging_category="纸箱", weight_tons=0.8, rate_per_ton=32.0, total_commission=25.6),
                DriverCommissionLedger(driver_id="D01", driver_name="王师傅", waybill_no="SXJD012", shipper_name="张三物流", packaging_category="纸箱", weight_tons=0.8, rate_per_ton=32.0, total_commission=25.6),
                DriverCommissionLedger(driver_id="D02", driver_name="李师傅", waybill_no="SXJD021", shipper_name="某某木架", packaging_category="木架", weight_tons=0.9, rate_per_ton=22.0, total_commission=19.8),
                DriverCommissionLedger(driver_id="D02", driver_name="李师傅", waybill_no="SXJD022", shipper_name="某某木架", packaging_category="木架", weight_tons=0.7, rate_per_ton=22.0, total_commission=15.4),
            ]
            db.add_all(sample_ledgers)
            db.commit()

        # 4. 种子系统用户（如果用户表为空）
        auth.seed_default_users(db)

        # 5. 种子顺心捷达3个账号
        if db.query(ShunxinAccount).count() == 0:
            import json
            logger.info("Seeding 3 Shunxin Jieda accounts...")
            seed_accounts = [
                ShunxinAccount(
                    id="ACC-01", label="账号一 (自营总账号)",
                    login_url="https://login.sxjdfreight.com/login-web/index.html",
                    client_id="sx-jm-portal", app_key="sx-jm-portal", app_secret="Sx@123456789",
                    redirect_uri="https://sxne.sxjdfreight.com",
                    session_status="CONNECTED_ACTIVE",
                    session_token="SX_SEED_TOKEN_ACC01",
                    sub_stores=json.dumps(["顺心郑州未来路营业部", "顺心金水区枢纽"], ensure_ascii=False),
                    is_self_operated=True,
                    last_scan_time=datetime.now(), last_sync_time=datetime.now(),
                    auto_keep_alive=True
                ),
                ShunxinAccount(
                    id="ACC-02", label="账号二 (合作加盟)",
                    login_url="https://login.sxjdfreight.com/login-web/index.html",
                    client_id="sx-jm-portal", app_key="sx-jm-portal", app_secret="Sx@123456789",
                    redirect_uri="https://sxne.sxjdfreight.com",
                    session_status="CONNECTED_ACTIVE",
                    session_token="SX_SEED_TOKEN_ACC02",
                    sub_stores=json.dumps(["顺心十八里河分拨网点", "顺心中牟物流园"], ensure_ascii=False),
                    is_self_operated=False,
                    last_scan_time=datetime.now(), last_sync_time=datetime.now(),
                    auto_keep_alive=True
                ),
                ShunxinAccount(
                    id="ACC-03", label="账号三 (代理备用)",
                    login_url="https://login.sxjdfreight.com/login-web/index.html",
                    client_id="sx-jm-portal", app_key="sx-jm-portal", app_secret="Sx@123456789",
                    redirect_uri="https://sxne.sxjdfreight.com",
                    session_status="PENDING_SCAN",
                    sub_stores=json.dumps(["顺心高新区合作站"], ensure_ascii=False),
                    is_self_operated=False,
                    auto_keep_alive=True
                ),
            ]
            db.add_all(seed_accounts)
            db.commit()
            logger.info("Seeded 3 Shunxin accounts: ACC-01 (自营), ACC-02 (加盟), ACC-03 (待扫码)")

        logger.info("Initial demo seed check complete.")
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=True)





