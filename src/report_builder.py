from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Iterable, Sequence

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


# Satz nach der verlinkten OVGU-Richtlinie, für eine Facharbeit angepasst.
BODY_FONT = "Times New Roman"
HEADING_FONT = "Arial"
TEXT = "202020"
GRAY = "555555"
GREEN = "80CC28"
LIGHT_GRAY = "B8B8B8"
LIGHT_GREEN = "F2F9E9"
CONTENT_WIDTH_DXA = 9072  # DIN A4 mit 2,5 cm Rand links und rechts


def _set_run_font(run, *, name: str = BODY_FONT, size: float | None = None,
                  bold: bool | None = None, italic: bool | None = None,
                  color: str | None = None) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def _set_style_font(style, *, name: str, size: float, bold: bool = False,
                    italic: bool = False, color: str = TEXT) -> None:
    style.font.name = name
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor.from_string(color)


def _set_top_border(paragraph, color: str = "000000", size: str = "6") -> None:
    properties = paragraph._p.get_or_add_pPr()
    borders = properties.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        properties.append(borders)
    top = borders.find(qn("w:top"))
    if top is None:
        top = OxmlElement("w:top")
        borders.append(top)
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), size)
    top.set(qn("w:space"), "4")
    top.set(qn("w:color"), color)


def _set_page_numbering(section, *, start: int, fmt: str) -> None:
    properties = section._sectPr
    node = properties.find(qn("w:pgNumType"))
    if node is None:
        node = OxmlElement("w:pgNumType")
        properties.append(node)
    node.set(qn("w:start"), str(start))
    node.set(qn("w:fmt"), fmt)


def _add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    _set_run_font(run, size=10, color=TEXT)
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


def _configure_section(section, *, page_number: bool, start: int = 1,
                       fmt: str = "decimal") -> None:
    section.page_width = Inches(8.2677)
    section.page_height = Inches(11.6929)
    section.top_margin = Inches(0.9843)
    section.bottom_margin = Inches(0.7874)
    section.left_margin = Inches(0.9843)
    section.right_margin = Inches(0.9843)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)
    section.is_linked_to_previous = False

    section.header.paragraphs[0].text = ""
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    paragraph.text = ""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    if page_number:
        _set_top_border(paragraph)
        _add_page_field(paragraph)
        _set_page_numbering(section, start=start, fmt=fmt)


def _configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    _set_style_font(normal, name=BODY_FONT, size=11)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    for name, size, before, after in (
        ("Heading 1", 15, 14, 8),
        ("Heading 2", 12, 10, 5),
        ("Heading 3", 11, 8, 4),
    ):
        style = document.styles[name]
        _set_style_font(style, name=HEADING_FONT, size=size, bold=True)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    caption = document.styles["Caption"]
    _set_style_font(caption, name=BODY_FONT, size=10)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(8)
    caption.paragraph_format.keep_together = True


def _add_body_paragraph(document: Document, text: str):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.keep_together = True
    paragraph.add_run(text)
    return paragraph


def _add_centered_paragraph(document: Document, text: str, *, size: float,
                            bold: bool = False, italic: bool = False,
                            color: str = TEXT, space_after: float = 6):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(space_after)
    run = paragraph.add_run(text)
    _set_run_font(run, size=size, bold=bold, italic=italic, color=color)
    return paragraph


def _add_table_borders(table, color: str = LIGHT_GRAY, size: str = "4") -> None:
    properties = table._tbl.tblPr
    borders = properties.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        properties.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def _set_cell_margins(cell, top: int = 70, start: int = 90,
                      bottom: int = 70, end: int = 90) -> None:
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
        if row._tr.get_or_add_trPr().find(qn("w:cantSplit")) is None:
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, width in zip(row.cells, widths):
            _set_cell_width(cell, width)
            _set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def _set_cell_text(cell, text: str, *, bold: bool = False, size: float = 10) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(str(text))
    _set_run_font(run, size=size, bold=bold, color=TEXT)


def _add_table(document: Document, headers: Sequence[str], rows: Iterable[Sequence[str]],
               widths: Sequence[int]):
    table = document.add_table(rows=1, cols=len(headers))
    _set_table_geometry(table, widths)
    _add_table_borders(table)
    for cell, header in zip(table.rows[0].cells, headers):
        _set_cell_text(cell, header, bold=True, size=9.5)
        _set_cell_shading(cell, LIGHT_GREEN)
    for values in rows:
        row = table.add_row()
        for cell, value in zip(row.cells, values):
            _set_cell_text(cell, value, size=10)
    _set_table_geometry(table, widths)
    document.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def _set_cell_shading(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), fill)


def _add_caption(document: Document, text: str, *, above: bool = False):
    paragraph = document.add_paragraph(text, style="Caption")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if above else WD_ALIGN_PARAGRAPH.CENTER
    return paragraph


def _add_figure(document: Document, image_path: Path, caption: str, width: float):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    run.add_picture(str(image_path), width=Inches(width))
    _add_caption(document, caption)
    return paragraph


def _add_formula(document: Document, formula: str, number: str):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(6.30), WD_TAB_ALIGNMENT.RIGHT)
    run = paragraph.add_run(formula)
    _set_run_font(run, size=11, italic=True)
    paragraph.add_run("\t")
    run = paragraph.add_run(number)
    _set_run_font(run, size=10)
    return paragraph


def _add_toc_entry(document: Document, label: str, page: int, *, level: int = 0,
                   bold: bool = False):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.28 * level)
    paragraph.paragraph_format.first_line_indent = Inches(-0.28 * level) if level else Inches(0)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(6.30), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    run = paragraph.add_run(label)
    _set_run_font(run, size=11, bold=bold)
    paragraph.add_run("\t")
    run = paragraph.add_run(str(page))
    _set_run_font(run, size=11, bold=bold)
    return paragraph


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
    root_pdf_path = root / "Abgabe_Aufgabe_9_Hopfield.pdf"

    metadata = results["metadata"]
    analysis = results["target_analysis"]
    examples = results["example_cases"]
    paths = results["paths"]

    document = Document()
    _configure_styles(document)

    # Titelblatt. Abschlussarbeits-spezifische Angaben aus der Vorlage entfallen.
    title_section = document.sections[0]
    _configure_section(title_section, page_number=False)
    _add_centered_paragraph(document, "Otto-von-Guericke-Universität Magdeburg", size=14, space_after=3)
    _add_centered_paragraph(document, "Fakultät für Elektrotechnik und Informationstechnik", size=13, space_after=20)
    _add_centered_paragraph(document, "Facharbeit", size=23, space_after=16)

    logo_path = root / "assets" / "ovgu_logo_fakultaetsfarbe.png"
    if logo_path.exists():
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(24)
        paragraph.add_run().add_picture(str(logo_path), width=Inches(3.45))

    _add_centered_paragraph(document, "Hopfield-Netz: Rekonstruktion gestörter Binärbilder", size=17, space_after=8)
    _add_centered_paragraph(document, "Aufgabe 9 im Kurs Künstliche Neuronale Netze", size=12, italic=True, color=GRAY, space_after=34)

    for label, value in (
        ("erstellt im", "Sommersemester 2026"),
        ("von", "Name 1 | Name 2 | Name 3  (vor Abgabe ersetzen)"),
        ("Datum", "____________________"),
    ):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(1.0)
        paragraph.paragraph_format.space_after = Pt(5)
        paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(2.05), WD_TAB_ALIGNMENT.LEFT)
        run = paragraph.add_run(f"{label}:\t")
        _set_run_font(run, size=11)
        run = paragraph.add_run(value)
        _set_run_font(run, size=11)

    # Kurzreferat auf römisch nummerierter Seite.
    front_section = document.add_section(WD_SECTION_START.NEW_PAGE)
    _configure_section(front_section, page_number=True, start=1, fmt="lowerRoman")
    document.add_heading("Kurzreferat", level=1)
    _add_body_paragraph(
        document,
        "In dieser Facharbeit wird untersucht, wie gut ein Hopfield-Netz ein gestörtes, gespeichertes "
        "20 × 20-Binärbild rekonstruieren kann. Dazu werden ein markantes H als Zielmuster und 19 "
        "ausgeglichene Zufallsmuster verwendet. Verglichen werden Netze mit 5, 10, 15 und 20 gespeicherten "
        "Mustern. Die Störung wird bis 50 % gesteigert und für jede Stufe in 20 Versuchen geprüft. Für die "
        "verwendete Datenbasis liegen die robusten Rekonstruktionsschwellen bei 45 %, 44 %, 40 % und 39 %; "
        "die möglichen Schwellen liegen bei 49 %, 46 %, 44 % und 43 %.",
    )

    # Inhalts-, Abbildungs- und Tabellenverzeichnis mit arabischer Zählung ab dem Inhaltsverzeichnis.
    body_section = document.add_section(WD_SECTION_START.NEW_PAGE)
    _configure_section(body_section, page_number=True, start=1, fmt="decimal")
    document.add_heading("Inhaltsverzeichnis", level=1)
    _add_toc_entry(document, "Abbildungsverzeichnis", 2)
    _add_toc_entry(document, "Tabellenverzeichnis", 3)
    _add_toc_entry(document, "1 Einleitung", 4, bold=True)
    _add_toc_entry(document, "2 Grundlagen und Vorgehen", 4, bold=True)
    _add_toc_entry(document, "2.1 Das Hopfield-Netz", 4, level=1)
    _add_toc_entry(document, "2.2 Fragestellung", 4, level=1)
    _add_toc_entry(document, "3 Durchführung", 5, bold=True)
    _add_toc_entry(document, "3.1 Datensatz", 5, level=1)
    _add_toc_entry(document, "3.2 Störung und Messung", 5, level=1)
    _add_toc_entry(document, "4 Ergebnisse", 6, bold=True)
    _add_toc_entry(document, "4.1 Trefferquote und Schwellenwerte", 6, level=1)
    _add_toc_entry(document, "4.2 Beispielrekonstruktionen", 7, level=1)
    _add_toc_entry(document, "5 Einordnung und Grenzen", 8, bold=True)
    _add_toc_entry(document, "6 Zusammenfassung und Reproduzierbarkeit", 9, bold=True)
    _add_toc_entry(document, "Literaturverzeichnis", 10, bold=True)

    document.add_page_break()
    document.add_heading("Abbildungsverzeichnis", level=1)
    _add_toc_entry(document, "Abbildung 1: Verwendeter Datensatz", 5)
    _add_toc_entry(document, "Abbildung 2: Exakte Trefferquote des Zielmusters", 6)
    _add_toc_entry(document, "Abbildung 3: Beispielrekonstruktionen von P01", 7)

    document.add_page_break()
    document.add_heading("Tabellenverzeichnis", level=1)
    _add_toc_entry(document, "Tabelle 1: Zusammenfassung der Messwerte", 6)

    # Haupttext: Die Einleitung und die Grundlagen bilden gemeinsam den ersten Textabschnitt.
    document.add_page_break()
    document.add_heading("1 Einleitung", level=1)
    _add_body_paragraph(
        document,
        "In der vorliegenden Arbeit wird ein Hopfield-Netz untersucht, das ein gestörtes Binärbild wieder "
        "in Richtung eines gespeicherten Musters entwickeln soll. Die Aufgabenstellung sieht vor, 20 Bilder "
        "mit jeweils 20 × 20 Pixeln zu erzeugen, zunächst ungefähr zehn davon zu speichern und anschließend "
        "ein markantes Bild durch das Invertieren einzelner Pixel zu stören [1]. Danach wird betrachtet, bis "
        "zu welchem Störungsgrad das Bild noch rekonstruiert werden kann. Zusätzlich wird die Anzahl der "
        "gespeicherten Muster variiert.",
    )
    _add_body_paragraph(
        document,
        "Der Schwerpunkt liegt dabei auf einer überschaubaren Umsetzung der im Kurs behandelten Grundidee. "
        "Die einzelnen Festlegungen werden deshalb so beschrieben, dass der Aufbau des Netzes und die "
        "anschließende Auswertung nachvollziehbar bleiben.",
    )

    document.add_heading("2 Grundlagen und Vorgehen", level=1)
    document.add_heading("2.1 Das Hopfield-Netz", level=2)
    _add_body_paragraph(
        document,
        "Ein Hopfield-Netz besteht aus miteinander verbundenen Neuronen, deren Zustände hier bipolar mit −1 "
        "und +1 beschrieben werden. Die Muster werden in der Gewichtsmatrix gespeichert. Für P gespeicherte "
        "Muster X wird die Hebb-Matrix nach [2, S. 129–144] und [3, S. 10–12] gebildet:",
    )
    _add_formula(document, "W = (1/P) · XᵀX,    wᵢᵢ = 0", "(2.1)")
    _add_body_paragraph(
        document,
        "Anschließend werden die Diagonaleinträge wᵢᵢ auf null gesetzt. Bei der Rekonstruktion wird jeweils "
        "ein Neuron nach dem Vorzeichen seines Feldes aktualisiert. Bei einem Feld von null bleibt der bisherige "
        "Zustand erhalten. Für diese Untersuchung werden die Neuronen nacheinander und immer in derselben "
        "Reihenfolge aktualisiert. Ein Durchlauf endet, wenn sich kein Zustand mehr ändert; höchstens "
        f"{metadata['max_sweeps']} vollständige Durchläufe werden zugelassen [2, S. 129–144].",
    )
    document.add_heading("2.2 Fragestellung", level=2)
    _add_body_paragraph(
        document,
        "Untersucht wird, wie stark das Zielmuster P01 gestört werden kann, bevor die exakte Rekonstruktion "
        "nicht mehr zuverlässig gelingt. Dafür werden Netze mit 5, 10, 15 und 20 gespeicherten Mustern "
        "verglichen. Die Musteranzahl wird damit als einzige systematisch veränderte Netzgröße betrachtet.",
    )

    document.add_page_break()
    document.add_heading("3 Durchführung", level=1)
    document.add_heading("3.1 Datensatz", level=2)
    _add_body_paragraph(
        document,
        "Als Zielmuster wurde P01 gewählt. Es stellt ein symmetrisches H dar und enthält genau 200 positive "
        "und 200 negative Pixel. Die übrigen 19 Muster werden mit dem Zufallsstart "
        f"{metadata['seed']} erzeugt. Auch sie sind ausgeglichen; außerdem wird ein neues Muster nur dann "
        "übernommen, wenn seine normierte Korrelation zu den bereits verwendeten Mustern höchstens "
        f"{metadata['max_pattern_correlation']:.2f} beträgt. P01 gehört selbst zu den gespeicherten Mustern.",
    )
    dataset_path = root / paths["dataset_grid"]
    _add_figure(document, dataset_path, "Abbildung 1: Verwendeter Datensatz. P01 ist das Zielmuster.", 3.90)
    document.add_heading("3.2 Störung und Messung", level=2)
    _add_body_paragraph(
        document,
        f"Das Zielmuster wird zwischen {metadata['noise_levels'][0]} und {metadata['noise_levels'][-1]} % "
        "gestört. Die Stufen werden in 1-%-Schritten durchlaufen; bei 400 Pixeln entsprechen vier "
        "invertierte Pixel einem Prozent. Für jede Stufe werden "
        f"{metadata['target_trials']} Versuche mit jeweils neu gewählten Störpixeln durchgeführt. Nach dem "
        "Recall wird die Ausgabe mit dem ursprünglichen P01 verglichen. Ein Versuch zählt nur dann als Treffer, "
        "wenn alle 400 Pixel übereinstimmen.",
    )
    _add_body_paragraph(
        document,
        "Für die Auswertung werden zwei Schwellen angegeben. Die mögliche Schwelle ist die letzte "
        "zusammenhängende Störstufe, bei der wenigstens ein exakter Treffer auftritt. Als robuste Schwelle "
        "wird die letzte zusammenhängende Stufe mit mindestens 50 % exakten Treffern bezeichnet. Beide Werte "
        "gelten nur für diesen Datensatz und die beschriebene Versuchsanordnung.",
    )

    document.add_page_break()
    document.add_heading("4 Ergebnisse", level=1)
    document.add_heading("4.1 Trefferquote und Schwellenwerte", level=2)
    _add_body_paragraph(
        document,
        "Die Ergebnisse zeigen zunächst, dass das Zielmuster bei einer Störung von 20 % in allen vier "
        "Netzgrößen in allen Versuchen exakt rekonstruiert wurde. Bei 40 % Störung wird der Einfluss der "
        "Musteranzahl deutlicher: Während das Netz mit fünf Mustern noch in allen Versuchen trifft, sinkt die "
        "Trefferquote bei 20 gespeicherten Mustern auf 45 %.",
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
    _add_caption(document, "Tabelle 1: Zusammenfassung der Messwerte.", above=True)
    _add_table(
        document,
        ["Muster", "robuste\nSchwelle", "mögliche\nSchwelle", "Treffer\n20 %", "Treffer\n40 %", "Fixpunkte"],
        threshold_rows,
        [1000, 1450, 1450, 1680, 1680, 1812],
    )
    _add_body_paragraph(
        document,
        "Die robuste Schwelle liegt je nach Netzgröße bei 45 %, 44 %, 40 % beziehungsweise 39 %. Die "
        "möglichen Schwellen liegen bei 49 %, 46 %, 44 % und 43 %. Die Werte fallen in dieser konkreten "
        "Reihe nicht streng monoton. Das lässt sich dadurch erklären, dass nicht nur die Musteranzahl, sondern "
        "auch die jeweils gespeicherten Zufallsmuster die Gewichtsmatrix beeinflussen.",
    )
    chart_path = root / paths["target_chart"]
    _add_figure(document, chart_path, "Abbildung 2: Exakte Trefferquote des Zielmusters in Abhängigkeit von der Störung.", 4.60)

    document.add_page_break()
    document.add_heading("4.2 Beispielrekonstruktionen", level=2)
    _add_body_paragraph(
        document,
        "Die Abbildung zeigt das Original, vier gestörte Eingaben und die jeweilige Rekonstruktion für das "
        "Netz mit zehn gespeicherten Mustern. Sie verwendet eine feste Reihenfolge der Störpixel und dient "
        "daher als anschauliches Einzelbeispiel. Die Schwellenwerte aus Tabelle 1 beruhen dagegen auf "
        f"{metadata['target_trials']} verschiedenen Versuchen je Störstufe.",
    )
    examples_path = root / paths["reconstruction_examples"]
    _add_figure(document, examples_path, "Abbildung 3: Beispielrekonstruktionen von P01 im 10er-Netz.", 5.35)
    final_example = next(case for case in examples if case["noise_percent"] == 50)
    _add_body_paragraph(
        document,
        "Im gezeigten Einzelbeispiel gelingt die Rekonstruktion bis 40 % noch exakt. Bei 50 % Störung "
        f"wird das ursprüngliche Muster nicht mehr exakt erreicht; die Bildähnlichkeit beträgt "
        f"{_format_similarity(final_example['similarity_percent'])}.",
    )

    document.add_page_break()
    document.add_heading("5 Einordnung und Grenzen", level=1)
    _add_body_paragraph(
        document,
        "Die Untersuchung verwendet synthetische Binärmuster, ein einziges Zielmuster und zufällig gewählte "
        "Pixelinvertierungen. Damit wird der grundsätzliche Ablauf der Rekonstruktion sichtbar, aber nur ein "
        "kleiner Ausschnitt möglicher Eingaben untersucht. Auch die 20 Versuche pro Störstufe reichen für eine "
        "übersichtliche Kursauswertung aus, erlauben aber keine umfassende statistische Aussage.",
    )
    _add_body_paragraph(
        document,
        "Die Ergebnisse zeigen außerdem, dass die gespeicherte Musteranzahl allein nicht jede Veränderung der "
        "Schwelle erklärt. Bei unterschiedlichen Zufallsmustern können sich die Gewichte und damit die "
        "Einzugsbereiche der gespeicherten Zustände verändern. Die Zahlen sind deshalb als Ergebnis dieser "
        "konkreten Datenbasis zu lesen.",
    )

    document.add_page_break()
    document.add_heading("6 Zusammenfassung und Reproduzierbarkeit", level=1)
    _add_body_paragraph(
        document,
        "Für die gewählte Datenbasis kann das Hopfield-Netz das markante Zielmuster auch bei deutlicher "
        "Pixelstörung noch rekonstruieren. Im 10er-Netz liegt die robuste Schwelle bei 44 % und die mögliche "
        "Schwelle bei 46 %. Die Untersuchung bestätigt damit die Grundidee: Ein gestörtes Muster kann in einen "
        "gespeicherten Zustand zurückfallen. Gleichzeitig machen die unterschiedlichen Schwellen der vier Netze "
        "deutlich, dass die konkrete Musterwahl einen wesentlichen Einfluss hat.",
    )
    _add_body_paragraph(document, "Die Ergebnisse lassen sich aus dem Projektverzeichnis mit den folgenden Befehlen erneut erzeugen:")
    command = document.add_paragraph()
    command.alignment = WD_ALIGN_PARAGRAPH.LEFT
    command.paragraph_format.left_indent = Inches(0.3)
    command.paragraph_format.space_after = Pt(9)
    run = command.add_run("python -m pip install -r requirements.txt\npython run_all.py")
    _set_run_font(run, name="Courier New", size=10)
    _add_body_paragraph(
        document,
        "Die Messdaten werden unter output/data/ und die Abbildungen unter output/figures/ abgelegt. Die "
        "Facharbeit wird als DOCX und PDF unter output/report/ gespeichert; zusätzlich liegt die PDF-Fassung "
        "im Projektstammverzeichnis. Die zentralen Parameter stehen am Anfang von src/hopfield_experiment.py.",
    )

    document.add_page_break()
    document.add_heading("Literaturverzeichnis", level=1)
    references = [
        "[1] Aufgabensammlung Neuronale Netze, Aufgabe 9, S. 9 (lokale PDF im Arbeitsverzeichnis).",
        "[2] Vorlesungsskript Neuronale Netze, Abschnitte zu Hopfield-Netzen, Energie und Konvergenz, S. 129–144 (lokale PDF).",
        "[3] M. Biehl, The Shallow and the Deep, Abschnitte 1.2–1.4, S. 10–12 (lokale PDF).",
        "[4] J. J. Hopfield (1982), Neural networks and physical systems with emergent collective computational abilities, Proceedings of the National Academy of Sciences 79(8), 2554–2558.",
    ]
    for reference in references:
        paragraph = document.add_paragraph(reference)
        paragraph.paragraph_format.left_indent = Inches(0.28)
        paragraph.paragraph_format.first_line_indent = Inches(-0.28)
        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_after = Pt(6)

    document.save(docx_path)
    exported_pdf = _export_docx_to_pdf(docx_path, pdf_path)
    if exported_pdf:
        shutil.copy2(exported_pdf, root_pdf_path)
    return {
        "docx": str(docx_path),
        "pdf": str(exported_pdf) if exported_pdf else None,
        "root_pdf": str(root_pdf_path) if exported_pdf else None,
    }
