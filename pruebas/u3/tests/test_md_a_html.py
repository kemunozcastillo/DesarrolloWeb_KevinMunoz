from pruebas.u3.md_a_html import convertir


def test_titulos_parrafos_y_enlaces():
    html = convertir("# Título\n\nUn párrafo con **negrita**, *énfasis*, `código` y un [enlace](https://ejemplo.cl).\n")
    assert "<h1" in html and "Título</h1>" in html
    assert "<strong>negrita</strong>" in html and "<em>énfasis</em>" in html and "<code>código</code>" in html
    assert '<a href="https://ejemplo.cl">enlace</a>' in html


def test_tabla_con_celdas_y_br():
    html = convertir("| A | B |\n|---|---|\n| uno | dos<br>tres |\n| `x|y` | 4 |\n")
    assert "<table>" in html and "<th>A</th>" in html and "<td>uno</td>" in html
    assert "dos<br>tres" in html


def test_listas_ordenadas_y_no_ordenadas():
    html = convertir("- uno\n- dos\n\n1. primero\n2. segundo\n")
    assert html.count("<li>") == 4 and "<ul>" in html and "<ol>" in html


def test_bloque_de_codigo_se_escapa_y_no_interpreta_markdown():
    html = convertir("```powershell\npython a.py --x <y> **no**\n```\n")
    assert "<pre><code" in html and "&lt;y&gt;" in html and "<strong>" not in html


def test_imagen_y_comentarios_html():
    html = convertir("![texto alternativo](diagrama.svg)\n\n<!-- nota interna -->\n\nFin\n")
    assert '<img src="diagrama.svg" alt="texto alternativo"' in html
    assert "nota interna" not in html


def test_texto_con_menor_que_se_escapa():
    assert "&lt;script&gt;" in convertir("a <script> b\n")


def test_cita_y_regla_horizontal():
    html = convertir("> una cita\n\n---\n")
    assert "<blockquote>" in html and "<hr" in html
