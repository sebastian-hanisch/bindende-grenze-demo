"""Textbausteine: Verfahrenstabelle, Annahmen, Symbole und Formeln. Zahlen aus den Messreihen stehen nicht hier, sondern kommen in der App aus data/bdg_results.json."""

METHODS_ROWS = [
    ("Suche mit beiden Kapazitäten (S2)", "Ruin-and-Recreate mit Relocate, Swap, 2-opt, 2-opt* und Verschmelzen; jede Tour muss Masse und Volumen einhalten. Die Referenz der Demo, nicht das Optimum.",
     "Alle Fragen; bei bis zu 12 Kunden gegen ein exaktes Verfahren"),
    ("Haupt-Lösung (S_haupt)", "Dieselbe Suche, aber nur die Hauptdimension zählt (die mit der größeren Mindestfahrzeugzahl; bei Gleichstand die Masse); die andere Kapazität wird ignoriert. "
                               "Start aus der besseren von Savings-Lösung und S2-Lösung, deshalb nie teurer als S2: das ist Bauart, kein Befund.", "Fragen 1 und 2"),
    ("Reparatur roh", "Touren der Haupt-Lösung, die die Nebendimension überladen, verlieren den Kunden mit der größten normierten Last, bis sie zulässig sind; die Entfernten kommen an die billigste "
                      "zulässige Stelle, wenn diese billiger ist als eine eigene Tour (2 mal die Entfernung zum Depot plus Fixkosten), sonst bekommen sie eine eigene Tour.", "Frage 3"),
    ("Reparatur mit lokaler Suche", "Dazu eine lokale Suche ohne Neustarts, die beide Kapazitäten einhält.", "Frage 3"),
    ("Faustregel „größte normierte Last“", "Eine Suche mit einer Zahl je Kunde, w = größeres von Masse/Q_m und Volumen/Q_v, und Kapazität 1: konservativ, die Lösung ist in beiden Kapazitäten zulässig. "
                                           "Der Praxisbegriff „frachtpflichtiges Gewicht“ (das größere von tatsächlichem und volumetrischem Gewicht, so in der Luftfracht, erklärt etwa bei Maersk, „Air cargo chargeable weight calculation explained“, 10. März 2025) bezieht sich auf die Sendung; "
                                           "hier wird je Kunde normiert und die Summe der Normierungen begrenzt. Die Demo behauptet keine Gleichheit.", "Frage 3"),
    ("Faustregel „halbe Summe“", "Wie oben mit w = Mittel aus Masse/Q_m und Volumen/Q_v. Sie garantiert nichts: die Lösung kann eine oder beide Kapazitäten verletzen "
                                 "(die App zeigt die Zulässigkeit je Zeile).", "Frage 3"),
    ("Unabhängiger Prüfer", "Rechnet jede Lösung aus Instanz und Touren neu nach (jeder Kunde genau einmal; Masse und Volumen je Tour, bei der Haupt-Lösung nur in der Hauptdimension, "
                            "bei der „halben Summe“ nur die Kundenpartition); er kennt keinen Löser.", "Alle Lösungen der Messreihen und der App"),
]

ASSUMPTIONS_MARKDOWN = """
| Annahme | Was das heißt |
|---|---|
| Zwei skalare Kapazitäten, keine Geometrie der Ware | Je Tour zählen nur die Summen von Masse und Volumen. Fläche, Stapelbarkeit und Schwerpunkt fehlen (Fläche mit Geometrie: `packrouten-demo`; dieselben zwei Maße ohne Entfernungen: `vektor-packen-demo`). |
| Erzeugte Instanzen | Kunden gleichverteilt im 100 × 100-Gebiet, Mengen ganzzahlig (Standard 5 bis 25; weit 1 bis 40; schief: 80 % mit 3 bis 10 und 20 % mit 25 bis 45; fast gleich 14 bis 16), Fixkosten 250 Entfernungseinheiten (25 Längeneinheiten) je Fahrzeug. Keine Praxisdaten. |
| β ≥ 1 | Das Volumen ist β-mal so locker wie die Masse, die Masse ist also die engere oder gleich enge Kapazität. Aussagen wie „die Masse bindet öfter“ sind eine Folge dieser Rasterwahl, keine Aussage über echte Waren. β < 1 ist nicht Teil der Messung. In allen gemessenen Instanzen ist die Hauptdimension deshalb die Masse: gemessen ist der Preis, das Volumen zu ignorieren, nicht der Preis, die Masse zu ignorieren. |
| Raster | 8 Instanzen je Zelle (n, k, Zusammenhang, β, Reserve). Das Depot in der Mitte oder am Rand (je 72 Zellen); das feine β-Raster nur als Gruppe mit n und k zusammengelegt, die Mengenverteilungen nur für 20 Kunden mit 3 und 40 Kunden mit 5 Ladungen (beide nur Depot Mitte). Eine Zelle mit 8 Instanzen ist grob. |
| Die Suche ist keine Optimalität | Gegen das exakte Verfahren geprüft nur bis 12 Kunden (erste Reihe mit 2 Ladungen und Reserve 0 %, zweite mit 3 Ladungen und Reserve 5 %; β = 1,00 und 2,00; Depot Mitte); bei 40 Kunden sind Kosten eine Obergrenze des Optimums, ein fünffach längerer Lauf findet im Mittel etwas Besseres. |
| Der Preis ist ein Quotient zweier Näherungen | Δ2 ≥ 0 gilt durch den Start der Haupt-Lösung aus S2, das ist Bauart. Die Reparatur ist in einzelnen Instanzen billiger als S2: dort war S2 nicht optimal (die Suche ist nicht exakt). |
| Kein zeitgleicher Vergleich | Reparatur startet aus der Haupt-Lösung, S2 und die Faustregeln starten kalt. Die Haupt-Lösung startet aus der besseren von Savings- und S2-Lösung, die Reparatur kann also von der Vorarbeit der S2-Suche profitieren (wie viel, ist nicht gemessen). Die Tabelle ist keine Rangfolge der Rechenzeit. |
| Zeiten | Alle Rechenzeiten sind lokal gemessen (Wanduhr, ein Prozess, teils unter fremder Last); auf Streamlit Cloud sind sie nicht gemessen. |
"""

NOT_MEASURED = ("Nicht gemessen und nicht versprochen: Fläche und Stapelbarkeit der Ware, Schwerpunkt, Zeitfenster, Fahrerzeiten, Flottenmix, β < 1, Praxisdaten, "
                "mehr als 40 Kunden und andere Fixkosten als 250 im Hauptraster (drei Fixkostenstufen nur als Gruppen). Literatur zu Routing mit mehreren Kapazitäten wurde nicht gelesen, "
                "die Demo nennt deshalb keine Zahlen daraus.")

SYMBOLS_MARKDOWN = """
| Symbol | Bedeutung |
|---|---|
| m_i, v_i | Masse und Volumen des Kunden i |
| Q_m, Q_v | Kapazität eines Fahrzeugs in Masse und Volumen |
| k | Ladungen: die Gesamtmenge füllt k Fahrzeuge (ohne Reserve) |
| s | Reserve in Prozent |
| β | Verhältnis der Lockerheit: das Volumen ist β-mal so locker wie die Masse (β = Prozentwert / 100) |
| R | eine Tour (Folge von Kunden), Länge(R) ihre Länge einschließlich Depot |
| F | Fixkosten je Fahrzeug (250 Entfernungseinheiten) |
| Δ2 | Preis der zweiten Kapazität: Mehrkosten von S2 gegenüber der Haupt-Lösung in Prozent der Kosten der Haupt-Lösung |
| w_i | normierte Last des Kunden i in den Faustregeln |
"""

FORMULAS = [
    r"Q_m = \max\left(\left\lceil \frac{(100+s)\sum_i m_i}{100\,k} \right\rceil,\ \max_i m_i\right)",
    r"Q_v = \max\left(\left\lceil \frac{\beta\,(100+s)\sum_i v_i}{100\,k} \right\rceil,\ \max_i v_i\right)",
    r"\text{Tour } R \text{ zulässig (S2):}\quad \sum_{i\in R} m_i \le Q_m \ \text{ und } \ \sum_{i\in R} v_i \le Q_v",
    r"K = \sum_{R} \bigl(\text{Länge}(R) + F\bigr),\qquad F = 250",
    r"\Delta_2 = \frac{K_{S2} - K_{\mathrm{haupt}}}{K_{\mathrm{haupt}}}",
    r"\text{Lücke der Reparatur} = \frac{K_{\mathrm{Rep}} - K_{S2}}{K_{S2}}",
    r"w_i = \max\left(\frac{m_i}{Q_m},\ \frac{v_i}{Q_v}\right),\qquad \sum_{i\in R} w_i \le 1",
    r"w_i = \frac12\left(\frac{m_i}{Q_m} + \frac{v_i}{Q_v}\right),\qquad \sum_{i\in R} w_i \le 1",
    r"\sigma_R = \sqrt{\frac{1}{|R|}\sum_{i\in R}\left(\ln\frac{m_i}{v_i} - \overline{\ln\frac{m}{v}}\right)^2}",
]
FORMULAS_NOTE = ("Die Hauptdimension ist die mit der größeren Mindestfahrzeugzahl ⌈Σm_i/Q_m⌉ bzw. ⌈Σv_i/Q_v⌉ (bei Gleichstand die Masse). Die Haupt-Lösung hält nur ihre Kapazität ein; "
                 "S2 beide. Die Streuung der Dichte σ_R ist eine Beschreibung der Instanz, keine Größe, die die Suche benutzt.")
