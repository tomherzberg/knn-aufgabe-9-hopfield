# Review-Notiz: Aufgabe 9 Hopfield

## Ziel

Den aktuellen Stand gegen die originale Aufgabenstellung prüfen, Zahlen und Aussagen reproduzieren, den aktuellen Output bewerten und offene Punkte bis zur Abgabe benennen. Keine unbelegten Behauptungen übernehmen.

## Prüfstand am 2026-08-30

- Repository: sauberer Git-Stand auf `main`; keine uncommitteten Änderungen beim Start der Prüfung.
- Aufgabenblatt: `Aufgabensammlung Neuronale Netze.pdf`, Aufgabe 9 auf PDF-Seite 9.
- Gefordert: 20 Binärbilder der Größe 20x20; Hopfield-Netz mit 400 Neuronen; zunächst etwa 10 Bilder speichern; markantes Bild auswählen; gezielte Pixelinvertierungen bis maximal 50 % in ganzen Prozenten (4 Pixel = 1 %); Rekonstruktion testen; weitere Netze mit mehr Bildern trainieren; Abhängigkeit von der Zahl gespeicherter Bilder untersuchen.
- Vorhandene Abgabe: `output/report/Abgabe_Aufgabe_9_Hopfield.pdf` und `.docx`, Daten unter `output/data/`, Abbildungen unter `output/figures/`.

## Bisher verifiziert

- Codeparameter: 20 Muster, 20x20, Trainingsgrößen 5/10/15/20, 0-50 % in 1-%-Schritten, 25 Versuche je Stufe, 4 Pixel je Prozent, Seed 42.
- Muster werden deterministisch aus geglätteten Zufallsfeldern erzeugt; Balanceabweichung höchstens 2 %, paarweise normierte Korrelation höchstens 0,16.
- P09 ist in der festen Trainingsreihenfolge an erster Stelle und damit in jedem Netz enthalten.
- `results.json` wurde mit dem aktuellen Code reproduziert: `target_analysis` und `overall_analysis` stimmen bei einer schreibfreien Neuberechnung exakt (`True`) überein.
- Datensatz-Neuberechnung liefert 20 Muster, alle mit Summe 0; maximale paarweise Korrelation ist 0,15.
- Aktuelle Zielschwellen: 5 -> zuverlässig 44 %, möglich 48 %; 10 -> 44 %, 48 %; 15 -> 42 %, 46 %; 20 -> 40 %, 45 %.
- Aktuelle mittlere Schwellen über gespeicherte Muster: 5 -> 44,4 % (min 44, max 45); 10 -> 43,7 % (43-45); 15 -> 42,2 % (41-43); 20 -> 40,65 % (39-43).
- Alle gespeicherten Muster sind bei 0 % Störung synchrone Fixpunkte (5/5, 10/10, 15/15, 20/20).
- Beispielabbildung für P09 im 10er-Netz: 0/10/20/30/40 % exakt, 50 % nicht exakt; letzte Ähnlichkeit 49,5 %.
- Lokale Quellen gelesen: Aufgabenblatt; Vorlesungsskript Hopfield-Seiten 129-144; Biehl, `The Shallow and the Deep`, Abschnitt 1.3.1 (gedruckte Seiten 10-12). Die Quellen stützen Hopfield-Rekonstruktion, symmetrische Null-Diagonale, Energie-/Recall-Idee, 30-50-%-Robustheit als grobe Skriptangabe und alpha_r ca. 0,14 für zufällige Muster.

## Noch zu prüfen

1. Vollständigkeit und sachliche Richtigkeit des Berichts gegen die reproduzierten Daten.
2. Visuelles Layout der Abgabe-PDF und der zentralen Abbildungen.
3. Methodische Risiken: synchrone Updates plus asynchrone Nachbereinigung, fehlender Konvergenznachweis/Abbruchstatus, Definition der 50-%-Schwelle, Trainingsreihenfolge und Auswahl des angeblich markanten Musters.
4. Ob Aussagen zu Literatur, Kapazität und Normalisierung der Gewichte sauber und nicht überzogen formuliert sind.
5. Konkrete To-dos bis zur Professorenabgabe.

## Neue Befunde aus der Methodenprüfung

- Die visuelle Prüfung der Aufgabenblatt-Seite 9 und aller 11 Abgabeseiten zeigt keine abgeschnittenen oder unlesbaren Elemente. Die Abbildungsunterschrift zu Abbildung 1 steht allerdings am oberen Rand der Folgeseite statt direkt unter dem Datensatzbild.
- Der automatisch erzeugte Datensatz ist formal korrekt, aber P09 wirkt in der Übersicht wie ein zufälliges Texturmuster und nicht klar wie ein "markantes Bild". Das ist mindestens ein Abgaberisiko; entweder ein sichtbar markanteres Muster verwenden oder die Auswahl plausibel begründen.
- Die gespeicherten Zielschwellen sind mit dem aktuellen Hybridverfahren reproduziert. In den Zielversuchen enden bei 10/15/20 Mustern jeweils einige Läufe nach 20 synchronen Schritten ohne Fixpunkt; bei 20 Mustern betrifft das insgesamt 72/1275 Zielversuche, bei 15 Mustern 42/1275. Nach der aktuellen Zwei-Zyklus-Nachbereinigung bleiben in der Zielanalyse bei 10/15/20 Mustern 1/39/76 Endzustände keine synchronen Fixpunkte.
- Diese nicht konvergierten Läufe liegen nicht nur bei 50 %: bei P09 und 20 gespeicherten Mustern gibt es z.B. 3 nicht konvergierte Fälle bei 40 % und 3 bei 41 %; der berichtete Zielerfolg bei 40 % ist 15/25 = 60 %.
- Ein schreibfreier Vergleich mit einem reinen sequentiellen/asynchronen Sweep (gleiche Muster, Seeds und Erfolgskriterium, bis zur Stabilität) ergibt andere P09-Schwellen: 5 -> 45 %/47 %, 10 -> 43 %/46 %, 15 -> 43 %/48 %, 20 -> 41 %/46 % (zuverlässig/möglich). Die aktuellen Hybridwerte 44/48, 44/48, 42/46, 40/45 % sind daher update-regelabhängig.
- Das Vorlesungsskript begründet die Energieabnahme/Konvergenz für einzelne sequentielle Neuronenupdates; der Bericht nennt den Hybrid ausdrücklich, weist aber die fehlende Konvergenz der Abbruchfälle nicht aus. Vor der Abgabe sollte die Update-Regel standardisiert, die Konvergenz sauber erfasst und der Bericht neu erzeugt werden.
- Bei der aktuellen synchronen Dynamik steigt die implementierte Energie in Zielversuchen tatsächlich an: 0 Fälle im 5er-Netz, 1 im 10er-Netz, 38 im 15er-Netz und 76 im 20er-Netz (über die jeweils bis zum Abbruch geprüften Übergänge). Die Aussage, die Rekonstruktion bewege sich generell in energetisch günstigere Zustände, gilt daher nur für den sequentiellen/asynchronen Teil und muss im Bericht präzisiert oder durch reine asynchrone Rekonstruktion abgesichert werden.
- Die Formel im Bericht verwendet `sign(...)` ohne Nullfall, der Code hält bei einem lokalen Feld 0 den bisherigen Zustand. In der vollständigen P09-Prüfung traten solche Nullfelder im 20er-Netz in 587 Zuständen/745 Neuronenfeldern auf, in den kleineren Netzen nicht. Diese Tie-Break-Regel sollte explizit dokumentiert werden.
- `threshold_text`/PIL-Formatierung zeigt den exakten Mittelwert 40,65 % als 40,6 %; für übliche Rundung sollte entweder 40,65 % oder 40,7 % verwendet werden. Das ist eine Darstellungsfrage, kein Rechenfehler in `results.json`.
- Die Tabellenbezeichnung "mittlere robuste Grenze" muss erklärt werden: Sie ist der Mittelwert der 5/10/15/20 einzelnen Muster-Schwellen, nicht die Schwelle der gemittelten Erfolgsquote. Letztere liegt bei 5/10/15/20 Mustern bei 44/44/42/41 %, während die berichteten Mittelwerte 44,4/43,7/42,2/40,65 % lauten. Beides kann korrekt sein, ist aber nicht dasselbe.
- Die Zielschwelle bei 10 Mustern beträgt 44 % bei 13/25 erfolgreichen Läufen (52 %); "zuverlässig" ist dafür sprachlich zu stark. Besser: "größter getesteter Störgrad mit mindestens 50 % Erfolgsquote". 25 Versuche bedeuten für die Zielkurve eine grobe Schrittweite von 4 Prozentpunkten.
- Die Aussage "mit jedem zusätzlichen Trainingsmuster wurde die Toleranz kleiner" ist als strikte Schritt-für-Schritt-Aussage zu stark: Die Zielschwelle bleibt von 5 auf 10 Mustern bei 44 %. "Im Trend" bzw. der direkte Vergleich 5 gegen 20 ist korrekt.
- Der Schwellen-Code nimmt jeweils das letzte Niveau mit Quote >= 0,5 bzw. > 0. Das entspricht nur dann einer zusammenhängenden "bis dahin"-Grenze, wenn die Kurve danach nicht wieder zurückspringt. Im aktuellen Ziel-10er-Lauf gibt es bereits eine kleine Erholung von 84 % bei 41 % auf 88 % bei 42 %; die aktuelle Schwelle 44 % bleibt davon unberührt, die Definition sollte trotzdem als Schwellenkonvention angegeben werden.
- Die lokale Biehl-Quelle schreibt die Hebb-Gewichte in Eq. (1.13) mit dem Vorfaktor 1/P (P = Musterzahl), während Bericht und Code 1/N (N = 400 Neuronen) verwenden. Das ist eine positive globale Skalierung pro Netz und ändert die Vorzeichen-Dynamik und damit die aktuellen Trefferzahlen nicht; die Wahl sollte im Bericht dennoch explizit als Konvention begründet werden, statt sie unkommentiert als identisch zur Quelle erscheinen zu lassen.
- Die Idee mit Markenlogos wurde geprüft: Sie würde ein klar markantes Zielbild erleichtern, wäre aber wegen Weißraum/Balance, 20x20-Reduktion und Datenherkunft zusätzlicher Aufwand. Für die formale Aufgabe reichen synthetische Muster; falls P09 beibehalten wird, ist die Markantheit zu begründen, falls nicht, sollte ein klar erkennbares eigenes 20x20-Symbol mit dokumentierter Vorverarbeitung eingesetzt werden.
- Die bibliografische Angabe zu Amit/Gutfreund/Sompolinsky (1985), PRL 55(14), 1530-1533, ist an der APS-Primärquelle korrekt; dort wird alpha_c >= ca. 0,14 als Kapazitätsaussage des asymptotischen Zufallsmuster-Modells angegeben. Die Hopfield-Angabe 1982, PNAS 79(8), 2554-2558 ist ebenfalls bibliografisch bestätigt.

## Vorläufiges Gesamturteil

Die formalen Aufgabenzahlen und die aktuelle Messpipeline stimmen: 20 Bilder, 20x20/400 Neuronen, 10er-Netz plus 5/15/20 zum Vergleich, 4 Pixel pro Prozent bis 50 %, Rekonstruktion und Abhängigkeit von der Speicherzahl sind vorhanden. Die gespeicherten Ergebnisse sind keine erfundenen Zahlen und werden mit dem aktuellen Code exakt reproduziert.

Die Abgabe ist dennoch noch nicht als methodisch endgültig abzusichern. Vor Abgabe müssen mindestens Update-/Tie-Break-Regel und Konvergenz sauber festgelegt bzw. dokumentiert, die Begriffe für die 50-%-Schwelle entschärft/definiert, das markante Zielbild geklärt und die Autorenangaben ergänzt werden. Danach Bericht, Daten und Grafiken gemeinsam neu erzeugen und die PDF erneut prüfen.

## Quellenabgleich: Was ist belegt, was ist eigene Konstruktion?

### Direkt in Skript/Buch abgedeckt

- voll verbundene rekurrente Hopfield-Struktur;
- symmetrische Gewichte und Null-Diagonale;
- binäre Aktivierungen und Recall eines verrauschten/unvollständigen Musters;
- Hebb-artige Gewichtskonstruktion;
- Energie-/Attraktorinterpretation;
- parallele Updates als mögliche Dynamik und sequenzielle/deterministische oder randomisierte Updates als Alternative im Biehl-Buch;
- Energieabnahme und Konvergenzargument im Vorlesungsskript für sequentielle Einzelneuron-Updates;
- Kapazitätsaussage für Zufallsmuster mit alpha ca. 0,14 im Biehl-Buch sowie grobe 30-50-%-Störungsrobustheit im Skript.

### Eigene, nicht aus den Quellen übernommene Verfahren/Parameter

- Hybrid aus synchroner Hauptdynamik, Zwei-Zyklus-Erkennung, 20 synchronen Schritten und maximal sechs asynchronen Nachbereinigungssweeps;
- Tie-Break bei lokalem Feld 0: alten Zustand beibehalten;
- geglättete Zufallsfelder, Median-Schwelle, Balancefilter 2 % und Korrelationsfilter 0,16;
- feste Musterreihenfolge mit P09 an erster Stelle;
- feste Pixelpermutationen, Seed 42, 25 Versuche je Niveau und 1-%-Raster;
- Erfolg = exakte Gleichheit sowie Schwellen "mindestens 50 %" und "irgendein Treffer";
- Mittelwertbildung der Einzelmusterschwellen, Vergleichstabellen, Beispielbilder und automatische Berichtserzeugung.

Diese Eigenentscheidungen sind nicht automatisch unzulässig; sie müssen als Versuchsdesign dokumentiert werden. Die Hybrid-Dynamik ist jedoch die einzige eigene Kernmethode mit direktem Einfluss auf das Hopfield-Verfahren und sollte durch ein quellen-näheres reines sequentielles Update ersetzt oder sehr deutlich begründet werden.

## Sichere Vereinfachungen

1. **Kern zuerst vereinfachen:** `reconstruct` als deterministischen oder randomisierten sequentiellen Einzelneuron-Sweep bis "keine Änderung" implementieren, mit Sicherheitsobergrenze und Konvergenzflag. Dadurch entfallen parallele Hauptschleife, Zwei-Zyklus-Erkennung und separate Nachbereinigung; das passt direkt zum Konvergenzargument des Skripts.
2. **Unbenutzte Energiefunktion entweder entfernen oder wirklich auswerten.** Wenn sie nur Theorie bleibt, die Aussage auf sequentielle Dynamik beschränken. Wenn sie bleibt, keine globale Energieabnahme für synchrone Updates behaupten.
3. **Gesamtauswertung optional kürzen:** Die P09-Kurve für 5/10/15/20 Muster beantwortet die Aufgabenfrage bereits. `evaluate_overall`, die zusätzliche Schwellenmittelung und zwei Diagramme sind wertvolle Zusatzanalyse, aber nicht zwingend. Weglassen würde die Auswertung und die missverständliche Differenz zwischen "Mittelwert der Schwellen" und "Schwelle der Mittelkurve" vereinfachen.
4. **Datensatz deterministischer machen:** Statt einer Annahmeschleife mit Glättung/Filtern könnten 20 feste, versionierte 20x20-Muster verwendet werden. Das erleichtert Sichtprüfung und Markantheit; Balance und Fixpunkte müssen danach trotzdem geprüft werden.
5. **Noise-Auswertung reduzieren:** 25 Versuche und 0-50 % in jedem 1-%-Schritt sind Zusatzaufwand. Für eine kürzere Abgabe wären grobe Stufen plus eine feine 1-%-Auswertung nur im Übergangsbereich ausreichend; für eine exakte Ganzprozentgrenze muss dort aber weiter 1-%-Auflösung vorliegen.
6. **Beispiel-/PNG-Code kürzen:** Das Beispielbild ist didaktisch nützlich, aber für die Kernaufgabe nicht zwingend. Der Bericht könnte auf Datensatzübersicht, Erfolgsquote und eine kompakte Ergebnistabelle reduziert werden.

Nicht vereinfachen sollte man: 20 Muster, 20x20/400 Neuronen, ein 10er-Netz, weitere Trainingsgrößen, Pixelinvertierung bis 50 %, die Fixpunktprüfung und eine nachvollziehbare Erfolgsauswertung.

## Antwort auf die nächste Reviewfrage

Die Materialien erlauben parallele Updates als mögliche Dynamik, behandeln die Konvergenz/Energieabnahme aber über sequentielle Einzelneuron-Updates. Daher ist nicht das synchrone Update allein fremd, sondern die konkrete Hybridlogik. Die wichtigsten sachlich sicheren Vereinfachungen sind: reiner sequentieller Recall, Konvergenzflag, weniger Zusatzanalyse und ein fester/dokumentierter Datensatz mit markantem Zielbild.

## Arbeitsregel

Diese Notiz wird während des Reviews aktualisiert. Sie ist eine interne Übergabegrundlage und ersetzt nicht die abschließende Zusammenfassung an den Nutzer.

## Umstellung auf eine studentengerechte Minimalversion (2026-08-30)

### Umstellungskonzept

- Nur die für Aufgabe 9 nötige Zielanalyse bleibt: ein Zielmuster, vier Netzgrößen, Störung 0–50 % und exakte Rekonstruktionsquote.
- Das Hybridverfahren wurde entfernt. Der Recall besteht jetzt aus einem deterministischen sequentiellen in-place Sweep bis zu einem Fixpunkt bzw. höchstens 100 Sweeps.
- Das Zielmuster ist ein selbst gezeichnetes, symmetrisches H in einem Rahmen (`P01`), exakt 20×20 und exakt balanciert mit 200 positiven/200 negativen Pixeln. Markenlogos wurden nicht verwendet, weil Datenherkunft, 20×20-Reduktion und zusätzliche Vorverarbeitung den Versuch unnötig verkompliziert hätten.
- Die 19 weiteren Muster werden reproduzierbar, exakt balanciert und mit einem dokumentierten Korrelationsfilter (`<= 0.16`) erzeugt. Eine Glättungs-/Balance-Toleranzschleife wurde entfernt.
- Die Gewichte werden als `(X.T @ X) / P` mit Null-Diagonale berechnet; das entspricht der Biehl-Notation. Der Nullfeldfall ist explizit: alter Zustand bleibt erhalten.
- `evaluate_overall`, Mittelwertschwellen und zwei redundante Diagramme wurden entfernt. Übrig bleiben `results.json`, zwei CSV-Dateien, drei Abbildungen und ein fünfseitiger Kurzbericht.

### Aktuell reproduzierte Ergebnisse

Der vollständige Lauf mit Seed 42 läuft erfolgreich durch. `results.json` und eine erneute In-Memory-Berechnung von `evaluate_target` stimmen vollständig überein (`match=True`). Alle 20 Muster haben Form 20×20 und Balance 200/200.

| gespeicherte Muster | robuste Schwelle | mögliche Schwelle | Treffer bei 20 % | Treffer bei 40 % | Fixpunkte |
|---:|---:|---:|---:|---:|---:|
| 5 | 45 % | 49 % | 100 % | 100 % | 5/5 |
| 10 | 44 % | 46 % | 100 % | 95 % | 10/10 |
| 15 | 40 % | 44 % | 100 % | 70 % | 15/15 |
| 20 | 39 % | 43 % | 100 % | 45 % | 20/20 |

Die robuste Schwelle ist hier definiert als letzte zusammenhängende Stufe mit mindestens 50 % exakten Treffern; die mögliche Schwelle als letzte zusammenhängende Stufe mit mindestens einem exakten Treffer. Das verhindert, dass eine spätere zufällige Erholung die Grenze künstlich vergrößert.

### Output-/Layoutprüfung

- `python run_all.py` erzeugt erfolgreich den aktuellen Bericht als `output/report/Abgabe_Aufgabe_9_Hopfield.docx` und `.pdf`.
- Der Bericht wurde mit LibreOffice gerendert und als fünf PNG-Seiten visuell geprüft. Tabellen, Bildunterschriften, Figuren, Seitenzahlen und Seitenumbrüche sind sauber; die Ergebnistabelle bleibt auf einer Seite.
- Im Report-Ordner verbleiben nur die beiden aktuellen Abgabedateien. Alte automatisch erzeugte Report-Duplikate werden beim Reportlauf gezielt entfernt.
- Aktuelle Figuren: Datensatzübersicht, Ziel-Erfolgsquote und Rekonstruktionsbeispiele für P01. Die Zielmarkierung ist in der Übersicht blau hervorgehoben.

### Noch offen vor der Professorenabgabe

1. Im Bericht `Name 1 | Name 2 | Name 3` und das Datum durch die tatsächlichen Angaben ersetzen.
2. Prüfen, ob der Professor statt synthetischer Zufallsmuster feste/visuell erkennbare Muster erwartet. Die Aufgabenstellung verlangt Binärbilder, nicht ausdrücklich Markenlogos; das H ist daher vertretbar und transparenter.
3. Falls der Kurs eine bestimmte Definition von "bis zu welchem Grad" oder eine bestimmte Update-Reihenfolge verlangt, diese Vorgabe gegen den Bericht abgleichen. Die aktuelle Wahl ist quellennahe sequentielle Dynamik und wird offen dokumentiert.
4. PDF einmal lokal öffnen und ggf. Namen/Datum nach dem Eintragen erneut rendern; Zahlen und Grafiken müssen danach nicht neu berechnet werden.

## Facharbeitsfassung und Layoutrevision (2026-08-30)

- Als Stilreferenz wurde die zuletzt bearbeitete `Digitalhandwerk_Hausarbeit_Arbeitsfassung_Liz_Tom.docx` aus Google Drive verwendet. Übernommen wurden vor allem der fließende, beobachtende Facharbeitsstil, die nummerierte Gliederung und die zurückhaltende Darstellung; der Inhalt der Hopfield-Ausarbeitung wurde nur sprachlich und formal umgestellt.
- Die aktuelle OVGU-CD-Seite der Fakultät für Elektrotechnik und Informationstechnik wurde geprüft. Da dort keine aktuelle Word-Vorlage für diese Facharbeit angeboten wird, wurde ein Word-Satz rekonstruiert: Lucida Sans für Office, Fakultätsgrün `#95C12D` nur als Akzent, schmaler Fakultätskopf und keine nachgebaute Logo-Grafik.
- Der Bericht enthält jetzt eine Titelseite sowie die Kapitel Einleitung, Grundlagen und Vorgehen, Durchführung, Ergebnisse, Einordnung und Grenzen, Fazit und Reproduzierbarkeit und Quellen. Die agentischen Elemente „Kurzfazit“, „Vereinfachtes Vorgehen“ und Tabellen-Callouts wurden entfernt.
- `run_all.py` kopiert die erzeugte PDF zusätzlich nach `Abgabe_Aufgabe_9_Hopfield.pdf` in den Projektstamm. Die Root-PDF und `output/report/Abgabe_Aufgabe_9_Hopfield.pdf` sind bytegleich (SHA-256 `0EA558D77E06155A2E172EC80ED26A29057746C37C9ED5F8CC7A0C7D474F36B7`).
- Die finale DOCX-Fassung wurde mit LibreOffice gerendert und alle sechs Seiten wurden visuell geprüft. Es gibt keine leeren Zwischenblätter oder abgeschnittenen Abbildungen. Die Zahlen in `output/data/threshold_summary.csv` bleiben unverändert: robuste Schwellen 45/44/40/39 %, mögliche Schwellen 49/46/44/43 %, Trefferquote bei 20 % jeweils 100 % und bei 40 % 100/95/70/45 %.
- Vor der Abgabe bleiben nur die bekannten personenbezogenen Platzhalter (`Name 1 | Name 2 | Name 3`, Datum) zu ersetzen und die konkrete Kursvorgabe des Professors zur Definition der Störungsschwelle bzw. Update-Reihenfolge noch einmal gegenzulesen.

## Richtlinienfassung nach der verlinkten OVGU-Ausarbeitungsrichtlinie (2026-08-30)

- Die vom Nutzer verlinkte Richtlinie wurde lokal geladen und inhaltlich sowie anhand gerenderter Seiten geprüft.
- Die Gestaltung wurde für eine Facharbeit rekonstruiert, nicht als Bachelor- oder Masterarbeit ausgegeben: Titelblatt mit Fakultätsbezeichnung und grünem OVGU-Logo, deutsches Kurzreferat, Inhalts-, Abbildungs- und Tabellenverzeichnis, Haupttext und Literaturverzeichnis.
- Nicht übernommen wurden Bachelor-/Master-spezifische Bestandteile wie englisches Abstract, Originalaufgabe als eigener Bestandteil, eidesstattliche Erklärung und Thesenanhang. Dadurch bleibt die Arbeit inhaltlich eine Facharbeit.
- Umgesetzt sind A4, 2,5 cm Rand oben/links/rechts, 2,0 cm unten, 1,5-zeiliger Blocksatz, Times New Roman im Fließtext, Arial in Überschriften, dezimale Nummerierung, nummerierte Gleichung, nummerierte Tabellen und Abbildungen sowie numerische Quellenverweise in eckigen Klammern.
- Das Kurzreferat verwendet römische Seitenzählung; die arabische Seitenzählung beginnt – wie in der Richtlinie beschrieben – mit dem Inhaltsverzeichnis. Die fertige PDF umfasst 12 physische Seiten, davon 10 arabisch gezählte Textseiten sowie Titelblatt und Kurzreferat.
- Das offizielle grüne OVGU-Logo wurde aus der bereitgestellten Richtlinien-PDF übernommen und als `assets/ovgu_logo_fakultaetsfarbe.png` abgelegt.
- Die fachlichen Daten wurden durch die Formatumstellung nicht verändert. Die aktuelle Ergebnistabelle bleibt: robuste Schwellen 45/44/40/39 %, mögliche Schwellen 49/46/44/43 %, Trefferquote bei 20 % jeweils 100 % und bei 40 % 100/95/70/45 %.
- Die PDF und die DOCX wurden nach der letzten Änderung mit LibreOffice gerendert; alle 12 PDF-Seiten wurden visuell geprüft. Es wurden keine abgeschnittenen oder unlesbaren Inhalte festgestellt.
- Vor Abgabe sind weiterhin ausschließlich die personenbezogenen Platzhalter `Name 1 | Name 2 | Name 3` und das Datum zu ersetzen. Danach sollte die PDF noch einmal kurz geöffnet bzw. gerendert werden.
