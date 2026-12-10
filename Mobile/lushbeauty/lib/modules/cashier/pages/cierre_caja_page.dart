import 'package:material_ui/material_ui.dart';

import '../../../shared/api/api_client.dart';
import '../../../shared/api/api_scope.dart';
import '../../../shared/connection.dart';
import '../../../shared/dates.dart';
import '../../../shared/money.dart';
import '../../../shared/routes.dart';
import '../../../shared/theme/tokens.dart';
import '../../../shared/ui/lush_button.dart';
import '../../../shared/ui/lush_field.dart';
import '../../../shared/ui/lush_parts.dart';
import '../../../shared/ui/lush_screen.dart';
import '../../sales/pages/hoy_page.dart' show adminTabs;
import '../cashier.dart';

/// Se declara lo contado por método; cada método se aprueba aparte y queda de solo lectura.
class CierreCajaPage extends StatefulWidget {
  const CierreCajaPage({super.key});

  @override
  State<CierreCajaPage> createState() => _CierreCajaPageState();
}

class _CierreCajaPageState extends State<CierreCajaPage> {
  final _day = apiDay(DateTime.now());
  final _counted = {for (final m in cashMethods.keys) m: TextEditingController()};
  final _reason = {for (final m in cashMethods.keys) m: TextEditingController()};
  Map<String, int>? _expected;
  Map<String, Map> _saved = {};
  bool _busy = false;
  bool _attempted = false;
  String? _message;

  @override
  void initState() {
    super.initState();
    _run(_load);
  }

  @override
  void dispose() {
    for (final c in [..._counted.values, ..._reason.values]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await action();
    } on ApiError catch (failure) {
      _message = failure.message;
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _load() async {
    final api = ApiScope.of(context);
    final summary = await fetchDaySummary(api, _day);
    final rows = await api.get('/api/v1/caja/cierres/?desde=$_day&hasta=$_day') as List;
    _saved = {for (final r in rows) r['metodo'] as String: r as Map};
    _expected = {for (final m in cashMethods.entries) m.key: summary.byMethod[m.value]!};
    for (final entry in _saved.entries) {
      _counted[entry.key]!.text = (entry.value['declarado'] as String).replaceAll('.', ',');
      _reason[entry.key]!.text = entry.value['justificacion'] as String? ?? '';
    }
  }

  bool _approved(String method) => _saved[method]?['aprobado'] == true;

  /// Los métodos sin cobros y sin escribir nada no se declaran.
  bool _optional(String method) => _expected![method] == 0 && !_saved.containsKey(method) && _counted[method]!.text.isEmpty;

  List<String> get _toRegister => [for (final m in cashMethods.keys) if (!_approved(m) && !_optional(m)) m];

  int? _diff(String method) {
    final counted = parseAmountToCents(_counted[method]!.text);
    return counted == null ? null : counted - _expected![method]!;
  }

  bool _invalid(String method) {
    final diff = _diff(method);
    return diff == null || (requiresJustification(diff) && _reason[method]!.text.trim().isEmpty);
  }

  void _save() {
    setState(() => _attempted = true);
    final methods = _toRegister;
    if (methods.isEmpty || methods.any(_invalid)) return;
    _run(() async {
      await ApiScope.of(context).post('/api/v1/caja/cierres/', {
        'fecha': _day,
        'declaraciones': [
          for (final m in methods)
            {
              'metodo': m,
              'declarado': centsToApi(parseAmountToCents(_counted[m]!.text)!),
              if (_diff(m) != 0) 'justificacion': _reason[m]!.text.trim(),
            }
        ],
      });
      await _load();
      _message = 'Conteo registrado. Apruebe cada método.';
    });
  }

  Future<void> _approve(String method) async {
    final row = _saved[method]!;
    final ok = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('¿Aprobar ${cashMethods[method]}?', style: LushText.headline),
        content: Text(
          'Declarado ${formatBs(centsFromApi(row['declarado'] as String))}. Queda de solo lectura.',
          style: LushText.body,
        ),
        actions: [
          LushButton(label: 'Cancelar', variant: LushButtonVariant.link, onPressed: () => Navigator.of(context).pop(false)),
          LushButton(label: 'Confirmar', block: false, onPressed: () => Navigator.of(context).pop(true)),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    await _run(() async {
      await ApiScope.of(context).post('/api/v1/caja/cierres/${row['id']}/aprobar/');
      await _load();
    });
  }

  @override
  Widget build(BuildContext context) {
    final online = ConnectionScope.of(context).online;
    final expected = _expected;
    final blocked = _busy || !online;
    return LushScreen(
      title: 'Caja',
      backRoute: Routes.home,
      tabs: adminTabs,
      currentRoute: Routes.cashClose,
      syncRoute: Routes.sync,
      footer: [
        LushButton(label: 'Guardar conteo', onPressed: blocked || expected == null || _toRegister.isEmpty ? null : _save),
        if (!online) Text('El cierre de caja requiere conexión.', style: LushText.caption, textAlign: TextAlign.center),
        if (_message != null) Text(_message!, style: LushText.caption, textAlign: TextAlign.center),
      ],
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Eyebrow(showDay(_day)),
            const SizedBox(height: LushSpace.s2),
            Semantics(header: true, child: Text('Cierre de caja', style: LushText.headline)),
          ],
        ),
        if (expected == null)
          LushButton(label: 'Reintentar', variant: LushButtonVariant.link, onPressed: _busy ? null : () => _run(_load))
        else
          for (final method in cashMethods.keys) _methodPanel(method, expected[method]!, blocked),
      ],
    );
  }

  Widget _methodPanel(String method, int expected, bool blocked) {
    final name = cashMethods[method]!;
    final approved = _approved(method);
    final shownExpected = approved ? centsFromApi(_saved[method]!['esperado'] as String) : expected;
    final counted = parseAmountToCents(_counted[method]!.text);
    final diff = counted == null ? null : counted - shownExpected;
    return LushPanel(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          LushLine(label: name, value: 'Esperado ${formatBs(shownExpected)}'),
          LushField(
            label: 'Contado en $name (Bs)',
            controller: _counted[method]!,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            readOnly: approved || blocked,
            error: _attempted && !approved && !_optional(method) && counted == null ? 'Escriba un importe, incluido cero.' : null,
            onChanged: (_) => setState(() {}),
          ),
          if (diff != null)
            Text(
              switch (cashStatus(diff)) {
                CashStatus.conciliado => 'Conciliado',
                CashStatus.falta => 'Falta ${formatBs(-diff)}',
                CashStatus.sobra => 'Sobra ${formatBs(diff)}',
              },
              style: diff == 0 ? LushText.caption : LushText.captionRouge,
            ),
          if (diff != null && requiresJustification(diff))
            LushField(
              label: 'Justificación de $name',
              controller: _reason[method]!,
              readOnly: approved || blocked,
              error: _attempted && _reason[method]!.text.trim().isEmpty ? 'Explique la diferencia.' : null,
              onChanged: (_) => setState(() {}),
            ),
          if (approved)
            const LushTag('Aprobado', tone: LushTone.ok)
          else if (_saved.containsKey(method))
            LushButton(
              label: 'Aprobar $name',
              variant: LushButtonVariant.secondary,
              onPressed: blocked ? null : () => _approve(method),
            ),
        ],
      ),
    );
  }
}
