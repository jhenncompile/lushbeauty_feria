"""Genera los diagramas UML (SVG + PNG) en ../img/uml. Uso: python3 generar_uml.py [nombre ...]"""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import d_uc_clases as a

SALIDA = Path(__file__).resolve().parent.parent / "img" / "uml"
DIAGRAMAS = {
    "uml_01_casos_de_uso": a.casos_de_uso,
    "uml_02_clases": a.clases,
}
try:
    import d_resto as b
    DIAGRAMAS.update(b.DIAGRAMAS)
except ImportError:
    pass

if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    pedidos = sys.argv[1:] or list(DIAGRAMAS)
    for nombre in DIAGRAMAS:
        if not any(p in nombre for p in pedidos):
            continue
        svg = SALIDA / f"{nombre}.svg"
        svg.write_text(DIAGRAMAS[nombre]().render(), encoding="utf-8")
        subprocess.run(["magick", "-density", "192", "-background", "white", str(svg), "-flatten", str(SALIDA / f"{nombre}.png")], check=True)
        print("ok", nombre)
