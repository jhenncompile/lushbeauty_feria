/// Conciliación de caja en centavos, método por método.
library;

enum CashStatus { conciliado, falta, sobra }

CashStatus cashStatus(int diffCents) =>
    diffCents == 0 ? CashStatus.conciliado : (diffCents < 0 ? CashStatus.falta : CashStatus.sobra);

bool requiresJustification(int diffCents) => diffCents != 0;
