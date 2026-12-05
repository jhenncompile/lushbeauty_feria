# decisions

**Responsabilidad:** Lush Decision Studio en la PWA: contribución por servicio, simulación What-If, matriz multicriterio con sensibilidad, recomendación explicable e historial de decisiones (F08–F10). La web (`/web/decisiones`) usa el API cuando hay sesión; las pantallas móviles y la maqueta sin sesión siguen con datos sintéticos.

**Contrato público (`index.ts`):** `SimuladorPage`, `ComparacionPage`, `RecomendacionPage`, `HistorialPage`, `WebDecisionesPage`.

**Dependencias:** `shared/layout`, `shared/ui`, `shared/money`. No importa otros módulos.

**Web conectada:** `api/decisiones.ts` (cliente), `pages/DecisionesConectada.tsx` y sus componentes. Los cálculos, el ranking, la sensibilidad y la recomendación vienen del servidor; la web no los repite. Requiere conexión para escribir. La contribución por servicio del catálogo no se muestra conectada porque no hay endpoint.

**Reglas puras:** `domain/simulation.ts` (contribución y servicios para igualar, centavos enteros) y `domain/matrix.ts` (puntaje ponderado en décimas, pesos enteros que deben sumar 100). Se prueban sin React.

**Invariantes de UI:** todo escenario se rotula «hipotético e ilustrativo»; los supuestos se marcan «Supuesto» o «Dato»; sin costos registrados no se calcula contribución («Datos insuficientes»); la IA sugiere y la administradora aprueba. Ninguna pantalla modifica ventas, nóminas ni políticas.

**Eventos:** no emite ni consume.

**Matriz:** cada puntaje admite una justificación opcional (300 caracteres) y la sensibilidad al peso se ve como franjas por alternativa (`GraficoSensibilidad`).
