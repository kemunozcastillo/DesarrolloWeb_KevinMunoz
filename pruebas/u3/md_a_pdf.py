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
table { border-collapse: collapse; width: 100%; margin: 8px 0 14px; font-size: 7.6pt; table-layout: auto; }
th, td { border: 1px solid #9ca3af; padding: 3px 5px; vertical-align: top; word-break: break-word; }
th { background: #e5e7eb; text-align: left; }
tr { page-break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 8.6pt; background: #f3f4f6; padding: 0 2px; }
pre { background: #f3f4f6; padding: 8px; overflow-wrap: anywhere; white-space: pre-wrap; border-radius: 4px; }
pre code { background: none; }
blockquote { margin: 8px 0; padding: 6px 10px; border-left: 4px solid #9ca3af; background: #f9fafb; }
img { max-width: 100%; }
"""


def generar(origen: Path, destino: Path) -> None:
    from playwright.sync_api import sync_playwright

    origen, destino = Path(origen).resolve(), Path(destino).resolve()
    cuerpo = convertir(origen.read_text(encoding="utf-8"))
    pagina_html = origen.parent / ".informe-tmp.html"
    pagina_html.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Informe</title><style>{ESTILO}</style></head><body>{cuerpo}</body></html>', encoding="utf-8")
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
    generar(Path(sys.argv[1]), Path(sys.argv[2]))
