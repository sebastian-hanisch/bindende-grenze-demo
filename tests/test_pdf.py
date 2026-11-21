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
