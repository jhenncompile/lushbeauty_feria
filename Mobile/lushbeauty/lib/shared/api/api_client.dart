/// Cliente HTTP del API: token, errores en español y aviso de si el servidor responde.
library;

import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiError implements Exception {
  const ApiError(this.status, this.message, [this.code]);

  /// 0 = no se llegó al servidor.
  final int status;
  final String message;
  final String? code;

  bool get isNetwork => status == 0;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({required this.baseUrl, http.Client? client, this.timeout = const Duration(seconds: 8)})
      : _client = client ?? http.Client();

  final String baseUrl;
  final Duration timeout;
  final http.Client _client;
  String? token;
  void Function(bool reachable)? onReachability;
  void Function()? onUnauthorized;

  Future<dynamic> get(String path) => _send('GET', path, null);
  Future<dynamic> post(String path, [Object? body]) => _send('POST', path, body);

  Future<dynamic> _send(String method, String path, Object? body) async {
    final request = http.Request(method, Uri.parse('$baseUrl$path'))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json';
    final sentToken = token;
    if (sentToken != null) request.headers['Authorization'] = 'Bearer $sentToken';
    if (body != null) request.body = jsonEncode(body);

    final http.Response response;
    try {
      response = await http.Response.fromStream(await _client.send(request)).timeout(timeout);
    } catch (_) {
      onReachability?.call(false);
      throw const ApiError(0, 'No hay conexión con el servidor.');
    }
    onReachability?.call(true);

    dynamic data;
    try {
      data = jsonDecode(utf8.decode(response.bodyBytes));
    } catch (_) {
      data = null;
    }
    if (response.statusCode >= 200 && response.statusCode < 300) return data;
    if (response.statusCode == 401 && sentToken != null) onUnauthorized?.call();
    final map = data is Map ? data : const {};
    throw ApiError(
      response.statusCode,
      map['detail'] as String? ?? 'El servidor no pudo atender la solicitud.',
      map['codigo'] as String?,
    );
  }
}
