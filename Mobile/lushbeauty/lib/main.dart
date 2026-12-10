import 'package:material_ui/material_ui.dart';

import 'app/app.dart';
import 'shared/api/api_client.dart';
import 'shared/store.dart';

/// Por USB: `adb reverse tcp:8010 tcp:8010` hace que 127.0.0.1 del teléfono sea la laptop.
const _apiUrl = String.fromEnvironment('LUSH_API', defaultValue: 'http://127.0.0.1:8010');

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(LushApp(
    api: ApiClient(baseUrl: _apiUrl),
    store: PrefsStore(),
    secureStore: SecureStore(),
    retryEvery: const Duration(seconds: 10),
  ));
}
