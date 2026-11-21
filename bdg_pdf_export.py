"""Tourenplan als PDF (fpdf2, Standardschriften): Einstellungen, Kennzahlen, Verfahren gegen die Suche und die Touren mit Auslastung in Masse und Volumen.
Sonderzeichen werden vorher bereinigt: Gedankenstrich, Minuszeichen, Euro, Pfeile, griechische Buchstaben und Emoji stürzen die Standardschriften sonst ab
(DEMO-PLAYBOOK, fpdf2-Falle)."""

from fpdf import FPDF

import bdg_constants as K
import bdg_evaluation as E

_REPLACE = {"–": "-", "—": "-", "−": "-", "€": "EUR", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "→": "->", "×": "x", "±": "+/-",
            "≤": "<=", "≥": ">=", "·": "-", "…": "...", "β": "beta", "ρ": "rho", "Δ": "Delta", "Σ": "Summe", "σ": "sigma"}
NAMES = (("haupt", "Haupt-Lösung (nur die Hauptdimension)"), ("rep", "Reparatur roh"), ("repp", "Reparatur mit lokaler Suche"), ("fracht", "Faustregel größte normierte Last"),
         ("summe", "Faustregel halbe Summe"), ("repsumme", "Reparatur der Summen-Lösung"), ("S2", "Suche mit beiden Kapazitäten (S2)"))


def clean(text: str) -> str:
    """Nur Zeichen der Standardschrift (Latin-1) behalten; bekannte Sonderzeichen ersetzen, Unbekanntes (Emoji) streichen."""
    for old, new in _REPLACE.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "ignore").decode("latin-1")


def zulaessig_text(rec, key):
    """Zulässigkeit einer Lösung in BEIDEN Kapazitäten, aus den Überlasten je Tour (`ov`), nicht aus dem Prüfer, der die Haupt-Lösung nur in ihrer Dimension prüft."""
    if E.zulaessig_beide(rec, key):
        return "zulässig in beiden Kapazitäten"
    return "nicht zulässig: " + E.ueberlast_text(rec, key).removeprefix("nein: ")


def verfahren_zeilen(rec):
    """Eine Zeile je berechnetem Verfahren (Kosten, Fahrzeuge, Distanz, Lücke zur Suche, Zulässigkeit in beiden Kapazitäten)."""
    zeilen = []
    for key, name in NAMES:
        if key not in rec:
            continue
        e = rec[key]
        gap = "" if key == "S2" else f", Lücke zur Suche {E.fpct(E.gap_to_s2(rec, key))}"
        zeilen.append(f"{name}: Kosten {e['cost']}, {e['V']} Fahrzeuge, Distanz {E.fz(e['D'], 1)}{gap}; {zulaessig_text(rec, key)}.")
    return zeilen


def build_pdf(st, rec, quelle="") -> bytes:
    """`st`: Einstellungen (bdg_live.Settings); `rec`: Datensatz aus bdg_live.record (mit oder ohne Faustregeln); `quelle`: woher die Lösungen stammen."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, clean("Gewicht oder Volumen: Tourenplan"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, clean(
        f"{st.n} Kunden, {st.k} Ladungen, Masse und Volumen {K.RHO_LABEL[st.rho]}, beta = {E.beta_text(st.beta)}, Reserve {st.s} %, Depot {K.DEPOT_LABEL[st.depot]}, "
        f"Mengenverteilung {K.DIST_LABEL[st.dist]}, Zufalls-Seed {st.seed}. Fixkosten je Fahrzeug {K.F_FIX} Entfernungseinheiten. Hauptdimension: {E.dim_text(rec['main'])} "
        f"(Mindestfahrzeuge: Masse {rec['kmin_m']}, Volumen {rec['kmin_v']}). {quelle}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, clean("Verfahren auf dieser Instanz"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for zeile in verfahren_zeilen(rec):
        pdf.multi_cell(0, 5, clean(zeile), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, clean(f"Preis der zweiten Kapazität Delta2 = {E.fpct(E.d2_of(rec))} (Basis: Kosten der Haupt-Lösung; durch den Start der Haupt-Lösung aus S2 nie negativ)."),
                   new_x="LMARGIN", new_y="NEXT")
    for key, name in (("S2", "Suche mit beiden Kapazitäten (S2)"), ("haupt", "Haupt-Lösung")):
        pdf.ln(3)
        if pdf.get_y() > 230:
            pdf.add_page()
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, clean(f"Touren: {name}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for i, (tour, info) in enumerate(zip(rec[key]["tours"], rec[key]["routes"])):
            stops = " - ".join(f"K{c}" for c in tour)
            neben = info["uv"] if rec["main"] == "m" else info["um"]
            mark = " (Nebendimension überladen)" if neben > 1.0 else ""
            pdf.multi_cell(0, 5, clean(f"Tour {i + 1}: Masse {E.fshare(info['um'])}, Volumen {E.fshare(info['uv'])}, {info['nc']} Kunden{mark}: Depot - {stops} - Depot"),
                           new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, clean("Eine Instanz, kein Beleg: die Aussagen der Demo stützen sich auf die vorgerechneten Messreihen (8 Instanzen je Zelle im Hauptraster). "
                               "Zwei skalare Kapazitäten ohne Geometrie; Distanz in Längeneinheiten des 100 x 100-Gebiets."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
