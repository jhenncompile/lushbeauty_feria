/// Contrato público de `offline`: cola de ventas guardada en el teléfono.
/// Cada registro conserva su UUID: reenviarlo no duplica la venta (RN-01).
library;

import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../../shared/api/api_client.dart';
import '../../shared/connection.dart';
import '../../shared/store.dart';

export 'pages/sincronizacion_page.dart';

enum QueueStatus { pendiente, confirmada, revision }

class QueueItem {
  const QueueItem({
    required this.id,
    required this.userId,
    required this.label,
    required this.createdAt,
    required this.amountCents,
    required this.body,
    this.status = QueueStatus.pendiente,
    this.error,
    this.response,
  });

  final String id;
  final String userId;
  final String label;
  final DateTime createdAt;
  final int amountCents;
  final Map<String, dynamic> body;
  final QueueStatus status;
  final String? error;

  /// Venta que devolvió el servidor (trae la comisión guardada).
  final Map<String, dynamic>? response;

  QueueItem copy({required QueueStatus status, String? error, Map<String, dynamic>? response}) => QueueItem(
        id: id,
        userId: userId,
        label: label,
        createdAt: createdAt,
        amountCents: amountCents,
        body: body,
        status: status,
        error: error,
        response: response,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'userId': userId,
        'label': label,
        'createdAt': createdAt.toIso8601String(),
        'amountCents': amountCents,
        'body': body,
        'status': status.name,
        'error': error,
        'response': response,
      };

  static QueueItem fromJson(Map<String, dynamic> j) => QueueItem(
        id: j['id'] as String,
        userId: j['userId'] as String,
        label: j['label'] as String,
        createdAt: DateTime.parse(j['createdAt'] as String),
        amountCents: j['amountCents'] as int,
        body: (j['body'] as Map).cast<String, dynamic>(),
        status: QueueStatus.values.byName(j['status'] as String),
        error: j['error'] as String?,
        response: (j['response'] as Map?)?.cast<String, dynamic>(),
      );
}

class OfflineController extends ChangeNotifier {
  OfflineController({required this.api, required this.store, required this.currentUser});

  static const _key = 'queue';
  final ApiClient api;
  final KeyValueStore store;
  final String? Function() currentUser;

  List<QueueItem> _items = [];
  bool _online = true;
  Future<void>? _flushing;

  bool get online => _online;

  /// Solo lo de quien tiene la sesión abierta.
  List<QueueItem> get queue => List.unmodifiable(_items.where((i) => i.userId == currentUser()));
  int get pending => queue.where((i) => i.status == QueueStatus.pendiente).length;
  ConnectionInfo get info => ConnectionInfo(online: _online, pending: pending);
  QueueItem? find(String id) => _items.where((i) => i.id == id).firstOrNull;

  Future<void> load() async {
    final raw = await store.read(_key);
    if (raw != null) {
      _items = [for (final j in jsonDecode(raw) as List) QueueItem.fromJson((j as Map).cast<String, dynamic>())];
    }
    notifyListeners();
  }

  void setReachable(bool value) {
    if (_online == value) return;
    _online = value;
    notifyListeners();
  }

  /// Guarda en el teléfono antes de intentar enviar.
  Future<void> enqueue(QueueItem item) async {
    if (find(item.id) != null) return;
    _items = [item, ..._items];
    await _save();
  }

  Future<void> resend(String id) async {
    final item = find(id);
    if (item == null || item.status != QueueStatus.revision) return;
    _replace(item.copy(status: QueueStatus.pendiente));
    await _save();
    await flush();
  }

  /// Envía lo pendiente, de a uno. Una sola pasada a la vez.
  Future<void> flush() => _flushing ??= _flush().whenComplete(() => _flushing = null);

  Future<void> _flush() async {
    final tried = <String>{};
    while (true) {
      final user = currentUser();
      final item = _items.reversed
          .where((i) => i.userId == user && i.status == QueueStatus.pendiente && !tried.contains(i.id))
          .firstOrNull;
      if (user == null || item == null) return;
      tried.add(item.id);
      try {
        final sale = await api.post('/api/v1/ventas/', item.body);
        _replace(item.copy(status: QueueStatus.confirmada, response: (sale as Map).cast<String, dynamic>()));
      } on ApiError catch (failure) {
        // Sin red, sesión vencida o servidor caído: se reintenta más tarde sin tocar el registro.
        if (failure.isNetwork || failure.status == 401 || failure.status >= 500) return;
        _replace(item.copy(status: QueueStatus.revision, error: failure.message));
      }
      await _save();
    }
  }

  void _replace(QueueItem next) => _items = [for (final i in _items) i.id == next.id ? next : i];

  Future<void> _save() async {
    // Lo confirmado hace más de un día ya está en el servidor: no hace falta conservarlo.
    final limit = DateTime.now().subtract(const Duration(days: 1));
    _items = _items.where((i) => i.status != QueueStatus.confirmada || i.createdAt.isAfter(limit)).toList();
    await store.write(_key, jsonEncode([for (final i in _items) i.toJson()]));
    notifyListeners();
  }
}
