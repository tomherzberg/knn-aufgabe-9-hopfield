# Aufgabe 9 – Hopfield-Netz

Dieses Repository enthält eine bewusst schlanke Bearbeitung der Aufgabe 9: Ein Hopfield-Netz rekonstruiert ein gestörtes 20×20-Binärbild. Untersucht wird, wie sich die Rekonstruktion verändert, wenn 5, 10, 15 oder 20 Muster gespeichert werden.

## Ausführen

```text
python -m pip install -r requirements.txt
python run_all.py
```

Die Pipeline erzeugt:

- `output/data/results.json` – vollständige Messdaten und Metadaten
- `output/data/target_success_rates.csv` – Trefferquote des Zielmusters je Störstufe
- `output/data/threshold_summary.csv` – kompakte Ergebnistabelle
- `output/figures/` – Datensatz, Erfolgsdiagramm und Beispielrekonstruktionen
- `output/report/` – automatisch erzeugter DOCX- und PDF-Bericht
- `Abgabe_Aufgabe_9_Hopfield.pdf` – PDF-Fassung der Facharbeit im Projektstammverzeichnis

Die Facharbeit ist an die verlinkte Ausarbeitungsrichtlinie der Fakultät für Elektrotechnik und
Informationstechnik angelehnt: A4, 2,5 cm Seitenränder (unten 2,0 cm), 1,5-zeiliger Blocksatz,
Times New Roman im Fließtext, Arial für Überschriften, dezimale Gliederung sowie getrennte Verzeichnisse
für Abbildungen und Tabellen. Die Vorlage wurde als Facharbeit angepasst; Bachelor-/Master-spezifische
Bestandteile wie eidesstattliche Erklärung, englisches Abstract und Thesenanhang sind nicht enthalten.
Die PDF wird bei jedem Lauf neu erzeugt.

## Festlegungen

- 20 Muster mit 20×20 Pixeln, bipolar als −1/+1 codiert
- P01 ist ein selbst gezeichnetes, exakt balanciertes H als markantes Zielmuster
- die übrigen 19 Muster sind reproduzierbare, balancierte Zufallsmuster
- Hebb-Regel `W = (1/P) · XᵀX`, anschließend `wᵢᵢ = 0`
- deterministische sequentielle Updates bis zum Fixpunkt, höchstens 100 Sweeps
- Störung von 0 % bis 50 % in 1-%-Schritten; 4 invertierte Pixel entsprechen 1 %
- 20 Störversuche je Störstufe und Netzgröße
- Zufallsseed `42`

Die zentralen Parameter stehen am Anfang von `src/hopfield_experiment.py`. Die lokale Aufgabenstellung, das Vorlesungsskript und die verwendete Literatur liegen im Arbeitsverzeichnis.
