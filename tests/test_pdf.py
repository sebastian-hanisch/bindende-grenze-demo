"""PDF-Export: Sonderzeichen werden bereinigt (fpdf2-Standardschriften), der Tourenplan lässt sich für ein Preset und für eine Live-Instanz mit und ohne Faustregeln ausgeben."""

import bdg_constants as K
import bdg_live as L
import bdg_pdf_export as PDF


def test_clean_ersetzt_sonderzeichen_und_streicht_emoji():
    text = PDF.clean("Fahrzeuge – Σd ≥ 20 % → ± 5 € „Test“ 🚚 ✓ Δ β ρ σ − ≤")
    for zeichen in "–→±€🚚✓Δβρσ−≤Σ":
        assert zeichen not in text
    assert "Fahrzeuge" in text and ">= 20" in text and "EUR" in text and "Summe" in text and "beta" in text and "rho" in text and "Delta" in text
    text.encode("latin-1")                                       # muss in der Standardschrift darstellbar sein
    assert PDF.clean("Größe, Lücke, Maße, überladen") == "Größe, Lücke, Maße, überladen"          # Umlaute und ß bleiben


def test_pdf_fuer_ein_preset_mit_allen_verfahren():
    st = L.settings_from_preset(list(K.PRESETS.values())[1])
    rec, quelle = L.record(st)
    data = PDF.build_pdf(st, rec, quelle)
    assert data[:5] == b"%PDF-" and len(data) > 1500


def test_pdf_fuer_eine_live_instanz_ohne_und_mit_faustregeln():
    st = L.Settings(12, 3, "gleichlaufend", 125, 0, "mitte", "fast", 995003)
    for mit in (False, True):
        rec, quelle = L.record(st, mit_faust=mit)
        data = PDF.build_pdf(st, rec, quelle)
        assert data[:5] == b"%PDF-" and len(data) > 1500


def test_pdf_zulaessigkeit_nennt_die_ueberlast_je_dimension():
    """Die Zulässigkeit im PDF steht für BEIDE Kapazitäten (Überlast je Tour), nicht nur für die Prüferliste: die halbe Summe und die Haupt-Lösung des ersten Presets überladen Touren."""
    st = L.settings_from_preset(list(K.PRESETS.values())[0])
    rec, _ = L.record(st, mit_faust=True)
    zeilen = {z.split(":")[0]: z for z in PDF.verfahren_zeilen(rec)}
    assert any("nicht zulässig: Masse in" in z and "überladen" in z for z in zeilen.values())            # die halbe Summe überlädt die Masse
    haupt = zeilen["Haupt-Lösung (nur die Hauptdimension)"]
    assert "nicht zulässig: Volumen in" in haupt and "zulässig;" not in haupt
    assert zeilen["Suche mit beiden Kapazitäten (S2)"].endswith("zulässig in beiden Kapazitäten.")
    assert zeilen["Faustregel größte normierte Last"].endswith("zulässig in beiden Kapazitäten.")
