/// Contrato público de `sales`: registro de un servicio.
library;

import 'dart:math';

import 'package:material_ui/material_ui.dart';

import '../../shared/money.dart';
import '../catalog/catalog.dart';
import '../identity/identity.dart';
import '../offline/offline.dart';
import 'domain/sale.dart';

export 'pages/descuento_page.dart';
export 'pages/guardado_page.dart';
export 'pages/hoy_page.dart';
export 'pages/registrar_page.dart';

const paymentMethods = {'Efectivo': 'EFECTIVO', 'QR': 'QR', 'Transferencia': 'TRANSFERENCIA', 'Tarjeta': 'TARJETA'};
const discountReasons = ['Clienta frecuente', 'Promoción', 'Corrección', 'Otro'];

/// Umbral del servidor (decisión 8): por encima, solo la administradora puede aprobar.
const discountLimitBps = 1000;

class Discount {
  const Discount(this.cents, this.reason, this.detail);
  final int cents;
  final String reason;
  final String detail;
}

class SavedSale {
  const SavedSale({
    required this.id,
    required this.serviceName,
    required this.specialistName,
    required this.method,
    required this.listCents,
    required this.discountCents,
    required this.discountReason,
    required this.chargedCents,
  });
  final String id;
  final String serviceName;
  final String specialistName;
  final String method;
  final int listCents;
  final int discountCents;
  final String? discountReason;
  final int chargedCents;
}

String _newUuid() {
  final random = Random.secure();
  final bytes = List.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  final hex = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
}

class SalesController extends ChangeNotifier {
  SalesController({required this.offline, required this.catalog, required this.session}) {
    catalog.addListener(notifyListeners);
  }

  final OfflineController offline;
  final CatalogController catalog;
  final SessionController session;

  String? _serviceId;
  String? _specialistId;
  String? _clientId;
  String? method;
  Discount? discount;
  SavedSale? saved;
  bool saving = false;

  CatalogService? get service =>
      catalog.services.where((s) => s.id == _serviceId).firstOrNull ?? catalog.services.firstOrNull;
  Specialist? get specialist =>
      catalog.specialists.where((s) => s.id == _specialistId).firstOrNull ?? catalog.specialists.firstOrNull;

  Client? get client => catalog.clients.where((c) => c.id == _clientId).firstOrNull;

  SaleResult? get result => service == null
      ? null
      : calculateSale(
          listCents: service!.listPriceCents,
          discountCents: min(discount?.cents ?? 0, service!.listPriceCents),
          maxDiscountBps: discountLimitBps,
        );

  bool get needsApproval => (result?.exceedsLimit ?? false) && session.session?.role != Role.administradora;
  bool get canSave => !saving && method != null && service != null && specialist != null && !needsApproval;

  void pickService(String id) {
    _serviceId = id;
    discount = null;
    notifyListeners();
  }

  void pickSpecialist(String id) {
    _specialistId = id;
    notifyListeners();
  }

  void pickClient(String? id) {
    _clientId = id;
    notifyListeners();
  }

  void pickMethod(String value) {
    method = value;
    notifyListeners();
  }

  void setDiscount(Discount? value) {
    discount = value;
    notifyListeners();
  }

  /// Guarda en el teléfono y luego intenta enviar.
  Future<bool> save() async {
    if (!canSave) return false;
    saving = true;
    notifyListeners();
    final r = result!;
    final chosen = service!;
    final who = specialist!;
    final id = _newUuid();
    final now = DateTime.now();
    final reason = discount == null
        ? null
        : [discount!.reason, discount!.detail].where((t) => t.isNotEmpty).join(' · ');
    await offline.enqueue(QueueItem(
      id: id,
      userId: session.session!.userId,
      label: '${chosen.name} · ${who.name}',
      createdAt: now,
      amountCents: r.chargedCents,
      body: {
        'uuid_cliente': id,
        // El API solo anota los rechazos de envíos diferidos con este origen.
        'origen': 'PWA_OFFLINE',
        'cliente_id': ?client?.id,
        'fecha_servicio': now.toUtc().toIso8601String(),
        'lineas': [
          {
            'servicio_id': chosen.id,
            'especialista_id': who.id,
            'cantidad': 1,
            'precio_lista_esperado': centsToApi(r.listCents),
            'descuento': centsToApi(r.discountCents),
            'motivo_descuento': ?reason,
          }
        ],
        'pagos': [
          {'metodo': paymentMethods[method]!, 'monto': centsToApi(r.chargedCents)}
        ],
      },
    ));
    saved = SavedSale(
      id: id,
      serviceName: chosen.name,
      specialistName: who.name,
      method: method!,
      listCents: r.listCents,
      discountCents: r.discountCents,
      discountReason: discount?.reason,
      chargedCents: r.chargedCents,
    );
    method = null;
    discount = null;
    _serviceId = null;
    _clientId = null;
    saving = false;
    notifyListeners();
    offline.flush();
    return true;
  }

  @override
  void dispose() {
    catalog.removeListener(notifyListeners);
    super.dispose();
  }
}
