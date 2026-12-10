import 'package:material_ui/material_ui.dart';

import '../../../shared/api/api_client.dart';
import '../../../shared/api/api_scope.dart';
import '../../../shared/dates.dart';
import '../../../shared/money.dart';
import '../../../shared/routes.dart';
import '../../../shared/state/controller_scope.dart';
import '../../../shared/theme/tokens.dart';
import '../../../shared/ui/lush_button.dart';
import '../../../shared/ui/lush_parts.dart';
import '../../../shared/ui/lush_screen.dart';
import '../../identity/identity.dart';
import '../../sales/pages/registrar_page.dart' show specialistTabs;

class MiLiquidacionPage extends StatefulWidget {
  const MiLiquidacionPage({super.key});

  @override
  State<MiLiquidacionPage> createState() => _MiLiquidacionPageState();
}

class _MiLiquidacionPageState extends State<MiLiquidacionPage> {
  List<Map>? _weeks;
  int _index = 0;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      // El servidor devuelve solo las propias, aprobadas o pagadas, de la más reciente a la más vieja.
      final rows = await ApiScope.of(context).get('/api/v1/nomina/mis-liquidaciones/') as List;
      if (mounted) {
        setState(() {
        _weeks = rows.cast<Map>();
        _error = null;
      });
      }
    } on ApiError catch (failure) {
      if (mounted) setState(() => _error = failure.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final weeks = _weeks;
    final own = weeks == null || weeks.isEmpty ? null : weeks[_index];
    int cents(String key) => centsFromApi(own![key] as String);
    return LushScreen(
      tabs: specialistTabs,
      currentRoute: Routes.myPayroll,
      syncRoute: Routes.sync,
      header: Container(
        height: 56,
        alignment: Alignment.center,
        decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: LushColors.hairline))),
        child: Text('LUSH BEAUTY', style: LushText.button),
      ),
      children: [
        Semantics(header: true, child: Text('Mi liquidación', style: LushText.headline)),
        if (_error != null) ...[
          Text('Error: $_error', style: LushText.captionRouge),
          LushButton(label: 'Reintentar', variant: LushButtonVariant.link, onPressed: _load),
        ],
        if (weeks != null && weeks.isEmpty) Text('Aún no tiene liquidaciones aprobadas.', style: LushText.body),
        if (own != null) ...[
          Eyebrow('${showDay(own['periodo_inicio'] as String)} al ${showDay(own['periodo_fin'] as String)}'),
          LushStat(
            label: 'Neto a pagar',
            value: formatBs(cents('neto')),
            delta: own['estado'] == 'PAGADA' ? 'Pagada' : 'Aprobada',
            tone: LushTone.ok,
          ),
          Column(
            children: [
              LushLine(label: 'Sueldo fijo', value: formatBs(cents('sueldo_fijo'))),
              LushLine(label: 'Comisiones', value: formatBs(cents('total_comision'))),
              LushLine(label: 'Propinas', value: formatBs(cents('total_propina'))),
              LushLine(label: 'Movimientos', value: formatBs(cents('total_movimientos'))),
            ],
          ),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              LushButton(
                label: 'Anterior',
                variant: LushButtonVariant.link,
                block: false,
                onPressed: _index + 1 < weeks!.length ? () => setState(() => _index++) : null,
              ),
              LushButton(
                label: 'Siguiente',
                variant: LushButtonVariant.link,
                block: false,
                onPressed: _index > 0 ? () => setState(() => _index--) : null,
              ),
            ],
          ),
        ],
        LushButton(
          label: 'Salir',
          variant: LushButtonVariant.link,
          block: false,
          onPressed: () async {
            final navigator = Navigator.of(context);
            await ControllerScope.read<SessionController>(context).signOut();
            navigator.pushNamedAndRemoveUntil(Routes.login, (_) => false);
          },
        ),
      ],
    );
  }
}
