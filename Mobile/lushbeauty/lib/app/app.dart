import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../modules/cashier/cashier.dart';
import '../modules/catalog/catalog.dart';
import '../modules/identity/identity.dart';
import '../modules/offline/offline.dart';
import '../modules/payroll/payroll.dart';
import '../modules/sales/sales.dart';
import '../shared/api/api_client.dart';
import '../shared/api/api_scope.dart';
import '../shared/connection.dart';
import '../shared/routes.dart';
import '../shared/state/controller_scope.dart';
import '../shared/store.dart';
import '../shared/theme/theme.dart';

/// Raíz de la app: compone los controladores de cada módulo y las rutas.
/// El cliente y los almacenes se inyectan para que las pruebas usen un servidor falso.
class LushApp extends StatefulWidget {
  const LushApp({super.key, required this.api, required this.store, required this.secureStore, this.retryEvery});

  final ApiClient api;
  final KeyValueStore store;
  final KeyValueStore secureStore;

  /// Cada cuánto reintentar lo pendiente y comprobar el servidor; `null` en pruebas.
  final Duration? retryEvery;

  @override
  State<LushApp> createState() => _LushAppState();
}

class _LushAppState extends State<LushApp> with WidgetsBindingObserver {
  late final SessionController _session;
  late final OfflineController _offline;
  late final CatalogController _catalog;
  late final SalesController _sales;
  final _navigator = GlobalKey<NavigatorState>();
  Timer? _timer;
  bool _ready = false;

  @override
  void initState() {
    super.initState();
    _session = SessionController(api: widget.api, store: widget.secureStore);
    _offline = OfflineController(api: widget.api, store: widget.store, currentUser: () => _session.session?.userId);
    _catalog = CatalogController(api: widget.api, store: widget.store);
    _sales = SalesController(offline: _offline, catalog: _catalog, session: _session);
    widget.api.onReachability = _offline.setReachable;
    // Sesión vencida: volver a ingresar. La cola se conserva.
    widget.api.onUnauthorized = () async {
      await _session.signOut();
      _navigator.currentState?.pushNamedAndRemoveUntil(Routes.login, (_) => false);
    };
    WidgetsBinding.instance.addObserver(this);
    _start();
  }

  Future<void> _start() async {
    await _session.restore();
    await _offline.load();
    if (!mounted) return;
    setState(() => _ready = true);
    _tick();
    final every = widget.retryEvery;
    if (every != null) _timer = Timer.periodic(every, (_) => _tick());
  }

  Future<void> _tick() async {
    if (_session.session == null) return;
    if (_offline.pending > 0) return _offline.flush();
    try {
      await widget.api.get('/api/auth/me');
    } on ApiError {
      // El estado de conexión ya lo actualizó el cliente.
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && _ready) _tick();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _sales.dispose();
    _catalog.dispose();
    _offline.dispose();
    _session.dispose();
    super.dispose();
  }

  static final _routes = <String, WidgetBuilder>{
    Routes.login: (_) => const LoginPage(),
    Routes.home: (_) => const HoyPage(),
    Routes.register: (_) => const RegistrarPage(),
    Routes.discount: (_) => const DescuentoPage(),
    Routes.saved: (_) => const GuardadoPage(),
    Routes.myPayroll: (_) => const MiLiquidacionPage(),
    Routes.cashClose: (_) => const CierreCajaPage(),
    Routes.sync: (_) => const SincronizacionPage(),
  };

  // Rutas que solo puede abrir la administradora. El servidor además lo comprueba.
  static const _adminOnly = {Routes.home, Routes.cashClose};

  Route<dynamic> _onGenerateRoute(RouteSettings settings) {
    var name = settings.name ?? Routes.login;
    final role = _session.session?.role;
    if (name != Routes.login && role == null) {
      name = Routes.login;
    } else if (role == Role.especialista && _adminOnly.contains(name)) {
      name = homeRouteFor(role!);
    } else if (role == Role.administradora && name == Routes.myPayroll) {
      name = Routes.home;
    }
    return PageRouteBuilder<void>(
      settings: RouteSettings(name: name),
      pageBuilder: (context, _, _) => (_routes[name] ?? _routes[Routes.login]!)(context),
      transitionDuration: Duration.zero,
      reverseTransitionDuration: Duration.zero,
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!_ready) return const SizedBox.shrink();
    final role = _session.session?.role;
    final initial = role == null ? Routes.login : homeRouteFor(role);
    return ApiScope(
      api: widget.api,
      child: ControllerScope<SessionController>(
        controller: _session,
        child: ControllerScope<OfflineController>(
          controller: _offline,
          child: ControllerScope<CatalogController>(
            controller: _catalog,
            child: ControllerScope<SalesController>(
              controller: _sales,
              child: ListenableBuilder(
                listenable: _offline,
                builder: (context, child) => ConnectionScope(info: _offline.info, child: child!),
                child: MaterialApp(
                  navigatorKey: _navigator,
                  title: 'Lush Beauty Smart',
                  debugShowCheckedModeBanner: false,
                  theme: buildLushTheme(),
                  initialRoute: initial,
                  // Una sola ruta inicial: sin esto Flutter apila «/», «/registrar», etc.
                  onGenerateInitialRoutes: (name) => [_onGenerateRoute(RouteSettings(name: name))],
                  onGenerateRoute: _onGenerateRoute,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
