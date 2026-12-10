import 'package:flutter_test/flutter_test.dart';
import 'package:lushbeauty/modules/cashier/domain/reconcile.dart';
import 'package:lushbeauty/shared/dates.dart';
import 'package:lushbeauty/shared/money.dart';

void main() {
  test('estado de la diferencia y justificación obligatoria', () {
    expect(cashStatus(0), CashStatus.conciliado);
    expect(cashStatus(-1000), CashStatus.falta);
    expect(cashStatus(500), CashStatus.sobra);
    expect(requiresJustification(0), isFalse);
    expect(requiresJustification(-1), isTrue);
  });

  test('importes del API de ida y vuelta', () {
    expect(centsFromApi('112.00'), 11200);
    expect(centsFromApi('-10.50'), -1050);
    expect(centsToApi(805), '8.05');
  });

  test('el día es el de Bolivia, no el de UTC', () {
    expect(apiDay(DateTime.utc(2026, 12, 10, 2)), '2026-12-09');
    expect(showDay('2026-12-09'), '09/12/2026');
  });
}
