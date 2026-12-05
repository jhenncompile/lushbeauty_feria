#!/usr/bin/env python3
"""Ejecuta las pruebas y escribe el informe de CP-01..10 y DSS-CP01..07 (F14-T4). Uso: scripts/informe_casos.py"""

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs" / "pruebas" / "informe-casos.md"

# caso -> (resultado esperado, pruebas de backend "modulo:inicio", pruebas web "archivo:texto", límite de la evidencia)
CASOS = {
    "CP-01": ("Se conserva la lista y el cobro neto es Bs 112",
              ["sales.tests.test_ventas_api:test_cp01", "sales.tests.test_calculo_domain:test_cp01"],
              ["sales/sales.test.tsx:CP-01"], ""),
    "CP-02": ("Comisión de Bs 42,00 con regla histórica",
              ["sales.tests.test_comision:test_cp02", "commissions.tests.test_domain:test_cp02"], [],
              "35 % es ilustrativo; redondeo sin confirmar (decisión 1)."),
    "CP-03": ("Solo una venta confirmada", ["sales.tests.test_offline:test_cp03"], [], "Sin prueba concurrente."),
    "CP-04": ("Registro local pendiente y confirmación posterior", [],
              ["offline/useDurableQueue.test.tsx:", "offline/offline.test.tsx:"],
              "Probado en entorno simulado; falta cortar la red en un teléfono real (F05-T6)."),
    "CP-05": ("Se sugiere el mismo servicio antes de aprobar", ["imports.tests.test_confirmacion:test_cp05"], [], ""),
    "CP-06": ("Acceso rechazado y registro de incidencia", ["payroll.tests.test_propia:test_cp06"], [], ""),
    "CP-07": ("Indica falta de información y no inventa", ["insight.tests.test_insight:test_cp07"], [],
              "El asistente funciona con reglas, sin IA externa."),
    "CP-08": ("Un solo aviso lógico", ["notifications.tests.test_outbox:test_cp08"], [], "Sin envío a un n8n real."),
    "CP-09": ("No se recalculan ventas históricas",
              ["sales.tests.test_comision:test_cp09", "commissions.tests.test_api_bd:test_cp09"], [], ""),
    "CP-10": ("La nómina persiste y el aviso se reintenta", ["payroll.tests.test_aprobacion:test_cp10"], [],
              "El fallo de correo se simula en el envío; sin n8n ni SMTP reales."),
    "DSS-CP01": ("Cobrado 108, comisión 42, contribución 46",
                 ["financial_models.tests.test_contribucion:test_dss_cp01"], [], ""),
    "DSS-CP02": ("Total 5.800 y volumen mínimo 127", ["financial_models.tests.test_contribucion:test_dss_cp02"], [], ""),
    "DSS-CP03": ("Pesos que no suman 100 % se bloquean o se normalizan con confirmación",
                 ["criteria_evaluation.tests.test_matriz_domain:test_dss_cp03",
                  "criteria_evaluation.tests.test_matriz_api:"],
                 ["decisions/api/decisiones.test.tsx:solo normaliza"], "Pesos definitivos sin acordar (decisión 4)."),
    "DSS-CP04": ("Guardar un escenario no toca ventas, pagos ni políticas",
                 ["decision_scenarios.tests.test_escenarios_api:test_dss_cp04"], [], ""),
    "DSS-CP05": ("Indica datos insuficientes y no informa utilidad neta",
                 ["recommendations.tests.test_recomendacion_api:test_sin_costos"],
                 ["decisions/api/decisiones.test.tsx:evidencia es insuficiente"], ""),
    "DSS-CP06": ("Sin rol de administración no se aprueba ni se ve nómina ajena",
                 ["recommendations.tests.test_recomendacion_api:test_dss_cp06", "payroll.tests.test_propia:test_cp06"],
                 [], ""),
    "DSS-CP07": ("Se conserva lo esperado, el responsable y la revisión sin reescribir",
                 ["decision_outcomes.tests.test_seguimiento_api:test_dss_cp07",
                  "decision_scenarios.tests.test_decision_inmutable:"], [], ""),
}


def correr(orden, cwd=RAIZ):
    return subprocess.run(orden, cwd=cwd, capture_output=True, text=True, check=False)


def backend():
    r = correr(["docker", "compose", "exec", "-T", "api", "python", "manage.py", "test", "-v", "2"])
    patron = re.compile(r"^(test\w+) \(apps\.([\w.]+)\.\w+\.\1\)(?:\n[^\n]*?)?\s\.\.\.\s.*?(ok|FAIL|ERROR|skipped)",
                        re.MULTILINE)
    total = re.search(r"^Ran (\d+) tests", r.stderr, re.MULTILINE)
    pruebas = [(modulo, nombre, estado == "ok") for nombre, modulo, estado in patron.findall(r.stderr)]
    return pruebas, int(total.group(1)) if total else 0, r.returncode


def web():
    reporte = RAIZ / "Frontend" / "lushbeauty" / "informe-vitest.json"
    r = correr(["pnpm", "vitest", "run", "--reporter=json", f"--outputFile={reporte.name}"], reporte.parent)
    datos = json.loads(reporte.read_text())
    reporte.unlink()
    pruebas = [(archivo["name"].split("/src/modules/")[-1], a["fullName"], a["status"] == "passed")
               for archivo in datos["testResults"] for a in archivo["assertionResults"]]
    return pruebas, r.returncode


def main():
    de_backend, total_backend, codigo_backend = backend()
    de_web, codigo_web = web()
    filas, todos = [], True
    for caso, (esperado, en_backend, en_web, limite) in CASOS.items():
        resultados = []
        for selector in en_backend:
            modulo, inicio = selector.split(":")
            hallados = [(f"{m}.{n}", ok) for m, n, ok in de_backend if m == modulo and n.startswith(inicio)]
            resultados += hallados or [(f"NO ENCONTRADA {selector}", False)]
        for selector in en_web:
            archivo, texto = selector.split(":")
            hallados = [(f"{a} · {n}", ok) for a, n, ok in de_web if a == archivo and texto in n]
            resultados += hallados or [(f"NO ENCONTRADA {selector}", False)]
        aprobado = bool(resultados) and all(ok for _, ok in resultados)
        todos &= aprobado
        fallas = "; ".join(n for n, ok in resultados if not ok)
        filas.append(f"| {caso} | {esperado} | {'Aprobado' if aprobado else 'FALLIDO: ' + fallas} | "
                     f"{len(resultados)} | {limite or '—'} |")
    commit = correr(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(
        "# Informe de casos de prueba (Anexos J y P)\n\n"
        f"Generado por `scripts/informe_casos.py` el {datetime.now():%d/%m/%Y %H:%M} sobre el commit `{commit}`, "
        "con datos ficticios.\n\n"
        f"Suites completas: backend {total_backend} pruebas "
        f"({'sin fallos' if codigo_backend == 0 else 'CON FALLOS'}), web {sum(ok for *_, ok in de_web)}/{len(de_web)} (salida {codigo_web}).\n\n"
        "«Aprobado» significa que pasaron las pruebas automáticas asociadas; no es una prueba con usuarias.\n\n"
        "| Caso | Resultado esperado | Resultado | Pruebas | Límite de la evidencia |\n|---|---|---|---|---|\n"
        + "\n".join(filas) + "\n"
    )
    print(SALIDA.read_text())
    return 0 if todos and codigo_backend == 0 and codigo_web == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
