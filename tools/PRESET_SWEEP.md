# Zufalls-Seeds der fünf Presets (zweite Messreihe, Punkt f)

Erzeugt von `tools/preset_sweep_md.py` aus `tools/preset_suche.json` (Suche: `tools/find_preset_seeds.py`) und `data/bdg_results.json`. Alle Läufe: Depot Mitte, Reserve 0 %, Fixkosten 250, 1 000 Iterationen, Kern der Demo (`bdg_core.py`).

## Regeln (die Kriterien sowie Regel 1 und 3 vor der Suche festgelegt; Regel 2 nach dem ersten Lauf ergänzt)

1. Je Preset werden die Zufalls-Seeds 850000, 850001, … der Reihe nach gerechnet und gegen das Kriterium des Presets geprüft (`bdg_messreihe.preset_ok`); die Suche eines Presets endet nach fünf Treffern oder nach 200 Kandidaten.
2. Ein Preset nimmt den ersten Treffer, dessen Zufalls-Seed in keinem Preset mit kleinerer Nummer vorkommt. Jeder Zufalls-Seed erscheint damit in höchstens einem Preset; zwei Presets mit demselben Zufalls-Seed hätten dieselben Orte und Massen (nur das Volumen und die Kapazitäten unterscheiden sich).
3. Die Kandidatennummer ist die Stelle des gewählten Zufalls-Seeds in der Reihe (850000 = 1).

Die zweite Messreihe (Punkt f) hatte je Preset den ersten Treffer genommen und dabei 850000 für die Presets 2 und 4 sowie 850002 für die Presets 1 und 5 gefunden. Die Presets 1 bis 3 behalten ihre Zufalls-Seeds; die Presets 4 und 5 nehmen den nächsten freien Treffer (Regel 2). Der Kern der Demo wiederholt die ersten Treffer der zweiten Messreihe (Punkt f): 850002, 850000 und 850001 für die Presets 1 bis 3 (Kosten und Δ2 gleich, Test `tests/test_reproduktion.py`).

## Ergebnis

| Preset | Kriterium | erster Treffer der Messreihe (Punkt f) | gewählt | Kandidat Nr. | Treffer in der Suche |
|---|---|---|---|---|---|
| 1 Grenzfall (unabhängig, β = 1,15) | Nebendimension in der Haupt-Lösung überladen **und** die Reparatur (mit lokaler Suche) höchstens 1 % über S2 | 850002 (Kandidat 3) | **850002** | 3 | 850002, 850004, 850009, 850011, 850013 |
| 2 Beide Grenzen gleich knapp (gegenläufig, β = 1,00) | Δ2 ≥ 3 % **und** S2 braucht mindestens ein Fahrzeug mehr als die Haupt-Lösung | 850000 (Kandidat 1) | **850000** | 1 | 850000, 850012, 850022, 850029, 850031 |
| 3 Eine Grenze reicht (β = 2,00) | Haupt-Lösung in beiden Kapazitäten zulässig, Δ2 = 0 **und** die Faustregel „größte normierte Last“ mindestens 1 % teurer als S2 | 850001 (Kandidat 2) | **850001** | 2 | 850001, 850002, 850003, 850004, 850005 |
| 4 Gleichlauf (β = 1,15) | Rangkorrelation von Masse und Volumen ≥ 0,8 **und** die Haupt-Lösung zulässig | 850000 (Kandidat 1) | **850003** | 4 | 850000, 850001, 850002, 850003, 850004 |
| 5 Gegenläufig (β = 1,15) | Rangkorrelation ≤ −0,8, Nebendimension überladen **und** Δ2 ≥ 1 % | 850002 (Kandidat 3) | **850004** | 5 | 850002, 850003, 850004, 850006, 850010 |

Kennzahlen der gewählten Instanzen (Haupt-Lösung = nur die Hauptdimension, S2 = beide Kapazitäten; Zähleinheit: je eine Instanz):

| Preset | n, k | ρ, β | Hauptdimension | Δ2 | Reparatur (lokal) gegen S2 | Faustregel gegen S2 | Touren mit Überlast der Nebendimension | Rangkorrelation | Streuung der Dichte | Fahrzeuge S2 / Haupt |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 (Zufalls-Seed 850002) | 20, 3 | unabhängig, 1,15 | Masse | 3,39 % | 0,00 % | 1,64 % | 2 | 0,10 | 0,564 | 4 / 3 |
| 2 (Zufalls-Seed 850000) | 20, 5 | gegenläufig, 1,00 | Masse | 12,78 % | 22,23 % | 15,25 % | 4 | -0,86 | 0,915 | 6 / 5 |
| 3 (Zufalls-Seed 850001) | 40, 3 | unabhängig, 2,00 | Masse | 0,00 % | 0,00 % | 6,38 % | 0 | 0,19 | 0,596 | 3 / 3 |
| 4 (Zufalls-Seed 850003) | 20, 3 | gleichlaufend, 1,15 | Masse | 0,00 % | 0,00 % | 1,43 % | 0 | 0,83 | 0,181 | 4 / 4 |
| 5 (Zufalls-Seed 850004) | 20, 3 | gegenläufig, 1,15 | Masse | 4,05 % | 7,11 % | 19,20 % | 1 | -0,84 | 1,057 | 4 / 4 |

Grenzen: Die Kennzahlen gelten für diese einzelnen Instanzen und sind kein Befund; die Befunde stehen in den Messreihen (Zellen mit je 8 Instanzen). Die Kriterien wurden vor der Suche festgelegt (vor den Läufen der zweiten Messreihe); Δ2 ≥ 0 gilt durch den Warmstart der Haupt-Lösung aus S2. Preset 1 zeigt, dass die Reparatur mit lokaler Suche dieselben Kosten wie S2 erreichen kann; Preset 2 zeigt den entgegengesetzten Fall.

Festgehalten in `bdg_messreihe.PRESET_SEEDS = (850002, 850000, 850001, 850003, 850004)`.
