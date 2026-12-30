import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:http/http.dart' as http;
import 'onboarding.dart';

const driverApiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://127.0.0.1:8001',
);

class DriverToolsPage extends StatefulWidget {
  const DriverToolsPage({super.key});
  @override
  State<DriverToolsPage> createState() => _DriverToolsPageState();
}

class _DriverToolsPageState extends State<DriverToolsPage> {
  String? token;
  String? scannedWaybill;
  XFile? proofPhoto;
  Position? position;
  String status = '';
  final username = TextEditingController();
  final password = TextEditingController();

  @override
  void initState() {
    super.initState();
    _loadToken();
  }

  Future<void> _loadToken() async {
    final prefs = await SharedPreferences.getInstance();
    setState(() => token = prefs.getString('driver_token'));
  }

  Future<void> _login() async {
    setState(() => status = '正在登录…');
    try {
      final response = await http.post(
        Uri.parse('$driverApiBase/api/v1/auth/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'username': username.text.trim(),
          'password': password.text,
        }),
      );
      if (response.statusCode != 200) throw Exception('账号或密码错误');
      final data = jsonDecode(response.body);
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('driver_token', data['access_token']);
      setState(() {
        token = data['access_token'];
        status = '登录成功';
      });
    } catch (e) {
      setState(() => status = e.toString().replaceFirst('Exception: ', ''));
    }
  }

  Future<void> _captureProof() async {
    final photo = await ImagePicker().pickImage(
      source: ImageSource.camera,
      imageQuality: 80,
    );
    if (photo != null)
      setState(() {
        proofPhoto = photo;
        status = '签收照片已准备，可以提交';
      });
  }

  Future<void> _reportLocation() async {
    setState(() => status = '正在获取定位…');
    final enabled = await Geolocator.isLocationServiceEnabled();
    if (!enabled) {
      setState(() => status = '请先打开手机定位服务');
      return;
    }
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied)
      permission = await Geolocator.requestPermission();
    if (permission == LocationPermission.denied ||
        permission == LocationPermission.deniedForever) {
      setState(() => status = '定位权限未开启');
      return;
    }
    final current = await Geolocator.getCurrentPosition();
    final response = await http.post(
      Uri.parse('$driverApiBase/api/v1/driver/location'),
      headers: {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      },
      body: jsonEncode({
        'driver_id': 'D01',
        'driver_name': '王师傅',
        'lng': current.longitude,
        'lat': current.latitude,
        'speed_kmh': current.speed * 3.6,
      }),
    );
    setState(() {
      position = current;
      status = response.statusCode == 200 ? '位置已同步到调度中台' : '位置同步失败';
    });
  }

  Future<String?> _uploadProof() async {
    if (proofPhoto == null) return null;
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$driverApiBase/api/v1/driver/proof/upload'),
    );
    if (token != null) request.headers['Authorization'] = 'Bearer $token';
    request.fields['driver_id'] = 'D01';
    request.files.add(
      await http.MultipartFile.fromPath(
        'file',
        proofPhoto!.path,
        filename: proofPhoto!.name,
      ),
    );
    final response = await request.send();
    final body = await response.stream.bytesToString();
    if (response.statusCode != 200) throw Exception('签收照片上传失败');
    final data = jsonDecode(body) as Map<String, dynamic>;
    final path = data['url'] as String;
    return path.startsWith('http') ? path : '$driverApiBase$path';
  }

  Future<void> _submitSignOff() async {
    if (scannedWaybill == null) {
      setState(() => status = '请先扫描运单条码');
      return;
    }
    try {
      setState(() => status = '正在上传签收凭证…');
      final proofUrl = await _uploadProof();
      final response = await http.post(
        Uri.parse('$driverApiBase/api/v1/driver/delivery/sign-off'),
        headers: {
          'Content-Type': 'application/json',
          if (token != null) 'Authorization': 'Bearer $token',
        },
        body: jsonEncode({
          'driver_id': 'D01',
          'driver_name': '王师傅',
          'waybill_no': scannedWaybill,
          'store_name': '客户收货点',
          'sign_type': '正常签收',
          'photo_urls': proofUrl == null ? [] : [proofUrl],
        }),
      );
      setState(
        () => status = response.statusCode == 200 ? '签收已提交，凭证已永久保存' : '签收提交失败',
      );
    } catch (e) {
      setState(() => status = e.toString().replaceFirst('Exception: ', ''));
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Row(
        children: [
          Image.asset('assets/dispatchone_logo.png', width: 30, height: 30),
          const SizedBox(width: 8),
          const Text('司机工具'),
        ],
      ),
    ),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (token == null)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    '司机登录',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: username,
                    decoration: const InputDecoration(labelText: '工号 / 用户名'),
                  ),
                  TextField(
                    controller: password,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: '密码'),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton(
                      onPressed: _login,
                      child: const Text('登录到 DispatchOne'),
                    ),
                  ),
                  Align(
                    alignment: Alignment.center,
                    child: TextButton(
                      onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => const DriverRegisterPage(),
                        ),
                      ),
                      child: const Text('还没有账号？注册司机账号'),
                    ),
                  ),
                ],
              ),
            ),
          ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.qr_code_scanner),
            title: const Text('扫描运单条码'),
            subtitle: Text(scannedWaybill ?? '扫描后用于提货或签收核验'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () async {
              final code = await Navigator.push<String>(
                context,
                MaterialPageRoute(builder: (_) => const BarcodeScannerPage()),
              );
              if (code != null)
                setState(() {
                  scannedWaybill = code;
                  status = '已扫描 $code';
                });
            },
          ),
        ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.camera_alt_outlined),
            title: const Text('拍摄签收凭证'),
            subtitle: Text(proofPhoto?.name ?? '现场拍照留痕'),
            trailing: const Icon(Icons.chevron_right),
            onTap: _captureProof,
          ),
        ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.location_on_outlined),
            title: const Text('同步实时位置'),
            subtitle: Text(
              position == null
                  ? '向调度中台报告 GPS 位置'
                  : '${position!.latitude.toStringAsFixed(5)}, ${position!.longitude.toStringAsFixed(5)}',
            ),
            trailing: const Icon(Icons.chevron_right),
            onTap: _reportLocation,
          ),
        ),
        const SizedBox(height: 8),
        SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            onPressed: _submitSignOff,
            icon: const Icon(Icons.done),
            label: const Text('提交正常签收'),
          ),
        ),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 16),
            child: Text(
              status,
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: Color(0xff2563eb),
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
      ],
    ),
  );
}

class BarcodeScannerPage extends StatelessWidget {
  const BarcodeScannerPage({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('扫描运单')),
    body: MobileScanner(
      onDetect: (capture) {
        final code = capture.barcodes.firstOrNull?.rawValue;
        if (code != null) Navigator.pop(context, code);
      },
    ),
  );
}

class DriverWorkflowPage extends StatefulWidget {
  const DriverWorkflowPage({super.key});
  @override
  State<DriverWorkflowPage> createState() => _DriverWorkflowPageState();
}

class _DriverWorkflowPageState extends State<DriverWorkflowPage> {
  String? tripId;
  String status = '正在加载已派车次…';
  final stops = <Map<String, dynamic>>[];

  @override
  void initState() {
    super.initState();
    loadTrip();
  }

  Future<void> loadTrip() async {
    try {
      final response = await http.get(
        Uri.parse('$driverApiBase/api/v1/driver/trips?driver_id=D01'),
      );
      if (response.statusCode != 200) throw Exception('车次加载失败');
      final trips = (jsonDecode(response.body)['trips'] as List? ?? []);
      if (trips.isEmpty) {
        if (mounted) setState(() => status = '当前没有已派发车次');
        return;
      }
      final trip = Map<String, dynamic>.from(trips.first);
      final loaded = (trip['stops'] as List? ?? []).map<Map<String, dynamic>>((
        raw,
      ) {
        final source = Map<String, dynamic>.from(raw);
        final waybills = (source['waybills'] as List? ?? []);
        return {
          'id': source['id'],
          'customer': source['customer_name'],
          'address': source['address'],
          'time': source['appointment_time'] ?? '',
          'type': source['stop_type'],
          'items': waybills.map((w) => w['waybill_no']).toList(),
          'scanned': <String>{
            for (final w in waybills)
              if (w['status'] == 'SCANNED') w['waybill_no'],
          },
          'done': source['status'] == 'COMPLETED',
        };
      }).toList();
      if (mounted)
        setState(() {
          tripId = trip['id'];
          stops
            ..clear()
            ..addAll(loaded);
          status = '';
        });
    } catch (error) {
      if (mounted)
        setState(
          () => status = error.toString().replaceFirst('Exception: ', ''),
        );
    }
  }

  Future<String?> get token async =>
      (await SharedPreferences.getInstance()).getString('driver_token');

  Future<void> scanFor(Map<String, dynamic> stop) async {
    final code = await Navigator.push<String>(
      context,
      MaterialPageRoute(builder: (_) => const BarcodeScannerPage()),
    );
    if (code == null || tripId == null) return;
    if (!(stop['items'] as List).contains(code)) {
      setState(() => status = '条码 $code 不属于当前地址');
      return;
    }
    final response = await http.post(
      Uri.parse(
        '$driverApiBase/api/v1/driver/trips/$tripId/waybills/$code/scan',
      ),
      headers: {'Authorization': 'Bearer ${await token}'},
    );
    if (response.statusCode == 200)
      setState(() {
        (stop['scanned'] as Set<String>).add(code);
        status = '已扫描 $code';
      });
  }

  Future<void> completeStop(Map<String, dynamic> stop) async {
    final response = await http.post(
      Uri.parse(
        '$driverApiBase/api/v1/driver/trips/$tripId/stops/${stop['id']}/complete',
      ),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ${await token}',
      },
      body: jsonEncode({'status': 'COMPLETED'}),
    );
    if (response.statusCode == 200)
      setState(() {
        stop['done'] = true;
        status = '地址已完成';
      });
    else
      setState(() => status = '地址完成提交失败');
  }

  Future<void> completeDelivery(Map<String, dynamic> stop) async {
    final photo = await ImagePicker().pickImage(
      source: ImageSource.camera,
      imageQuality: 80,
    );
    if (photo == null) return;
    final authToken = await token;
    final upload = http.MultipartRequest(
      'POST',
      Uri.parse('$driverApiBase/api/v1/driver/proof/upload'),
    );
    if (authToken != null)
      upload.headers['Authorization'] = 'Bearer $authToken';
    upload.fields['driver_id'] = 'D01';
    upload.files.add(
      await http.MultipartFile.fromPath(
        'file',
        photo.path,
        filename: photo.name,
      ),
    );
    final sent = await upload.send();
    final body = await sent.stream.bytesToString();
    if (sent.statusCode != 200) {
      setState(() => status = '签收照片上传失败');
      return;
    }
    final proof = jsonDecode(body)['url'];
    final signoff = await http.post(
      Uri.parse('$driverApiBase/api/v1/driver/delivery/sign-off'),
      headers: {
        'Content-Type': 'application/json',
        if (authToken != null) 'Authorization': 'Bearer $authToken',
      },
      body: jsonEncode({
        'driver_id': 'D01',
        'driver_name': '王师傅',
        'waybill_no': (stop['items'] as List).first,
        'store_name': stop['customer'],
        'sign_type': '正常签收',
        'photo_urls': [proof],
      }),
    );
    if (signoff.statusCode == 200) {
      await completeStop(stop);
      setState(() => status = '签收已完成，照片凭证已保存');
    } else {
      setState(() => status = '签收提交失败');
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('今日车次 · 多地址执行')),
    body: RefreshIndicator(
      onRefresh: loadTrip,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (status.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                status,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Color(0xff2563eb)),
              ),
            ),
          if (tripId != null)
            Card(
              child: ListTile(
                leading: const Icon(Icons.route),
                title: Text(tripId!),
                subtitle: Text('${stops.length} 个地址 · 数据来自已派车次'),
              ),
            ),
          ...stops.map((stop) {
            final items = (stop['items'] as List).cast<String>();
            final scanned = stop['scanned'] as Set<String>;
            return Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          '${stops.indexOf(stop) + 1}. ${stop['customer']}',
                          style: const TextStyle(fontWeight: FontWeight.w800),
                        ),
                        Text(
                          stop['done']
                              ? '已完成'
                              : stop['type'] == 'DELIVERY'
                              ? '派货'
                              : '取货',
                        ),
                      ],
                    ),
                    Text(
                      '${stop['address']} · ${stop['time']}',
                      style: const TextStyle(color: Color(0xff64748b)),
                    ),
                    const SizedBox(height: 8),
                    Text('扫码进度 ${scanned.length}/${items.length}'),
                    ...items.map(
                      (item) => ListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        title: Text(item),
                        trailing: Text(scanned.contains(item) ? '已扫' : '待扫'),
                      ),
                    ),
                    if (!stop['done'])
                      Row(
                        children: [
                          OutlinedButton.icon(
                            onPressed: () => scanFor(stop),
                            icon: const Icon(Icons.qr_code_scanner),
                            label: const Text('扫码'),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(
                            onPressed: () => stop['type'] == 'DELIVERY'
                                ? completeDelivery(stop)
                                : completeStop(stop),
                            child: Text(
                              stop['type'] == 'DELIVERY' ? '拍照签收' : '完成取货',
                            ),
                          ),
                        ],
                      ),
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    ),
  );
}
