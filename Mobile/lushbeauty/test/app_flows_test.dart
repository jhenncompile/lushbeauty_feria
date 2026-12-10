import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:lushbeauty/app/app.dart';
import 'package:lushbeauty/shared/store.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_api.dart';

/// Los botones y etiquetas se muestran en mayúsculas.
Finder up(String text) => find.text(text.toUpperCase());

class Phone {
  final server = FakeApi();
  final store = MemoryStore();
  final secure = MemoryStore();

  /// Abre la app como si el teléfono la arrancara: solo queda lo guardado.
  Future<void> open(WidgetTester tester, {String? as}) async {
    tester.view.physicalSize = const Size(390 * 3, 900 * 3);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    if (as != null) {
      server.role = as == 'administradora' ? 'ADMINISTRADORA' : 'ESPECIALISTA';
      secure.values['session'] = jsonEncode({'userId': 'u1', 'userName': 'Daniela', 'role': as, 'token': 't'});
    }
    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pumpWidget(LushApp(key: UniqueKey(), api: server.client(), store: store, secureStore: secure));
    await tester.pumpAndSettle();
  }
}

Future<void> tap(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

Future<void> type(WidgetTester tester, int field, String text) async {
  final finder = find.byType(EditableText).at(field);
  await tester.ensureVisible(finder);
  await tester.enterText(finder, text);
  await tester.pumpAndSettle();
}

Future<void> registerSale(WidgetTester tester) async {
  await tap(tester, find.text('Efectivo'));
  await tap(tester, up('Guardar servicio'));
}

void main() {
  testWidgets('ingreso: muestra el error y el rol lo decide el servidor', (tester) async {
    final phone = Phone()..server.role = 'ESPECIALISTA';
    await phone.open(tester);
    await type(tester, 0, 'daniela@muestra.test');
    await type(tester, 1, 'mala');
    await tap(tester, up('Ingresar'));
    expect(find.text('Error: Usuario o contraseña incorrectos.'), findsOneWidget);
    await type(tester, 1, 'clave');
    await tap(tester, up('Ingresar'));
    expect(up('Registrar servicio'), findsOneWidget);
    expect(up('Mi liquidación'), findsOneWidget);
    expect(up('Caja'), findsNothing);
  });

  testWidgets('registrar con descuento envía una venta y muestra la comisión del servidor', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'administradora');
    await tap(tester, up('Registrar servicio'));
    expect(find.textContaining('Retirado'), findsNothing);
    await tap(tester, up('Aplicar descuento'));
    await type(tester, 0, '8');
    await tap(tester, find.text('Clienta frecuente'));
    await tap(tester, up('Aplicar descuento'));
    await registerSale(tester);

    final sale = phone.server.sales.single;
    expect(sale['origen'], 'PWA_OFFLINE');
    expect(sale['lineas'][0]['descuento'], '8.00');
    expect(sale['pagos'][0], {'metodo': 'EFECTIVO', 'monto': '112.00'});
    expect(find.text('Enviado y confirmado por el servidor'), findsOneWidget);
    expect(find.text('Bs 42,00'), findsOneWidget);
  });

  testWidgets('la clienta es opcional: se busca, se envía y no se arrastra a la siguiente venta', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'especialista');
    expect(phone.store.values.values.join(), isNot(contains('60000000')));
    await tap(tester, up('Agregar clienta (opcional)'));
    await type(tester, 0, 'bet');
    expect(find.text('Ana Rojas'), findsNothing);
    await tap(tester, find.text('Bety Soliz'));
    expect(find.text('Clienta: Bety Soliz'), findsOneWidget);
    await registerSale(tester);
    await tap(tester, up('Registrar otro servicio'));
    await registerSale(tester);
    expect(phone.server.sales.map((s) => s['cliente_id']), ['c2', null]);
  });

  testWidgets('una especialista no puede guardar un descuento sobre el límite', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'especialista');
    await tap(tester, find.text('Efectivo'));
    await tap(tester, up('Aplicar descuento'));
    await type(tester, 0, '15');
    await tap(tester, find.text('Otro'));
    await tap(tester, up('Aplicar descuento'));
    expect(find.textContaining('necesita la aprobación de la administradora'), findsOneWidget);
    await tap(tester, up('Guardar servicio'));
    expect(phone.server.sales, isEmpty);
  });

  testWidgets('sin red sobrevive al cierre de la app y llega una sola vez', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'especialista');
    phone.server.offline = true;
    await registerSale(tester);
    expect(find.textContaining('Guardado en este teléfono'), findsOneWidget);
    expect(find.text('Se calcula al enviar'), findsOneWidget);

    await phone.open(tester);
    expect(find.text('Sin conexión · 1 pendientes'), findsOneWidget);
    expect(find.textContaining('Manicura gel'), findsOneWidget);

    phone.server.offline = false;
    await phone.open(tester);
    expect(phone.server.sales, hasLength(1));
    await phone.open(tester);
    expect(phone.server.sales, hasLength(1));
  });

  testWidgets('un rechazo del servidor queda en revisión con su motivo', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'especialista');
    phone.server.rejectSale = 'El precio cambió.';
    await registerSale(tester);
    expect(find.text('Requiere revisión: El precio cambió.'), findsOneWidget);
    phone.server.rejectSale = null;
    await tap(tester, find.text('En línea · todo sincronizado'));
    await tap(tester, up('Reenviar Bs 120,00'));
    expect(phone.server.sales, hasLength(1));
    expect(up('Confirmada'), findsOneWidget);
  });

  testWidgets('Hoy muestra lo cobrado según el servidor', (tester) async {
    await Phone().open(tester, as: 'administradora');
    expect(find.text('Bs 692'), findsOneWidget);
    expect(find.text('Bs 412'), findsOneWidget);
    expect(up('Al día'), findsOneWidget);
  });

  testWidgets('mi liquidación muestra la propia y la caja no está al alcance', (tester) async {
    await Phone().open(tester, as: 'especialista');
    await tap(tester, up('Mi liquidación'));
    expect(find.text('Bs 146,00'), findsOneWidget);
    expect(up('Caja'), findsNothing);
  });

  testWidgets('caja: exige justificar la diferencia, guarda y aprueba por método', (tester) async {
    final phone = Phone();
    await phone.open(tester, as: 'administradora');
    await tap(tester, up('Caja'));
    await type(tester, 0, '402');
    await type(tester, 2, '200'); // el campo 1 es la justificación del efectivo
    await type(tester, 3, '80');
    await tap(tester, up('Guardar conteo'));
    expect(phone.server.closes, isEmpty);
    expect(find.text('Error: Explique la diferencia.'), findsOneWidget);
    await type(tester, 1, 'Vuelto mal dado');
    await tap(tester, up('Guardar conteo'));
    expect(phone.server.closes.map((c) => c['metodo']), ['EFECTIVO', 'QR', 'TRANSFERENCIA']);
    await tap(tester, up('Aprobar Efectivo'));
    await tap(tester, up('Confirmar'));
    expect(up('Aprobado'), findsOneWidget);
  });
}
