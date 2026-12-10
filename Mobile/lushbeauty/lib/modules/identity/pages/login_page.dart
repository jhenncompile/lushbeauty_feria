import 'package:material_ui/material_ui.dart';

import '../../../shared/state/controller_scope.dart';
import '../../../shared/theme/tokens.dart';
import '../../../shared/ui/lush_button.dart';
import '../../../shared/ui/lush_field.dart';
import '../identity.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _user = TextEditingController();
  final _password = TextEditingController();
  String? _userError;
  String? _passwordError;
  String? _formError;
  bool _busy = false;

  @override
  void dispose() {
    _user.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _enter() async {
    setState(() {
      _userError = _user.text.trim().isEmpty ? 'Ingrese su usuario.' : null;
      _passwordError = _password.text.isEmpty ? 'Ingrese su contraseña.' : null;
      _formError = null;
    });
    if (_userError != null || _passwordError != null) return;
    setState(() => _busy = true);
    final session = ControllerScope.read<SessionController>(context);
    final error = await session.signIn(_user.text.trim(), _password.text);
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _busy = false;
        _formError = error;
      });
      return;
    }
    Navigator.of(context).pushReplacementNamed(homeRouteFor(session.session!.role));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 480),
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Container(
                    color: LushColors.inverse,
                    padding: const EdgeInsets.symmetric(vertical: LushSpace.s7, horizontal: LushSpace.s5),
                    child: Column(
                      children: [
                        Text('LUSH BEAUTY', style: jost(28, 400, letterSpacing: 4.5, color: LushColors.inkInverse)),
                        const SizedBox(height: LushSpace.s3),
                        Text('SALÓN DE BELLEZA', style: LushText.eyebrow.copyWith(color: LushColors.inkInverse)),
                      ],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.all(LushSpace.s5),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Semantics(header: true, child: Text('Ingresar', style: LushText.headline)),
                        const SizedBox(height: LushSpace.s5),
                        LushField(label: 'Usuario', controller: _user, hint: 'Su correo.', error: _userError, keyboardType: TextInputType.emailAddress),
                        const SizedBox(height: LushSpace.s5),
                        LushField(label: 'Contraseña', controller: _password, obscureText: true, error: _passwordError),
                        const SizedBox(height: LushSpace.s5),
                        if (_formError != null) ...[
                          Text('Error: $_formError', style: LushText.captionRouge),
                          const SizedBox(height: LushSpace.s3),
                        ],
                        LushButton(label: _busy ? 'Ingresando…' : 'Ingresar', onPressed: _busy ? null : _enter),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
