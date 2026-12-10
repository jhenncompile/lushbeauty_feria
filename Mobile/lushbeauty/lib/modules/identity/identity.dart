/// Contrato público de `identity`: sesión y roles. El rol lo decide el servidor.
library;

import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../../shared/api/api_client.dart';
import '../../shared/routes.dart';
import '../../shared/store.dart';

export 'pages/login_page.dart';

enum Role { administradora, especialista }

class Session {
  const Session({required this.userId, required this.userName, required this.role, required this.token});
  final String userId;
  final String userName;
  final Role role;
  final String token;
}

String homeRouteFor(Role role) => role == Role.administradora ? Routes.home : Routes.register;

class SessionController extends ChangeNotifier {
  SessionController({required this.api, required this.store});

  static const _key = 'session';
  final ApiClient api;
  final KeyValueStore store;
  Session? _session;
  Session? get session => _session;

  /// Recupera la sesión guardada: permite registrar sin conexión tras cerrar la app.
  Future<void> restore() async {
    final raw = await store.read(_key);
    if (raw == null) return;
    final data = jsonDecode(raw) as Map<String, dynamic>;
    _set(Session(
      userId: data['userId'] as String,
      userName: data['userName'] as String,
      role: Role.values.byName(data['role'] as String),
      token: data['token'] as String,
    ));
  }

  /// Devuelve el motivo si no se pudo ingresar.
  Future<String?> signIn(String email, String password) async {
    try {
      api.token = null;
      final data = await api.post('/api/auth/login', {'email': email, 'password': password});
      final user = data['usuario'] as Map<String, dynamic>;
      final roles = (user['roles'] as List).cast<String>();
      final Role role;
      if (roles.contains('ADMINISTRADORA')) {
        role = Role.administradora;
      } else if (roles.contains('ESPECIALISTA')) {
        role = Role.especialista;
      } else {
        return 'Esta cuenta se usa desde la web.';
      }
      final next = Session(
        userId: user['id'] as String,
        userName: user['nombre'] as String,
        role: role,
        token: data['token'] as String,
      );
      await store.write(
        _key,
        jsonEncode({'userId': next.userId, 'userName': next.userName, 'role': role.name, 'token': next.token}),
      );
      _set(next);
      return null;
    } on ApiError catch (error) {
      return error.status == 401 ? 'Usuario o contraseña incorrectos.' : error.message;
    }
  }

  Future<void> signOut() async {
    await store.delete(_key);
    api.token = null;
    _session = null;
    notifyListeners();
  }

  void _set(Session next) {
    _session = next;
    api.token = next.token;
    notifyListeners();
  }
}
