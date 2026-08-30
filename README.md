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
