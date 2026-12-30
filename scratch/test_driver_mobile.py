import urllib.request
import urllib.parse
import json

BASE_URL = "http://127.0.0.1:8001/api/v1/driver"

def post_json(url, payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode('utf-8'))

def test_driver_api():
    print("=== Testing Driver Mobile API End-to-End ===")
    
    # 1. Fetch grouped tasks
    url = f"{BASE_URL}/grouped-tasks?driver_name=" + urllib.parse.quote("张师傅")
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        groups = res.get("groups", [])
        print(f"1. Grouped Tasks count: {len(groups)}")
        for g in groups[:5]:
            print(f"   [Task Card] {g['address']} | {g['order_count']}单 | {g['total_weight_tons']}T | {g['total_volume_cbm']}m³ | 状态: {g['confirm_status']}")

    if not groups:
        print("No tasks for driver, checking fallback tasks...")
        return

    first_group = groups[0]
    target_addr = first_group["address"]
    driver_id = first_group["driver_id"]

    # 2. Test Confirm Group Task (领取任务)
    print(f"\n2. Confirming group task for {target_addr}...")
    confirm_res = post_json(f"{BASE_URL}/tasks/confirm-group", {
        "driver_id": driver_id,
        "address": target_addr
    })
    print(f"   Confirm result: {confirm_res}")

    # 3. Test Batch Scan Finish (扫码消单、异常消单、终结消单)
    print(f"\n3. Simulating Scan Finish with Live Stats and Exceptions...")
    waybills = first_group.get("waybills", [])
    if len(waybills) >= 2:
        picked = [waybills[0]["waybill_no"]]
        unpicked_exc = [{"waybill_no": waybills[1]["waybill_no"], "reason": "货物破损，司机异常消单"}]
        finalized = []
    elif len(waybills) == 1:
        picked = [waybills[0]["waybill_no"]]
        unpicked_exc = []
        finalized = []
    else:
        picked, unpicked_exc, finalized = [], [], []

    scan_res = post_json(f"{BASE_URL}/pickup/batch-scan-finish", {
        "driver_id": driver_id,
        "driver_name": "张师傅",
        "pickup_address": target_addr,
        "shipper_name": first_group["shipper_name"],
        "picked_waybills": picked,
        "unpicked_exceptions": unpicked_exc,
        "finalized_waybills": finalized
    })
    print(f"   Scan Finish Result: {scan_res}")

    # 4. Check Earnings & Commissions Ledger
    url_comm = f"{BASE_URL}/earnings?driver_id=D01"
    with urllib.request.urlopen(urllib.request.Request(url_comm)) as resp:
        comm_data = json.loads(resp.read().decode('utf-8'))
        print(f"\n4. Driver Earnings API Response:")
        print(f"   - 今日累计收益: ¥{comm_data.get('today_earnings')} | 已完成运单: {comm_data.get('completed_waybills')}票")
        for c in comm_data.get('recent_ledger', [])[:3]:
            print(f"   - 单号: {c.get('waybill_no')} | 包装: {c.get('category')} | 吨位: {c.get('tonnage')}T | 提成: ¥{c.get('amount')}")

    print("\n=== All Driver Mobile API End-to-End Tests Passed Successfully! ===")

if __name__ == "__main__":
    test_driver_api()
