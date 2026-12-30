import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

const onboardingApiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://127.0.0.1:8001',
);

class DriverRegisterPage extends StatefulWidget {
  const DriverRegisterPage({super.key});
  @override
  State<DriverRegisterPage> createState() => _DriverRegisterPageState();
}

class _DriverRegisterPageState extends State<DriverRegisterPage> {
  final username = TextEditingController();
  final password = TextEditingController();
  final name = TextEditingController();
  final phone = TextEditingController();
  String status = '';

  Future<void> register() async {
    setState(() => status = '正在创建司机账号…');
    try {
      final response = await http.post(
        Uri.parse('$onboardingApiBase/api/v1/auth/driver/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'username': username.text.trim(),
          'password': password.text,
          'real_name': name.text.trim(),
          'phone': phone.text.trim(),
        }),
      );
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      if (response.statusCode != 200) throw Exception(data['detail'] ?? '注册失败');
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('driver_token', data['access_token']);
      if (!mounted) return;
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => ProfileCompletionPage(token: data['access_token']),
        ),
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
          const Text('注册司机账号'),
        ],
      ),
    ),
    body: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        const Text(
          '加入 DispatchOne',
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 6),
        const Text(
          '注册完成后，还需要补充车辆与证件资料。',
          style: TextStyle(color: Color(0xff64748b)),
        ),
        const SizedBox(height: 24),
        TextField(
          controller: username,
          decoration: const InputDecoration(
            labelText: '登录用户名',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: password,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: '登录密码（至少6位）',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: name,
          decoration: const InputDecoration(
            labelText: '真实姓名',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: phone,
          keyboardType: TextInputType.phone,
          decoration: const InputDecoration(
            labelText: '手机号',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 20),
        FilledButton(onPressed: register, child: const Text('注册并完善资料')),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 14),
            child: Text(status, textAlign: TextAlign.center),
          ),
      ],
    ),
  );
}

class ProfileCompletionPage extends StatefulWidget {
  final String token;
  const ProfileCompletionPage({super.key, required this.token});
  @override
  State<ProfileCompletionPage> createState() => _ProfileCompletionPageState();
}

class _ProfileCompletionPageState extends State<ProfileCompletionPage> {
  final plate = TextEditingController();
  final vehicle = TextEditingController(text: '4.2米厢式货车');
  final license = TextEditingController();
  final emergency = TextEditingController();
  final emergencyPhone = TextEditingController();
  final address = TextEditingController();
  String status = '';

  Future<void> save() async {
    setState(() => status = '正在保存资料…');
    final response = await http.put(
      Uri.parse('$onboardingApiBase/api/v1/auth/driver/profile'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ${widget.token}',
      },
      body: jsonEncode({
        'vehicle_plate': plate.text.trim(),
        'vehicle_type': vehicle.text.trim(),
        'license_number': license.text.trim(),
        'emergency_contact': emergency.text.trim(),
        'emergency_phone': emergencyPhone.text.trim(),
        'home_address': address.text.trim(),
      }),
    );
    if (!mounted) return;
    setState(
      () => status = response.statusCode == 200
          ? '资料已完成并同步到管理后台'
          : '保存失败，请检查必填资料',
    );
    if (response.statusCode == 200)
      Future.delayed(const Duration(milliseconds: 700), () {
        if (mounted) Navigator.pop(context);
      });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('完善司机资料')),
    body: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        const Text(
          '完成资料后才能接收正式派工',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 18),
        TextField(
          controller: plate,
          decoration: const InputDecoration(
            labelText: '车牌号 *',
            hintText: '豫A·88F21',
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
            labelText: '驾驶证号 *',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: emergency,
          decoration: const InputDecoration(
            labelText: '紧急联系人',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: emergencyPhone,
          keyboardType: TextInputType.phone,
          decoration: const InputDecoration(
            labelText: '紧急联系人电话',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: address,
          maxLines: 2,
          decoration: const InputDecoration(
            labelText: '常住地址',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 20),
        FilledButton(onPressed: save, child: const Text('保存并进入司机工作台')),
        if (status.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 14),
            child: Text(
              status,
              textAlign: TextAlign.center,
              style: const TextStyle(color: Color(0xff2563eb)),
            ),
          ),
      ],
    ),
  );
}
