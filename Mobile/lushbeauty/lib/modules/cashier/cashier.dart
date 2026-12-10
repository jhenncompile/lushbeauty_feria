/// Contrato público de `cashier`: cobrado del día y cierre por método.
library;

import '../../shared/api/api_client.dart';
import '../../shared/money.dart';

export 'domain/reconcile.dart';
export 'pages/cierre_caja_page.dart';

/// Código del API → nombre en pantalla.
const cashMethods = {'EFECTIVO': 'Efectivo', 'QR': 'QR', 'TRANSFERENCIA': 'Transferencia', 'TARJETA': 'Tarjeta'};

class DaySummary {
  const DaySummary(this.totalCents, this.byMethod);
  final int totalCents;
  final Map<String, int> byMethod;
}

/// Lo cobrado ese día según el servidor (solo ventas confirmadas).
Future<DaySummary> fetchDaySummary(ApiClient api, String day) async {
  final rows = await api.get('/api/v1/caja/resumen/?desde=$day&hasta=$day') as List;
  final row = rows.where((r) => r['dia'] == day).firstOrNull as Map?;
  final byCode = (row?['por_metodo'] as Map?) ?? const {};
  return DaySummary(
    row == null ? 0 : centsFromApi(row['total'] as String),
    {for (final m in cashMethods.entries) m.value: centsFromApi(byCode[m.key] as String? ?? '0.00')},
  );
}
