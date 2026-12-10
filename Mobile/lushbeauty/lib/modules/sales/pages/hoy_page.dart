import 'package:material_ui/material_ui.dart';

import '../../../shared/api/api_client.dart';
import '../../../shared/api/api_scope.dart';
import '../../../shared/connection.dart';
import '../../../shared/dates.dart';
import '../../../shared/money.dart';
import '../../../shared/routes.dart';
import '../../../shared/state/controller_scope.dart';
import '../../../shared/theme/tokens.dart';
import '../../../shared/ui/lush_button.dart';
import '../../../shared/ui/lush_parts.dart';
import '../../../shared/ui/lush_screen.dart';
import '../../cashier/cashier.dart';
import '../../identity/identity.dart';

/// Pestañas del administrador en el teléfono (nómina y decisiones se usan desde la web).
const adminTabs = [TabSpec('Hoy', Routes.home), TabSpec('Caja', Routes.cashClose)];

class HoyPage extends StatefulWidget {
  const HoyPage({super.key});

  @override
  State<HoyPage> createState() => _HoyPageState();
}

class _HoyPageState extends State<HoyPage> {
  DaySummary? _summary;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final summary = await fetchDaySummary(ApiScope.of(context), apiDay(DateTime.now()));
      if (mounted) {
        setState(() {
        _summary = summary;
        _error = null;
      });
      }
    } on ApiError catch (failure) {
      if (mounted) setState(() => _error = failure.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final pending = ConnectionScope.of(context).pending;
    final summary = _summary;
    return LushScreen(
      title: 'Lush Beauty',
      tabs: adminTabs,
      currentRoute: Routes.home,
      syncRoute: Routes.sync,
      footer: [
        LushButton(label: 'Registrar servicio', onPressed: () => Navigator.of(context).pushNamed(Routes.register)),
      ],
      children: [
        Container(
          color: LushColors.inverse,
          padding: const EdgeInsets.all(LushSpace.s5),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('${showDay(apiDay(DateTime.now()))} · HOY', style: LushText.eyebrow.copyWith(color: LushColors.hairline)),
              const SizedBox(height: LushSpace.s3),
              Text(
                summary == null ? '—' : formatBs(summary.totalCents, decimals: 0),
                style: jost(56, 300, height: 60, letterSpacing: -2, color: LushColors.inkInverse, tabular: true),
              ),
              Text('Cobrado hoy', style: LushText.body.copyWith(color: LushColors.inkInverse)),
            ],
          ),
        ),
        if (_error != null) ...[
          Text('Error: $_error', style: LushText.captionRouge),
          LushButton(label: 'Reintentar', variant: LushButtonVariant.link, onPressed: _load),
        ],
        if (summary != null)
          Column(
            children: [
              for (final item in summary.byMethod.entries) LushLine(label: item.key, value: formatBs(item.value, decimals: 0)),
            ],
          ),
        Column(
          children: [
            LushLine(
              label: 'Cola de envío',
              onTap: () => Navigator.of(context).pushNamed(Routes.sync),
              trailing: pending > 0 ? LushTag('$pending por enviar', tone: LushTone.rouge) : const LushTag('Al día', tone: LushTone.ok),
            ),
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
        ),
      ],
    );
  }
}
