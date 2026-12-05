# Definición de terminado por función (F14-T6)

Criterio (cap. 14): interfaz usable, validación en backend, permisos, pruebas reproducibles y documentación.
Sí = existe y hay pruebas · Parcial = ver nota. **Ninguna fila está firmada:** «usable» no se ha validado con la administradora.
Pruebas: `scripts/informe_casos.py` e [informe de casos](informe-casos.md).

| Función | UI web | Validación | Permisos | Pruebas | Doc. | Falta | Firma |
|---|---|---|---|---|---|---|---|
| F00 Base y acceso | Sí | Sí | Sí | Sí | Sí | — | |
| F01 Caja, ventas y pagos | Sí | Sí | Sí | Sí | Sí | Confirmación escrita de la administradora | |
| F02 Comisiones | Sí | Sí | Sí | Sí | Sí | Porcentaje real sin confirmar | |
| F03 Nómina | Sí | Sí | Sí | Sí | Sí | Decisiones abiertas del módulo | |
| F04 Cierre de caja | Sí | Sí | Sí | Sí | Sí | Datos reales del piloto (decisión 5) | |
| F05 Sin conexión | Sí | Sí | Sí | Sí | Sí | Publicar con HTTPS y repetir en el teléfono | |
| F06 Importador | Sí | Sí | Sí | Sí | Sí | Probar con una planilla y combos reales | |
| F07 Panel | Parcial | Sí | Sí | Sí | Sí | Filtro por servicio | |
| F08 Contribución y What-If | Sí | Sí | Sí | Sí | Sí | Cargar los costos reales (decisión 3) | |
| F09 Matriz | Sí | Sí | Sí | Sí | Sí | — | |
| F10 Recomendación | Sí | Sí | Sí | Sí | Sí | Rúbrica del Anexo Q | |
| F11 Insight | Sí | Sí | Sí | Sí | Sí | Preguntas reales de la usuaria | |
| F12 Guard | Sí | Sí | Sí | Sí | Sí | T5 opcional (necesita datos etiquetados) | |
| F13 Avisos | Sí | Sí | Sí | Parcial | Sí | Probar el flujo en n8n | |
| F14 Feria | — | — | Sí | Sí | Sí | Ensayo, video, teléfono y checklist del Anexo N | |

## Anexo N (preparación para la feria)

- [x] Datos ficticios separados del piloto (`LUSH_ENTORNO`, `seed_demo`) — depende de configurar el equipo del piloto.
- [ ] Teléfono con PWA instalada y cola verificada. (Cola verificada el 2026-12-05 por USB; falta verificar la instalación y el acceso sin cable.)
- [x] Planilla de prueba con nombres inconsistentes (`planilla_demo`).
- [ ] Reglas financieras aprobadas por la administradora.
- [x] Cuenta de demostración sin datos reales de nómina.
- [ ] Dos preguntas de Insight ensayadas.
- [ ] Flujos n8n visibles con registro de ejecución.
- [ ] Respaldos (listo el script), entorno local y video de contingencia.
- [ ] Guion de cinco minutos con responsables (guion escrito, sin responsables).
- [ ] Métricas de pruebas impresas.
