import 'package:flutter_test/flutter_test.dart';
import 'package:lushbeauty/modules/sales/domain/sale.dart';

void main() {
  group('calculateSale (CP-01: lista Bs 120, descuento Bs 8)', () {
    test('cobra 112 y conserva la lista', () {
      final r = calculateSale(listCents: 12000, discountCents: 800, maxDiscountBps: 1000);
      expect(r.chargedCents, 11200);
      expect(r.listCents, 12000);
      expect(r.exceedsLimit, isFalse);
      expect(r.discountBps, 667);
    });

    test('el límite exacto de 10 % no requiere aprobación; un centavo más sí', () {
      expect(calculateSale(listCents: 12000, discountCents: 1200, maxDiscountBps: 1000).exceedsLimit, isFalse);
      expect(calculateSale(listCents: 12000, discountCents: 1201, maxDiscountBps: 1000).exceedsLimit, isTrue);
    });

    test('rechaza descuento mayor que la lista o negativo', () {
      expect(() => calculateSale(listCents: 12000, discountCents: 12001, maxDiscountBps: 1000), throwsRangeError);
      expect(() => calculateSale(listCents: 12000, discountCents: -1, maxDiscountBps: 1000), throwsRangeError);
    });
  });

  test('formatPercent: un decimal con coma, sin ,0', () {
    expect(formatPercent(667), '6,7 %');
    expect(formatPercent(1000), '10 %');
    expect(formatPercent(3500), '35 %');
  });
}
