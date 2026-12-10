/// Contrato público de `catalog`: servicios y especialistas del servidor, con copia local.
library;

import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../../shared/api/api_client.dart';
import '../../shared/money.dart';
import '../../shared/store.dart';

class CatalogService {
  const CatalogService(this.id, this.name, this.listPriceCents);
  final String id;
  final String name;
  final int listPriceCents;
}

class Specialist {
  const Specialist(this.id, this.name);
  final String id;
  final String name;
}

class CatalogController extends ChangeNotifier {
  CatalogController({required this.api, required this.store});

  final ApiClient api;
  final KeyValueStore store;
  List<CatalogService> services = const [];
  List<Specialist> specialists = const [];
  String? error;
  String? _owner;

  /// Primero la copia del teléfono; después, lo que diga el servidor.
  Future<void> load({required String userId, required bool own}) async {
    final key = 'catalog:$userId';
    if (_owner != userId) {
      _owner = userId;
      services = const [];
      specialists = const [];
      final cached = await store.read(key);
      if (cached != null) _apply(jsonDecode(cached) as Map<String, dynamic>);
    }
    try {
      final data = {
        'servicios': await api.get('/api/v1/servicios/'),
        'especialistas': await api.get('/api/v1/especialistas/${own ? '?propia=true' : ''}'),
      };
      await store.write(key, jsonEncode(data));
      _apply(data);
    } on ApiError catch (failure) {
      error = services.isEmpty ? failure.message : null;
      notifyListeners();
    }
  }

  void _apply(Map<String, dynamic> data) {
    services = [
      for (final s in data['servicios'] as List)
        if (s['activo'] == true)
          CatalogService(s['id'] as String, s['nombre'] as String, centsFromApi(s['precio_lista'] as String)),
    ];
    specialists = [
      for (final e in data['especialistas'] as List)
        if (e['activo'] == true) Specialist(e['id'] as String, e['nombre'] as String),
    ];
    error = null;
    notifyListeners();
  }
}
