import 'package:material_ui/material_ui.dart';

import '../../../shared/money.dart';
import '../../../shared/routes.dart';
import '../../../shared/state/controller_scope.dart';
import '../../../shared/theme/tokens.dart';
import '../../../shared/ui/lush_button.dart';
import '../../../shared/ui/lush_choice.dart';
import '../../../shared/ui/lush_field.dart';
import '../../../shared/ui/lush_parts.dart';
import '../../../shared/ui/lush_screen.dart';
import '../../catalog/catalog.dart';
import '../../identity/identity.dart';
import '../../offline/offline.dart';
import '../domain/sale.dart';
import '../sales.dart';

const specialistTabs = [TabSpec('Registrar', Routes.register), TabSpec('Mi liquidación', Routes.myPayroll)];

class RegistrarPage extends StatefulWidget {
  const RegistrarPage({super.key});

  @override
  State<RegistrarPage> createState() => _RegistrarPageState();
}

class _RegistrarPageState extends State<RegistrarPage> {
  @override
  void initState() {
    super.initState();
    final session = ControllerScope.read<SessionController>(context).session!;
    final catalog = ControllerScope.read<CatalogController>(context);
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => catalog.load(userId: session.userId, own: session.role == Role.especialista),
    );
  }

  Widget _grid(List<Widget> items) => LayoutBuilder(
        builder: (context, box) => Wrap(
          spacing: LushSpace.s2,
          runSpacing: LushSpace.s2,
          children: [for (final item in items) SizedBox(width: (box.maxWidth - LushSpace.s2) / 2, child: item)],
        ),
      );

  @override
  Widget build(BuildContext context) {
    final sales = ControllerScope.of<SalesController>(context);
    final session = ControllerScope.of<SessionController>(context).session;
    ControllerScope.of<OfflineController>(context);
    final isSpecialist = session?.role == Role.especialista;
    final r = sales.result;
    final hint = sales.catalog.error ??
        (r == null
            ? 'Cargando el catálogo…'
            : sales.specialist == null
                ? 'Su cuenta no tiene una ficha de especialista activa.'
                : sales.method == null
                    ? 'Elija un método de pago para guardar.'
                    : sales.needsApproval
                        ? 'El descuento supera el límite: necesita la aprobación de la administradora.'
                        : null);

    return LushScreen(
      title: 'Registrar servicio',
      backRoute: isSpecialist ? null : Routes.home,
      tabs: isSpecialist ? specialistTabs : null,
      currentRoute: Routes.register,
      syncRoute: Routes.sync,
      footer: [
        if (r != null)
          LushLine(label: 'Importe', big: true, value: formatBs(r.chargedCents, decimals: r.chargedCents % 100 == 0 ? 0 : 2)),
        LushButton(
          label: 'Guardar servicio',
          onPressed: sales.canSave
              ? () async {
                  final navigator = Navigator.of(context);
                  if (await sales.save()) navigator.pushNamed(Routes.saved);
                }
              : null,
        ),
        if (hint != null) Text(hint, style: LushText.caption, textAlign: TextAlign.center),
      ],
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Eyebrow('Servicio'),
            const SizedBox(height: LushSpace.s3),
            ConstrainedBox(
              constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.28),
              child: SingleChildScrollView(
                child: _grid([
                  for (final item in sales.catalog.services)
                    LushChoice(
                      label: '${item.name}\n${formatBs(item.listPriceCents, decimals: 0)}',
                      centered: true,
                      selected: item.id == sales.service?.id,
                      onTap: () => sales.pickService(item.id),
                    ),
                ]),
              ),
            ),
          ],
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Eyebrow('Especialista'),
            const SizedBox(height: LushSpace.s3),
            _grid([
              for (final item in sales.catalog.specialists)
                LushChoice(
                  label: item.name,
                  centered: true,
                  selected: item.id == sales.specialist?.id,
                  onTap: () => sales.pickSpecialist(item.id),
                ),
            ]),
          ],
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Eyebrow('Método de pago'),
            const SizedBox(height: LushSpace.s3),
            _grid([
              for (final method in paymentMethods.keys)
                LushChoice(label: method, centered: true, selected: sales.method == method, onTap: () => sales.pickMethod(method)),
            ]),
          ],
        ),
        if (sales.catalog.clients.isNotEmpty)
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (sales.client != null) Text('Clienta: ${sales.client!.name}', style: LushText.body),
              Wrap(
                spacing: LushSpace.s4,
                children: [
                  LushButton(
                    label: sales.client == null ? 'Agregar clienta (opcional)' : 'Cambiar clienta',
                    variant: LushButtonVariant.link,
                    block: false,
                    onPressed: () => showModalBottomSheet<void>(
                      context: context,
                      isScrollControlled: true,
                      shape: const RoundedRectangleBorder(),
                      builder: (_) => _ClientSheet(clients: sales.catalog.clients, onPick: sales.pickClient),
                    ),
                  ),
                  if (sales.client != null)
                    LushButton(label: 'Quitar', variant: LushButtonVariant.link, block: false, onPressed: () => sales.pickClient(null)),
                ],
              ),
            ],
          ),
        if (r != null)
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (sales.discount != null)
                Text(
                  'Lista ${formatBs(r.listCents)} · Descuento ${formatBs(r.discountCents)} (${formatPercent(r.discountBps)}) · ${sales.discount!.reason}',
                  style: LushText.caption,
                ),
              LushButton(
                label: sales.discount != null ? 'Cambiar descuento' : 'Aplicar descuento',
                variant: LushButtonVariant.link,
                block: false,
                onPressed: () => Navigator.of(context).pushNamed(Routes.discount),
              ),
            ],
          ),
      ],
    );
  }
}

class _ClientSheet extends StatefulWidget {
  const _ClientSheet({required this.clients, required this.onPick});
  final List<Client> clients;
  final ValueChanged<String> onPick;

  @override
  State<_ClientSheet> createState() => _ClientSheetState();
}

class _ClientSheetState extends State<_ClientSheet> {
  final _query = TextEditingController();

  @override
  void dispose() {
    _query.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final query = _query.text.trim().toLowerCase();
    final matches = widget.clients.where((c) => c.name.toLowerCase().contains(query)).toList();
    return Padding(
      // Deja el buscador por encima del teclado.
      padding: EdgeInsets.fromLTRB(LushSpace.s5, LushSpace.s5, LushSpace.s5, MediaQuery.viewInsetsOf(context).bottom),
      child: SizedBox(
        height: MediaQuery.sizeOf(context).height * 0.5,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            LushField(label: 'Buscar clienta', controller: _query, onChanged: (_) => setState(() {})),
            Expanded(
              child: matches.isEmpty
                  ? Padding(
                      padding: const EdgeInsets.only(top: LushSpace.s4),
                      child: Text('No hay coincidencias. Las clientas nuevas se cargan desde la web.', style: LushText.caption),
                    )
                  : ListView(
                      children: [
                        for (final c in matches)
                          LushLine(
                            label: c.name,
                            onTap: () {
                              widget.onPick(c.id);
                              Navigator.of(context).pop();
                            },
                          ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
