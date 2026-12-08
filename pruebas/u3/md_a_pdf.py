"""Genera el PDF del informe: Markdown -> HTML (conversor propio) -> Chromium (Playwright) -> PDF.

    python -m pruebas.u3.md_a_pdf docs/unidad3/informe.md docs/unidad3/informe.pdf
"""

import sys
from pathlib import Path

from pruebas.u3.md_a_html import convertir

ESTILO = """
@page { size: A4; margin: 18mm 15mm 18mm 15mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #111827; }
h1 { font-size: 20pt; border-bottom: 2px solid #1f2937; padding-bottom: 4px; }
h2 { font-size: 14.5pt; margin-top: 22px; border-bottom: 1px solid #9ca3af; padding-bottom: 2px; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin-top: 16px; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 14px; font-size: 7.2pt; table-layout: auto; }
th, td { border: 1px solid #9ca3af; padding: 3px 5px; vertical-align: top; overflow-wrap: break-word; word-break: normal; }
td:first-child, th:first-child { white-space: nowrap; }
td strong { white-space: nowrap; }
th { background: #e5e7eb; text-align: left; }
tr { page-break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 8.6pt; background: #f3f4f6; padding: 0 2px; }
pre { background: #f3f4f6; padding: 8px; overflow-wrap: anywhere; white-space: pre-wrap; border-radius: 4px; }
pre code { background: none; }
blockquote { margin: 8px 0; padding: 6px 10px; border-left: 4px solid #9ca3af; background: #f9fafb; }
img { max-width: 100%; }
.portada { text-align: center; padding-top: 28mm; page-break-after: always; }
.portada img { width: 70mm; margin-bottom: 14mm; }
.portada h1 { border: none; font-size: 24pt; margin: 10mm 0 4mm; }
.portada .sub { font-size: 13pt; color: #374151; margin-bottom: 16mm; }
.portada table { width: 120mm; margin: 0 auto; font-size: 10.5pt; text-align: left; }
.portada td:first-child { font-weight: 700; background: #f3f4f6; }
"""

PORTADA = """<section class="portada">
<img src="../latex/logo-unab.jpg" alt="Universidad Andrés Bello">
<div class="sub">Facultad de Ingeniería, Ingeniería Civil Informática</div>
<h1>Poke Fresh: integración frontend–backend y validación basada en evidencias</h1>
<div class="sub">Evaluación 3, Desarrollo Web</div>
<table>
<tr><td>Caso</td><td>24, Poke Fresh</td></tr>
<tr><td>Integrante</td><td>Kevin Muñoz Castillo</td></tr>
<tr><td>Docente</td><td>Ernesto Vivanco</td></tr>
<tr><td>Versión entregada</td><td>etiqueta <code>u3-final</code>, rama <code>unidad-3</code></td></tr>
<tr><td>Fecha</td><td>28-11-2026</td></tr>
</table>
</section>
"""


def generar(origen: Path, destino: Path, portada: bool = True) -> None:
    from playwright.sync_api import sync_playwright

    origen, destino = Path(origen).resolve(), Path(destino).resolve()
    cuerpo = convertir(origen.read_text(encoding="utf-8"))
    pagina_html = origen.parent / ".informe-tmp.html"
    pagina_html.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Informe</title><style>{ESTILO}</style></head><body>{PORTADA if portada else ''}{cuerpo}</body></html>', encoding="utf-8")
    try:
        with sync_playwright() as pw:
            navegador = pw.chromium.launch()
            pagina = navegador.new_page()
            pagina.goto(pagina_html.as_uri())
            pagina.wait_for_load_state("load")
            pagina.pdf(path=str(destino), format="A4", print_background=True, display_header_footer=True,
                       header_template="<span></span>", footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#6b7280"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                       margin={"top": "18mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
            navegador.close()
    finally:
        pagina_html.unlink(missing_ok=True)


if __name__ == "__main__":
    generar(Path(sys.argv[1]), Path(sys.argv[2]), portada="--sin-portada" not in sys.argv)
