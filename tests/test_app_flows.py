"""Abläufe der App (AppTest): Regler und Permalink, Live-Instanz mit und ohne Faustregeln, Hinweise ohne Zelle, Preset-Geschichte, Tabs und Expander."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

import bdg_constants as K

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    for key, value in state.items():
        at.session_state[key] = value
    if state:
        at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at):
    return " ".join([m.value for m in at.markdown] + [c.value for c in at.caption] + [i.value for i in at.info] + [w.value for w in at.warning] + [s.value for s in at.success])


def test_standardlauf_zeigt_die_vier_kernfragen_und_die_preset_geschichte():
    at = _app()
    text = _texte(at)
    for frage in ("Kernfrage 1", "Kernfrage 2", "Kernfrage 3", "Kernfrage 4"):
        assert frage in text
    assert "Diese Instanz (Zufalls-Seed 850002" in text and "Kriterium" in text
    assert len(at.get("plotly_chart")) >= 10


def test_live_instanz_mit_40_kunden_und_faustregel_knopf():
    at = _app(n_radio=40, k_radio=3, rho_radio="unabhaengig", beta_select=130, reserve_radio=0, depot_radio="mitte", dist_radio="std", seed_input=123)
    assert "Diese Instanz (Zufalls-Seed" not in _texte(at)            # kein Preset: keine Geschichte
    knoepfe = [b for b in at.button if b.key == "faust_btn"]
    assert len(knoepfe) == 1
    knoepfe[0].click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not [b for b in at.button if b.key == "faust_btn"]          # nach dem Rechnen steht der Knopf nicht mehr da
    assert any("Faustregel" in str(c) for c in at.dataframe[0:]) or "Faustregel" in _texte(at)


def test_mengenverteilung_ausserhalb_der_gemessenen_gruppen_nennt_den_grund():
    at = _app(dist_radio="weit", beta_select=115, seed_input=77)          # weit ist nur bei 1,00, 1,25 und 2,00 gemessen
    assert "gibt es nur Gruppen bei β" in _texte(at)


def test_reserve_5_beim_feinen_raster_nennt_die_gruppe():
    at = _app(reserve_radio=5, beta_select=115, seed_input=77)
    assert "Reserve 5 %" in _texte(at) and "Gruppe (" in _texte(at)


def test_beta_im_feinen_raster_nennt_die_gruppe_und_ihre_instanzzahl():
    at = _app(beta_select=115, seed_input=77)
    text = _texte(at)
    assert "Gruppe (" in text and "n und k zusammengelegt" in text and "Instanzen" in text


def test_permalink_rastet_ein_und_spiegelt_die_einstellungen():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["beta"] = "1.17"
    at.query_params["n"] = "33"
    at.query_params["rho"] = "gleichlaufend"
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state["beta_select"] == 115 and at.session_state["n_radio"] == 40 and at.session_state["rho_radio"] == "gleichlaufend"
    assert at.query_params["beta"] == ["115"] or at.query_params["beta"] == "115"


def test_neue_instanz_wuerfelt_einen_seed_unter_300():
    at = _app()
    at.sidebar.button[len(K.PRESETS)].click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert 0 <= at.session_state["seed_input"] <= K.OWN_SEED_MAX


def test_expander_und_tabs_sind_da_und_die_formeln_haben_je_einen_block():
    at = _app()
    labels = [e.label for e in at.expander]
    assert any("Wie wir das erreichen" in label for label in labels) and "Wie funktioniert diese Demo?" in labels and any("Mathematische" in label for label in labels)
    assert len(at.get("latex")) == 9
    assert [t.label for t in at.tabs][:5] == ["📋 Verfahren", "🔎 Zellen", "🧰 Billige Wege", "📍 Depot und Fixkosten", "📈 Messreihe"]
