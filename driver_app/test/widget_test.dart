import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:dispatchone_driver/main.dart';

void main() {
  testWidgets('driver workspace renders', (tester) async {
    await tester.pumpWidget(const DispatchOneDriverApp());
    expect(find.text('DispatchOne 司机端 (APP/小程序)'), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
  });
}
