import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

const accountApiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://127.0.0.1:8001',
);

Future<String?> _token() async =>
    (await SharedPreferences.getInstance()).getString('driver_token');

class VehicleDocumentsPage extends StatefulWidget {
  const VehicleDocumentsPage({super.key});
  @override
  State<VehicleDocumentsPage> createState() => _VehicleDocumentsPageState();
}

class _VehicleDocumentsPageState extends State<VehicleDocumentsPage> {
  final plate = TextEditingController();
  final vehicle = TextEditingController();
  final license = TextEditingController();
  String status = '';
  final docs = <String, String>{};
  final labels = const {
    'LICENSE': '驾驶证',
    'REGISTRATION': '行驶证',
    'INSURANCE': '车辆保险',
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final token = await _token();
    if (token == null) return;
    final response = await http.get(
      Uri.parse('$accountApiBase/api/v1/auth/driver/profile'),
      headers: {'Authorization': 'Bearer $token'},
    );
    if (response.statusCode == 200) {
      final profile =
          (jsonDecode(response.body)['profile'] ?? {}) as Map<String, dynamic>;
      setState(() {
        plate.text = profile['vehicle_plate'] ?? '';
        vehicle.text = profile['vehicle_type'] ?? '';
        license.text = profile['license_number'] ?? '';
      });
    }
    final docsResponse = await http.get(
      Uri.parse('$accountApiBase/api/v1/driver/documents'),
      headers: {'Authorization': 'Bearer $token'},
    );
    if (docsResponse.statusCode == 200)
      for (final item
          in (jsonDecode(docsResponse.body)['documents'] as List? ?? [])) {
        docs[item['document_type']] = item['status'];
      }
    if (mounted) setState(() {});
  }

  Future<void> _save() async {
    final token = await _token();
    if (token == null) {
      setState(() => status = '请先登录司机账号');
      return;
    }
    final response = await http.put(
      Uri.parse('$accountApiBase/api/v1/auth/driver/profile'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $token',
      },
      body: jsonEncode({
        'vehicle_plate': plate.text.trim(),
        'vehicle_type': vehicle.text.trim(),
        'license_number': license.text.trim(),
      }),
    );
    setState(
      () => status = response.statusCode == 200 ? '车辆资料已保存' : '保存失败，请检查登录状态',
    );
  }

  Future<void> _upload(String type) async {
    final token = await _token();
    if (token == null) {
      setState(() => status = '请先登录司机账号');
      return;
    }
    final photo = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      imageQuality: 82,
    );
    if (photo == null) return;
    final request = http.MultipartRequest(
      'POST',
      Uri.parse(
        '$accountApiBase/api/v1/driver/documents/upload?document_type=$type',
      ),
    );
    request.headers['Authorization'] = 'Bearer $token';
    request.files.add(
      await http.MultipartFile.fromPath(
        'file',
        photo.path,
        filename: photo.name,
      ),
    );
    final response = await request.send();
    setState(
      () => status = response.statusCode == 200
          ? '${labels[type]}已上传，等待审核'
          : '上传失败，请重试',
    );
    if (response.statusCode == 200) {
      docs[type] = 'PENDING';
      setState(() {});
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('车辆与证件')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text(
          '车辆资料',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 14),
        TextField(
          controller: plate,
          decoration: const InputDecoration(
            labelText: '车牌号',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: vehicle,
          decoration: const InputDecoration(
            labelText: '车辆类型',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: license,
          decoration: const InputDecoration(
            labelText: '驾驶证号',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        FilledButton(onPressed: _save, child: const Text('保存车辆资料')),
        const SizedBox(height: 22),
        const Text(
          '证件资料',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        ...labels.entries.map(
          (entry) => Card(
            child: ListTile(
              leading: Icon(
                entry.key == 'LICENSE'
                    ? Icons.badge_outlined
                    : Icons.description_outlined,
              ),
              title: Text(entry.value),
              subtitle: Text(docs[entry.key] == 'PENDING' ? '已上传，等待审核' : '未上传'),
              trailing: OutlinedButton(
                onPressed: () => _upload(entry.key),
                child: const Text('上传'),
              ),
            ),
          ),
        ),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 12),
            child: Text(status, textAlign: TextAlign.center),
          ),
      ],
    ),
  );
}

class PayoutAccountPage extends StatefulWidget {
  const PayoutAccountPage({super.key});
  @override
  State<PayoutAccountPage> createState() => _PayoutAccountPageState();
}

class _PayoutAccountPageState extends State<PayoutAccountPage> {
  final name = TextEditingController();
  final number = TextEditingController();
  final bank = TextEditingController();
  String status = '';
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final t = await _token();
    if (t == null) return;
    final r = await http.get(
      Uri.parse('$accountApiBase/api/v1/driver/payout-account'),
      headers: {'Authorization': 'Bearer $t'},
    );
    if (r.statusCode == 200 && jsonDecode(r.body)['account'] != null) {
      final a = jsonDecode(r.body)['account'];
      setState(() {
        name.text = a['account_name'] ?? '';
        number.text = a['account_number'] ?? '';
        bank.text = a['bank_name'] ?? '';
      });
    }
  }

  Future<void> _save() async {
    final t = await _token();
    if (t == null) {
      setState(() => status = '请先登录司机账号');
      return;
    }
    final r = await http.put(
      Uri.parse('$accountApiBase/api/v1/driver/payout-account'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $t',
      },
      body: jsonEncode({
        'account_name': name.text,
        'account_number': number.text,
        'bank_name': bank.text,
      }),
    );
    setState(() => status = r.statusCode == 200 ? '收款账户已保存' : '保存失败');
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('收款账户')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('用于接收运费和佣金结算', style: TextStyle(color: Color(0xff64748b))),
        const SizedBox(height: 18),
        TextField(
          controller: name,
          decoration: const InputDecoration(
            labelText: '账户姓名',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: number,
          keyboardType: TextInputType.number,
          decoration: const InputDecoration(
            labelText: '银行卡号 / 手机号',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: bank,
          decoration: const InputDecoration(
            labelText: '银行或收款平台',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 20),
        FilledButton(onPressed: _save, child: const Text('保存收款账户')),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 12),
            child: Text(status, textAlign: TextAlign.center),
          ),
      ],
    ),
  );
}

class SupportPage extends StatefulWidget {
  const SupportPage({super.key});
  @override
  State<SupportPage> createState() => _SupportPageState();
}

class _SupportPageState extends State<SupportPage> {
  final subject = TextEditingController();
  final message = TextEditingController();
  String status = '';
  List tickets = [];
  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final t = await _token();
    if (t == null) return;
    final r = await http.get(
      Uri.parse('$accountApiBase/api/v1/driver/support/tickets'),
      headers: {'Authorization': 'Bearer $t'},
    );
    if (r.statusCode == 200)
      setState(() => tickets = jsonDecode(r.body)['tickets'] ?? []);
  }

  Future<void> _send() async {
    final t = await _token();
    if (t == null) {
      setState(() => status = '请先登录司机账号');
      return;
    }
    final r = await http.post(
      Uri.parse('$accountApiBase/api/v1/driver/support/tickets'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $t',
      },
      body: jsonEncode({'subject': subject.text, 'message': message.text}),
    );
    setState(
      () => status = r.statusCode == 200 ? '问题已提交，客服会尽快联系你' : '提交失败，请重试',
    );
    if (r.statusCode == 200) {
      subject.clear();
      message.clear();
      _load();
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('帮助与客服')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: const ListTile(
            leading: Icon(Icons.phone_in_talk_outlined),
            title: Text('司机服务热线'),
            subtitle: Text('工作日 08:00 - 20:00 · 400-800-1024'),
          ),
        ),
        const SizedBox(height: 16),
        const Text(
          '提交问题',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: subject,
          decoration: const InputDecoration(
            labelText: '问题主题',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: message,
          maxLines: 4,
          decoration: const InputDecoration(
            labelText: '请描述你遇到的问题',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        FilledButton(onPressed: _send, child: const Text('提交客服工单')),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(status, textAlign: TextAlign.center),
          ),
        const SizedBox(height: 22),
        if (tickets.isNotEmpty)
          const Text(
            '历史工单',
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
          ),
        ...tickets.map(
          (t) => ListTile(
            title: Text(t['subject'] ?? ''),
            subtitle: Text(t['message'] ?? ''),
            trailing: Text(t['status'] ?? 'OPEN'),
          ),
        ),
      ],
    ),
  );
}
