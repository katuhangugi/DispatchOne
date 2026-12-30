import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'driver_tools.dart';
import 'driver_account.dart';

const apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://127.0.0.1:8001',
);

void main() => runApp(const DispatchOneDriverApp());

class DispatchOneDriverApp extends StatelessWidget {
  const DispatchOneDriverApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'DispatchOne 司机端',
    theme: ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff2563eb)),
      scaffoldBackgroundColor: const Color(0xfff8fafc),
      fontFamily: 'Arial',
    ),
    home: const DriverHomePage(),
  );
}

// -------------------------------------------------------------
// 数据模型: 需求 7.B 按照提货地址呈现作业任务
// -------------------------------------------------------------

class GroupWaybill {
  final String taskId;
  final String waybillNo;
  final String shipperName;
  final String packagingCategory;
  final double weightTons;
  final double volumeCbm;
  final bool isPriority;
  final String status;

  GroupWaybill.fromJson(Map<String, dynamic> json)
    : taskId = json['task_id'] ?? '',
      waybillNo = json['waybill_no'] ?? '',
      shipperName = json['shipper_name'] ?? '',
      packagingCategory = json['packaging_category'] ?? '纸箱',
      weightTons = (json['weight_tons'] ?? 0).toDouble(),
      volumeCbm = (json['volume_cbm'] ?? 0).toDouble(),
      isPriority = json['is_priority_flagged'] ?? false,
      status = json['status'] ?? 'DISPATCHED';
}

class DriverTaskGroup {
  final String address;
  final String shipperName;
  final String driverId;
  final String driverName;
  final int orderCount;
  final double totalWeightTons;
  final double totalVolumeCbm;
  final String confirmStatus;
  final String confirmDeadline;
  final bool isOverdue30m;
  final int minutesLeft;
  final bool isPriority;
  final List<GroupWaybill> waybills;

  DriverTaskGroup.fromJson(Map<String, dynamic> json)
    : address = json['address'] ?? '',
      shipperName = json['shipper_name'] ?? '',
      driverId = json['driver_id'] ?? '',
      driverName = json['driver_name'] ?? '',
      orderCount = json['order_count'] ?? 0,
      totalWeightTons = (json['total_weight_tons'] ?? 0).toDouble(),
      totalVolumeCbm = (json['total_volume_cbm'] ?? 0).toDouble(),
      confirmStatus = json['confirm_status'] ?? 'PENDING_CONFIRM',
      confirmDeadline = json['confirm_deadline'] ?? '',
      isOverdue30m = json['is_overdue_30m'] ?? false,
      minutesLeft = json['minutes_left'] ?? 30,
      isPriority = json['is_priority'] ?? false,
      waybills = (json['waybills'] as List? ?? [])
          .map((w) => GroupWaybill.fromJson(w))
          .toList();
}

class EarningsSummary {
  final double today, monthly, tonnage;
  final int completed;
  final List<Map<String, dynamic>> ledger;
  EarningsSummary.fromJson(Map<String, dynamic> json)
    : today = (json['today_earnings'] ?? 0).toDouble(),
      monthly = (json['monthly_earnings'] ?? 0).toDouble(),
      tonnage = (json['total_tonnage'] ?? 0).toDouble(),
      completed = json['completed_waybills'] ?? 0,
      ledger = List<Map<String, dynamic>>.from(
        json['recent_ledger'] ?? const [],
      );
}

// -------------------------------------------------------------
// API 通信层
// -------------------------------------------------------------

class DriverApi {
  Future<List<DriverTaskGroup>> fetchGroupedTasks(String driverId) async {
    final response = await http.get(
      Uri.parse('$apiBaseUrl/api/v1/driver/grouped-tasks?driver_id=$driverId'),
    );
    if (response.statusCode != 200) {
      throw Exception('提货任务加载失败 (${response.statusCode})');
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    final groups = data['groups'] as List? ?? [];
    return groups.map((g) => DriverTaskGroup.fromJson(g)).toList();
  }

  Future<void> confirmGroup(String driverId, String address) async {
    final response = await http.post(
      Uri.parse('$apiBaseUrl/api/v1/driver/tasks/confirm-group'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'driver_id': driverId, 'address': address}),
    );
    if (response.statusCode != 200) throw Exception('接单确认失败');
  }

  Future<void> rejectGroup(String driverId, String address, String reason) async {
    final response = await http.post(
      Uri.parse('$apiBaseUrl/api/v1/driver/tasks/reject-group'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'driver_id': driverId, 'address': address, 'reject_reason': reason}),
    );
    if (response.statusCode != 200) throw Exception('拒领任务失败');
  }

  Future<Map<String, dynamic>> batchScanFinish({
    required String driverId,
    required String driverName,
    required String address,
    required String shipperName,
    required List<String> pickedWaybills,
    required List<Map<String, String>> unpickedExceptions,
    required List<Map<String, String>> finalizedWaybills,
  }) async {
    final response = await http.post(
      Uri.parse('$apiBaseUrl/api/v1/driver/pickup/batch-scan-finish'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'driver_id': driverId,
        'driver_name': driverName,
        'pickup_address': address,
        'shipper_name': shipperName,
        'picked_waybills': pickedWaybills,
        'unpicked_exceptions': unpickedExceptions,
        'finalized_waybills': finalizedWaybills,
      }),
    );
    if (response.statusCode != 200) throw Exception('扫码提货结算失败');
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  Future<EarningsSummary> fetchEarnings(String driverId) async {
    final response = await http.get(
      Uri.parse('$apiBaseUrl/api/v1/driver/earnings?driver_id=$driverId'),
    );
    if (response.statusCode != 200) {
      throw Exception('收入流水加载失败 (${response.statusCode})');
    }
    return EarningsSummary.fromJson(jsonDecode(utf8.decode(response.bodyBytes)));
  }
}

// -------------------------------------------------------------
// 主视图控制器
// -------------------------------------------------------------

class DriverHomePage extends StatefulWidget {
  const DriverHomePage({super.key});
  @override
  State<DriverHomePage> createState() => _DriverHomePageState();
}

class _DriverHomePageState extends State<DriverHomePage> {
  final api = DriverApi();
  String currentDriverId = 'D01';
  int tab = 0;
  bool loading = true;
  String? error;
  List<DriverTaskGroup> taskGroups = [];
  EarningsSummary? earnings;

  final Map<String, String> driverNames = {
    'D01': '王师傅 (豫A·88F21)',
    'D02': '李师傅 (豫A·55K90)',
    'D03': '王建国 (豫A·33D76)',
    'D04': '赵志敏 (豫A·91E44)',
  };

  @override
  void initState() {
    super.initState();
    refresh();
  }

  Future<void> refresh() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final results = await Future.wait([
        api.fetchGroupedTasks(currentDriverId),
        api.fetchEarnings(currentDriverId),
      ]);
      if (!mounted) return;
      setState(() {
        taskGroups = results[0] as List<DriverTaskGroup>;
        earnings = results[1] as EarningsSummary;
        loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        error = e.toString().replaceFirst('Exception: ', '');
        loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final driverName = driverNames[currentDriverId] ?? '司机';
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 1,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'DispatchOne 司机端 (APP/小程序)',
              style: TextStyle(fontSize: 11, color: Color(0xff64748b), fontWeight: FontWeight.bold),
            ),
            Text(
              driverName,
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: Color(0xff0f172a)),
            ),
          ],
        ),
        actions: [
          PopupMenuButton<String>(
            icon: const Icon(Icons.swap_horiz, color: Color(0xff2563eb)),
            tooltip: '切换司机身份测试',
            onSelected: (val) {
              setState(() => currentDriverId = val);
              refresh();
            },
            itemBuilder: (_) => driverNames.entries
                .map((e) => PopupMenuItem(value: e.key, child: Text(e.value)))
                .toList(),
          ),
          IconButton(onPressed: refresh, icon: const Icon(Icons.refresh, color: Color(0xff2563eb))),
        ],
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : error != null
              ? _ErrorState(message: error!, onRetry: refresh)
              : IndexedStack(
                  index: tab,
                  children: [
                    _GroupedTasksView(
                      groups: taskGroups,
                      driverId: currentDriverId,
                      driverName: driverName,
                      onRefresh: refresh,
                    ),
                    _EarningsMatrixView(data: earnings!, onRefresh: refresh),
                    _ProfileView(driverName: driverName),
                  ],
                ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (value) => setState(() => tab = value),
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.local_shipping_outlined),
            selectedIcon: const Icon(Icons.local_shipping),
            label: '提货任务 (${taskGroups.length})',
          ),
          const NavigationDestination(
            icon: Icon(Icons.account_balance_wallet_outlined),
            selectedIcon: Icon(Icons.account_balance_wallet),
            label: '提成流水',
          ),
          const NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person),
            label: '我的',
          ),
        ],
      ),
    );
  }
}

// -------------------------------------------------------------
// 需求 7.B: 按照地址呈现作业任务卡片 (逸云设备厂 35单 0.5T 4m³ 领取/拒绝)
// -------------------------------------------------------------

class _GroupedTasksView extends StatelessWidget {
  final List<DriverTaskGroup> groups;
  final String driverId;
  final String driverName;
  final VoidCallback onRefresh;

  const _GroupedTasksView({
    required this.groups,
    required this.driverId,
    required this.driverName,
    required this.onRefresh,
  });

  @override
  Widget build(BuildContext context) {
    final totalOrders = groups.fold<int>(0, (sum, g) => sum + g.orderCount);
    final totalTons = groups.fold<double>(0, (sum, g) => sum + g.totalWeightTons);
    final totalCbm = groups.fold<double>(0, (sum, g) => sum + g.totalVolumeCbm);

    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        // 顶部总览卡片
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: const Color(0xff2563eb),
            borderRadius: BorderRadius.circular(16),
            boxShadow: const [BoxShadow(color: Colors.black12, blurRadius: 8, offset: Offset(0, 3))],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('今日提货作业排班', style: TextStyle(color: Colors.white70, fontSize: 12)),
                  Text('● 正在接单', style: TextStyle(color: Color(0xffbbf7d0), fontSize: 12, fontWeight: FontWeight.bold)),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  _SummaryItem(title: '提货地址', value: '${groups.length} 处'),
                  _SummaryItem(title: '总单量', value: '$totalOrders 单'),
                  _SummaryItem(title: '总吨位', value: '${totalTons.toStringAsFixed(2)} T'),
                  _SummaryItem(title: '总体积', value: '${totalCbm.toStringAsFixed(1)} m³'),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),

        if (groups.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(32),
              child: Center(
                child: Text('当前暂无待提货地址任务\n调度中心派工后将自动呈现在此', textAlign: TextAlign.center, style: TextStyle(color: Color(0xff64748b))),
              ),
            ),
          ),

        // 地址作业卡片列表
        ...groups.map((g) => _AddressTaskCard(
              group: g,
              driverId: driverId,
              driverName: driverName,
              onRefresh: onRefresh,
            )),
      ],
    );
  }
}

class _SummaryItem extends StatelessWidget {
  final String title;
  final String value;
  const _SummaryItem({required this.title, required this.value});

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(color: Colors.white70, fontSize: 11)),
      const SizedBox(height: 2),
      Text(value, style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.w800)),
    ],
  );
}

class _AddressTaskCard extends StatelessWidget {
  final DriverTaskGroup group;
  final String driverId;
  final String driverName;
  final VoidCallback onRefresh;

  const _AddressTaskCard({
    required this.group,
    required this.driverId,
    required this.driverName,
    required this.onRefresh,
  });

  @override
  Widget build(BuildContext context) {
    final isConfirmed = group.confirmStatus == 'CONFIRMED';
    final isOverdue = group.isOverdue30m;

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(
          color: isOverdue ? const Color(0xffef4444) : (isConfirmed ? const Color(0xff10b981) : const Color(0xffe2e8f0)),
          width: isOverdue || isConfirmed ? 1.5 : 1.0,
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 头部: 客户工厂标签与 30分钟倒计时状态 (需求 7.C)
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(color: const Color(0xffdbeafe), borderRadius: BorderRadius.circular(6)),
                  child: Text(
                    group.shipperName,
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: Color(0xff1e40af)),
                  ),
                ),
                if (isConfirmed)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(color: const Color(0xffdcfce7), borderRadius: BorderRadius.circular(6)),
                    child: const Text('✓ 已确认接单', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xff166534))),
                  )
                else if (isOverdue)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(color: const Color(0xfffee2e2), borderRadius: BorderRadius.circular(6)),
                    child: const Text('⚠️ 超30分未接单告警', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xffb91c1c))),
                  )
                else
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(color: const Color(0xfffef3c7), borderRadius: BorderRadius.circular(6)),
                    child: Text('⏱ 接单剩余 ${group.minutesLeft} 分钟', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xff92400e))),
                  ),
              ],
            ),
            const SizedBox(height: 8),

            // 地址标题
            Text(
              group.address,
              style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: Color(0xff1e293b)),
            ),
            const SizedBox(height: 12),

            // 核心指标行: 35单  0.5T  4m³
            Row(
              children: [
                _Pill(label: '单量', value: '${group.orderCount} 单', color: const Color(0xff2563eb)),
                const SizedBox(width: 8),
                _Pill(label: '重量', value: '${group.totalWeightTons} 吨', color: const Color(0xff059669)),
                const SizedBox(width: 8),
                _Pill(label: '体积', value: '${group.totalVolumeCbm} m³', color: const Color(0xffd97706)),
              ],
            ),
            const SizedBox(height: 14),

            // 操作行: 领取 / 拒绝 / 进场扫码消单 (需求 7.B, 7.C, 7.D, 7.E)
            if (!isConfirmed)
              Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: FilledButton.icon(
                      icon: const Icon(Icons.check, size: 16),
                      label: const Text('领取任务'),
                      style: FilledButton.styleFrom(backgroundColor: const Color(0xff2563eb)),
                      onPressed: () => _confirmGroup(context),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    flex: 1,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(foregroundColor: const Color(0xffef4444)),
                      child: const Text('拒绝'),
                      onPressed: () => _rejectGroup(context),
                    ),
                  ),
                ],
              )
            else
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  icon: const Icon(Icons.qr_code_scanner, size: 18),
                  label: Text('进场扫码消单 (${group.orderCount} 单)'),
                  style: FilledButton.styleFrom(backgroundColor: const Color(0xff059669)),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => PickupScanningSheet(
                          group: group,
                          driverId: driverId,
                          driverName: driverName,
                          onFinished: onRefresh,
                        ),
                      ),
                    );
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmGroup(BuildContext context) async {
    try {
      await DriverApi().confirmGroup(driverId, group.address);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('已成功确认领取地址 [${group.shipperName}] 的任务！')),
        );
      }
      onRefresh();
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('接单失败: $e'), backgroundColor: Colors.red),
        );
      }
    }
  }

  Future<void> _rejectGroup(BuildContext context) async {
    String selectedReason = '车辆装载空间已满，无法容纳';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setState) => AlertDialog(
          title: const Text('拒领提货任务'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('拒领后该地址的 ${group.orderCount} 票运单将立即返回调度池，并打上特殊标记优先重新派工。', style: const TextStyle(fontSize: 12, color: Color(0xff64748b))),
              const SizedBox(height: 12),
              const Text('选择拒领原因:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              const SizedBox(height: 6),
              DropdownButton<String>(
                isExpanded: true,
                value: selectedReason,
                items: const [
                  DropdownMenuItem(value: '车辆装载空间已满，无法容纳', child: Text('车辆装载空间已满')),
                  DropdownMenuItem(value: '车辆突发机械故障需检修', child: Text('车辆机械故障')),
                  DropdownMenuItem(value: '行驶路线方向严重冲突', child: Text('行驶路线冲突')),
                ],
                onChanged: (val) {
                  if (val != null) setState(() => selectedReason = val);
                },
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('取消')),
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: const Color(0xffef4444)),
              onPressed: () => Navigator.pop(ctx, true),
              child: const Text('确认拒领退回池'),
            ),
          ],
        ),
      ),
    );

    if (confirmed == true) {
      try {
        await DriverApi().rejectGroup(driverId, group.address, selectedReason);
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('已拒领该任务，单据已退回调度池打特殊标记！')),
          );
        }
        onRefresh();
      } catch (e) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('拒领失败: $e'), backgroundColor: Colors.red),
          );
        }
      }
    }
  }
}

class _Pill extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  const _Pill({required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) => Expanded(
    child: Container(
      padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 8),
      decoration: BoxDecoration(color: const Color(0xfff1f5f9), borderRadius: BorderRadius.circular(8)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 10, color: Color(0xff64748b))),
          const SizedBox(height: 1),
          Text(value, style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: color)),
        ],
      ),
    ),
  );
}

// -------------------------------------------------------------
// 需求 7.E & 7.F: 现场扫码消单、未揽收异常备注退回与批量任务终结
// -------------------------------------------------------------

class PickupScanningSheet extends StatefulWidget {
  final DriverTaskGroup group;
  final String driverId;
  final String driverName;
  final VoidCallback onFinished;

  const PickupScanningSheet({
    super.key,
    required this.group,
    required this.driverId,
    required this.driverName,
    required this.onFinished,
  });

  @override
  State<PickupScanningSheet> createState() => _PickupScanningSheetState();
}

class _PickupScanningSheetState extends State<PickupScanningSheet> {
  final Set<String> scannedWaybills = {};
  final textController = TextEditingController();
  String unpickedMode = 'FINALIZE'; // 'FINALIZE' or 'EXCEPTION'
  final remarkController = TextEditingController(text: '客户自行发运装车未完，批量终结');
  bool submitting = false;

  @override
  Widget build(BuildContext context) {
    final waybills = widget.group.waybills;
    final scannedCount = scannedWaybills.length;
    final unpickedCount = waybills.length - scannedCount;

    double scannedWeight = 0;
    double scannedVolume = 0;
    for (final w in waybills) {
      if (scannedWaybills.contains(w.waybillNo)) {
        scannedWeight += w.weightTons;
        scannedVolume += w.volumeCbm;
      }
    }

    return Scaffold(
      appBar: AppBar(
        title: Text('${widget.group.shipperName} · 扫码消单'),
        backgroundColor: Colors.white,
        elevation: 1,
      ),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          // 需求 7.E: 扫码消单显示已揽收汇总情况 (单量, 重量, 体积)
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: const Color(0xfff8fafc),
              border: Border.all(color: const Color(0xffe2e8f0)),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                _LiveStat(label: '已扫码揽收', value: '$scannedCount 单', color: const Color(0xff059669)),
                _LiveStat(label: '已揽重量', value: '${scannedWeight.toStringAsFixed(2)} T', color: const Color(0xff2563eb)),
                _LiveStat(label: '已揽体积', value: '${scannedVolume.toStringAsFixed(1)} m³', color: const Color(0xffd97706)),
                _LiveStat(label: '未扫待处理', value: '$unpickedCount 单', color: const Color(0xffdc2626)),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // 模拟扫码与手动录入栏
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: textController,
                  decoration: const InputDecoration(
                    hintText: '输入或条码枪扫描单号...',
                    border: OutlineInputBorder(),
                    contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  ),
                  onSubmitted: (val) => _scanWaybill(val.trim()),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: () => _scanWaybill(textController.text.trim()),
                child: const Text('消单'),
              ),
              const SizedBox(width: 6),
              OutlinedButton(
                onPressed: () {
                  setState(() {
                    for (final w in waybills) {
                      scannedWaybills.add(w.waybillNo);
                    }
                  });
                },
                child: const Text('全揽'),
              ),
            ],
          ),
          const SizedBox(height: 14),

          const Text('运单明细与现场状态', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
          const SizedBox(height: 6),

          // 运单列表
          ...waybills.map((w) {
            final isScanned = scannedWaybills.contains(w.waybillNo);
            return Card(
              color: isScanned ? const Color(0xffecfdf5) : Colors.white,
              margin: const EdgeInsets.only(bottom: 6),
              child: ListTile(
                dense: true,
                title: Row(
                  children: [
                    Text(w.waybillNo, style: const TextStyle(fontWeight: FontWeight.bold, fontFamily: 'monospace')),
                    const SizedBox(width: 6),
                    Chip(
                      label: Text(w.packagingCategory, style: const TextStyle(fontSize: 10)),
                      visualDensity: VisualDensity.compact,
                      padding: EdgeInsets.zero,
                    ),
                  ],
                ),
                subtitle: Text('${w.weightTons} T · ${w.volumeCbm} m³'),
                trailing: isScanned
                    ? const Text('✓ 已消单', style: TextStyle(color: Color(0xff059669), fontWeight: FontWeight.bold))
                    : TextButton(
                        onPressed: () => _scanWaybill(w.waybillNo),
                        child: const Text('扫码消单'),
                      ),
              ),
            );
          }),

          const SizedBox(height: 16),

          // 未揽收处理决策区 (需求 7.E 异常退回 & 需求 7.F 任务终结)
          if (unpickedCount > 0)
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xfffffbeb),
                border: Border.all(color: const Color(0xfffde68a)),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('⚠️ 现场尚有 $unpickedCount 票未扫码提货订单，请选择处理方式：', style: const TextStyle(color: Color(0xffb45309), fontWeight: FontWeight.bold, fontSize: 12)),
                  const SizedBox(height: 8),
                  RadioListTile<String>(
                    dense: true,
                    title: const Text('任务终结 (客户已自行发运装车，不再返回调度池)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                    value: 'FINALIZE',
                    groupValue: unpickedMode,
                    onChanged: (val) => setState(() => unpickedMode = val!),
                  ),
                  RadioListTile<String>(
                    dense: true,
                    title: const Text('异常消单退回任务池 (未备齐/破损，调度池特殊标注)', style: TextStyle(fontSize: 12)),
                    value: 'EXCEPTION',
                    groupValue: unpickedMode,
                    onChanged: (val) => setState(() => unpickedMode = val!),
                  ),
                  TextField(
                    controller: remarkController,
                    decoration: const InputDecoration(
                      hintText: '输入异常/终结备注原因',
                      border: OutlineInputBorder(),
                      contentPadding: EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                    ),
                    style: const TextStyle(fontSize: 12),
                  ),
                ],
              ),
            ),

          const SizedBox(height: 14),

          // 揽收结束提交按钮
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: const Color(0xff2563eb),
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: submitting ? null : _submitFinish,
            child: submitting
                ? const CircularProgressIndicator(color: Colors.white)
                : const Text('🏁 点击揽收结束并结算入账', style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  void _scanWaybill(String no) {
    if (no.isEmpty) return;
    setState(() => scannedWaybills.add(no));
    textController.clear();
  }

  Future<void> _submitFinish() async {
    setState(() => submitting = true);
    final waybills = widget.group.waybills;
    final unpicked = waybills.where((w) => !scannedWaybills.contains(w.waybillNo)).toList();

    final unpickedList = unpicked.map((w) => {
      'waybill_no': w.waybillNo,
      'reason': remarkController.text.trim(),
    }).toList();

    try {
      final res = await DriverApi().batchScanFinish(
        driverId: widget.driverId,
        driverName: widget.driverName,
        address: widget.group.address,
        shipperName: widget.group.shipperName,
        pickedWaybills: scannedWaybills.toList(),
        unpickedExceptions: unpickedMode == 'EXCEPTION' ? unpickedList : [],
        finalizedWaybills: unpickedMode == 'FINALIZE' ? unpickedList : [],
      );

      if (!mounted) return;
      await showDialog(
        context: context,
        builder: (_) => AlertDialog(
          title: const Text('提货完结与收入到账'),
          content: Text(res['message']?.toString() ?? '揽收完结成功！'),
          actions: [
            FilledButton(
              onPressed: () {
                Navigator.pop(context);
                Navigator.pop(context);
                widget.onFinished();
              },
              child: const Text('确定'),
            ),
          ],
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('结算失败: $e'), backgroundColor: Colors.red));
    } finally {
      if (mounted) setState(() => submitting = false);
    }
  }
}

class _LiveStat extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  const _LiveStat({required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Text(label, style: const TextStyle(fontSize: 10, color: Color(0xff64748b))),
      const SizedBox(height: 2),
      Text(value, style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: color)),
    ],
  );
}

// -------------------------------------------------------------
// 需求 8: 司机半提成标准矩阵与流水视图
// -------------------------------------------------------------

class _EarningsMatrixView extends StatelessWidget {
  final EarningsSummary data;
  final VoidCallback onRefresh;
  const _EarningsMatrixView({required this.data, required this.onRefresh});

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(14),
    children: [
      Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(color: const Color(0xff0f172a), borderRadius: BorderRadius.circular(16)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('今日即时揽收提成', style: TextStyle(color: Color(0xff94a3b8), fontSize: 12)),
            const SizedBox(height: 6),
            Text(
              '¥ ${data.today.toStringAsFixed(2)}',
              style: const TextStyle(color: Color(0xff38bdf8), fontSize: 28, fontWeight: FontWeight.w800),
            ),
            Text(
              '已完成 ${data.completed} 票销账 · 累计承运 ${data.tonnage} 吨',
              style: const TextStyle(color: Color(0xffcbd5e1), fontSize: 12),
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),

      // 需求 8.C 提成标准矩阵
      Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('司机半提成核算标准 (大/中/小客户 × 包装品类)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              const SizedBox(height: 4),
              const Text('大客户: >500KG | 中客户: 100-500KG | 小客户: 0-100KG', style: TextStyle(fontSize: 11, color: Color(0xff64748b))),
              const Divider(height: 16),
              Table(
                border: TableBorder.all(color: const Color(0xffe2e8f0)),
                children: const [
                  TableRow(
                    decoration: BoxDecoration(color: Color(0xfff8fafc)),
                    children: [
                      Padding(padding: EdgeInsets.all(6), child: Text('品类', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),
                      Padding(padding: EdgeInsets.all(6), child: Text('大客户', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),
                      Padding(padding: EdgeInsets.all(6), child: Text('中客户', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),
                      Padding(padding: EdgeInsets.all(6), child: Text('小客户', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11))),
                    ],
                  ),
                  TableRow(children: [
                    Padding(padding: EdgeInsets.all(6), child: Text('木架 (木)', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('22 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('45 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('85 元', style: TextStyle(fontSize: 11, color: Color(0xffb45309)))),
                  ]),
                  TableRow(children: [
                    Padding(padding: EdgeInsets.all(6), child: Text('纸箱 (纸)', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('16 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('32 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('64 元', style: TextStyle(fontSize: 11, color: Color(0xffb45309)))),
                  ]),
                  TableRow(children: [
                    Padding(padding: EdgeInsets.all(6), child: Text('托盘 (托)', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('6 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('14 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('24 元', style: TextStyle(fontSize: 11, color: Color(0xffb45309)))),
                  ]),
                  TableRow(children: [
                    Padding(padding: EdgeInsets.all(6), child: Text('床垫 (床)', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('9 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('18 元', style: TextStyle(fontSize: 11))),
                    Padding(padding: EdgeInsets.all(6), child: Text('36 元', style: TextStyle(fontSize: 11, color: Color(0xffb45309)))),
                  ]),
                ],
              ),
            ],
          ),
        ),
      ),
      const SizedBox(height: 14),

      const Text('最近提成到账流水', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
      const SizedBox(height: 6),

      if (data.ledger.isEmpty)
        const Card(
          child: Padding(padding: EdgeInsets.all(24), child: Center(child: Text('暂无提成结算流水', style: TextStyle(color: Color(0xff64748b))))),
        ),

      ...data.ledger.map((item) => Card(
            margin: const EdgeInsets.only(bottom: 6),
            child: ListTile(
              dense: true,
              title: Text(item['shipper']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${item['waybill_no']} · ${item['category']} · ${item['time']}'),
              trailing: Text(
                '+¥${(item['amount'] ?? 0)}',
                style: const TextStyle(color: Color(0xff059669), fontWeight: FontWeight.bold, fontSize: 14),
              ),
            ),
          )),
    ],
  );
}

// -------------------------------------------------------------
// 我的个人中心
// -------------------------------------------------------------

class _ProfileView extends StatelessWidget {
  final String driverName;
  const _ProfileView({required this.driverName});

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      const SizedBox(height: 18),
      const CircleAvatar(
        radius: 36,
        backgroundColor: Color(0xff2563eb),
        child: Icon(Icons.person, size: 40, color: Colors.white),
      ),
      const SizedBox(height: 12),
      Center(child: Text(driverName, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800))),
      const Center(child: Text('顺心捷达合作承运司机 · 已通过身份实名认证', style: TextStyle(color: Color(0xff64748b), fontSize: 12))),
      const SizedBox(height: 24),
      Card(
        child: Column(
          children: [
            ListTile(
              leading: const Icon(Icons.local_shipping_outlined),
              title: const Text('车辆与证件资料'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const VehicleDocumentsPage())),
            ),
            ListTile(
              leading: const Icon(Icons.account_balance_outlined),
              title: const Text('收款银行账户'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PayoutAccountPage())),
            ),
            ListTile(
              leading: const Icon(Icons.support_agent_outlined),
              title: const Text('帮助与调度支持工单'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SupportPage())),
            ),
            ListTile(
              leading: const Icon(Icons.build_circle_outlined),
              title: const Text('现场诊断工具 (GPS/登录)'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const DriverToolsPage())),
            ),
          ],
        ),
      ),
    ],
  );
}

class _ErrorState extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;
  const _ErrorState({required this.message, required this.onRetry});

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, size: 48, color: Color(0xff94a3b8)),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          FilledButton(onPressed: onRetry, child: const Text('重新连接')),
        ],
      ),
    ),
  );
}
