"""
Final correct verification using actual API schemas
"""
import urllib.request, urllib.parse, json

BASE = "http://127.0.0.1:8001/api/v1"
PASS = []
FAIL = []

def req(method, path, payload=None, label=""):
    url = BASE + path
    data = json.dumps(payload).encode() if payload else None
    headers = {"Content-Type": "application/json"}
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            body = json.loads(resp.read().decode())
            PASS.append(f"✅ {label}")
            return body
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        FAIL.append(f"❌ {label} → HTTP {e.code}: {body[:120]}")
        return None
    except Exception as e:
        FAIL.append(f"❌ {label} → {e}")
        return None

print("=" * 65)
print("DispatchOne 完整需求验证 (正确API字段)")
print("=" * 65)

# 需求1: 顺心捷达对接 (多账号)
print("\n【1】顺心捷达对接 (多账号管理)")
accts = req("GET", "/orders/shunxin-accounts", label="shunxin-accounts 多账号列表")
if accts:
    print(f"   总账号: {accts['total']}个  活跃: {sum(1 for a in accts['data'] if a['session_status']=='CONNECTED_ACTIVE')}个")
cfg = req("GET", "/orders/shunxin-config", label="shunxin-config 兼容汇总")
if cfg: print(f"   状态: {cfg['data']['connection_status']}  活跃账号: {cfg['data']['active_accounts']}")
sync = req("POST", "/orders/sync-from-shunxin", {"date": "2026-11-17"}, label="sync-from-shunxin 多账号自动同步")
if sync: print(f"   同步入库: {sync.get('synced_count')}票  账号: {sync.get('synced_accounts')}")

# 需求2: 预开单条件筛选抓取
print("\n【2】预开单条件筛选与批量抓取")
pre = req("GET", "/orders/pre-orders?status=UNACTIVATED", label="pre-orders 未激活预开单查询")
if pre:
    print(f"   未激活预开单: {pre['total']}张")
    nos = [o["waybill_no"] for o in pre.get("data", [])[:2]]
    if nos:
        cap = req("POST", "/orders/batch-capture", {"waybill_nos": nos}, label="batch-capture 一键抓取入池")
        if cap: print(f"   抓取入池: {cap.get('captured_count')}票")

# 需求3: 地址管理规则 (寄件人关联发货地址)
print("\n【3】地址管理规则 (一客多址)")
addrs = req("GET", "/ops/customers/addresses", label="GET customers/addresses 地址库列表")
if addrs:
    total = addrs.get("total") or len(addrs.get("data", addrs if isinstance(addrs, list) else []))
    print(f"   地址库总条目: {total}")

new_addr = req("POST", "/ops/customers/addresses", {
    "customer_name": "逸云设备厂",
    "address": "郑州市金水区科学大道99号逸云工业园",
    "alias": "主厂区",
    "contact_name": "李厂长",
    "contact_phone": "13800138001",
    "geocode": False
}, label="POST customers/addresses 新建寄件人地址")

# 需求4: 司机管理规则 (地址/客户 → 司机)
print("\n【4】司机管理规则 (地址/客户 关联司机)")
bindings = req("GET", "/ops/driver-bindings", label="GET driver-bindings 规则列表")
if bindings: print(f"   现有规则数: {len(bindings) if isinstance(bindings, list) else '?'}")

# 按地址绑定 (正确字段: target_key)
req("POST", "/ops/driver-bindings", {
    "rule_type": "ADDRESS",
    "target_key": "郑州市金水区科学大道99号逸云工业园",
    "driver_id": "D01",
    "driver_name": "张师傅",
    "vehicle_plate": "豫A12345",
    "contact_phone": "13912345678",
    "remark": "逸云工厂专属司机"
}, label="POST driver-bindings ADDRESS按地址绑定司机")

# 按客户绑定
req("POST", "/ops/driver-bindings", {
    "rule_type": "CUSTOMER",
    "target_key": "逸云设备厂",
    "driver_id": "D01",
    "driver_name": "张师傅",
    "vehicle_plate": "豫A12345",
    "contact_phone": "13912345678",
    "remark": "逸云客户专属司机"
}, label="POST driver-bindings CUSTOMER按客户绑定司机")

# 需求5: 地址补录
print("\n【5】地址补录 (AUTO自动 + MANUAL手动)")
auto = req("POST", "/orders/batch-fill-address", {"mode": "AUTO", "customer_name": "逸云设备厂"}, label="batch-fill-address AUTO自动补录")
if auto: print(f"   自动补录: {auto.get('updated_count')}条")
manual = req("POST", "/orders/batch-fill-address", {
    "mode": "MANUAL_BATCH",
    "customer_name": "执意工厂",
    "target_address": "郑州市管城区紫荆山南路88号智能装备产业园B座"
}, label="batch-fill-address MANUAL批量补录")
if manual: print(f"   手动批量补录: {manual.get('updated_count')}条")

# 需求6: 调度系统 (派工)
print("\n【6】调度系统 (自动/规则/手动派工、标记优先)")
pool = req("GET", "/dispatch-pool/tasks?status=PENDING", label="dispatch-pool PENDING待派工任务")
if pool and isinstance(pool, list):
    print(f"   待派工: {len(pool)}单")
    ids = [t["id"] for t in pool[:2]]
    if ids:
        req("POST", f"/dispatch-pool/tasks/{ids[0]}/toggle-priority", label="toggle-priority 标记优先单置顶")
        req("POST", "/dispatch-pool/batch-dispatch", {
            "task_ids": ids, "driver_id": "D02", "driver_name": "李师傅"
        }, label="batch-dispatch 手动批量派工")
req("POST", "/dispatch-pool/auto-dispatch", {
    "use_rules": True, "prioritize_flagged": True
}, label="auto-dispatch 自动规则派工(优先标记单)")

# 需求7: 司机揽件 (地址卡片/确认/拒领/扫码消单/异常退回/任务终结)
print("\n【7】司机揽件操作 (全流程)")
groups = req("GET", "/driver/grouped-tasks?driver_id=D01", label="grouped-tasks 按地址作业卡片")
if groups:
    glist = groups.get("groups", [])
    print(f"   提货地址组: {len(glist)}个")
    for g in glist:
        flag = "⚠️超时" if g.get("is_overdue_30m") else f"⏱{g.get('minutes_left')}分钟"
        print(f"   📦 {g['address'][:35]}  {g['order_count']}单 {g['total_weight_tons']}T {g['total_volume_cbm']}m³  [{g['confirm_status']}] {flag}")
    if glist:
        g = glist[0]
        req("POST", "/driver/tasks/confirm-group", {"driver_id": "D01", "address": g["address"]}, label="confirm-group 任务领取确认")
        req("POST", "/driver/tasks/reject-group", {
            "driver_id": "D01", "address": glist[-1]["address"], "reject_reason": "车辆装载空间已满，无法容纳"
        }, label="reject-group 拒领退回任务池")
        wbs = [w["waybill_no"] for w in g.get("waybills", [])[:1]]
        exc = [{"waybill_no": w["waybill_no"], "reason": "货物未备齐异常消单"} for w in g.get("waybills", [])[1:2]]
        scan = req("POST", "/driver/pickup/batch-scan-finish", {
            "driver_id": "D01", "driver_name": "张师傅",
            "pickup_address": g["address"], "shipper_name": g["shipper_name"],
            "picked_waybills": wbs, "unpicked_exceptions": exc, "finalized_waybills": []
        }, label="batch-scan-finish 扫码消单+异常消单+实时汇总")
        if scan:
            s = scan.get("summary", {})
            print(f"   揽收: {s.get('picked_count')}票 {s.get('picked_weight_tons')}T  提成: ¥{s.get('total_commission_earned')}")

# 需求8: 司机提成 (矩阵+流水)
print("\n【8】司机提成 (4×3矩阵+实时流水)")
earn = req("GET", "/driver/earnings?driver_id=D01", label="driver/earnings 提成收益中心")
if earn:
    print(f"   今日累计: ¥{earn.get('today_earnings')}  完工: {earn.get('completed_waybills')}票")
    for rec in (earn.get("recent_ledger") or [])[:3]:
        print(f"   {rec.get('waybill_no')} [{rec.get('category')}] {rec.get('tonnage')}T → ¥{rec.get('amount')}")

# 需求9: 报表中心
print("\n【9】报表中心 (异常/日报/提成/明细导出)")
req("GET", "/reports/daily-exceptions", label="daily-exceptions 当日提货异常明细")
req("GET", "/reports/daily-completion", label="daily-completion 当日提货完成报表")
req("GET", "/reports/driver-commission", label="driver-commission 司机提成报表")
req("GET", "/reports/period-details?start_date=2026-11-01&end_date=2026-11-17", label="period-details 阶段时间内作业明细")

# 总结
print("\n" + "=" * 65)
print(f"验证完成: {len(PASS)} ✅ 通过   {len(FAIL)} ❌ 失败")
print("=" * 65)
for p in PASS: print(p)
if FAIL:
    print("\n--- 需修复 ---")
    for f in FAIL: print(f)
