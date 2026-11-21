"""Geschichten der Presets: ein kurzer Absatz aus den gespeicherten Kennzahlen der Preset-Instanz (nicht von Hand geschrieben, damit jede Zahl aus den Daten kommt).

Die Kennzahlen gelten für diese eine Instanz und sind kein Befund; die Befunde stehen in den Zellen und Gruppen der Messreihen (Kernfragen weiter unten)."""

from __future__ import annotations

import bdg_evaluation as E

KRITERIEN = {
    1: "Die Haupt-Lösung überlädt die zweite Grenze, und die Reparatur mit lokaler Suche liegt höchstens 1 % über der Suche mit beiden Kapazitäten.",
    2: "Δ2 mindestens 3 % und mindestens ein Fahrzeug mehr, wenn beide Grenzen gelten.",
    3: "Die Haupt-Lösung ist in beiden Kapazitäten zulässig (Δ2 = 0), und die Faustregel „größte normierte Last“ liegt mindestens 1 % über der Suche mit beiden Kapazitäten.",
    4: "Rangkorrelation von Masse und Volumen mindestens 0,8 und die Haupt-Lösung in beiden Kapazitäten zulässig.",
    5: "Rangkorrelation höchstens −0,8, die Nebendimension in der Haupt-Lösung überladen und Δ2 mindestens 1 %.",
}


def story(idx, p):
    """Markdown-Absatz zur Preset-Instanz `p` (Datensatz aus bdg_results.preset)."""
    s2, ha = p["loesungen"]["S2"], p["loesungen"]["haupt"]
    dv = s2["V"] - ha["V"]
    neben = "Volumen" if p["haupt_dim"] == "m" else "Masse"
    hauptd = "Masse" if p["haupt_dim"] == "m" else "Volumen"
    if p["neben_ueberlast"]:
        ueber = f"Die Haupt-Lösung ({hauptd}) überlädt in {p['neben_ueberlast']} Touren die Nebendimension ({neben})."
    else:
        ueber = f"Die Haupt-Lösung ({hauptd}) hält auch die Nebendimension ({neben}) ein."
    return (f"**Diese Instanz (Zufalls-Seed {p['seed']}, Kandidat {p['kandidat_nr']} der Suche):** {ueber} Mit beiden Kapazitäten kostet die Lösung {E.fpct(p['d2'], 2)} mehr (Δ2; "
            f"{s2['V']} statt {ha['V']} Fahrzeuge, {dv:+d}). Die Reparatur mit lokaler Suche liegt {E.fpct(p['rep_luecke'], 2)} über der Suche mit beiden Kapazitäten, "
            f"die Faustregel „größte normierte Last“ {E.fpct(p['fracht_luecke'], 2)}. Rangkorrelation von Masse und Volumen {E.fz(p['rangkorrelation'], 2)}, "
            f"Streuung der Dichte {E.fz(p['streuung_der_dichte'], 2)}. Gewählt nach dem Kriterium: {KRITERIEN[idx]} "
            "Das Kriterium wurde vor der Suche der Zufalls-Seeds festgelegt; die Kennzahlen gelten für diese eine Instanz und sind kein Befund.")
