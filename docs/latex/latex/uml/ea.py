"""Primitivas SVG para diagramas UML 2.5.1 con estética tipo Enterprise Architect.

Sin dependencias: genera SVG como texto. Estilo: fondo blanco, trazo negro de 1 px,
relleno pastel #FFFFCC, tipografía sans-serif pequeña, conectores ortogonales.
"""
from __future__ import annotations

from xml.sax.saxutils import escape

FONT = "Arial, 'Liberation Sans', Helvetica, sans-serif"
FILL = "#FFFFCC"
FILL2 = "#FFF8DC"
PKG = "#FAFAE6"
LANE = "#F4F7FB"
INK = "#000000"
CHAR = 0.56  # ancho medio de un carácter, en múltiplos del tamaño de fuente


def tw(texto: str, size: float = 11, bold: bool = False) -> float:
    return len(texto) * size * CHAR * (1.07 if bold else 1)


class Svg:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.e: list[str] = []

    def add(self, s: str) -> None:
        self.e.append(s)

    # ---------- primitivas ----------
    def rect(self, x, y, w, h, fill=FILL, stroke=INK, rx=0, dash=None, sw=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, t, size=11, anchor="start", bold=False, italic=False, fill=INK, under=False, halo=False):
        st = ' stroke="#FFFFFF" stroke-width="3" paint-order="stroke"' if halo else ""
        if bold:
            st += ' font-weight="bold"'
        if italic:
            st += ' font-style="italic"'
        if under:
            st += ' text-decoration="underline"'
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{st}>{escape(t)}</text>')

    def line(self, pts, dash=None, end=None, start=None, sw=1, stroke=INK):
        p = " ".join(f"{x},{y}" for x, y in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ""
        if end:
            m += f' marker-end="url(#{end})"'
        if start:
            m += f' marker-start="url(#{start})"'
        self.add(f'<polyline points="{p}" fill="none" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def circle(self, cx, cy, r, fill=INK, stroke=INK, sw=1):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def poly(self, pts, fill=FILL, stroke=INK, sw=1):
        p = " ".join(f"{x},{y}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    # ---------- elementos compuestos ----------
    def frame(self, kind: str, name: str):
        """Marco de diagrama con pentágono de cabecera (`kind name`)."""
        self.rect(6, 6, self.w - 12, self.h - 12, fill="none")
        t = f"{kind} {name}"
        w = tw(t, 11, True) + 26
        self.poly([(6, 6), (6 + w, 6), (6 + w, 22), (6 + w - 9, 31), (6, 31)], fill="#FFFFFF")
        self.text(14, 24, t, 11, bold=True)

    def nota(self, x, y, w, lineas, size=10, ancla=None):
        """Nota con esquina doblada; `ancla` = (xn, yn, xe, ye) para la línea discontinua."""
        h = 10 + 14 * len(lineas)
        self.poly([(x, y), (x + w - 12, y), (x + w, y + 12), (x + w, y + h), (x, y + h)], fill="#FFFFE1")
        self.line([(x + w - 12, y), (x + w - 12, y + 12), (x + w, y + 12)])
        for i, l in enumerate(lineas):
            self.text(x + 6, y + 15 + 14 * i, l, size)
        if ancla:
            self.line([(ancla[0], ancla[1]), (ancla[2], ancla[3])], dash="4,3")
        return h

    def clase(self, x, y, w, nombre, attrs=(), ops=(), estereo=None, abstracta=False, fill=FILL):
        """Clase UML con 3 compartimentos. Devuelve (x, y, w, h)."""
        cab = 22 + (13 if estereo else 0)
        ha = 8 + 13.5 * len(attrs) if attrs else 8
        ho = 8 + 13.5 * len(ops) if ops else 8
        h = cab + ha + ho
        self.rect(x, y, w, h, fill=fill)
        yy = y + 15
        if estereo:
            self.text(x + w / 2, yy, f"«{estereo}»", 10, "middle")
            yy += 13
        self.text(x + w / 2, yy, nombre, 11, "middle", bold=True, italic=abstracta)
        self.line([(x, y + cab), (x + w, y + cab)])
        for i, a in enumerate(attrs):
            self.text(x + 6, y + cab + 14 + 13.5 * i, a, 10)
        self.line([(x, y + cab + ha), (x + w, y + cab + ha)])
        for i, o in enumerate(ops):
            self.text(x + 6, y + cab + ha + 14 + 13.5 * i, o, 10)
        return (x, y, w, h)

    def paquete(self, x, y, w, h, nombre, fill=PKG):
        pw = tw(nombre, 11, True) + 18
        self.rect(x, y, pw, 18, fill=fill)
        self.rect(x, y + 18, w, h - 18, fill=fill)
        self.text(x + 8, y + 13, nombre, 11, bold=True)

    def componente(self, x, y, w, h, nombre, estereo="component", fill=FILL):
        self.rect(x, y, w, h, fill=fill)
        ix, iy = x + w - 24, y + 5
        self.rect(ix, iy, 16, 11, fill=fill)
        self.rect(ix - 4, iy + 2, 8, 3, fill=fill)
        self.rect(ix - 4, iy + 6, 8, 3, fill=fill)
        self.text(x + w / 2 - 6, y + h / 2 - 3, f"«{estereo}»", 9, "middle")
        self.text(x + w / 2 - 6, y + h / 2 + 11, nombre, 11, "middle", bold=True)

    def actor(self, cx, y, nombre, size=10.5):
        self.circle(cx, y + 7, 7, fill="#FFFFFF")
        self.line([(cx, y + 14), (cx, y + 36)])
        self.line([(cx - 13, y + 22), (cx + 13, y + 22)])
        self.line([(cx, y + 36), (cx - 11, y + 52)])
        self.line([(cx, y + 36), (cx + 11, y + 52)])
        self.text(cx, y + 66, nombre, size, "middle", bold=True)

    def elipse(self, cx, cy, rx, ry, lineas, fill=FILL):
        self.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{INK}" stroke-width="1"/>')
        n = len(lineas)
        for i, l in enumerate(lineas):
            self.text(cx, cy + 4 + (i - (n - 1) / 2) * 13, l, 10, "middle")

    def accion(self, x, y, w, h, lineas, fill=FILL):
        self.rect(x, y, w, h, fill=fill, rx=9)
        n = len(lineas)
        for i, l in enumerate(lineas):
            self.text(x + w / 2, y + h / 2 + 4 + (i - (n - 1) / 2) * 13, l, 10, "middle")

    def decision(self, cx, cy, w=30, h=22):
        self.poly([(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)], fill=FILL)

    def estado(self, x, y, w, h, nombre, internos=(), fill=FILL):
        self.rect(x, y, w, h, fill=fill, rx=12)
        if internos:
            self.text(x + w / 2, y + 16, nombre, 11, "middle", bold=True)
            self.line([(x, y + 22), (x + w, y + 22)])
            for i, t in enumerate(internos):
                self.text(x + 8, y + 37 + 13.5 * i, t, 10)
        else:
            self.text(x + w / 2, y + h / 2 + 4, nombre, 11, "middle", bold=True)

    def render(self) -> str:
        defs = f"""<defs>
<marker id="tri" viewBox="0 0 12 12" refX="12" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="#FFFFFF" stroke="#000" stroke-width="1"/></marker>
<marker id="open" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10" fill="none" stroke="#000" stroke-width="1"/></marker>
<marker id="solid" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#000" stroke="#000" stroke-width="1"/></marker>
<marker id="dia" viewBox="0 0 16 12" refX="0" refY="6" markerWidth="16" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,6 L8,0 L16,6 L8,12 z" fill="#FFFFFF" stroke="#000" stroke-width="1"/></marker>
<marker id="diaf" viewBox="0 0 16 12" refX="0" refY="6" markerWidth="16" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,6 L8,0 L16,6 L8,12 z" fill="#000" stroke="#000" stroke-width="1"/></marker>
</defs>"""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="{FONT}">\n<rect width="100%" height="100%" fill="#FFFFFF"/>\n{defs}\n' + "\n".join(self.e) + "\n</svg>\n")
