/// Reglas puras de una venta: sin Flutter, centavos enteros.
/// La comisión no se calcula aquí: la regla vigente vive en el servidor.
library;

class SaleResult {
  const SaleResult({
    required this.listCents,
    required this.discountCents,
    required this.chargedCents,
    required this.discountBps,
    required this.exceedsLimit,
  });
  final int listCents;
  final int discountCents;
  final int chargedCents;
  final int discountBps;
  final bool exceedsLimit;
}

int _roundDiv(int numerator, int denominator) => (numerator * 2 + denominator) ~/ (denominator * 2);

SaleResult calculateSale({required int listCents, required int discountCents, required int maxDiscountBps}) {
  if (discountCents < 0 || discountCents > listCents) {
    throw RangeError('El descuento debe estar entre 0 y el precio de lista');
  }
  return SaleResult(
    listCents: listCents,
    discountCents: discountCents,
    chargedCents: listCents - discountCents,
    discountBps: listCents == 0 ? 0 : _roundDiv(discountCents * 10000, listCents),
    exceedsLimit: discountCents * 10000 > maxDiscountBps * listCents,
  );
}

/// 667 → «6,7 %»; 1000 → «10 %».
String formatPercent(int bps) {
  final tenths = _roundDiv(bps, 10);
  final whole = tenths ~/ 10;
  final decimal = tenths % 10;
  return '$whole${decimal != 0 ? ',$decimal' : ''} %';
}
