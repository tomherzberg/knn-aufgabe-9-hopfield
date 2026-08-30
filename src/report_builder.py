from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


NAVY = "17365D"
BLUE = "2E74B5"
LIGHT_BLUE = "D9EAF7"
LIGHT_GRAY = "F2F4F7"
DARK_GRAY = "555555"
TEXT = "242424"
PAGE_WIDTH_DXA = 9360


def _set_cell_shading(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), fill)


def _set_cell_margins(cell, top: int = 80, start: int = 120, bottom: int = 80, end: int = 120) -> None:
    properties = cell._tc.get_or_add_tcPr()
    margins = properties.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        properties.append(margins)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def _set_cell_width(cell, width_dxa: int) -> None:
    properties = cell._tc.get_or_add_tcPr()
    width = properties.find(qn("w:tcW"))
    if width is None:
        width = OxmlElement("w:tcW")
        properties.append(width)
    width.set(qn("w:w"), str(width_dxa))
    width.set(qn("w:type"), "dxa")


def _set_row_cant_split(row) -> None:
    properties = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    properties.append(cant_split)


def _set_table_geometry(table, widths: Sequence[int]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    properties = table._tbl.tblPr
    layout = properties.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        properties.append(layout)
    layout.set(qn("w:type"), "fixed")

    table_width = properties.find(qn("w:tblW"))
    if table_width is None:
        table_width = OxmlElement("w:tblW")
        properties.append(table_width)
    table_width.set(qn("w:w"), str(sum(widths)))
    table_width.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        grid_col = OxmlElement("w:gridCol")
        grid_col.set(qn("w:w"), str(width))
        grid.append(grid_col)

    for row in table.rows:
        _set_row_cant_split(row)
        for cell, width in zip(row.cells, widths):
            _set_cell_width(cell, width)
            _set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def _set_cell_text(cell, text: str, *, bold: bool = False, color: str = TEXT, size: float = 9.5) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)


def _add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Seite ")
    run.font.name = "Calibri"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(DARK_GRAY)
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run._r.append(field_begin)
    run._r.append(instruction)
    run._r.append(field_end)


def _set_keep(paragraph, *, next_paragraph: bool = False) -> None:
    paragraph.paragraph_format.keep_together = True
    paragraph.paragraph_format.keep_with_next = next_paragraph


def _configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(TEXT)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for name, size, color, before, after in (
        ("Heading 1", 16, BLUE, 16, 8),
        ("Heading 2", 13, BLUE, 12, 6),
        ("Heading 3", 12, "1F4D78", 8, 4),
    ):
        style = document.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    caption = document.styles["Caption"]
    caption.font.name = "Calibri"
    caption.font.size = Pt(9)
    caption.font.italic = True
    caption.font.color.rgb = RGBColor.from_string(DARK_GRAY)
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(8)
    caption.paragraph_format.keep_together = True


def _configure_section(section) -> None:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    header = section.header
    header.is_linked_to_previous = False
    header_paragraph = header.paragraphs[0]
    header_paragraph.text = "Aufgabe 9  |  Hopfield-Netz"
    header_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header_paragraph.paragraph_format.space_after = Pt(0)
    for run in header_paragraph.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor.from_string(DARK_GRAY)

    footer = section.footer
    footer.is_linked_to_previous = False
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.text = ""
    _add_page_number(footer_paragraph)


def _add_body_paragraph(document: Document, text: str, *, bold_lead: str | None = None):
    paragraph = document.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        lead = paragraph.add_run(bold_lead)
        lead.bold = True
        paragraph.add_run(text[len(bold_lead):])
    else:
        paragraph.add_run(text)
    return paragraph


def _add_table(document: Document, headers: Sequence[str], rows: Iterable[Sequence[str]], widths: Sequence[int]):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    _set_table_geometry(table, widths)
    for cell, header in zip(table.rows[0].cells, headers):
        _set_cell_shading(cell, LIGHT_BLUE)
        _set_cell_text(cell, header, bold=True, color=NAVY)

    for row_values in rows:
        row = table.add_row()
        _set_row_cant_split(row)
        for cell, value, width in zip(row.cells, row_values, widths):
            _set_cell_width(cell, width)
            _set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            _set_cell_text(cell, str(value))

    _set_table_geometry(table, widths)
    document.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def _add_figure(document: Document, image_path: Path, caption: str, width: float):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    run.add_picture(str(image_path), width=Inches(width))
    caption_paragraph = document.add_paragraph(caption, style="Caption")
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return paragraph


def _add_callout(document: Document, title: str, text: str):
    table = document.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    _set_table_geometry(table, [PAGE_WIDTH_DXA])
    cell = table.cell(0, 0)
    _set_cell_shading(cell, LIGHT_GRAY)
    _set_cell_margins(cell, top=120, start=160, bottom=120, end=160)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    lead = paragraph.add_run(title + "  ")
    lead.bold = True
    lead.font.color.rgb = RGBColor.from_string(NAVY)
    paragraph.add_run(text)
    document.add_paragraph().paragraph_format.space_after = Pt(1)


def _format_rate(rate: float) -> str:
    return f"{rate * 100:.0f} %"


def _format_similarity(value: float) -> str:
    return f"{value:.1f} %"


def _find_soffice() -> str | None:
    candidates = [
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        os.environ.get("PROGRAMFILES", "") + r"\LibreOffice\program\soffice.exe",
        os.environ.get("PROGRAMFILES(X86)", "") + r"\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def _export_docx_to_pdf(docx_path: Path, pdf_path: Path) -> Path | None:
    soffice = _find_soffice()
    if not soffice:
        return None
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent), str(docx_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    generated = pdf_path.parent / f"{docx_path.stem}.pdf"
    if generated != pdf_path and generated.exists():
        generated.replace(pdf_path)
    return pdf_path if pdf_path.exists() else None


def build_report(root: Path, results: Dict[str, object]) -> Dict[str, str | None]:
    report_dir = root / "output" / "report"
    report_dir.mkdir(parents=True, exist_ok=True)
    docx_path = report_dir / "Abgabe_Aufgabe_9_Hopfield.docx"
    pdf_path = report_dir / "Abgabe_Aufgabe_9_Hopfield.pdf"
    for obsolete_name in ("aufgabe9_hopfield_bericht.docx", "aufgabe9_hopfield_bericht.pdf"):
        obsolete_path = report_dir / obsolete_name
        if obsolete_path.exists():
            obsolete_path.unlink()

    metadata = results["metadata"]
    analysis = results["target_analysis"]
    examples = results["example_cases"]
    paths = results["paths"]

    document = Document()
    _configure_styles(document)
    _configure_section(document.sections[0])

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.paragraph_format.space_before = Pt(28)
    title.paragraph_format.space_after = Pt(5)
    title.paragraph_format.keep_with_next = True
    run = title.add_run("Aufgabe 9")
    run.font.name = "Calibri"
    run.font.size = Pt(30)
    run.font.bold = True
    run.font.color.rgb = RGBColor.from_string(NAVY)

    subtitle = document.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(18)
    subtitle.paragraph_format.keep_with_next = True
    run = subtitle.add_run("Hopfield-Netz: Rekonstruktion gestörter Binärbilder")
    run.font.name = "Calibri"
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor.from_string(BLUE)

    _add_table(
        document,
        ["Angabe", "Eintrag"],
        [
            ["Bearbeitet von", "Name 1 | Name 2 | Name 3  (vor Abgabe ersetzen)"],
            ["Kurs / Datum", "Künstliche Neuronale Netze  |  Datum: __________"],
            ["Untersuchung", "20 Muster · 400 Neuronen · 5/10/15/20 gespeicherte Muster"],
        ],
        [2200, 7160],
    )
    _add_callout(
        document,
        "Kurzfazit",
        f"Das Zielmuster {metadata['target_symbol']} wurde im 10er-Netz bis zu "
        f"{analysis['10']['reliable_threshold']} % Störung zuverlässig rekonstruiert. "
        "Die genaue Grenze hängt von den gewählten Mustern, Störpixeln und Update-Reihenfolgen ab.",
    )

    document.add_heading("1  Aufgabenstellung", level=1)
    _add_body_paragraph(
        document,
        "Es werden 20 Binärbilder der Größe 20 × 20 Pixel erzeugt. Ein Hopfield-Netz mit 400 Neuronen "
        "wird zunächst mit ungefähr 10 Bildern trainiert. Ein markantes Bild wird anschließend durch "
        "das Invertieren einzelner Pixel gestört und dem Netz zur Rekonstruktion angeboten. Vier invertierte "
        "Pixel entsprechen 1 % Störung; untersucht wird der Bereich bis 50 %. Danach wird die Zahl der "
        "gespeicherten Bilder variiert.",
    )

    document.add_heading("2  Vereinfachtes Vorgehen", level=1)
    _add_body_paragraph(
        document,
        "Die Umsetzung bleibt bewusst bei den Bausteinen, die im Vorlesungsskript und in der begleitenden "
        "Literatur direkt vorkommen. Dadurch ist jeder Rechenschritt aus dem Code nachvollziehbar.",
    )
    _add_table(
        document,
        ["Baustein", "Verwendete Festlegung"],
        [
            ["Daten", "Ein symmetrisches, ausgeglichenes H als Zielmuster P01 plus 19 ausgeglichene Zufallsmuster."],
            ["Zustände", "Bipolar: jedes Pixel ist −1 oder +1."],
            ["Gewichte", "Hebb-Regel W = (1/P) · XᵀX; Diagonale wᵢᵢ = 0."],
            ["Recall", "Deterministisches sequentielles Update in-place; bei Feld 0 bleibt der Zustand."],
            ["Abbruch", f"Bis keine Änderung mehr auftritt, höchstens {metadata['max_sweeps']} vollständige Sweeps."],
            ["Störung", f"{metadata['noise_levels'][0]}–{metadata['noise_levels'][-1]} % in 1-%-Schritten; je Stufe {metadata['target_trials']} Versuche."],
        ],
        [2200, 7160],
    )
    _add_body_paragraph(
        document,
        "Die 19 Zufallsmuster werden exakt balanciert (200 positive und 200 negative Pixel) und nur "
        "angenommen, wenn ihre normierte Korrelation zu den bereits angenommenen Mustern höchstens "
        f"{metadata['max_pattern_correlation']:.2f} beträgt. Der Zufallsstart ist mit Seed "
        f"{metadata['seed']} reproduzierbar.",
    )
    dataset_path = root / paths["dataset_grid"]
    _add_figure(document, dataset_path, "Abbildung 1: Verwendeter Datensatz. P01 (blau umrandet) ist das Zielmuster.", 5.65)

    document.add_page_break()
    document.add_heading("3  Messgröße und Auswertung", level=1)
    _add_body_paragraph(
        document,
        "Für jede Stufe wird gezählt, in wie vielen Versuchen das rekonstruierte 400-Pixel-Muster exakt "
        "mit P01 übereinstimmt. Als robuste Schwelle bezeichnen wir die letzte zusammenhängende Störstufe "
        "mit mindestens 50 % exakten Treffern. Die mögliche Schwelle ist analog die letzte zusammenhängende "
        "Stufe mit mindestens einem exakten Treffer. Diese Begriffe sind Arbeitsdefinitionen für diesen Versuch "
        "und keine allgemeine Kapazitätsgrenze.",
    )
    threshold_rows = []
    for size in metadata["training_sizes"]:
        data = analysis[str(size)]
        threshold_rows.append(
            [
                str(size),
                f"{data['reliable_threshold']} %",
                f"{data['possible_threshold']} %",
                _format_rate(data["success_at_20"]),
                _format_rate(data["success_at_40"]),
                f"{data['exact_fixed_points']}/{size}",
            ]
        )
    _add_table(
        document,
        ["Anzahl", "robust", "möglich", "Treffer 20 %", "Treffer 40 %", "Fixpunkte"],
        threshold_rows,
        [1100, 1300, 1300, 1800, 1800, 2060],
    )
    _add_body_paragraph(
        document,
        "Bei 20 % Störung bleiben die Trefferquoten in allen vier Netzen hoch. Bei 40 % wird der Unterschied "
        "zwischen den Netzen sichtbar. Die robuste Schwelle verläuft in diesem Datensatz nicht streng monoton; "
        "das ist ein Ergebnis dieser konkreten Muster und kein Widerspruch zur Aufgabe.",
    )
    chart_path = root / paths["target_chart"]
    _add_figure(document, chart_path, "Abbildung 2: Exakte Trefferquote des Zielmusters über der Störung.", 5.95)

    document.add_heading("4  Beispielrekonstruktionen", level=1)
    _add_body_paragraph(
        document,
        "Die folgende Übersicht zeigt für das 10er-Netz eine feste Störpixel-Reihenfolge bei vier "
        "Störstufen. Sie illustriert den Ablauf; die Schwellenwerte aus Tabelle 1 beruhen dagegen auf "
        f"{metadata['target_trials']} Versuchen je Stufe.",
    )
    examples_path = root / paths["reconstruction_examples"]
    _add_figure(document, examples_path, "Abbildung 3: Original, gestörtes Bild und Rekonstruktion für P01.", 5.95)
    final_example = next(case for case in examples if case["noise_percent"] == 50)
    _add_callout(
        document,
        "Bei 50 % Störung",
        "war in diesem einzelnen Beispiel keine exakte Rekonstruktion mehr vorhanden; "
        f"die Bildähnlichkeit betrug {_format_similarity(final_example['similarity_percent'])}.",
    )

    document.add_page_break()
    document.add_heading("5  Einordnung und Grenzen", level=1)
    _add_body_paragraph(
        document,
        "Die Implementierung nutzt genau ein Recall-Verfahren und eine klar definierte Zielgröße. Das macht "
        "die Auswertung übersichtlich, schränkt aber die Aussage ein: Es werden synthetische Binärmuster, "
        "nur ein Zielmuster und zufällige Pixelinvertierungen untersucht. Die 20 Versuche pro Störstufe sind "
        "für eine Kursaufgabe ausreichend, ersetzen aber keine statistisch umfassende Studie.",
    )
    _add_body_paragraph(
        document,
        "Die sequentielle Aktualisierung passt zur Konvergenzargumentation im Skript: Bei symmetrischen "
        "Gewichten und wᵢᵢ = 0 kann die Energie bei Änderungen nicht steigen. Die Entscheidung für 1/P statt "
        "1/400 ändert hier nur die positive Skalierung der Gewichte und damit nicht deren Vorzeichen; sie "
        "entspricht der in der Literatur notierten Hebb-Normierung.",
    )

    document.add_heading("6  Reproduzierbarkeit", level=1)
    _add_body_paragraph(document, "Im Projektverzeichnis genügt:")
    command = document.add_paragraph()
    command.paragraph_format.left_indent = Inches(0.25)
    command.paragraph_format.space_after = Pt(8)
    run = command.add_run("python -m pip install -r requirements.txt\npython run_all.py")
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string(NAVY)
    _add_body_paragraph(
        document,
        "Die Messdaten liegen danach unter output/data/, die drei Abbildungen unter output/figures/ und "
        "der automatisch erzeugte Bericht unter output/report/. Die Eingabeparameter sind im Kopf von "
        "src/hopfield_experiment.py dokumentiert.",
    )

    document.add_heading("Quellen", level=1)
    references = [
        "Aufgabensammlung Neuronale Netze, Aufgabe 9, S. 9 (lokale PDF im Arbeitsverzeichnis).",
        "Vorlesungsskript Neuronale Netze, Abschnitte zu Hopfield-Netzen, Energie und Konvergenz, S. 129–144 (lokale PDF).",
        "M. Biehl, The Shallow and the Deep, Abschnitte 1.2–1.4, S. 10–12 (lokale PDF).",
        "J. J. Hopfield (1982), Neural networks and physical systems with emergent collective computational abilities, Proceedings of the National Academy of Sciences 79(8), 2554–2558.",
    ]
    for reference in references:
        paragraph = document.add_paragraph(reference)
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        paragraph.paragraph_format.space_after = Pt(4)

    document.save(docx_path)
    exported_pdf = _export_docx_to_pdf(docx_path, pdf_path)
    return {"docx": str(docx_path), "pdf": str(exported_pdf) if exported_pdf else None}
