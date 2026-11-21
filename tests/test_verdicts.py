"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt die Evidenz einer Zelle oder Gruppe, nicht Zufalls-Seeds. Damit prüft der Test die Grenzen (≥, >) und jede genannte Zahl
direkt; ohne diese Datei überleben Mutanten der Verdikt-Arithmetik (Schwellen, Vorzeichen, Zähler im Text), weil die App-Tests sie nicht treffen."""

import pytest

import bdg_evaluation as E
import bdg_results as R


def _ev(art="zelle", m=8, ueber=0.0, d2=0.0, med=0.0, ge1=0.0, rep=0.0, dv=0.0, fr=0.0, klasse=None, beschreibung="Zelle X", hinweis=""):
    return {"art": art, "m": m, "beschreibung": beschreibung, "hinweis": hinweis, "ueber": ueber, "d2_mittel": d2, "d2_median": med, "d2_ge1": ge1, "rep_luecke": rep, "rep_dV": dv,
            "fracht_luecke": fr, "klasse": klasse or {"m1": None, "m2": None, "m4": None, "m5": None}}


def _kl(m1=None, m2=None, m4=None, m5=None):
    return {"m1": m1, "m2": m2, "m4": m4, "m5": m5}


# ------------------------------------------------------------------------------------------------ Klassen: Schwellen inklusive

@pytest.mark.parametrize("share,erwartet", [(0.0, "nie"), (0.10, "nie"), (0.1001, "dazwischen"), (0.4999, "dazwischen"), (0.50, "oft"), (1.0, "oft")])
def test_klasse_m1_schwellen(share, erwartet):
    assert E.klasse_m1(share) == erwartet


@pytest.mark.parametrize("mean,share,erwartet", [(2.0, 0.5, "relevant"), (2.0, 0.4999, "dazwischen"), (1.9999, 1.0, "dazwischen"), (0.5, 0.0, "dazwischen"), (0.4999, 1.0, "nicht relevant"),
                                                 (5.0, 0.9, "relevant")])
def test_klasse_m2_schwellen(mean, share, erwartet):
    assert E.klasse_m2(mean, share) == erwartet


@pytest.mark.parametrize("gap,dv,erwartet", [(1.0, 0.1, "reicht"), (1.0, None, "reicht"), (1.0001, 0.0, "dazwischen"), (0.5, 0.1001, "dazwischen"), (3.0, 0.0, "reicht nicht"),
                                             (0.0, 0.3, "reicht nicht"), (2.99, 0.29, "dazwischen"), (2.99, None, "dazwischen")])
def test_klasse_m4_schwellen(gap, dv, erwartet):
    assert E.klasse_m4(gap, dv) == erwartet


@pytest.mark.parametrize("gap,erwartet", [(1.0, "reicht"), (1.0001, "dazwischen"), (2.9999, "dazwischen"), (3.0, "reicht nicht"), (-0.5, "reicht")])
def test_klasse_m5_schwellen(gap, erwartet):
    assert E.klasse_m5(gap) == erwartet


# ------------------------------------------------------------------------------------------------ Verdikte: Art und Zahlen im Text

def test_verdict_reicht_oft_ist_eine_warnung_mit_anteil_und_instanzzahl():
    kind, text = E.verdict_reicht(_ev(ueber=0.625, klasse=_kl(m1="oft")))
    assert kind == "warning" and "reicht hier oft nicht" in text and "in 62,5 % der 8 Instanzen" in text and "Zelle X" in text


def test_verdict_reicht_nie_ist_erfolg_und_dazwischen_ist_info():
    assert E.verdict_reicht(_ev(ueber=0.0, klasse=_kl(m1="nie")))[0] == "success"
    kind, text = E.verdict_reicht(_ev(ueber=0.25, klasse=_kl(m1="dazwischen")))
    assert kind == "info" and "Zwischen „nie“ und „oft“" in text and "25,0 %" in text


def test_verdict_ohne_evidenz_nennt_den_hinweis():
    for fn in (E.verdict_reicht, E.verdict_preis, E.verdict_reparatur, E.verdict_faustregel):
        kind, text = fn(_ev(art="keine", ueber=None, d2=None, med=None, rep=None, fr=None, hinweis="Keine Zelle hier."))
        assert kind == "info" and "Keine Zelle hier." in text


def test_verdict_preis_zeigt_mittel_median_und_anteil_ab_ein_prozent():
    kind, text = E.verdict_preis(_ev(d2=4.25, med=0.0, ge1=0.75, klasse=_kl(m2="relevant")))
    assert kind == "warning" and "mittleres Δ2 4,2 % (Median 0,0 %)" in text      # 4,25 wird auf 4,2 gerundet (Python rundet auf die gerade Ziffer)
    assert "in 75,0 % der Instanzen mindestens 1 %" in text
    assert E.verdict_preis(_ev(d2=0.1, klasse=_kl(m2="nicht relevant")))[0] == "success"
    assert E.verdict_preis(_ev(d2=1.0, klasse=_kl(m2="dazwischen")))[0] == "info"


def test_verdict_preis_ohne_median_und_ohne_anteil_laesst_beides_weg():
    kind, text = E.verdict_preis(_ev(art="gruppe", d2=1.0, med=None, ge1=None, klasse=_kl(m2="dazwischen")))
    assert "Median" not in text and "der Instanzen mindestens 1 %" not in text and "mittleres Δ2 1,0 %" in text


def test_verdict_reparatur_arten_und_fahrzeugzahl():
    kind, text = E.verdict_reparatur(_ev(rep=0.5, dv=0.0, klasse=_kl(m4="reicht")))
    assert kind == "success" and "0,5 %" in text and "0,00 Fahrzeuge mehr" in text
    kind, text = E.verdict_reparatur(_ev(rep=4.0, dv=0.5, klasse=_kl(m4="reicht nicht")))
    assert kind == "warning" and "4,0 %" in text and "0,50 Fahrzeuge" in text
    assert E.verdict_reparatur(_ev(rep=2.0, klasse=_kl(m4="dazwischen")))[0] == "info"
    kind, text = E.verdict_reparatur(_ev(art="gruppe", rep=2.0, dv=None, klasse=_kl(m4="dazwischen")))
    assert "Fahrzeuge mehr" not in text


def test_verdict_faustregel_arten():
    assert E.verdict_faustregel(_ev(fr=0.5, klasse=_kl(m5="reicht")))[0] == "success"
    kind, text = E.verdict_faustregel(_ev(fr=6.1, klasse=_kl(m5="reicht nicht")))
    assert kind == "warning" and "6,1 %" in text and "größte normierte Last" in text
    assert E.verdict_faustregel(_ev(fr=2.0, klasse=_kl(m5="dazwischen")))[0] == "info"


# ------------------------------------------------------------------------------------------------ Kennzahlen einer Lösung

def _rec(main="m", haupt_routes=None, s2_cost=1100, haupt_cost=1000):
    return {"main": main, "S2": {"cost": s2_cost, "V": 4, "ov": [0, 0], "routes": [{"um": 0.97, "uv": 0.5}, {"um": 0.5, "uv": 0.99}]},
            "haupt": {"cost": haupt_cost, "V": 3, "ov": [0, 1], "routes": haupt_routes or [{"um": 0.9, "uv": 1.2}, {"um": 0.97, "uv": 0.8}, {"um": 0.5, "uv": 1.0}]},
            "rep": {"cost": 1150, "V": 4, "ov": [0, 0], "routes": []}, "err": {"S2": [], "haupt": [], "rep": ["Masse"]}}


def test_d2_und_luecke_haben_die_richtige_basis():
    rec = _rec()
    assert E.d2_of(rec) == pytest.approx(10.0)                                  # (1100 − 1000) / 1000
    assert E.gap_to_s2(rec, "rep") == pytest.approx(4.5454545, rel=1e-6)        # (1150 − 1100) / 1100
    assert E.rel(5, 0) == 0.0


def test_neben_ueber_zaehlt_nur_werte_ueber_eins_in_der_nebendimension():
    assert E.neben_ueber(_rec("m")) == [(1, 1.2)]          # Hauptdimension Masse: Nebendimension Volumen; exakt 1,0 ist nicht überladen
    rec = _rec("v", haupt_routes=[{"um": 1.05, "uv": 0.9}, {"um": 1.0, "uv": 0.5}])
    assert E.neben_ueber(rec) == [(1, 1.05)]
    assert E.neben_text(_rec("m")) == "Volumen" and E.neben_text(_rec("v")) == "Masse"


def test_bindend_dim_schwelle_ist_inklusive_und_braucht_die_groessere_dimension():
    assert E.bindend_dim({"um": 0.95, "uv": 0.5}) == "Masse"
    assert E.bindend_dim({"um": 0.9499, "uv": 0.5}) == "–"
    assert E.bindend_dim({"um": 0.5, "uv": 1.0}) == "Volumen"
    assert E.bindend_dim({"um": 0.97, "uv": 0.99}) == "Volumen"
    assert E.bindend_dim({"um": 0.97, "uv": 0.97}) == "–"
    assert E.bindend_dim({"um": 0.85, "uv": 0.5}, 0.80) == "Masse"


def test_verdeckter_leerraum_grenzen():
    assert E.verdeckter_leerraum({"um": 0.90, "uv": 0.60})
    assert not E.verdeckter_leerraum({"um": 0.8999, "uv": 0.60})
    assert not E.verdeckter_leerraum({"um": 0.95, "uv": 0.6001})
    assert E.verdeckter_leerraum({"um": 0.3, "uv": 1.2})


def test_bindend_flags_und_zulaessigkeit():
    rec = _rec()
    assert E.bindend_flags(rec) == (True, True)
    assert E.zulaessig_beide(rec, "S2") and not E.zulaessig_beide(rec, "haupt")
    assert E.ueberlast_text(rec, "S2") == "ja"
    assert E.ueberlast_text(rec, "haupt") == "nein: Volumen in 1 Touren überladen"
    rec["haupt"]["ov"] = [2, 3]
    assert E.ueberlast_text(rec, "haupt") == "nein: Masse in 2 Touren, Volumen in 3 Touren überladen"
    assert E.pruefer_beanstandungen(rec) == {"rep": ["Masse"]}
    assert E.zulaessig(rec, "S2") and not E.zulaessig(rec, "rep")


def test_verfahren_rows_nur_berechnete_verfahren_in_fester_reihenfolge():
    rows = E.verfahren_rows(_rec())
    assert [r["key"] for r in rows] == ["haupt", "rep", "S2"]
    assert rows[-1]["Lücke zu S2"] is None and rows[1]["Lücke zu S2"] == pytest.approx(4.5454545, rel=1e-6)


def test_verdict_instanz_mit_und_ohne_ueberlast():
    kind, text = E.verdict_instanz(_rec())
    assert kind == "warning" and "**1 von 3 Touren**" in text and "120 %" in text and "10,0 %" in text and "+1 Fahrzeuge" in text
    rec = _rec(haupt_routes=[{"um": 0.9, "uv": 0.8}], s2_cost=1000)
    rec["haupt"]["V"] = 4
    kind, text = E.verdict_instanz(rec)
    assert kind == "success" and "kostet hier nichts" in text and "Δ2 = 0,0 %" in text
    # zulässige Haupt-Lösung, aber S2 fand eine teurere Lösung: Streuung der Suche, kein Preis der zweiten Kapazität (Aussagenprüfung B2)
    rec = _rec(haupt_routes=[{"um": 0.9, "uv": 0.8}])
    rec["haupt"]["V"] = 4
    kind, text = E.verdict_instanz(rec)
    assert kind == "info" and "kostet hier nichts" not in text and "Streuung der Suche, kein Preis der zweiten Kapazität" in text and "10,0 %" in text


def test_kennzahl_anteile_zaehlt_wechsel_und_irre_je_instanzen_ohne_gleichstand():
    m3b = {"Masse-Füllgrad": {"n": 126, "wechsel": 39, "irre": 33}}
    w, i = E.kennzahl_anteile(m3b, "Masse-Füllgrad")
    assert w == pytest.approx(39 / 126) and i == pytest.approx(33 / 126)


# ------------------------------------------------------------------------------------------------ Evidenz: Zelle, Gruppe, Verteilung, nichts

def _res():
    zelle = {"n": 20, "k": 3, "rho": "unabhaengig", "beta": 100, "s": 0, "m": 8, "ueber": 0.9, "d2_mittel": 3.0, "d2_median": 2.0, "d2_anteil_ge1": 0.8, "rep_luecke": 2.0, "rep_dV": 0.1,
             "fracht_luecke": 5.0, "klasse": {"m1": "oft", "m2": "relevant", "m4": "dazwischen", "m5": "reicht nicht"}}
    rand = dict(zelle, ueber=0.1, klasse={"m1": "nie", "m2": "dazwischen", "m4": "reicht", "m5": "reicht"})
    punkt = {"rho": "unabhaengig", "s": 0, "beta": 115, "n": 24, "ueber": 0.4583, "d2_mittel": 0.84, "d2_anteil_ge1": 0.33, "rep_luecke": 0.57, "fracht_luecke": 6.1}
    return {"hauptraster": {"zellen": [zelle]}, "depot_rand": {"zellen": [rand]}, "uebergang": {"punkte": [punkt]},
            "mengenverteilungen": {"verteilungen": {"weit": {"je_rho_beta": {"unabhaengig|100": {"n": 16, "ueber": 1.0, "d2_mittel": 4.0, "d2_median": 3.0, "d2_anteil_ge1": 0.9},
                                                                                        "unabhaengig|200": {"n": 16, "ueber": 0.0, "d2_mittel": 0.0, "d2_median": 0.0, "d2_anteil_ge1": 0.0},
                                                                                        "gleichlaufend|125": {"n": 16, "ueber": 0.2, "d2_mittel": 1.0, "d2_median": 0.5, "d2_anteil_ge1": 0.4}}}}}}


def test_evidenz_zelle_gruppe_verteilung_und_keine():
    res = _res()
    z = E.evidenz(res, 20, 3, "unabhaengig", 100, 0, "mitte", "std")
    assert z["art"] == "zelle" and z["m"] == 8 and z["klasse"]["m1"] == "oft" and "Depot Mitte" in z["beschreibung"]
    r = E.evidenz(res, 20, 3, "unabhaengig", 100, 0, "rand", "std")
    assert r["art"] == "zelle" and r["klasse"]["m1"] == "nie" and "Depot Rand" in r["beschreibung"]
    g = E.evidenz(res, 20, 3, "unabhaengig", 115, 0, "mitte", "std")
    assert g["art"] == "gruppe" and g["m"] == 24 and g["klasse"] == {"m1": "dazwischen", "m2": "dazwischen", "m4": "reicht", "m5": "reicht nicht"} and "zusammengelegt" in g["beschreibung"]
    g_rand = E.evidenz(res, 20, 3, "unabhaengig", 115, 0, "rand", "std")
    assert "Depot Mitte" in g_rand["hinweis"]
    v = E.evidenz(res, 40, 5, "unabhaengig", 100, 0, "mitte", "weit")
    assert v["art"] == "verteilung" and v["m"] == 16 and v["klasse"]["m1"] == "oft" and v["klasse"]["m4"] is None and v["rep_luecke"] is None
    # Klasse des Preises auch für die Gruppen der Mengenverteilungen (Aussagenprüfung B1: vorher immer „dazwischen“)
    assert v["klasse"]["m2"] == "relevant" and v["d2_ge1"] == 0.9
    kind, text = E.verdict_preis(v)
    assert kind == "warning" and "spürbar" in text and "4,0 %" in text and "dazwischen" not in text
    v2 = E.evidenz(res, 40, 5, "unabhaengig", 200, 0, "mitte", "weit")
    kind, text = E.verdict_preis(v2)
    assert v2["klasse"]["m2"] == "nicht relevant" and kind == "success" and "kaum" in text and "0,0 %" in text
    v3 = E.evidenz(res, 40, 5, "gleichlaufend", 125, 0, "mitte", "weit")
    kind, text = E.verdict_preis(v3)
    assert v3["klasse"]["m2"] == "dazwischen" and kind == "info" and "dazwischen" in text
    nichts = E.evidenz(res, 20, 3, "unabhaengig", 115, 5, "mitte", "std")
    assert nichts["art"] == "keine" and "keine Zelle und keine Gruppe" in nichts["hinweis"]
    nichts2 = E.evidenz(res, 20, 3, "unabhaengig", 115, 0, "mitte", "weit")
    assert nichts2["art"] == "keine" and "Mengenverteilung" in nichts2["hinweis"]


def test_evidenz_mit_den_echten_daten_findet_jede_zelle_des_rasters():
    res = R.load()
    for depot in ("mitte", "rand"):
        for n in (20, 40):
            for k in (3, 5):
                for rho in ("unabhaengig", "gleichlaufend", "gegenlaeufig"):
                    for beta in (100, 125, 200):
                        for s in (0, 5):
                            ev = E.evidenz(res, n, k, rho, beta, s, depot, "std")
                            assert ev["art"] == "zelle" and ev["m"] == 8, (depot, n, k, rho, beta, s)
    for beta in (100, 105, 110, 115, 120, 125, 130, 140, 150, 200):
        for s in (0, 5):
            assert E.evidenz(res, 20, 3, "unabhaengig", beta, s, "mitte", "std")["art"] in ("zelle", "gruppe")


def test_format_helfer():
    assert E.fz(1.2345, 2) == "1,23" and E.fpct(4.0) == "4,0 %" and E.fshare(0.625, 1) == "62,5 %" and E.beta_text(115) == "1,15" and E.beta_text(200) == "2,00"


def test_vor_beta_stern_nennt_die_stufe_darunter():
    punkte = [{"rho": "gegenlaeufig", "s": 0, "beta": 150, "n": 24, "ueber": 0.2083}, {"rho": "gegenlaeufig", "s": 0, "beta": 200, "n": 32, "ueber": 0.0},
              {"rho": "gegenlaeufig", "s": 0, "beta": 140, "n": 24, "ueber": 0.29}, {"rho": "unabhaengig", "s": 0, "beta": 100, "n": 32, "ueber": 0.9}]
    assert E.vor_beta_stern(punkte, "gegenlaeufig", 0, 200) == (150, 0.2083, 24)
    assert E.vor_beta_stern(punkte, "gegenlaeufig", 0, 140) is None
    assert E.vor_beta_stern(punkte, "gegenlaeufig", 0, None) is None
    assert E.vor_beta_stern(punkte, "unabhaengig", 0, 100) is None
