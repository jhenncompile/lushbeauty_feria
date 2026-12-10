# identity (Flutter)

**Responsabilidad:** ingreso, sesión y rol.
**Contrato público (`identity.dart`):** `LoginPage`, `Session`, `Role`, `SessionController`, `homeRouteFor()`.
**Reglas:** el rol lo da el servidor; la sesión se guarda cifrada y al vencer (401) se vuelve a ingresar.
