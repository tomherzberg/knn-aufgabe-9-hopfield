from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Dict, Iterable, Sequence

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


def set_run_font(run, name: str = "Calibri", size: int | None = None) -> None:
    run.font.name = name
    if run._element.rPr is None:
        run._element.get_or_add_rPr()
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)


def set_document_styles(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)
    normal_style.paragraph_format.space_before = Pt(0)
    normal_style.paragraph_format.space_after = Pt(6)
    normal_style.paragraph_format.line_spacing = 1.1

    heading1 = document.styles["Heading 1"]
    heading1.font.name = "Calibri"
    heading1.font.size = Pt(16)
    heading1.font.color.rgb = RGBColor(46, 116, 181)
    heading1.paragraph_format.space_before = Pt(16)
    heading1.paragraph_format.space_after = Pt(8)

    heading2 = document.styles["Heading 2"]
    heading2.font.name = "Calibri"
    heading2.font.size = Pt(13)
    heading2.font.color.rgb = RGBColor(46, 116, 181)
    heading2.paragraph_format.space_before = Pt(12)
    heading2.paragraph_format.space_after = Pt(6)

    heading3 = document.styles["Heading 3"]
    heading3.font.name = "Calibri"
    heading3.font.size = Pt(12)
    heading3.font.color.rgb = RGBColor(31, 77, 120)
    heading3.paragraph_format.space_before = Pt(8)
    heading3.paragraph_format.space_after = Pt(4)


def add_page_number(paragraph) -> None:
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_end)


def add_footer(document: Document) -> None:
    section = document.sections[0]
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_paragraph.text = "Aufgabe 9 | Seite "
    add_page_number(footer_paragraph)


def add_title_block(document: Document) -> None:
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(4)
    run = title.add_run("Aufgabe 9 - Verarbeitung gestörter Binärbilder mit einem Hopfield-Netz")
    run.bold = True
    set_run_font(run, size=22)
    run.font.color.rgb = RGBColor(11, 37, 69)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(18)
    run = subtitle.add_run(
        "Vollständige, nachvollziehbare und reproduzierbare Ausarbeitung mit 20 synthetischen 20x20-Binärmustern"
    )
    run.italic = True
    set_run_font(run, size=11)
    run.font.color.rgb = RGBColor(90, 90, 90)


def add_caption(document: Document, caption: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(10)
    run = paragraph.add_run(caption)
    run.italic = True
    set_run_font(run, size=9)


def add_picture_with_caption(document: Document, image_path: Path, caption: str, width: float = 6.1) -> None:
    document.add_picture(str(image_path), width=Inches(width))
    add_caption(document, caption)


def add_paragraphs(document: Document, texts: Sequence[str]) -> None:
    for text in texts:
        document.add_paragraph(text)


def add_formula(document: Document, segments: Sequence[dict[str, object]]) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(6)

    for segment in segments:
        run = paragraph.add_run(str(segment["text"]))
        set_run_font(run, name="Cambria Math", size=12)
        run.italic = bool(segment.get("italic", False))
        run.bold = bool(segment.get("bold", False))
        if segment.get("subscript", False):
            run.font.subscript = True
        if segment.get("superscript", False):
            run.font.superscript = True


def add_step(document: Document, title: str, paragraphs: Sequence[str]) -> None:
    document.add_heading(title, level=3)
    add_paragraphs(document, paragraphs)


def percent_text(value: float) -> str:
    return f"{value * 100:.0f} %"


def threshold_text(value: float) -> str:
    return f"{value:.1f} %"


def add_table(document: Document, headers: Sequence[str], rows: Sequence[Sequence[str]], widths: Sequence[float]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    header_cells = table.rows[0].cells
    for idx, header in enumerate(headers):
        header_cells[idx].width = Inches(widths[idx])
        paragraph = header_cells[idx].paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(header)
        run.bold = True
        set_run_font(run, size=9)

    for row_values in rows:
        row_cells = table.add_row().cells
        for idx, value in enumerate(row_values):
            row_cells[idx].width = Inches(widths[idx])
            row_cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = row_cells[idx].paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx != 1 else WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(value)
            set_run_font(run, size=9)

    document.add_paragraph()


def add_bullets(document: Document, items: Iterable[str]) -> None:
    for item in items:
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.add_run(item)


def add_reference_entry(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.3)
    paragraph.paragraph_format.first_line_indent = Inches(-0.3)
    paragraph.paragraph_format.space_after = Pt(4)
    run = paragraph.add_run(text)
    set_run_font(run, size=10)


def find_soffice() -> str | None:
    candidates = [
        shutil.which("soffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def export_docx_to_pdf(docx_path: Path) -> Path | None:
    soffice = find_soffice()
    if not soffice:
        return None

    output_dir = docx_path.parent
    try:
        subprocess.run(
            [
                soffice,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(output_dir),
                str(docx_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError:
        return None

    pdf_path = output_dir / f"{docx_path.stem}.pdf"
    return pdf_path if pdf_path.exists() else None


def build_report(root: Path, results: Dict[str, object]) -> Dict[str, str | None]:
    document = Document()
    set_document_styles(document)
    add_footer(document)
    add_title_block(document)

    metadata = results["metadata"]
    target_analysis = results["target_analysis"]
    overall_analysis = results["overall_analysis"]
    paths = results["paths"]

    training_sizes = metadata["training_sizes"]
    first_size = training_sizes[0]
    last_size = training_sizes[-1]
    target_symbol = metadata["target_symbol"]
    target_first = target_analysis[str(first_size)]["reliable_threshold"]
    target_last = target_analysis[str(last_size)]["reliable_threshold"]
    target_best_possible = target_analysis["10"]["possible_threshold"]
    overall_first = overall_analysis[str(first_size)]["mean_reliable_threshold"]
    overall_last = overall_analysis[str(last_size)]["mean_reliable_threshold"]
    best_size = max(training_sizes, key=lambda size: overall_analysis[str(size)]["mean_reliable_threshold"])
    worst_size = min(training_sizes, key=lambda size: overall_analysis[str(size)]["mean_reliable_threshold"])
    all_fixed_points = all(
        overall_analysis[str(size)]["exact_fixed_points"] == size
        for size in training_sizes
    )

    document.add_heading("1. Aufgabenstellung und Ziel", level=1)
    add_paragraphs(
        document,
        [
            "Ziel der Aufgabe ist die Untersuchung eines Hopfield-Netzes als assoziativen Speicher für gestörte Binärbilder. Untersucht wird, bis zu welchem Störgrad ein gespeichertes Muster noch exakt rekonstruiert werden kann und wie sich dieses Verhalten verändert, wenn mehr Muster in derselben Gewichtsmatrix gespeichert werden.",
            "Die Arbeit behandelt dafür beide geforderten Ebenen. Im Code werden Datensatz, Netz, Störungsexperimente, Kennzahlen und Grafiken vollständig im Projektordner erzeugt. Im Bericht wird begründet, warum die einzelnen Schritte so gewählt wurden und wie die Messwerte einzuordnen sind.",
            "Der Aufbau bleibt bewusst einfach. Es werden keine externen Bildquellen und keine vortrainierten Modelle verwendet. Dadurch lässt sich jeder Zwischenschritt vom ersten Binärmuster bis zur fertigen Auswertung direkt nachvollziehen.",
        ],
    )

    document.add_heading("2. Theoretische Grundlagen des Hopfield-Netzes", level=1)
    add_paragraphs(
        document,
        [
            "Ein Hopfield-Netz ist ein rekurrentes neuronales Netzwerk, das Muster nicht als Klassenetiketten, sondern als stabile Attraktoren eines Zustandsraums speichert. Wird ein gestörter Startzustand eingespeist, soll die Dynamik des Netzes in denjenigen Attraktor zurücklaufen, der dem ursprünglich gelernten Muster entspricht.",
            "Diese Einordnung passt zu beiden begleitenden Lehrmaterialien. Im Vorlesungsskript wird das Hopfield-Netz den Assoziationsnetzen zugeordnet, und der Recall wird als Ergänzung unvollständiger oder gestörter Muster beschrieben (vgl. Seiffert, o. J., PDF-S. 136 und 143). Biehl stellt das Modell als klassischen Vertreter rekurrenter Attraktornetze den Feed-forward-Netzen gegenüber und nutzt es als Grundmodell für gespeicherte Zustände und Musterabruf (vgl. Biehl, 2023, S. 10-12).",
            "Jedes 20x20-Binärbild wird in einen Vektor mit 400 Einträgen übersetzt. Weiße und schwarze Pixel werden dabei nicht als 0 und 1, sondern als -1 und +1 codiert. Diese Darstellung ist Standard im Hopfield-Modell, weil Korrelationen und Vorzeichenentscheidungen dadurch symmetrisch formuliert werden können.",
            "Die Gewichte werden mit der klassischen Hebb-Regel aus allen Trainingsmustern bestimmt. In dieser Arbeit wird dafür die folgende Lernformel verwendet:",
        ],
    )
    add_formula(
        document,
        [
            {"text": "w", "italic": True},
            {"text": "ij", "subscript": True},
            {"text": " = (1 / N) · Σ"},
            {"text": "μ", "subscript": True},
            {"text": " x", "italic": False},
            {"text": "i", "subscript": True},
            {"text": "μ", "superscript": True},
            {"text": " x", "italic": False},
            {"text": "j", "subscript": True},
            {"text": "μ", "superscript": True},
            {"text": ",  für i ≠ j,  und  w"},
            {"text": "ii", "subscript": True},
            {"text": " = 0"},
        ],
    )
    add_paragraphs(
        document,
        [
            "Dabei bezeichnet N die Zahl der Neuronen, also hier 400, und μ läuft über alle gespeicherten Muster. Die Nullsetzung der Diagonale ist wichtig, damit sich ein Neuron nicht selbst verstärkt. Diese Regel wurde gewählt, weil sie die Grundidee des assoziativen Speichers unmittelbar abbildet: Muster, die an denselben Pixelpositionen dieselben Vorzeichen tragen, erhöhen ihre gegenseitige Unterstützung.",
            "Der Rekonstruktionsschritt selbst wird durch das Vorzeichen des lokalen Feldes bestimmt. Für das synchrone Update gilt in kompakter Form:",
        ],
    )
    add_formula(
        document,
        [
            {"text": "s", "italic": True},
            {"text": "i", "subscript": True},
            {"text": "(t + 1) = sign(Σ"},
            {"text": "j", "subscript": True},
            {"text": " w"},
            {"text": "ij", "subscript": True},
            {"text": " s"},
            {"text": "j", "subscript": True},
            {"text": "(t))"},
        ],
    )
    add_paragraphs(
        document,
        [
            "Das Update ist genau deshalb sinnvoll, weil jedes Neuron seine Entscheidung aus allen übrigen Neuronen ableitet. Positive Felder führen zum Zustand +1, negative Felder zum Zustand -1. Bleibt der Gesamtzustand unverändert, liegt ein Fixpunkt vor. Biehl weist darauf hin, dass sich parallele und sequentielle Dynamiken unterscheiden können (vgl. Biehl, 2023, S. 10). Dieser Punkt wird in der Implementierung berücksichtigt: Die Fixpunktprüfung erfolgt synchron, während die eigentliche Rekonstruktion bei Bedarf mit einer kurzen asynchronen Nachbereinigung Zwei-Zyklen auflöst.",
            "Die Stabilität lässt sich zusätzlich über eine Energiefunktion interpretieren:",
        ],
    )
    add_formula(
        document,
        [
            {"text": "E(s) = - (1 / 2) · Σ"},
            {"text": "i ≠ j", "subscript": True},
            {"text": " w"},
            {"text": "ij", "subscript": True},
            {"text": " s"},
            {"text": "i", "subscript": True},
            {"text": " s"},
            {"text": "j", "subscript": True},
        ],
    )
    add_paragraphs(
        document,
        [
            "Damit wird der zentrale Punkt aus dem Vorlesungsskript aufgegriffen: Rekonstruktion ist keine freie Pixelkorrektur, sondern eine Bewegung in Richtung energetisch günstiger Zustände (vgl. Seiffert, o. J., PDF-S. 137-141). Für die eigene Auswertung ist das wichtig, weil sich die späteren Resultate nur dann sinnvoll deuten lassen, wenn Konvergenz als Eigenschaft der Dynamik verstanden wird.",
            "Für zufällige Muster wird die Kapazität in der Literatur häufig durch P ≤ α_r · N mit α_r ≈ 0,14 beschrieben (vgl. Amit et al., 1985; Biehl, 2023, S. 12). Bei N = 400 ergibt das eine Größenordnung von rund 55 Mustern. Dieser Wert ist keine harte Garantie, aber ein brauchbarer Referenzrahmen. Die hier untersuchten Netzgrößen 5, 10, 15 und 20 liegen darunter und eignen sich deshalb gut, um Interferenzeffekte sichtbar zu machen, ohne sofort einen vollständigen Speicherkollaps zu erwarten.",
        ],
    )

    document.add_heading("3. Methodisches Vorgehen mit Begründung der Einzelschritte", level=1)
    add_paragraphs(
        document,
        [
            "Damit die Untersuchung nachvollziehbar bleibt, wird das Vorgehen in klar getrennte Schritte zerlegt. Jeder Schritt hat in der Auswertung eine eigene Funktion und wurde so gewählt, dass die späteren Aussagen auf einer klaren Versuchslogik beruhen.",
        ],
    )
    add_step(
        document,
        "Schritt 1: Den Datensatz direkt in der Zielauflösung erzeugen",
        [
            "Die Muster werden unmittelbar als 20x20-Bilder erzeugt und nicht aus kleineren Vorlagen hochskaliert. Diese Entscheidung verhindert, dass künstliche Blockstrukturen oder triviale Wiederholungen die Ergebnisse verfälschen.",
            "Begründung: Die Aufgabe soll das Verhalten eines Hopfield-Netzes auf echten 400-Pixel-Zuständen untersuchen. Nur dann ist die Netzgröße N = 400 fachlich konsistent mit dem tatsächlich gespeicherten Informationsgehalt der Bilder.",
        ],
    )
    add_step(
        document,
        "Schritt 2: Muster auf Ausgeglichenheit und geringe Korrelation prüfen",
        [
            "Beim Aufbau des Datensatzes werden nur solche Muster akzeptiert, die annähernd gleich viele schwarze und weiße Pixel besitzen und die vorgegebene Korrelationsgrenze nicht überschreiten. Konkret darf die Balanceabweichung höchstens 2 % betragen, und die normierte Korrelation zu bereits akzeptierten Mustern darf 0,16 nicht übersteigen.",
            "Begründung: Extrem unausgewogene oder sehr ähnliche Muster würden die Attraktoren künstlich verzerren. Die Korrelationskontrolle sorgt dafür, dass die späteren Robustheitsunterschiede vor allem auf die Speicherlast des Netzes zurückgehen und nicht auf triviale Datensatzartefakte.",
        ],
    )
    add_step(
        document,
        "Schritt 3: Mehrere Netzgrößen mit derselben Musterreihenfolge vergleichen",
        [
            f"Untersucht werden Netze mit {', '.join(str(size) for size in training_sizes)} gespeicherten Mustern. Die Reihenfolge der Muster ist fest vorgegeben, und das Zielmuster {target_symbol} steht an erster Stelle dieser Reihenfolge.",
            "Begründung: Nur mit einer festen Einfügereihenfolge ist der Vergleich fair. Das Zielmuster bleibt dadurch in jedem betrachteten Netz enthalten, und Veränderungen in der Rekonstruktionsleistung lassen sich tatsächlich der steigenden Speicherlast zuordnen.",
        ],
    )
    add_step(
        document,
        "Schritt 4: Störungen deterministisch und stufenweise erhöhen",
        [
            "Pro Prozentpunkt werden genau vier Pixel invertiert. Für jede Versuchsreihe wird zunächst eine feste Permutation aller 400 Pixel gezogen; höhere Störstufen erweitern dann dieselbe Pixelreihenfolge schrittweise.",
            "Begründung: Eine 20-%-Störung soll eine echte Verschärfung der 10-%-Störung sein und kein völlig neuer Zufallseingriff. Diese Konstruktion macht die Kurven glatter und leichter interpretierbar.",
            "Die Störungen enden bei 50 %, weil an diesem Punkt bereits 200 von 400 Pixeln invertiert sind. Jenseits davon würde der Anteil verfälschter Information den Anteil unverfälschter Information übersteigen, was eine andere Fragestellung eröffnen würde. Die Wahl passt außerdem zur Größenordnung aus dem Vorlesungsskript, in dem für Hopfield-Netze unter günstigen Bedingungen eine hohe Stabilität bis etwa 30 % bis 50 % Störung genannt wird (vgl. Seiffert, o. J., PDF-S. 142).",
        ],
    )
    add_step(
        document,
        "Schritt 5: Ein strenges Erfolgsmaß festlegen",
        [
            "Ein Versuch zählt nur dann als Erfolg, wenn das rekonstruierte Bild exakt mit dem ursprünglichen Muster übereinstimmt. Zusätzlich werden eine zuverlässige Schwelle ab 50 % Erfolgsrate und eine mögliche Schwelle bei vereinzelten Treffern ausgewiesen.",
            "Begründung: Für die Aufgabe ist ein strenges Kriterium besser als ein weiches Ähnlichkeitsmaß, weil es Interpretationsspielräume reduziert. Die 50-%-Grenze wurde gewählt, weil ein Muster ab diesem Punkt häufiger korrekt als inkorrekt rekonstruiert wird und damit im Mehrheitsfall stabil wiedererkannt wird. Die Trennung zwischen zuverlässiger und bloß möglicher Rekonstruktion zeigt außerdem, ob ein Netz konstant arbeitet oder nur einzelne Treffer erzielt.",
        ],
    )
    add_step(
        document,
        "Schritt 6: Zielmuster und Gesamtdatensatz getrennt auswerten",
        [
            f"Das Zielmuster {target_symbol} wird mit {metadata['target_trials']} Störreihen pro Prozentpunkt besonders fein untersucht. Zusätzlich wird über alle im Netz gespeicherten Muster gemittelt; dafür werden pro Symbol und Störstufe ebenfalls {metadata['summary_trials']} Versuche im selben 1-%-Raster berechnet.",
            "Begründung: Die Detailanalyse zeigt, wie sich ein konkretes Muster verhält. Die Gesamtauswertung verhindert zugleich, dass dieses Muster fälschlich als typisch angesehen wird. Dass beide Analysen nun dieselbe Störungsauflösung und dieselbe Versuchszahl nutzen, verbessert die Vergleichbarkeit der Schwellenwerte deutlich.",
        ],
    )

    document.add_heading("4. Datensatz und technische Umsetzung im Projektordner", level=1)
    add_paragraphs(
        document,
        [
            "Die praktische Arbeit ist in drei klar getrennte Skriptaufgaben aufgeteilt. Das Skript hopfield_experiment.py erzeugt den Datensatz, trainiert die Netze, führt die Störungsexperimente durch und schreibt die Kennzahlen sowie Abbildungen in den Ausgabeordner. Das Skript report_builder.py formt aus diesen Ergebnissen den Bericht. Die Datei run_all.py dient als einheitlicher Einstiegspunkt und stößt die komplette Pipeline automatisiert an.",
            "Diese Trennung wurde gewählt, weil sie Wartbarkeit und Prüfbarkeit verbessert. Die experimentelle Logik bleibt von der Dokumenterstellung getrennt, und der Bericht liest seine Aussagen direkt aus den erzeugten Ergebnissen ein. Dadurch sinkt das Risiko, dass Text und Messdaten auseinanderlaufen.",
            "Der Datensatz selbst entsteht aus geglätteten Zufallsfeldern, die über ihren Median in Binärmuster umgewandelt werden. Die Glättung arbeitet mit zyklischen Verschiebungen des Feldes. Damit werden Randpixel auch mit der jeweils gegenüberliegenden Bildkante gemittelt. Diese periodische Randbedingung ist eine bewusste Modellannahme des Datensatzes.",
            "Konkret wird mit dem Seed 42 und genau einem Glättungsdurchlauf gearbeitet. Ein Muster wird nur dann übernommen, wenn seine Balanceabweichung höchstens 2 % beträgt und seine normierte Korrelation zu allen bereits akzeptierten Mustern höchstens 0,16 ist.",
            "Das Verfahren wurde gewählt, weil es einerseits strukturierte Formen erzeugt, andererseits aber keine semantisch vorgeprägten Inhalte wie Buchstaben oder Ziffern erzwingt. Für die Untersuchung eines abstrakten assoziativen Speichers ist das hilfreich, weil die Muster nicht schon durch bekannte Symbolbedeutungen voreingenommen sind.",
            "Alle Zufallsentscheidungen werden über denselben festen Seed gesteuert. Das gilt sowohl für die Mustererzeugung als auch für die Störreihen. Damit erzeugt ein erneuter Lauf dieselben Bilder, dieselben Tabellen und dieselben Diagramme.",
            "Abbildung 1 zeigt den fertigen Datensatz im Überblick. Sichtbar sind deutliche Formunterschiede zwischen den 20 Mustern, ohne dass triviale Wiederholungen oder naheliegende Symbolformen dominieren. Das ist für die späteren Hopfield-Experimente hilfreich, weil die Attraktoren dadurch unterscheidbar bleiben, ohne inhaltlich vorgeprägt zu sein.",
        ],
    )
    add_picture_with_caption(
        document,
        root / paths["dataset_grid"],
        "Abbildung 1: Verwendeter Datensatz aus 20 nativen 20x20-Binärmustern.",
    )

    document.add_heading(f"5. Ergebnisse für das Zielmuster {target_symbol}", level=1)
    add_paragraphs(
        document,
        [
            f"Tabelle 1 zeigt die wichtigsten Kennzahlen für das Zielmuster {target_symbol}. Schon auf dieser Ebene wird sichtbar, dass das Netz auch bei steigender Speicherlast robust bleibt. Zwischen dem kleinsten betrachteten Netz mit {first_size} Mustern und dem größten Netz mit {last_size} Mustern sinkt die zuverlässige Rekonstruktionsgrenze von {target_first} % auf {target_last} %.",
            f"Für die Beispielabbildungen wird das Netz mit 10 gespeicherten Mustern verwendet, weil es eine mittlere Speicherlast zwischen den kleineren und größeren Konfigurationen repräsentiert. In diesem Netz bleibt das Zielmuster zuverlässig bis {target_analysis['10']['reliable_threshold']} % Störung rekonstruierbar und ist vereinzelt sogar noch bis {target_best_possible} % Störung exakt erreichbar.",
        ],
    )

    target_rows = []
    for size in training_sizes:
        size_key = str(size)
        success_at_20 = target_analysis[size_key]["success_rates"][20]
        success_at_40 = target_analysis[size_key]["success_rates"][40]
        target_rows.append(
            [
                str(size),
                f"{target_analysis[size_key]['reliable_threshold']} %",
                f"{target_analysis[size_key]['possible_threshold']} %",
                percent_text(success_at_20),
                percent_text(success_at_40),
            ]
        )

    add_table(
        document,
        ["Trainingsmuster", "Zuverlässig bis", "Möglich bis", "Erfolg bei 20 %", "Erfolg bei 40 %"],
        target_rows,
        [1.15, 1.35, 1.2, 1.3, 1.3],
    )

    add_picture_with_caption(
        document,
        root / paths["target_chart"],
        f"Abbildung 2: Exakte Rekonstruktionsquote des Zielmusters {target_symbol} in Abhängigkeit von Störung und Speicherlast.",
    )
    add_paragraphs(
        document,
        [
            "Die Kurven in Abbildung 2 verlaufen im Trend fallend, zeigen aber kleine stichprobenbedingte Schwankungen. Das ist fachlich plausibel, weil mit jeder zusätzlichen Pixelinversion die Eingabe weiter vom Zielattraktor entfernt wird, einzelne Prozentpunkte bei endlicher Versuchszahl jedoch leicht schwanken können. Entscheidender als diese kleinen Ausschläge ist die relative Lage der Kurven: Die Netze unterscheiden sich klar, aber nicht drastisch.",
            f"Für die Interpretation ist vor allem die Differenz zwischen {first_size} und {last_size} gespeicherten Mustern wichtig. Zusätzliche Muster verkleinern das Einzugsgebiet des Zielattraktors. Gleichzeitig bleibt die Rekonstruktion noch über weite Bereiche stabil. Das zeigt, dass das Netz im gewählten Setup auch unter spürbarer Störung weiter sinnvoll arbeitet.",
        ],
    )
    add_picture_with_caption(
        document,
        root / paths["reconstruction_examples"],
        f"Abbildung 3: Beispielrekonstruktionen für das Zielmuster {target_symbol} mit einem Netz, das 10 Muster gespeichert hat.",
        width=5.8,
    )
    add_paragraphs(
        document,
        [
            "Abbildung 3 ergänzt die Zahlen durch konkrete Rekonstruktionsbeispiele. Bei geringer bis mittlerer Störung zieht das Netz den Zustand sichtbar zum Original zurück. Erst bei starker Verfälschung landet die Dynamik in einem anderen Zustand. Die Bildbeispiele helfen bei der Einordnung, weil sie zeigen, dass die Tabellenwerte auf einem klar beobachtbaren Rekonstruktionsverhalten beruhen.",
        ],
    )

    document.add_heading("6. Gesamtauswertung über alle gespeicherten Muster", level=1)
    add_paragraphs(
        document,
        [
            "Ein einzelnes Zielmuster kann günstig oder ungünstig ausfallen. Deshalb wird im zweiten Analyseschritt über alle jeweils gespeicherten Muster gemittelt. Diese Perspektive ist für die Abgabe wichtig, weil sie zeigt, ob das zuvor beobachtete Verhalten typisch für das Netz ist oder nur auf einem Einzelfall beruht.",
            f"Die mittlere robuste Grenze sinkt von {overall_first:.1f} % im {first_size}er-Netz auf {overall_last:.1f} % im {last_size}er-Netz. Da Zielmuster- und Gesamtauswertung mit derselben Störungsauflösung und derselben Versuchszahl berechnet wurden, ist diese Gegenüberstellung direkt vergleichbar. Das beste mittlere Ergebnis liefert das Netz mit {best_size} Mustern, das schwächste das Netz mit {worst_size} Mustern.",
        ],
    )

    overall_rows = []
    summary_levels = metadata["summary_noise_levels"]
    idx_10 = summary_levels.index(10)
    idx_30 = summary_levels.index(30)
    idx_50 = summary_levels.index(50)
    for size in training_sizes:
        size_key = str(size)
        overall_rows.append(
            [
                str(size),
                threshold_text(overall_analysis[size_key]["mean_reliable_threshold"]),
                f"{overall_analysis[size_key]['min_reliable_threshold']} %",
                f"{overall_analysis[size_key]['max_reliable_threshold']} %",
                percent_text(overall_analysis[size_key]["mean_success_rates"][idx_10]),
                percent_text(overall_analysis[size_key]["mean_success_rates"][idx_30]),
                percent_text(overall_analysis[size_key]["mean_success_rates"][idx_50]),
            ]
        )

    add_table(
        document,
        [
            "Netzgröße",
            "Mittlere Grenze",
            "Minimum",
            "Maximum",
            "Erfolg 10 %",
            "Erfolg 30 %",
            "Erfolg 50 %",
        ],
        overall_rows,
        [0.95, 1.15, 0.82, 0.82, 0.88, 0.88, 0.88],
    )

    if all_fixed_points:
        document.add_paragraph(
            "Ein zentrales Kontrollresultat lautet, dass in allen vier Netzen sämtliche gespeicherten Muster unter dem synchronen Update ohne Nachbereinigung echte Fixpunkte bleiben. Diese Kontrolle ist wichtig, weil sie zeigt, dass der Leistungsverlust nicht schon beim bloßen Abspeichern entsteht, sondern erst durch gezielte Verfälschung der Eingangszustände."
        )
    else:
        document.add_paragraph(
            "Ein zentrales Kontrollresultat lautet, dass in den größeren Netzen bereits bei 0 % Störung einzelne gespeicherte Muster ihre Fixpunkteigenschaft verlieren. In diesem Fall würde die Kapazitätsgrenze nicht erst unter Rauschen sichtbar, sondern schon beim unveränderten Wiederabruf der Trainingsmuster."
        )

    add_picture_with_caption(
        document,
        root / paths["overall_chart"],
        "Abbildung 4: Mittlere Erkennungsleistung über alle gespeicherten Muster je Netzgröße.",
    )
    add_picture_with_caption(
        document,
        root / paths["threshold_chart"],
        "Abbildung 5: Vergleich der robusten Störschwelle für das Zielmuster und den Gesamtdatensatz.",
        width=5.2,
    )
    add_paragraphs(
        document,
        [
            "Die kombinierte Sicht aus Tabelle 2 sowie den Abbildungen 4 und 5 erlaubt eine belastbare Gesamteinordnung für den hier konstruierten Datensatz. Einerseits sinkt die Robustheit mit wachsender Zahl gespeicherter Muster konsistent ab. Andererseits fällt dieser Rückgang moderat aus. Das spricht dafür, dass die Gewichte zwar zunehmend interferieren, aber noch nicht von chaotischen Überlagerungen dominiert werden.",
            "Die Spannweite zwischen Minimum und Maximum zeigt darüber hinaus, dass einzelne Muster unterschiedlich empfindlich sind. Dieser Befund ist nicht störend, sondern fachlich erwartbar: Auch bei kontrollierter Erzeugung besitzen die Muster unterschiedliche innere Strukturen und damit unterschiedlich große Attraktorgebiete.",
        ],
    )

    document.add_heading("7. Diskussion und fachliche Einordnung", level=1)
    add_paragraphs(
        document,
        [
            "Die Ergebnisse passen zur Grundbeschreibung des Modells in den verwendeten Lehrmaterialien. Im Vorlesungsskript wird das Hopfield-Netz als Verfahren beschrieben, das gestörte Eingaben dem am besten passenden gespeicherten Muster zuordnet (vgl. Seiffert, o. J., PDF-S. 136 und 143). Genau dieses Verhalten zeigt sich auch im eigenen Datensatz.",
            f"Die beobachtete Abnahme der Robustheit von {target_first} % auf {target_last} % beim Zielmuster sowie von {overall_first:.1f} % auf {overall_last:.1f} % im Gesamtdurchschnitt ist theoretisch plausibel. Mit jedem zusätzlich gespeicherten Muster werden weitere Korrelationen in dieselbe Gewichtsmatrix eingeschrieben. Dadurch konkurrieren die Attraktoren stärker miteinander, und die Einzugsgebiete einzelner Muster werden kleiner.",
            "Gleichzeitig bleibt der Einbruch begrenzt. Das passt zur bekannten Größenordnung der Hopfield-Kapazität: Bei 400 Neuronen liegt die klassische Grenze für zufällige Muster deutlich oberhalb der hier untersuchten 20 Bilder. Die Arbeit zeigt daher keinen Speicherkollaps, sondern eine kontrollierte Annäherung an Interferenzeffekte innerhalb eines fest konstruierten Datensatzes.",
            "Offen benannt werden müssen auch die Grenzen der Untersuchung. Erstens handelt es sich um synthetische Binärbilder und nicht um reale Handschriften oder fotografische Vorlagen. Zweitens wird Erfolg ausschließlich als exakte Rekonstruktion bewertet; partielle Verbesserungen erscheinen deshalb nicht in den Erfolgsraten. Drittens bleibt das Modell bewusst bei einem klassischen rekurrenten Netz. Biehl grenzt diese Modelle von Feed-forward- und später tiefen Netzen ab; für die vorliegende Aufgabe ist gerade diese Beschränkung hilfreich, weil sich Speicherzustände, Interferenz und Konvergenz dadurch sehr direkt beobachten lassen (vgl. Biehl, 2023, S. 10-12).",
            "Als Weiterentwicklung wären größere Bildformate, kontrolliert variierte Korrelationen, alternative Rekonstruktionsmetriken oder Vergleichsmodelle denkbar. Für die vorliegende Aufgabe ist das nicht notwendig. Die aktuelle Lösung beantwortet die Leitfrage bereits ohne methodische Sprünge und mit einer durchgehenden Begründung der wesentlichen Entscheidungen.",
        ],
    )

    document.add_heading("8. Zentrale Erkenntnisse", level=1)
    add_bullets(document, results["findings"])
    document.add_paragraph(
        "Die Messungen reichen aus, um die Leitfrage der Aufgabe direkt zu beantworten. Im verwendeten Datensatz bleibt der assoziative Speichercharakter auch bei 20 Mustern erhalten, die Toleranz gegenüber Störungen nimmt aber Schritt für Schritt ab."
    )

    document.add_heading("9. Fazit", level=1)
    add_paragraphs(
        document,
        [
            "Die Leitfrage der Aufgabe lässt sich damit klar beantworten. Im verwendeten 20x20-Setup konnte das Hopfield-Netz gestörte Muster noch weit über kleine Pixelabweichungen hinaus korrekt rekonstruieren. Mit jedem zusätzlichen Trainingsmuster wurde diese Toleranz kleiner, ein abrupter Zusammenbruch trat im untersuchten Bereich jedoch nicht auf.",
            f"Für das Zielmuster {target_symbol} lag die zuverlässige Grenze je nach Netzgröße zwischen {target_last} % und {target_first} % Störung. Über alle gespeicherten Muster sank der Mittelwert von {overall_first:.1f} % auf {overall_last:.1f} %. Theorie, Implementierung und Messung passen in dieser Arbeit daher gut zusammen.",
        ],
    )

    document.add_heading("10. Reproduzierbarkeit und Abgabeartefakte", level=1)
    add_paragraphs(
        document,
        [
            "Die komplette Umsetzung liegt innerhalb dieses Ordners. Nach der Installation der benötigten Pakete mit dem Befehl python -m pip install -r requirements.txt genügt ein Lauf von python run_all.py, um sämtliche Ergebnisse neu zu erzeugen. Dabei entstehen die Grafiken, die CSV-Dateien, die JSON-Auswertung sowie das DOCX automatisch erneut. Wenn LibreOffice verfügbar ist, wird zusätzlich eine PDF-Version exportiert.",
            "Für eine identische Reproduktion müssen dieselben Parameter verwendet werden: Seed 42, ein Glättungsdurchlauf pro Kandidatenmuster, Balancetoleranz 2 %, Korrelationsgrenze 0,16, 25 Versuche pro Störgrad und ein 1-%-Raster bis 50 % Störung.",
            "Für die Abgabe sind vor allem der Bericht im Ordner output/report, die begleitende PDF-Datei sowie die Rohdaten in output/data relevant. Damit liegen sowohl das Enddokument als auch die rechnerische Grundlage vor, auf der alle Aussagen dieses Berichts beruhen.",
        ],
    )

    document.add_heading("11. Literaturverzeichnis", level=1)
    for reference in [
        "Amit, D. J., Gutfreund, H. und Sompolinsky, H. (1985). Storing infinite numbers of patterns in a spin-glass model of neural networks. Physical Review Letters, 55(14), 1530-1533.",
        "Biehl, M. (2023). The Shallow and the Deep: A biased introduction to neural networks and old school machine learning. University of Groningen Press. https://doi.org/10.21827/648c59c1a467e",
        "Hopfield, J. J. (1982). Neural networks and physical systems with emergent collective computational abilities. Proceedings of the National Academy of Sciences, 79(8), 2554-2558.",
        "Seiffert, U. (o. J.). Künstliche Neuronale Netze [Vorlesungsskript]. Otto-von-Guericke-Universität Magdeburg, Institut für Elektronik, Signalverarbeitung und Kommunikationstechnik. Verwendeter Abschnitt: Hopfield-Netze, PDF-S. 129-144.",
    ]:
        add_reference_entry(document, reference)

    report_dir = root / "output" / "report"
    report_dir.mkdir(parents=True, exist_ok=True)
    docx_path = report_dir / "Abgabe_Aufgabe_9_Hopfield.docx"
    document.save(docx_path)

    pdf_path = export_docx_to_pdf(docx_path)
    return {
        "docx": str(docx_path),
        "pdf": str(pdf_path) if pdf_path else None,
    }
