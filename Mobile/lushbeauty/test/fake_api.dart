import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:lushbeauty/shared/api/api_client.dart';
import 'package:lushbeauty/shared/dates.dart';

/// Servidor falso con las mismas formas que devuelve el API.
class FakeApi {
  bool offline = false;
  String role = 'ADMINISTRADORA';

  /// Si no es null, `POST /ventas/` responde con este rechazo.
  String? rejectSale;
  final sales = <Map<String, dynamic>>[];
  final closes = <Map<String, dynamic>>[];

  ApiClient client() => ApiClient(baseUrl: 'http://fake', client: MockClient(_handle));

  http.Response _json(Object body, [int status = 200]) =>
      http.Response.bytes(utf8.encode(jsonEncode(body)), status, headers: {'content-type': 'application/json'});

  Future<http.Response> _handle(http.Request request) async {
    if (offline) throw http.ClientException('sin red');
    final path = request.url.path;
    final body = request.body.isEmpty ? null : jsonDecode(request.body) as Map<String, dynamic>;
    final today = apiDay(DateTime.now());

    switch (path) {
      case '/api/auth/login':
        if (body!['password'] != 'clave') return _json({'detail': 'Credenciales inválidas.'}, 401);
        return _json({
          'token': 't',
          'usuario': {'id': 'u1', 'nombre': 'Daniela', 'roles': [role]},
        });
      case '/api/auth/me':
        return _json({});
      case '/api/v1/servicios/':
        return _json([
          {'id': 's1', 'nombre': 'Manicura gel', 'precio_lista': '120.00', 'activo': true},
          {'id': 's2', 'nombre': 'Retirado', 'precio_lista': '10.00', 'activo': false},
        ]);
      case '/api/v1/especialistas/':
        return _json([
          {'id': 'e1', 'nombre': 'Daniela', 'activo': true},
        ]);
      case '/api/v1/clientes/':
        return _json([
          {'id': 'c1', 'nombre': 'Ana Rojas', 'telefono': '60000000'},
          {'id': 'c2', 'nombre': 'Bety Soliz'},
        ]);
      case '/api/v1/ventas/':
        if (rejectSale != null) return _json({'detail': rejectSale, 'codigo': 'PRECIO'}, 409);
        final repeated = sales.any((s) => s['uuid_cliente'] == body!['uuid_cliente']);
        if (!repeated) sales.add(body!);
        return _json({
          'lineas': [
            {'comision': '42.00'}
          ],
        }, repeated ? 200 : 201);
      case '/api/v1/caja/resumen/':
        return _json([
          {
            'dia': today,
            'total': '692.00',
            'por_metodo': {'EFECTIVO': '412.00', 'QR': '200.00', 'TRANSFERENCIA': '80.00'},
          }
        ]);
      case '/api/v1/caja/cierres/':
        if (request.method == 'POST') {
          for (final d in body!['declaraciones'] as List) {
            closes.removeWhere((c) => c['metodo'] == d['metodo']);
            closes.add({
              'id': d['metodo'],
              'metodo': d['metodo'],
              'declarado': d['declarado'],
              'esperado': d['metodo'] == 'EFECTIVO' ? '412.00' : d['declarado'],
              'justificacion': d['justificacion'],
              'aprobado': false,
            });
          }
          return _json(closes, 201);
        }
        return _json(closes);
      case '/api/v1/nomina/mis-liquidaciones/':
        return _json([
          {
            'periodo_inicio': '2026-11-30',
            'periodo_fin': '2026-12-06',
            'estado': 'APROBADA',
            'sueldo_fijo': '0.00',
            'total_comision': '131.00',
            'total_propina': '15.00',
            'total_movimientos': '0.00',
            'neto': '146.00',
          }
        ]);
    }
    final approve = RegExp(r'/cierres/(\w+)/aprobar/$').firstMatch(path);
    if (approve != null) {
      final row = closes.firstWhere((c) => c['id'] == approve.group(1));
      row['aprobado'] = true;
      return _json(row);
    }
    return _json({'detail': 'No existe $path'}, 404);
  }
}
