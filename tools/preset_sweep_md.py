"""Schreibt tools/PRESET_SWEEP.md aus tools/preset_suche.json und data/bdg_results.json (Bericht der Seed-Suche; nichts wird gerechnet).

  python tools/preset_sweep_md.py"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import bdg_messreihe as M  # noqa: E402

KRIT = [
    "Nebendimension in der Haupt-Lösung überladen **und** die Reparatur (mit lokaler Suche) höchstens 1 % über S2",
    "Δ2 ≥ 3 % **und** S2 braucht mindestens ein Fahrzeug mehr als die Haupt-Lösung",
    "Haupt-Lösung in beiden Kapazitäten zulässig, Δ2 = 0 **und** die Faustregel „größte normierte Last“ mindestens 1 % teurer als S2",
    "Rangkorrelation von Masse und Volumen ≥ 0,8 **und** die Haupt-Lösung zulässig",
    "Rangkorrelation ≤ −0,8, Nebendimension überladen **und** Δ2 ≥ 1 %",
]


RHO = {"unabhaengig": "unabhängig", "gleichlaufend": "gleichlaufend", "gegenlaeufig": "gegenläufig"}


def f(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def main():
    spec = json.loads((ROOT / "tools" / "preset_suche.json").read_text(encoding="utf-8"))
    res = json.loads((ROOT / "data" / "bdg_results.json").read_text(encoding="utf-8"))
    ap0 = {x["preset"]: x for x in res["preset_seeds_ap0"]["ap0_treffer"]}
    out = ["# Zufalls-Seeds der fünf Presets (zweite Messreihe, Punkt f)", "",
           "Erzeugt von `tools/preset_sweep_md.py` aus `tools/preset_suche.json` (Suche: `tools/find_preset_seeds.py`) und `data/bdg_results.json`. Alle Läufe: Depot Mitte, Reserve 0 %, "
           "Fixkosten 250, 1 000 Iterationen, Kern der Demo (`bdg_core.py`).", "",
           "## Regeln (die Kriterien sowie Regel 1 und 3 vor der Suche festgelegt; Regel 2 nach dem ersten Lauf ergänzt)", "",
           "1. Je Preset werden die Zufalls-Seeds 850000, 850001, … der Reihe nach gerechnet und gegen das Kriterium des Presets geprüft (`bdg_messreihe.preset_ok`); die Suche eines Presets endet nach fünf Treffern oder nach 200 Kandidaten.",
           "2. Ein Preset nimmt den ersten Treffer, dessen Zufalls-Seed in keinem Preset mit kleinerer Nummer vorkommt. Jeder Zufalls-Seed erscheint damit in höchstens einem Preset; zwei Presets mit demselben Zufalls-Seed hätten dieselben Orte und Massen (nur das Volumen und die Kapazitäten unterscheiden sich).",
           "3. Die Kandidatennummer ist die Stelle des gewählten Zufalls-Seeds in der Reihe (850000 = 1).", "",
           "Die zweite Messreihe (Punkt f) hatte je Preset den ersten Treffer genommen und dabei 850000 für die Presets 2 und 4 sowie 850002 für die Presets 1 und 5 gefunden. Die Presets 1 bis 3 behalten ihre Zufalls-Seeds; "
           "die Presets 4 und 5 nehmen den nächsten freien Treffer (Regel 2). Der Kern der Demo wiederholt die ersten Treffer der zweiten Messreihe (Punkt f): 850002, 850000 und 850001 für die Presets 1 bis 3 (Kosten und Δ2 gleich, Test `tests/test_reproduktion.py`).", "",
           "## Ergebnis", "",
           "| Preset | Kriterium | erster Treffer der Messreihe (Punkt f) | gewählt | Kandidat Nr. | Treffer in der Suche |", "|---|---|---|---|---|---|"]
    for g in spec["gewaehlt"]:
        i = g["preset"]
        out.append(f"| {i} {g['name']} | {KRIT[i - 1]} | {ap0[i]['seed']} (Kandidat {ap0[i]['kandidaten']}) | **{g['seed']}** | {g['kandidat_nr']} | {', '.join(str(s) for s in g['ok_seeds'])} |")
    out += ["", "Kennzahlen der gewählten Instanzen (Haupt-Lösung = nur die Hauptdimension, S2 = beide Kapazitäten; Zähleinheit: je eine Instanz):", "",
            "| Preset | n, k | ρ, β | Hauptdimension | Δ2 | Reparatur (lokal) gegen S2 | Faustregel gegen S2 | Touren mit Überlast der Nebendimension | Rangkorrelation | Streuung der Dichte | Fahrzeuge S2 / Haupt |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in res["presets"]["presets"]:
        s2, hp = p["loesungen"]["S2"]["V"], p["loesungen"]["haupt"]["V"]
        out.append(f"| {p['preset']} (Zufalls-Seed {p['seed']}) | {p['n']}, {p['k']} | {RHO[p['rho']]}, {f(p['beta'] / 100)} | {'Masse' if p['haupt_dim'] == 'm' else 'Volumen'} | {f(p['d2'])} % | {f(p['rep_luecke'])} % | {f(p['fracht_luecke'])} % | "
                   f"{p['neben_ueberlast']} | {f(p['rangkorrelation'])} | {f(p['streuung_der_dichte'], 3)} | {s2} / {hp} |")
    out += ["", "Grenzen: Die Kennzahlen gelten für diese einzelnen Instanzen und sind kein Befund; die Befunde stehen in den Messreihen (Zellen mit je 8 Instanzen). Die Kriterien wurden vor der Suche festgelegt (vor den Läufen der zweiten Messreihe); "
            "Δ2 ≥ 0 gilt durch den Warmstart der Haupt-Lösung aus S2. Preset 1 zeigt, dass die Reparatur mit lokaler Suche dieselben Kosten wie S2 erreichen kann; Preset 2 zeigt den entgegengesetzten Fall.", "",
            f"Festgehalten in `bdg_messreihe.PRESET_SEEDS = {M.PRESET_SEEDS}`."]
    (ROOT / "tools" / "PRESET_SWEEP.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("tools/PRESET_SWEEP.md geschrieben")


if __name__ == "__main__":
    main()
