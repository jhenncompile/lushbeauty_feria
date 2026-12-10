import 'package:material_ui/material_ui.dart';

import 'api_client.dart';

class ApiScope extends InheritedWidget {
  const ApiScope({super.key, required this.api, required super.child});
  final ApiClient api;

  static ApiClient of(BuildContext context) => context.getInheritedWidgetOfExactType<ApiScope>()!.api;

  @override
  bool updateShouldNotify(ApiScope oldWidget) => api != oldWidget.api;
}
