# demo

**Responsabilidad:** datos sintéticos de desarrollo. No tiene tablas ni lógica de negocio; compone los contratos públicos de los demás módulos.

**Uso:** `python manage.py seed_demo` (en Docker: `docker compose exec api python manage.py seed_demo`). Solo corre con `DJANGO_DEBUG=true`. Es idempotente.

**Qué crea:** dos salones (para probar el aislamiento), cuentas `admin@lush.test`, `especialista@lush.test`, `lector@lush.test` y `admin@otro.test`, todas con la clave `demo-lush-2026`; servicios, especialistas, clientas, políticas de comisión (35 % sobre lista para el salón y 40 % sobre lo cobrado para la segunda especialista; porcentajes de ejemplo) tres ventas con su comisión y dos decisiones: una abierta con tres escenarios para recorrer en vivo (fichas DEC-01 y DEC-02) y otra ya aprobada y revisada (DEC-03). Todo es ficticio.

**Historial de muestra:** `python manage.py seed_muestra [--dias 98]` crea el salón aparte «Lush Beauty (datos de muestra)» con semanas de ventas, anulaciones, cierres aprobados, nómina (pagada, aprobada y en borrador), tres decisiones y alertas. Cuentas `carla@muestra.test` (administradora), `daniela@muestra.test` y `mariela@muestra.test`, clave `muestra-lush-2026`. Nombres, precios y porcentajes son inventados. Repetirlo no duplica y agrega los días que falten. Mismas protecciones que `seed_demo`.

**Eventos:** no emite ni consume ninguno por sí mismo; los casos de uso que invoca dejan sus eventos en el outbox.

**Protección (F14-T2):** `seed_demo` exige `DJANGO_DEBUG=true` y `LUSH_ENTORNO` en `desarrollo` o `demo`. La demo debe tener su propia base (`POSTGRES_DB`), distinta de la del piloto. Esto depende de que el equipo del piloto tenga `LUSH_ENTORNO=piloto`.
