# Aufgabe 9 - Hopfield-Netz

Dieses Repository enthält die praktische und schriftliche Bearbeitung von Aufgabe 9 zur Rekonstruktion gestörter 20x20-Binärmuster mit einem Hopfield-Netz.

## Inhalt

- `src/hopfield_experiment.py`: Datensatzaufbau, Netztraining, Störungsexperimente, Auswertung und Diagrammerzeugung
- `src/report_builder.py`: automatische Erstellung des Abgabeberichts als DOCX und PDF
- `run_all.py`: startet die komplette Pipeline
- `Aufgabensammlung Neuronale Netze.pdf`: Aufgabenblatt mit der ursprünglichen Aufgabenstellung
- `Script_NeuronaleNetze_unlocked.pdf`: Vorlesungsskript als lokale Referenz
- `The+Shallow+and+the+Deep.pdf`: begleitende Literatur, die im Bericht aufgegriffen wird
- `output/data/`: erzeugte Messdaten und Zusammenfassungen
- `output/figures/`: erzeugte Abbildungen
- `output/report/`: aktueller Abgabebericht

## Reproduzierbarkeit

1. `python -m pip install -r requirements.txt`
2. `python run_all.py`

Danach werden alle Ergebnisdateien unter `output/` neu erzeugt.

## Wichtige Parameter

- Seed: `42`
- Mustergröße: `20x20`
- Trainingsgrößen: `5`, `10`, `15`, `20`
- Störraster: `0 %` bis `50 %` in `1-%`-Schritten
- Versuche pro Störstufe: `25`
- Balancetoleranz für neue Muster: `2 %`
- maximale normierte Korrelation zwischen akzeptierten Mustern: `0.16`

## Hinweise für die Zusammenarbeit

- Der aktuelle Arbeitsstand ist bereits im Ordner `output/report/` als Bericht abgelegt.
- Die verwendeten PDF-Quellen liegen ebenfalls im Repository, damit der aktuelle Literaturbezug und der Bearbeitungsstand direkt geprüft werden können.
- Änderungen am Experiment sollten über `python run_all.py` neu berechnet werden, damit Code, Daten und Bericht zusammenpassen.
