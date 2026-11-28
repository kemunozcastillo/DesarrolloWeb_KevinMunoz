"""Conversor mínimo de Markdown a HTML para generar el PDF del informe sin instalar nada.

Soporta lo que usa el informe: títulos, párrafos, listas (con y sin orden), tablas, bloques de código, citas, reglas, imágenes,
enlaces, código en línea, negrita y énfasis. No es un Markdown completo, y no pretende serlo.
"""

import html as _html
import re

_COMENTARIO = re.compile(r"<!--.*?-->", re.S)


def _escapar(texto: str) -> str:
    return _html.escape(texto, quote=False)


def _inline(texto: str) -> str:
    codigos: list[str] = []

    def guardar(m: re.Match) -> str:
        codigos.append(f"<code>{_escapar(m.group(1))}</code>")
        return f"\x00{len(codigos) - 1}\x00"

    texto = re.sub(r"`([^`]+)`", guardar, texto)
    texto = _escapar(texto).replace("&lt;br&gt;", "<br>")
    texto = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: f'<img src="{m.group(2)}" alt="{_html.escape(m.group(1))}">', texto)
    texto = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', texto)
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texto)
    texto = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", texto)
    return re.sub(r"\x00(\d+)\x00", lambda m: codigos[int(m.group(1))], texto)


def _celdas(linea: str) -> list[str]:
    """Divide una fila de tabla en celdas sin partir las barras que van dentro de código en línea."""
    linea = linea.strip()
    if linea.startswith("|"):
        linea = linea[1:]
    if linea.endswith("|"):
        linea = linea[:-1]
    celdas, actual, en_codigo = [], "", False
    for c in linea:
        if c == "`":
            en_codigo = not en_codigo
        if c == "|" and not en_codigo:
            celdas.append(actual.strip())
            actual = ""
        else:
            actual += c
    celdas.append(actual.strip())
    return celdas


def _es_separador(linea: str) -> bool:
    return bool(re.fullmatch(r"\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*", linea))


def convertir(markdown: str) -> str:
    lineas = _COMENTARIO.sub("", markdown).splitlines()
    salida: list[str] = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        if not linea.strip():
            i += 1
        elif linea.startswith("```"):
            lenguaje = linea[3:].strip()
            i += 1
            bloque = []
            while i < len(lineas) and not lineas[i].startswith("```"):
                bloque.append(lineas[i])
                i += 1
            i += 1
            salida.append(f'<pre><code class="lenguaje-{lenguaje}">{_escapar(chr(10).join(bloque))}</code></pre>')
        elif m := re.match(r"(#{1,6})\s+(.*)", linea):
            nivel = len(m.group(1))
            salida.append(f"<h{nivel}>{_inline(m.group(2))}</h{nivel}>")
            i += 1
        elif re.fullmatch(r"\s*(-{3,}|\*{3,})\s*", linea):
            salida.append("<hr>")
            i += 1
        elif linea.startswith(">"):
            cita = []
            while i < len(lineas) and lineas[i].startswith(">"):
                cita.append(lineas[i][1:].strip())
                i += 1
            salida.append(f"<blockquote>{_inline(' '.join(cita))}</blockquote>")
        elif linea.lstrip().startswith("|") and i + 1 < len(lineas) and _es_separador(lineas[i + 1]):
            cab = _celdas(linea)
            i += 2
            filas = []
            while i < len(lineas) and lineas[i].lstrip().startswith("|"):
                filas.append(_celdas(lineas[i]))
                i += 1
            thead = "".join(f"<th>{_inline(c)}</th>" for c in cab)
            tbody = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in f) + "</tr>" for f in filas)
            salida.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>")
        elif re.match(r"\s*([-*]|\d+\.)\s+", linea):
            ordenada = bool(re.match(r"\s*\d+\.\s+", linea))
            items = []
            while i < len(lineas) and re.match(r"\s*([-*]|\d+\.)\s+", lineas[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lineas[i]))
                i += 1
            etiqueta = "ol" if ordenada else "ul"
            salida.append(f"<{etiqueta}>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + f"</{etiqueta}>")
        else:
            parrafo = [linea.strip()]  # la primera línea siempre se consume (evita un bucle con una fila `|` suelta)
            i += 1
            while i < len(lineas) and lineas[i].strip() and not re.match(r"(#{1,6}\s|```|>|\s*\|)", lineas[i]) and not re.match(r"\s*([-*]|\d+\.)\s+", lineas[i]):
                parrafo.append(lineas[i].strip())
                i += 1
            salida.append(f"<p>{_inline(' '.join(parrafo))}</p>")
    return "\n".join(salida)
