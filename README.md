# Gewicht oder Volumen: welche Grenze bindet? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-bindende-grenze-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`, Gruppe „Transport & Tourenplanung“). Ein Fahrzeug ist durch **Masse** und **Volumen** begrenzt. Die Demo fragt: **Wann reicht es, nur mit einer der beiden Zahlen zu planen, und was kostet es, wenn man die zweite Grenze ignoriert und die Lösung nachträglich zulässig machen muss?** Sie zeigt eine Instanz live (Suche mit beiden Kapazitäten, Planung nur mit der Hauptdimension, Reparatur; die Faustregeln auf Knopfdruck) und stützt jede Aussage auf **vorgerechnete Messreihen** über Zufallsinstanzen.

## Warum dieses Problem

Eine Lieferung kann nach Gewicht voll sein und nach Volumen nicht, oder umgekehrt. Wer Touren mit einer einzigen Mengenzahl plant, übersieht die zweite Grenze; ob sie verletzt ist, zeigt erst die Beladung. Ob das viel kostet, zeigt die Messung an erzeugten Instanzen: in Abhängigkeit davon, wie locker das Volumen gegenüber der Masse ist (β), ob schwere Stücke auch groß sind (Zusammenhang von Masse und Volumen) und wie unterschiedlich die Dichte der Kunden ist (die Streuung der Dichte nur als Beschreibung, siehe Befunde). Die Kernfrage der Demo lautet deshalb: **wovon hängt der Preis ab?** Ursachen werden nicht behauptet, nur gemessene Zusammenhänge.

## Modell

Eine Instanz besteht aus einem Depot und n Kunden mit ganzzahliger Masse und ganzzahligem Volumen (erzeugte Daten, keine Praxisdaten). Jedes Fahrzeug hat zwei Kapazitäten Q_m und Q_v. Q_m wird so gewählt, dass die Gesamtmasse k Fahrzeuge füllt (plus Reserve), und Q_v aus der Gesamtmenge an Volumen und β; beide sind mindestens so groß wie der größte einzelne Kunde. Die Kosten einer Lösung sind die Summe aus Weglängen und Fixkosten je Fahrzeug (250 Entfernungseinheiten, 25 Längeneinheiten). Die Formeln stehen im 📐-Expander der App.

β ≥ 1 heißt: das Volumen ist β-mal so locker wie die Masse, die Masse ist also die engere oder gleich enge Kapazität. Aussagen wie „die Masse bindet öfter“ sind deshalb eine **Folge dieser Rasterwahl** und keine Aussage über echte Waren. β < 1 ist nicht gemessen. In allen gemessenen Instanzen (2 976 von 2 976 aller Reihen) ist die Hauptdimension deshalb die Masse: gemessen ist der Preis, das Volumen zu ignorieren, nicht der Preis, die Masse zu ignorieren.

## Methodik

- **Suche mit beiden Kapazitäten (S2):** Start mit dem Savings-Verfahren, dann Ruin-and-Recreate mit Relocate, Swap, 2-opt, 2-opt* und Verschmelzen, 1 000 Iterationen; jede Tour hält Masse und Volumen ein. Das ist die Referenz der Demo, nicht das Optimum.
- **Haupt-Lösung:** dieselbe Suche, aber nur die **Hauptdimension** zählt (die mit der größeren Mindestfahrzeugzahl, bei Gleichstand die Masse). Sie startet aus der besseren von Savings-Lösung und S2-Lösung und ist deshalb nie teurer als S2: **Δ2 ≥ 0 ist Bauart, kein Befund.**
- **Preis der zweiten Kapazität Δ2** = (Kosten S2 − Kosten Haupt-Lösung) / Kosten Haupt-Lösung.
- **Reparatur:** Touren der Haupt-Lösung, die die Nebendimension überladen, verlieren den Kunden mit der größten normierten Last, bis sie zulässig sind; die Entfernten kommen an die billigste zulässige Stelle, wenn diese billiger ist als eine eigene Tour (2 mal die Entfernung zum Depot plus Fixkosten), sonst bekommen sie eine eigene Tour (roh); dazu eine lokale Suche ohne Neustarts (mit lokaler Suche). Die Reparatur startet aus der Haupt-Lösung, S2 und die Faustregeln starten kalt: **kein Vergleich bei gleichem Rechenaufwand.** Weil die Haupt-Lösung ihrerseits aus der besseren von Savings- und S2-Lösung startet, kann die Reparatur von der Vorarbeit der S2-Suche profitieren; wie viel das ausmacht, ist nicht gemessen.
- **Faustregeln:** „größte normierte Last“ (je Kunde das größere von Masse/Q_m und Volumen/Q_v, Summe höchstens 1, die Lösung ist dann in beiden Kapazitäten zulässig) und „halbe Summe“ (Mittel statt Maximum; garantiert nichts). Der Praxisbegriff „frachtpflichtiges Gewicht“ (das größere von tatsächlichem und volumetrischem Gewicht) kommt aus der Luftfracht (z. B. Maersk, „Air cargo chargeable weight calculation explained“, 10. März 2025) und bezieht sich auf die Sendung; die Faustregel hier normiert je Kunde und begrenzt die Summe. Gleichheit wird nicht behauptet; Literatur zu Routing mit mehreren Kapazitäten wurde nicht gelesen.
- **Unabhängiger Prüfer:** rechnet jede Lösung aus Instanz und Touren neu nach (jeder Kunde genau einmal; Masse und Volumen je Tour, bei der Haupt-Lösung nur in der Hauptdimension, bei der „halben Summe“ nur die Kundenpartition); er kennt keinen Löser.
- **Streuung der Dichte** einer Instanz = Standardabweichung von ln(Masse/Volumen) über die Kunden. Sie ist eine Beschreibung, keine Größe, die die Suche benutzt.

## Befunde (gemessen, keine Behauptungen)

Zähleinheiten: **Zelle** = (n, k, Zusammenhang, β, Reserve) mit 8 Instanzen; das **Hauptraster** hat 72 Zellen und 576 Instanzen (Depot Mitte, Mengen 5 bis 25, Fixkosten 25 Längeneinheiten, β ∈ {1,00; 1,25; 2,00}, Reserve 0 % und 5 %). Das feine β-Raster liegt nur als **Gruppe** mit n und k zusammengelegt vor (24 bis 32 Instanzen je Punkt, Depot Mitte). Die Mengenverteilungen (und der Vergleich mit „Standard“) gibt es nur für zwei Kombinationen, 20 Kunden mit 3 Ladungen und 40 Kunden mit 5 Ladungen (Depot Mitte, Reserve 0 %, 16 Instanzen je Verteilung, Zusammenhang und β). Schwellen für „nie/oft“, „spürbar/kaum“ und „reicht“ sind gesetzt, nicht hergeleitet. Die Zahlen stammen aus zwei Messreihen über erzeugte Instanzen: einer ersten (Hauptraster, Depot Rand mit 3 Ladungen, Orakel bei 10 und 12 Kunden, Suche bei 40 Kunden mit 3 Ladungen) und einer zweiten (Mengenverteilungen, Fixkosten, feines β-Raster, Depot Rand mit 5 Ladungen, weitere Orakel-Instanzen, Suche bei 40 Kunden mit 5 Ladungen, Plattform, Rechenzeit). Jede Zahl prüft ein Test gegen `data/bdg_results.json` (Spalte „Test“); die Datei selbst wird aus den Rohdaten beider Messreihen erzeugt und von `tests/test_reproduktion.py` mit ihnen verglichen, wenn sie vorliegen.

| Frage | Befund | Test |
|---|---|---|
| Reicht eine Kapazität? | Von den 72 Zellen sind 35 „nie überladen“ (höchstens 10 % der Instanzen überladen die zweite Grenze, bei 8 Instanzen also keine), 29 „oft“ (mindestens die Hälfte) und 8 dazwischen. Trennend (auf einer Stufe „oft“ in mindestens 60 % der Zellen, auf einer anderen in höchstens 20 %) ist über alle anderen Stufen gemittelt nur β: „oft“ in 100 % der Zellen bei β = 1,00, in 21 % bei β = 1,25 und in 0 % bei β = 2,00. Bei gegebenem β hängt die Überlast auch vom Zusammenhang ab: bei β = 1,25 überladen 0,0 %, 15,6 % und 48,4 % der je 64 Instanzen bei gleichlaufender, unabhängiger und gegenläufiger Ware. Die Reserve ändert den Anteil der „oft“-Zellen kaum (41,7 % bei 0 %, 38,9 % bei 5 %), verschiebt aber den Übergang (nächste Zeile). | `test_claim_reicht_zellenklassen` |
| Hilft die Streuung der Dichte je Tour? | Kontrolle auf Tour-Ebene: von 1 435 Touren der Hauptdimension mit Auslastung ab 0,95 und mindestens zwei Kunden sind in der Hälfte mit hoher Streuung 18,1 % überladen (717 Touren), in der mit niedriger 13,1 % (718 Touren). Der Unterschied von 5,0 Prozentpunkten liegt unter der gesetzten Schwelle von 30: die Kontrolle ist nicht erfüllt, die Rolle der Dichte-Streuung ist auf Tour-Ebene nur schwach belegt. | `test_claim_reicht_beta_und_m1b` |
| Wo liegt der Übergang? | Feines β-Raster (zehn Stufen von 1,00 bis 2,00, Gruppen mit 24 bis 32 Instanzen, Depot Mitte): bei Reserve 0 % trifft die Überlast ab β = 1,10 (gleichlaufend), 1,25 (unabhängig) und 2,00 (gegenläufig) höchstens noch 10 % der Instanzen und bei keiner größeren Stufe mehr; bei Reserve 5 % ab 1,10, 1,30 und 1,50. Bei gegenläufiger Ware und Reserve 0 % sind es bei β = 1,50 noch 20,8 %; zwischen 1,50 und 2,00 ist nichts gemessen, der Übergang kann dazwischen liegen. Eine Monotonieverletzung bei unabhängiger Ware und Reserve 0 %. | `test_claim_uebergang_beta_stern` |
| Was kostet die zweite Kapazität? | Δ2 ist schief verteilt (Hauptraster, 576 Instanzen, die drei Stufen β = 1,00; 1,25 und 2,00 mit gleichem Gewicht): in 60,4 % der Instanzen null, im Mittel 1,42 %, im Median 0,00 %, im größten Fall 16,86 %; mindestens 1 % in 31,8 %, mindestens 5 % in 9,9 %. Die 60,4 % sind eine Folge der Stufenwahl: Δ2 ist bei β = 1,00 in 11,5 % der Instanzen null (Median 2,82 %), bei 1,25 in 74,0 % und bei 2,00 in 95,8 %. Mittleres Δ2 bei β = 1,00: 3,71 %, bei 1,25: 0,49 %, bei 2,00: 0,05 %. Zellen: 17 „spürbar“ (Mittel ab 2 % und bei mindestens der Hälfte der Instanzen ab 1 %), 41 „kaum“ (Mittel unter 0,5 %), 14 dazwischen. | `test_claim_preis_verteilung` |
| Gilt das für jede Mengenverteilung? | Nein. Bei β = 1,00 überladen bei „Standard“ (5 bis 25) 92 %, bei „weit“ (1 bis 40) 96 %, bei „schief“ (80 % mit 3 bis 10, 20 % mit 25 bis 45) 96 % und bei „fast gleich“ (14 bis 16) 21 % der je 48 Instanzen bei β = 1,00 (je Verteilung 144 Instanzen über drei β-Stufen) die zweite Grenze (bei β = 2,00 überall 0 %); mittleres Δ2 bei β = 1,00: 3,93 %, 3,14 %, 4,68 % und 0,38 %. Über alle β ist Δ2 bei „weit“ in 55,6 % der Instanzen null (Median 0,00 %), bei „schief“ nur in 44,4 % (Median 0,45 %), bei „fast gleich“ in 90,3 % (Median 0,00 %, größter Wert 5,46 %). „Meist null und manchmal groß“ gilt im Standard erst ab β = 1,25 (bei β = 1,00 ist Δ2 nur in 11,5 % der Instanzen null) und über alle β bei „weit“, bei „schief“ nicht, und bei „fast gleich“ ist der Preis auch bei β = 1,00 klein. | `test_claim_mengenverteilungen` |
| Was ordnet den Preis? | Beschreibung, **nicht vorab festgelegt**: ordnet man die 144 Instanzen der Mengenverteilungen „weit“, „schief“ und „fast gleich“ (20 Kunden mit 3 und 40 Kunden mit 5 Ladungen, Depot Mitte, Reserve 0 %) bei β = 1,00 in drei Gruppen nach der Streuung der Dichte, überladen im unteren Drittel 21 %, im mittleren 92 % und im oberen 100 % der Instanzen die zweite Grenze, mittleres Δ2 0,38 %, 3,04 % und 4,78 %. Die Drittel sind aber im Kern die Gruppen selbst: das untere besteht ausschließlich aus „fast gleich“ (48 von 48), das mittlere und das obere aus „weit“ und „schief“; zwischen dem mittleren und dem oberen trennt der Zusammenhang (gleichlaufend 32 von 48 im mittleren, gegenläufig 30 von 48 im oberen). Innerhalb einer Verteilung ist der Unterschied zwischen niedriger und hoher Streuung klein (je 24 Instanzen je Hälfte): bei „weit“ überladen 91,7 % gegen 100,0 %, bei „schief“ 91,7 % gegen 100,0 %, bei „fast gleich“ 12,5 % gegen 29,2 %. Die Aufstellung unterscheidet die Gruppen; sie trennt die Streuung nicht von Verteilung und Zusammenhang und belegt keine Ursache. | `test_claim_streuung_terzile` |
| Reicht die Reparatur? | Die hier beschriebene Reparatur gegen S2 (Hauptraster): roh im Mittel 4,33 % teurer, mit lokaler Suche 1,24 % (Median 0,00 %); in 365 der 576 Instanzen ist die Haupt-Lösung schon zulässig. Zellen: 39 „reicht“ (höchstens 1 % und höchstens 0,1 Fahrzeuge mehr), 17 „reicht nicht“ (ab 3 % oder ab 0,3 Fahrzeugen mehr), 16 dazwischen. In 18 Instanzen ist die Reparatur billiger als S2: dort war S2 nicht optimal (die Suche ist nicht exakt). | `test_claim_reparatur` |
| Was taugt die Faustregel? | „Größte normierte Last“ liegt im Mittel 5,66 % über S2 (Median 4,85 %, größter Wert 27,04 %) und braucht in 303 der 576 Instanzen mehr Fahrzeuge; Zellen: 12 „reicht“ (höchstens 1 %), 43 „reicht nicht“ (ab 3 %), 17 dazwischen. Die „halbe Summe“ ist nur in 28 der 576 Instanzen zulässig. In 4 Instanzen ist die Faustregel billiger als S2. | `test_claim_faustregel` |
| Führt eine Auslastungskennzahl in die Irre? | Wählt man unter drei Lösungen (S2, Reparatur mit lokaler Suche, „größte normierte Last“) die mit der besten Kennzahl, wechselt der Rang gegenüber der Kostenrangfolge: bei der mittleren bindenden Auslastung in 41 % von 188 Instanzen (13 % aller 576; die gewählte Lösung kostet in 33 % dieser 188 mindestens 1 % mehr), beim Masse-Füllgrad in 31 % von 126 (26 %), beim Volumen-Füllgrad in 22 % von 130 (15 %). Bezugsgröße sind Instanzen ohne Gleichstand (388 von 576 sind ausgeschlossen, weil die beiden billigsten der drei Lösungen gleich teuer sind oder die beiden höchsten Werte der Kennzahl gleich sind); Füllgrade hängen an der Fahrzeugzahl. | `test_claim_kennzahlen` |
| Wie oft bindet welche Dimension? | In S2 (2 551 Touren des Hauptrasters) bindet bei Schwelle 0,95 die Masse in 45 % der Touren, das Volumen in 9 %; „verdeckter Leerraum“ (eine Dimension ab 90 %, die andere höchstens 60 %) kommt in 25 % der Touren vor. Das ist eine Folge von β ≥ 1, keine Aussage über echte Waren. | `test_claim_bindung_der_touren` |
| Hängt der Preis am Depot? | Mittleres Δ2 am Rand 1,67 % gegen 1,42 % in der Mitte; 15 von 72 Zellen wechseln die Klasse des Preises (Schwelle der Messreihe: höchstens 12 von 72). Der Preis hängt in einem Teil der Zellen am Depot. | `test_claim_depot` |
| Und an den Fixkosten? | Nur Zellen mit 3 Ladungen, Reserve 0 % und β = 1,00 oder 1,25 (12 Zellen je Stufe, 96 Instanzen, dieselben Zufalls-Seeds), mittleres Δ2 bei β = 1,00 bei 5, 25 und 100 Längeneinheiten je Fahrzeug: 2,46 %, 3,34 % und 9,53 %; „spürbar“ in 4, 4 und 7 von 12 Zellen. Der Wert für 25 Längeneinheiten (3,34 %) ist das Mittel dieser Teilmenge, nicht das des Hauptrasters (3,71 %). Für 5 Ladungen, Reserve 5 % und andere Mengenverteilungen nicht gemessen. Fixkosten sind kein Regler der App. | `test_claim_fixkosten` |
| Ist die Suche gut? | Gegen das exakte Verfahren (nur bis 12 Kunden; Depot Mitte; β = 1,00 und 2,00; Mengen 5 bis 25; erste Reihe 60 Instanzen mit 2 Ladungen und Reserve 0 %, zweite 48 Instanzen mit 3 Ladungen und Reserve 5 %): S2 trifft das Optimum in 104 von 108 Instanzen; in den vier anderen (alle mit 12 Kunden) liegt es 1,01 % bis 2,17 % darüber (1,01 %, 1,11 %, 1,47 % und 2,17 %), in keiner Instanz darunter; mittlere Lücke 0,077 % (erste Reihe) und 0,023 % (zweite Reihe). Bei 40 Kunden senkt ein fünffach längerer Lauf mit Start aus der kürzeren Suche die Kosten von S2 im Mittel um 0,28 % (k = 3, 54 Instanzen, größte 3,18 %) bzw. 0,21 % (k = 5, 54 Instanzen, größte 4,49 %; 7 Instanzen um mehr als 0,5 %); ein kalt gestarteter Lauf mit gleichem Budget (12 Instanzen, je 6 mit k = 3 und k = 5) lag in 10 genau auf dem langen Lauf, in einer um 0,94 % darunter und in einer um 0,46 % darüber; der mittlere Abstand von 0,12 % besteht aus diesen beiden Instanzen. Die Kosten bei 40 Kunden sind Obergrenzen der Kosten des Optimums. | `test_claim_suche_orakel`, `test_claim_suche_n40` |
| Plattform | Windows (Python 3.14.6) und Linux (Python 3.12.14, unter WSL2 auf demselben Rechner) liefern bei 24 von 24 Instanzen identische Lösungen (n = 20 und 40, β = 1,00 und 1,25); andere Hardware ist nicht geprüft. | `test_claim_plattform` |
| Wie lange rechnet das? | Lokal gemessen (Wanduhr, ein Prozess, Python 3.14.6, Last 15 %, 6 Läufe je Zeile; auf Streamlit Cloud **nicht gemessen**): Kern bei 20 Kunden im Mittel 1,9 s, bei 40 Kunden 4,5 s (4,1 bis 5,3 s); Faustregeln bei 20 Kunden 1,8 s, bei 40 Kunden 4,7 s. Die zweite Messreihe (Rechner teils unter fremder Last) ergab bei 40 Kunden Prozesszeit im Mittel 5,16 s und bei 20 Kunden Prozesszeit im Mittel 2,12 s, aber Wanduhr im Mittel 9,34 s (größter Wanduhrwert über alle Instanzen 21,87 s): unter Last dauert dieselbe Rechnung deutlich länger. | `test_claim_rechenzeit` |
| Presets | Fünf Presets mit den Zufalls-Seeds 850002, 850000, 850001, 850003 und 850004; jeder Zufalls-Seed kommt höchstens in einem Preset vor, die Kriterien standen vor der Suche fest (`tools/PRESET_SWEEP.md`). | `test_claim_presets` |

## Ehrliche Grenzen

- **Erzeugte Instanzen, zwei skalare Dimensionen.** Kunden gleichverteilt im Gebiet, Mengen 5 bis 25 (andere Verteilungen nur als Gruppen), Fixkosten 25 Längeneinheiten, ohne Geometrie der Ware, Zeitfenster und Fahrerzeiten. Keine Praxisdaten; die Ergebnisse zeigen, wovon eine Größe abhängt, nicht, wie hoch sie bei Ihnen ausfällt.
- **β ≥ 1.** Dass die Masse öfter bindet als das Volumen, ist eine Folge der Rasterwahl (Abschnitt „Modell“); die Hauptdimension ist in allen gemessenen Instanzen die Masse.
- **Zellen mit 8 Instanzen sind grob.** Das feine β-Raster ist eine Gruppe mit n und k zusammengelegt (Depot Mitte), die Mengenverteilungen gibt es nur für zwei Kombinationen von n und k, keine davon als Zelle mit 8 Instanzen.
- **Der Preis ist ein Quotient zweier Näherungen.** Δ2 ≥ 0 ist Bauart (Warmstart); beide Lösungen sind Suchergebnisse. Das exakte Verfahren gibt es nur bis 12 Kunden; bei 40 Kunden sind die Kosten Obergrenzen.
- **Der Preis hängt am Depot und an den Fixkosten** (siehe Befunde): Aussagen gelten für das Depot Mitte bzw. 25 Längeneinheiten, sofern nicht anders genannt.
- **Die Dichte-Streuung als Ordnung des Preises ist eine nachträgliche Beschreibung** aus drei Verteilungen, nicht vorab festgelegt, und auf Tour-Ebene nur schwach gestützt (Kontrolle nicht erfüllt).
- **Zeiten sind lokal gemessen.** Auf Streamlit Cloud sind sie nicht gemessen.
- **Nicht gemessen und nicht versprochen:** Fläche und Stapelbarkeit (siehe `packrouten-demo`), Schwerpunkt, Flottenmix, β < 1, mehr als 40 Kunden, andere Fixkosten im Hauptraster, Routing-Literatur.

## Verifikation

- **Kern:** Handbeispiele (drei Kunden, Kosten und Δ2 von Hand), unabhängiger Prüfer, Zufall (SplitMix64, Referenzwerte), Neu-Rechnen der gespeicherten Presets und einiger Instanzen mit 20 und 40 Kunden (`tests/test_core.py`, `tests/test_rng.py`, `tests/test_reproduktion.py`).
- **Orakel:** `tests/test_oracle_bindende_grenze.py` rechnet bei bis zu 12 Kunden Partitionen und Tourkosten (Held-Karp) unabhängig und vergleicht mit der Suche (Lücke höchstens 1,5 % je wiederholter Zeile, nie unter dem Optimum; die größte Lücke der Messreihen ist 2,17 %).
- **Messreihe:** `tests/test_messreihe.py` und `tests/test_results.py` prüfen Klassen, Bewertungen und Zählungen; `tests/test_reproduktion.py` rechnet `data/bdg_results.json` aus den Rohdaten nach, wenn sie neben dem Demo-Ordner liegen (`python tools/dump_results.py --check`).
- **Claims:** `tests/test_claims.py` prüft jede Zahl dieser README gegen `data/bdg_results.json` (Spalte „Test“); Zahlen, die sich aus den Zellen der Datei ergeben (Preis, Klassen), rechnet der Test aus den Zellen neu, die übrigen (Terzile, Kontrolle auf Tour-Ebene, Orakel, Suche bei 40 Kunden) stehen als feste Werte der Datei und werden nur von `tests/test_reproduktion.py` gegen die Rohdaten gehalten, wenn diese vorliegen.
- **Verdikte:** reine Funktionen in `bdg_evaluation.py`, an handgesetzten Werten getestet (`tests/test_verdicts.py`).
- **Oberfläche:** AppTest-Rauchtest, jeder Regler und jedes Preset (`tests/test_app.py` mit dem Smoke-Test des Portfolios, `tests/test_app_flows.py`), Layout, Presets, Footer, PDF-Export, Laufzeit-Importe.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `bdg_core.py` | Kern: Instanzen, Suche mit beiden Kapazitäten, Haupt-Lösung, Reparatur, Faustregeln, Prüfer, exaktes Verfahren |
| `bdg_rng.py` | SplitMix64 (plattformfester Zufall) |
| `bdg_messreihe.py` | Raster, Klassen und Bewertungen der Messreihen als reine Funktionen |
| `bdg_results.py` | Laden und Zugriff auf `data/bdg_results.json` |
| `bdg_live.py` | Live-Rechnung mit Zwischenspeicher |
| `bdg_constants.py` | Regler-Stufen, Schwellen, Farben, Presets |
| `bdg_evaluation.py` | Evidenz je Einstellung und Verdikte (reine Funktionen) |
| `bdg_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Knopf |
| `bdg_layout.py` | Fester Kopf (Stylesheet) |
| `bdg_visualization.py` | Plotly-Abbildungen |
| `bdg_texts.py`, `bdg_stories.py` | Textbausteine (Verfahren, Annahmen, Formeln) und Geschichten der Presets aus den gespeicherten Kennzahlen |
| `bdg_pdf_export.py` | PDF-Export der Instanz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu (Streamlit Cloud behält sie sonst bis zum Neustart) |
| `data/bdg_results.json` | Aggregate der Messreihen und die gespeicherten Lösungen der Presets (keine Rohdaten) |
| `tools/dump_results.py` | erzeugt die Ergebnisdatei aus den Rohdaten der Messreihen (`--check` vergleicht) |
| `tools/find_preset_seeds.py`, `tools/PRESET_SWEEP.md` | Suche der Preset-Zufalls-Seeds, Regel und Kennzahlen |
| `tools/MESSUNG_LIVE.md` | lokale Messung der Live-Rechenzeit |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Kern, Orakel, Messreihe, Claims, Verdikte, Presets, Layout, AppTest, Footer, PDF, Laufzeit-Importe |

## Bewusst nicht umgesetzt

- **Geometrie der Ware:** Fläche, Stapelbarkeit und Reihenfolge des Entladens stehen in [Packen und Routen](https://sebastianhanisch-packrouten-demo.streamlit.app/). Dieselben zwei Maße ohne Entfernungen zeigt [Vektor-Packen](https://sebastianhanisch-vektor-packen-demo.streamlit.app/); eine skalare Kapazität mit Fixkosten [Fahrzeuge oder Kilometer](https://sebastianhanisch-fahrzeuggroesse-demo.streamlit.app/).
- **β < 1, mehr als 40 Kunden, Flottenmix, Zeitfenster:** nicht gemessen.
- **Fixkosten als Regler:** im Hauptraster ist nur eine Stufe gemessen; drei Stufen liegen als Gruppen vor und stehen als Tabelle in der App.
- **Zeit auf Streamlit Cloud:** nicht gemessen; die App nennt alle Zeiten „lokal gemessen“.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und pandas.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Transporte kombinieren](https://sebastianhanisch.net/transporte-kombinieren.html).
