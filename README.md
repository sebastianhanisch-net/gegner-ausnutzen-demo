# Den Schwachen ausnutzen: Gleichgewicht oder Gewinn? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-gegner-ausnutzen-demo.streamlit.app/)**

Stück 5 der Linie **Spiele mit verdeckter Information** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ausgangspunkt ist die [`verdeckte-information-demo`](https://github.com/sebastian-hanisch/verdeckte-information-demo) (Kuhn-Poker, Leduc-Poker, Gleichgewichte). Geschwisterstücke: [Karten raten](https://sebastianhanisch-karten-raten-demo.streamlit.app/), [Teilspiel](https://sebastianhanisch-teilspiel-demo.streamlit.app/), [Tiefengrenze](https://sebastianhanisch-tiefengrenze-demo.streamlit.app/), [Hände bündeln](https://sebastianhanisch-haende-buendeln-demo.streamlit.app/), [Pokern zu dritt](https://sebastianhanisch-pokern-zu-dritt-demo.streamlit.app/), [Ziehen statt rechnen](https://sebastianhanisch-ziehen-statt-rechnen-demo.streamlit.app/).

Alles ist eine Miniatur auf **Leduc-Poker** mit drei erfundenen Gegnern, keine Aussage über echte Spieler oder über Programme, die gegen Menschen gespielt haben.

## Kernfrage

*Was kostet es, vom Gleichgewicht abzuweichen, um einen schwachen Gegner auszunutzen?* Wer bei diesen drei Gegnern die Schwäche voll ausnutzt, wird selbst ausnutzbar: die am wenigsten ausnutzbare beste Antwort ist um 0,51 (Gegner erhöht immer), 0,33 (geht immer mit) und 3,42 (spielt zufällig) Chips je Hand ausnutzbar. Einen großen Teil des Mehrgewinns gibt es aber schon für wenig, wenn man richtig abwägt: die Hälfte kostet bei allen drei Gegnern höchstens 6,3 % der Ausnutzbarkeit, die der volle Mehrgewinn kostet. Gleichgewicht und beste Antwort bloß zu mischen braucht für dieselbe Hälfte selbst bei günstigster Wahl das 6,8- bis 11-Fache an Ausnutzbarkeit.

## Befunde und Korrekturen gegenüber dem Plan

Der Einzelplan (Vormessung beim Gegenlesen, eigener Nachbau) wurde mit dem Code der Demo neu gemessen. Die Richtung der Kernaussagen hält; folgende Punkte weichen ab:

- **„Vier- bis Fünffach“ gilt nicht durchweg.** Bei Vertrauen *a* = 0,25 braucht selbst die günstigste Mischung für denselben Mehrgewinn das **3,5-Fache** (erhöht immer: 0,38 statt 0,11), das **4,1-Fache** (geht immer mit: 0,20 statt 0,05) und das **12-Fache** (zufällig: 0,90 statt 0,07). Für die Hälfte des vollen Mehrgewinns sind es 7,4, 11 und 6,8.
- **„Rund drei Viertel bei *a* = 0,25“ ist genauer:** 81 % (erhöht immer), 73 % (geht immer mit) und 33 % (zufällig).
- **Der Vorteil verschwindet bei hohem Vertrauen.** Ab dem vollen Mehrgewinn (erhöht immer ab *a* = 0,90, geht immer mit ab *a* = 0,80, zufällig erst bei *a* = 1) ist die beschränkte Antwort die am wenigsten ausnutzbare beste Antwort, und Mischen landet dort.
- **Der Vergleich nimmt die günstigste Mischung.** Gleichgewicht und beste Antwort sind nicht eindeutig. Für denselben Mehrgewinn darf das Mischen beide und eine Münze je Sitz so wählen, dass es am wenigsten ausnutzbar ist. Mit derselben Münze *a* an beiden Sitzen und dem gegen den Gegner besten Gleichgewicht ist es nicht günstiger und nicht überall linear in *a* (zufällig, *a* = 0,25: 0,80, die gerade Verbindung ergäbe 0,85; bei freier Wahl und demselben Mehrgewinn 0,66).
- **Ansicht 2** zeigt je Sitz bis zu drei Lagen (statt „wenige“); dazu zwei Experimente und ein PDF-Bericht.
- Johanson, Zinkevich und Bowling (2007) wurde für diese Demo gelesen (der Plan hatte das noch offen).

## Modell

**Leduc-Poker** (Regeln wie in der Wurzeldemo): drei Ränge je zweimal, Anfangseinsatz 1, Runde 1 mit Erhöhung um 2, eine Karte für alle, Runde 2 mit Erhöhung um 4, höchstens zwei Erhöhungen je Runde; ein Paar mit der Tischkarte schlägt alles, sonst der höhere Rang, bei Gleichstand wird geteilt. Baum: 1.939 Knoten, je Sitz 144 Informationsmengen und 337 Sequenzen. Spielwert für den ersten Spieler −0,0856, für den zweiten +0,0856.

**Die drei Gegner** (feste Strategien): *erhöht immer* (darf er nicht mehr erhöhen, geht er mit), *geht immer mit* (nie aufgeben, nie erhöhen), *spielt zufällig* (jeden erlaubten Zug gleich wahrscheinlich).

**Vertrauen *a*** von 0 bis 1 in Schritten von 0,05: Anteil der Hände, in denen sich der Gegner laut Annahme an seine Schwäche hält; in den übrigen antwortet er bestmöglich.

**Maße**, in Chips je Hand als Mittel beider Sitze (einmal fängt man an, einmal der Gegner):

- **Mehrgewinn:** Ertrag gegen den schwachen Gegner minus Ertrag des **gegen ihn besten** Gleichgewichts.
- **Ausnutzbarkeit:** was ein Gegner, der die Strategie kennt und bestmöglich antwortet, über den Spielwert hinaus gewinnt. Beide Sitze zusammen wäre das Doppelte; die [`verdeckte-information-demo`](https://github.com/sebastian-hanisch/verdeckte-information-demo) nennt in ihren Verfahrensvergleichen dagegen die größere der beiden Lücken.

## Methodik

- **Beschränkte Antwort** (restricted Nash response, Johanson, Zinkevich, Bowling 2007): max *a*·*c*ᵀ*x* + (1−*a*)·min_y *x*ᵀ*M y* als lineares Programm in Sequenzform (HiGHS). Die Quelle beschreibt dieselbe Idee als verändertes Spiel, in dem ein verdeckter Zufallszug den Gegner mit Wahrscheinlichkeit *a* auf seine Strategie festlegt. Unter allen optimalen Lösungen wählt ein zweites Programm die am wenigsten ausnutzbare (bei *a* = 0 das gegen den Gegner beste Gleichgewicht). So hängen Mehrgewinn und Ausnutzbarkeit nicht daran, welche von vielen gleich guten Lösungen der Löser liefert. Nach Satz 1 der Arbeit ist jede solche Antwort mit *a* > 0 eine beste Antwort unter den Strategien, die höchstens ein bestimmtes Maß ausnutzbar sind. Das folgt direkt: eine Strategie, die nicht ausnutzbarer ist und mehr gewinnt, hätte im Ziel *a*·*c*ᵀ*x* + (1−*a*)·min_y *x*ᵀ*M y* einen höheren Wert.
- **Grenze:** die kleinste mittlere Ausnutzbarkeit zu einem Mehrgewinn, als ein Programm über beide Sitze (41 Stützstellen).
- **Mischen:** vor jeder Hand eine Münze, beste Antwort oder Gleichgewicht. Beide sind nicht eindeutig. Mit **derselben Münze** *a* an beiden Sitzen wird das gegen den Gegner beste Gleichgewicht mit der für das Mischen günstigsten besten Antwort gemischt. Für **denselben Mehrgewinn** (Vergleich, Mischkurve) sind Gleichgewicht, beste Antwort und eine Münze je Sitz frei gewählt: ein Programm über beide Sitze sucht die am wenigsten ausnutzbare solche Mischung. Damit fällt der Vergleich für das Mischen so günstig aus wie möglich.
- **Lagen (Ansicht 2):** je Sitz die Lagen mit dem größten Unterschied (Häufigkeit mal Abstand der Zugwahrscheinlichkeiten), die mindestens 1 % der Hände ausmachen, in allen optimalen Lösungen des Gleichgewichts und der beschränkten Antwort dasselbe Verhalten haben und bei der beschränkten Antwort in allen optimalen Lösungen gleich oft vorkommen.
- **Vorgerechnet:** `tools/make_grid.py` rechnet alles nach `data/tables.json` (mit Prüfsumme der Quelldateien); die App liest nur die Tabelle.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen für das kleine Leduc-Spiel und diese drei Gegner. Chips je Hand, Mittel beider Sitze. Jede Zahl steht in `tests/test_claims.py` (Tabelle `data/tables.json`, die die Tests in Stichproben neu rechnen).

| Gegner | Gleichgewicht verdient | beste Antwort verdient | voller Mehrgewinn | Ausnutzbarkeit dabei |
|---|---|---|---|---|
| erhöht immer | 0,38 (je nach Gleichgewicht 0,23 bis 0,38) | 2,37 | 1,99 | 0,51 |
| geht immer mit | 0,70 (0,52 bis 0,70) | 1,47 | 0,76 | 0,33 |
| spielt zufällig | 0,75 (0,54 bis 0,75) | 2,37 | 1,63 | 3,42 |

Mehrgewinn / Ausnutzbarkeit je Vertrauen:

| Gegner | *a* | beschränkte Antwort | Mischen mit demselben *a* | Mischen für denselben Gewinn (Ausnutzbarkeit) |
|---|---|---|---|---|
| erhöht immer | 0,25 | 1,62 / 0,11 | 0,50 / 0,11 | 0,38 |
| | 0,50 | 1,85 / 0,26 | 0,99 / 0,23 | 0,46 |
| | 0,90 | 1,99 / 0,51 | 1,79 / 0,45 | 0,51 |
| geht immer mit | 0,25 | 0,55 / 0,05 | 0,19 / 0,05 | 0,20 |
| | 0,50 | 0,65 / 0,11 | 0,38 / 0,12 | 0,26 |
| | 0,90 | 0,76 / 0,33 | 0,69 / 0,28 | 0,33 |
| spielt zufällig | 0,25 | 0,53 / 0,07 | 0,41 / 0,80 | 0,90 |
| | 0,50 | 1,10 / 0,45 | 0,81 / 1,65 | 2,10 |
| | 1,00 | 1,63 / 3,42 | 1,63 / 3,42 | 3,42 |

Kleinste Ausnutzbarkeit zu einem Anteil am vollen Mehrgewinn (Grenze) und die der günstigsten Mischung:

| Anteil | erhöht immer | geht immer mit | spielt zufällig |
|---|---|---|---|
| 25 % | 0,009 / 0,110 | 0,002 / 0,043 | 0,038 / 0,656 |
| 50 % | 0,031 / 0,230 | 0,011 / 0,114 | 0,212 / 1,437 |
| 75 % | 0,081 / 0,352 | 0,057 / 0,214 | 0,599 / 2,404 |
| 90 % | 0,201 / 0,440 | 0,159 / 0,282 | 1,411 / 3,012 |
| 100 % | 0,505 / 0,505 | 0,329 / 0,329 | 3,417 / 3,417 |

| Frage | Befund |
|---|---|
| Bei wie vielen Stufen ist selbst die günstigste Mischung mindestens doppelt so ausnutzbar wie die beschränkte Antwort (gleicher Mehrgewinn)? | Von den 19 Stufen *a* = 0,05 bis 0,95: 9 (erhöht immer), 10 (geht immer mit), 17 (zufällig). Der größte Faktor ist 9,0, 16 und 50, der kleinste 1,0, 1,0 und 1,2. |
| Liegt eine Mischung je besser als die beschränkte Antwort (gleicher Mehrgewinn, weniger ausnutzbar)? | Nein, in keiner der 57 Zellen (19 Stufen, drei Gegner) und an den geprüften Punkten der Mischkurve. Das folgt auch aus der Rechnung: jede Mischung ist selbst eine zulässige Strategie. |
| Ist die beste Antwort „die“ beste Antwort? | Nein: bei den beiden sturen Gegnern gibt es beste Antworten mit demselben Ertrag, die mehr als doppelt so ausnutzbar sind (Beispiel: bei Gleichstand immer der erste Zug). Beim Zufallsspieler ist auch die am wenigsten ausnutzbare um 3,42 ausnutzbar. |
| Sind die Stufen eindeutig? | Nicht immer: erhöht immer, *a* = 0,50, liefert gleich gut 1,85 / 0,26 und 1,93 / 0,34 (Mehrgewinn / Ausnutzbarkeit). Die Demo zeigt die am wenigsten ausnutzbare und weist darauf hin. |

## Ehrliche Grenzen

- Der Fehler des Gegners ist **bekannt und bleibt gleich**. Aus gespielten Händen wird nichts geschätzt, und ein Gegner, der sich anpasst, wird nicht simuliert. Die Ausnutzbarkeit sagt nur, was er dann höchstens holen könnte.
- **Ein kleines Spiel, drei feste Gegner.** Wie groß die Zahlen bei anderen Spielen oder Gegnern sind, ist nicht gemessen.
- **Eine Hand.** Sicheres Ausnutzen im wiederholten Spiel (erst gewinnen, dann riskieren) ist ein eigenes Thema und nicht gebaut.
- Die Lagen in Ansicht 2 sind eine Auswahl, keine vollständige Liste.
- Mehrgewinn und Ausnutzbarkeit sind Erwartungswerte, keine Ergebnisse einzelner Partien; ihre Streuung zeigt die Demo nicht.

## Verifikation

- **Kuhn-Poker:** die beschränkte Antwort auf der Normalform (alle 64 reinen Strategien je Seite aufgezählt, gleiche zusammengefasst) gegen die Sequenzform der Demo, für alle drei Gegner und beide Sitze bei *a* = 0, 1/4, 1/2, 3/4 und 1; ein Fall zusätzlich in exakten Brüchen mit dem Bruch-Simplex.
- **Leduc, zweite Formulierung:** das Programm des Gegners mit unteren Schranken auf seinem Realisierungsplan (die Fassung aus der Quelle) gibt denselben Zielwert.
- **Baum gegen Programm:** Ertrag und Ausnutzbarkeit der beschränkten Antwort werden über den Spielbaum nachgerechnet (beste Antwort unabhängig vom linearen Programm), in Stichproben auch die der Mischung.
- **Günstigste Mischung:** in Stichproben gegen Mischungen aus verschiedenen Gleichgewichten, besten Antworten und Münzen je Sitz; keine davon ist weniger ausnutzbar. Die Lösung zerfällt je Sitz in Münze, beste Antwort und Gleichgewicht.
- **Störung:** mit um 1e-12 verschobenen Auszahlungen liefern beschränkte Antwort (*a* = 0,25, 0,5 und 1), Mischung mit derselben Münze (*a* = 0,25) und günstigste Mischung (halber Mehrgewinn) dieselben Werte.
- **Kopien:** `gan_games`, `gan_tree`, `gan_strategy`, `gan_seqform`, `gan_exact`, `gan_rng` sind aus der Wurzeldemo kopiert (nur das Modul-Präfix in den Importen geändert); `tests/test_copies.py` prüft das.

## Tests

`pytest tests/` – 157 Tests (lokal nacheinander rund 6 bis 9 Minuten, ohne die Vorberechnung), darunter die Orakel oben, Eigenschaften (Grenzkurve monoton und konvex, keine Mischung darunter, keine geprüfte Mischung günstiger als die günstigste), alle Zahlen dieser Seite, Verdikte, Presets, Permalink und AppTest.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `gan_antwort.py` | Lineare Programme: beschränkte Antwort, Grenze, günstigste Mischungen |
| `gan_messung.py` | Messungen und Lagen (Ansicht 2), Prüfsumme der Quellen |
| `gan_gegner.py` | Die drei Gegner |
| `gan_evaluation.py` | Ansichten, Verdikte, Lagen in Worten |
| `gan_visualization.py` | Kurve Mehrgewinn über Ausnutzbarkeit |
| `gan_presets.py`, `gan_layout.py`, `gan_constants.py`, `gan_pdf_export.py` | Regler und Permalink, fester Kopf, Konstanten, PDF |
| `gan_games.py`, `gan_tree.py`, `gan_strategy.py`, `gan_seqform.py`, `gan_exact.py`, `gan_rng.py` | Wörtliche Kopien aus der Wurzeldemo |
| `modul_frisch.py` | Lädt geänderte Module nach einem Update neu |
| `data/tables.json` | Vorgerechnete Ergebnisse |
| `tools/make_grid.py`, `tools/make_copies.py` | Tabelle neu rechnen, Kopien neu anlegen |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

Gegner aus gespielten Händen schätzen, sicheres Ausnutzen im wiederholten Spiel, ein anpassender Gegner, ein größeres Spiel. Verwandt im Portfolio: [`spielstaerke-demo`](https://github.com/sebastianhanisch-net/spielstaerke-demo) (stark gegen Zufall heißt nicht unausnutzbar, dort mit vollständiger Information), [`nullsummenspiel-demo`](https://github.com/sebastian-hanisch/nullsummenspiel-demo) (Zähler nutzen Muster aus), [`kontrollspiel-demo`](https://github.com/sebastian-hanisch/kontrollspiel-demo) (ein falsches Gegnermodell kostet).

**Literatur.** Johanson, M., Zinkevich, M., Bowling, M. (2007): Computing Robust Counter-Strategies. Advances in Neural Information Processing Systems 20 (NIPS 2007).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Lokal gerechnet unter Python 3.14; die CI ist auf Python 3.12 eingestellt. Die Tabelle neu rechnen (auf dem Entwicklungsrechner rund 25 Minuten): `python tools/make_grid.py`.

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
