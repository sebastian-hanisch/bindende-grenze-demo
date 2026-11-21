"""Ergebnisdatei data/bdg_results.json: Aufbau, Zählungen und die Kennzahlen der Messreihen als feste Werte.

Die festen Werte sind die der Messreihen (Vormessung: messreihe_kapazitaeten/analyse.json und ERGEBNIS.md; AP 0: messreihe_kapazitaeten_ap0/analyse.json und ERGEBNIS.md). Sie
wurden beim Bau der Datei gegen beide analyse.json verglichen (0 Abweichungen, auch bei den Zellen- und Ampelzahlen); tests/test_reproduktion.py wiederholt den Vergleich, wenn die
Rohdaten neben dem Demo-Ordner liegen."""

import json

import pytest

import bdg_messreihe as M
import bdg_results as R

RES = R.load()
H = RES["hauptraster"]


# ------------------------------------------------------------------------------------------------ Aufbau

def test_version_quelle_und_groesse():
    assert RES["version"] == 1 and "zweite Messreihe" in RES["quelle"] and "Rohdaten liegen nicht im Repo" in RES["quelle"]
    for wort in ("Vormessung", "AP 0"):
        assert wort not in RES["quelle"]
    assert R.PATH.stat().st_size < 300_000                                                 # Aggregate und fünf Presets, keine Rohdaten


def test_zaehlungen_der_rohdaten():
    assert RES["zaehlung"] == {"hauptraster": 576, "depot_rand_k3": 288, "n1": 192, "m6": 60, "k2": 54, "a1": 432, "a2": 192, "b": 1008, "c1": 60, "c2": 48, "d": 60, "f": 5, "g": 288}
    assert H["n_instanzen"] == 576 and H["n_zellen"] == 72 and len(H["zellen"]) == 72
    assert all(c["m"] == 8 and len(c["d2_je_instanz"]) == 8 for c in H["zellen"])
    assert len(RES["depot_rand"]["zellen"]) == 72 and all(c["m"] == 8 for c in RES["depot_rand"]["zellen"])


def test_zellen_in_der_reihenfolge_des_rasters_und_ohne_doppelte():
    keys = [(c["n"], c["k"], c["rho"], c["beta"], c["s"]) for c in H["zellen"]]
    assert keys == M.main_cells()
    assert [(c["n"], c["k"], c["rho"], c["beta"], c["s"]) for c in RES["depot_rand"]["zellen"]] == M.main_cells()


def test_klassen_je_zelle_zaehlen_wie_die_ampeln():
    for q, pos in (("m1", "oft"), ("m2", "relevant"), ("m3", "gemischt"), ("m4", "reicht nicht"), ("m5", "reicht nicht")):
        counted = {}
        for c in H["zellen"]:
            counted[c["klasse"][q]] = counted.get(c["klasse"][q], 0) + 1
        assert counted == H["ampel"][q]["klassen"], q
        assert H["ampel"][q]["pos"] == counted.get(pos, 0)


def test_histogramm_von_delta2_deckt_alle_instanzen():
    assert sum(b["n"] for b in H["delta2"]["histogramm"]) == 576
    assert [b["n"] for b in H["delta2"]["histogramm"]] == [348, 26, 19, 46, 80, 48, 9]
    assert H["delta2"]["histogramm"][0]["n"] / 576 == pytest.approx(H["delta2"]["anteil_null"], abs=1e-4)


def test_instanzwerte_je_zelle_passen_zum_zellenmittel():
    for c in H["zellen"]:
        assert c["d2_mittel"] == pytest.approx(sum(c["d2_je_instanz"]) / 8, abs=1e-3)
        assert c["d2_median"] == pytest.approx(sorted(c["d2_je_instanz"])[3:5][0] / 2 + sorted(c["d2_je_instanz"])[3:5][1] / 2, abs=1e-3)
        assert min(c["d2_je_instanz"]) >= 0                                                # Δ2 ≥ 0 durch den Warmstart: Konstruktionseffekt, kein Befund
        assert 0 <= c["ueber"] <= 1 and 0 <= c["bind_beide"] <= 1


# ------------------------------------------------------------------------------------------------ Vormessung

def test_hauptraster_ampeln_und_klassen():
    a = H["ampel"]
    assert (a["m1"]["ampel"], a["m2"]["ampel"], a["m3"]["ampel"], a["m4"]["ampel"], a["m5"]["ampel"], a["gesamt"]) == ("GELB", "GRÜN", "GRÜN", "GRÜN", "GELB", "GELB")
    assert a["m1"]["klassen"] == {"nie": 35, "oft": 29, "dazwischen": 8}
    assert a["m2"]["klassen"] == {"relevant": 17, "nicht relevant": 41, "dazwischen": 14}
    assert a["m3"]["klassen"] == {"gemischt": 17, "einheitlich": 38, "dazwischen": 17}
    assert a["m4"]["klassen"] == {"reicht nicht": 17, "reicht": 39, "dazwischen": 16}
    assert a["m5"]["klassen"] == {"reicht nicht": 43, "reicht": 12, "dazwischen": 17}
    assert [a[q]["trennend"] for q in ("m1", "m2", "m3", "m4", "m5")] == [["β"], ["β"], ["β"], ["β"], []]


def test_m1_trennender_faktor_beta():
    sh = H["ampel"]["m1"]["anteile_je_stufe"]["β"]
    assert sh == {"100": 1.0, "125": 0.2083, "200": 0.0}                                  # Anteil „oft“-Zellen je Stufe (24 Zellen je Stufe)
    assert H["m1b"]["erfuellt"] is False and H["m1b"]["niedrig"] == [718, 0.1309] and H["m1b"]["hoch"] == [717, 0.1813]   # Kontrolle M1b: Unterschied 0,050 statt ≥ 0,30


def test_preis_der_zweiten_kapazitaet_ist_schief():
    d = H["delta2"]
    assert (d["mittel"], d["median"], d["max"]) == (1.4157, 0.0, 16.8613)
    assert (d["anteil_null"], d["anteil_ge1"], d["anteil_ge5"]) == (0.6042, 0.3177, 0.099)
    assert d["mittel_bei_beta"] == {"100": 3.7112, "125": 0.4855, "200": 0.0504}
    assert d["mittel"] > d["median"]                                                       # Mittel und Median weichen stark ab: die Verteilung ist schief
    assert H["touren"]["s2"] == 2551 and H["touren"]["masse_bindend"] == 1160 and H["touren"]["volumen_bindend"] == 239 and H["touren"]["verdeckter_leerraum"] == 639


def test_reparatur_und_faustregeln():
    r, f = H["reparatur"], H["faustregel"]
    assert (r["roh_mittel"], r["lokal_mittel"], r["lokal_median"], r["billiger_als_s2_lokal"], r["haupt_schon_zulaessig"]) == (4.33, 1.2368, 0.0, 18, 365)
    assert (f["mehrkosten_mittel"], f["mehrkosten_median"], f["mehr_fahrzeuge"], f["billiger_als_s2"]) == (5.6614, 4.8538, 303, 4)
    assert (f["summe_zulaessig"], f["summe_unzulaessig_n"]) == (28, 548) and f["summe_zulaessig"] + f["summe_unzulaessig_n"] == 576
    assert H["m3b"]["bindende Auslastung"] == {"n": 188, "wechsel": 77, "irre": 62}


def test_pruefer_fehler_und_nullspalten():
    assert H["pruefer_fehler"] == {}                                                       # kein Fehler in 576 Instanzen und sieben Lösungen
    assert H["nullspalten"] == ["S2_ueberlast", "fracht_ueberlast", "haupt_ueberlast_haupt", "rep_ueberlast", "repp_ueberlast", "repsumme_ueberlast"]   # nach Konstruktion erwartet (Zulässigkeit)
    assert H["rangkorrelation"] == {"gegenlaeufig": -0.874, "gleichlaufend": 0.875, "unabhaengig": -0.004}


def test_orakel_und_suche_der_vormessung():
    m6, k2 = RES["orakel_m6"], RES["suche_k2"]
    assert (m6["n"], m6["luecke_s2_mittel"], m6["luecke_s2_max"], m6["unter_orakel"], m6["luecke_gt0"], m6["pruefer_fehler"]) == (60, 0.0775, 2.1725, 0, 3, 0)
    assert (m6["delta2_exakt_mittel"], m6["delta2_exakt_gt0"]) == (1.8993, 20)
    assert (k2["n"], k2["stabil"], k2["verbesserung_s2"], k2["verbesserung_s2_max"], k2["klassenwechsel"]) == (54, True, 0.276, 3.176, 1)


def test_depot_rand():
    d = RES["depot_rand"]
    assert (d["wechsel_m2"], d["wechsel_m2_k3"], d["wechsel_m2_k5"], d["wechsel_m1_k3"], d["ampel_g"], d["k6_haengt_nicht_am_depot"]) == (15, 9, 6, 4, "GELB", False)
    assert d["m2_klassen"] == {"relevant": 23, "nicht relevant": 36, "dazwischen": 13} and d["m2_klassen_mitte"] == {"relevant": 17, "nicht relevant": 41, "dazwischen": 14}
    assert (d["d2_rand"], d["d2_mitte"]) == (1.671, 1.4157)
    assert len(d["wechsel_liste"]) == 15 and all(w["mitte"] != w["rand"] for w in d["wechsel_liste"])


# ------------------------------------------------------------------------------------------------ AP 0

def test_mengenverteilungen_a1():
    a = RES["mengenverteilungen"]
    assert a["ampel"] == "ROT" and a["referenz_std"] == {"n": 144, "n100": 48, "ueber100": 0.9167, "ueber200": 0.0, "median_d2": 0.0, "mittel_d2_100": 3.9269}
    kenn = {d: (v["B1"], v["B2"], v["B3"]) for d, v in a["verteilungen"].items()}
    assert kenn == {"weit": (True, True, True), "schief": (True, True, True), "fast": (False, True, False)}
    f = a["verteilungen"]["fast"]
    assert (f["ueber100"], f["mittel_d2_100"], f["n"]) == (0.2083, 0.3797, 144)                         # „fast gleich“: Überlast 20,8 % statt ≥ 60 %, Mittel 0,38 % statt ≥ 2 %
    assert a["verteilungen"]["weit"]["ueber100"] == a["verteilungen"]["schief"]["ueber100"] == 0.9583
    assert a["pruefer_fehler"] == 0


def test_streuung_der_dichte_ordnet_den_preis():
    t = RES["mengenverteilungen"]["streuung_der_dichte"]["terzile"]
    assert [(x["n"], x["ueber"], x["d2_mittel"]) for x in t] == [(48, 0.2083, 0.3797), (48, 0.9167, 3.0403), (48, 1.0, 4.7798)]
    assert t[0]["sd_bis"] < t[1]["sd_von"] and t[1]["sd_bis"] < t[2]["sd_von"]           # die Terzile folgen aufeinander
    je = RES["mengenverteilungen"]["streuung_der_dichte"]["je_verteilung_rho"]
    assert je["fast|gleichlaufend"]["sd_mittel"] == 0.0 and je["fast|gleichlaufend"]["ueber"] == 0.0 and je["fast|gleichlaufend"]["d2_mittel"] == 0.0


def test_fixkosten_a2():
    a = RES["fixkosten"]
    assert a["ampel"] == "GELB"
    assert (a["je_fixkosten"]["50"]["wechsel"], a["je_fixkosten"]["1000"]["wechsel"]) == (2, 5)
    assert (a["je_fixkosten"]["50"]["m100"], a["je_fixkosten"]["250"]["m100"], a["je_fixkosten"]["1000"]["m100"]) == (2.4621, 3.34, 9.527)


def test_uebergang_b():
    b = RES["uebergang"]
    assert b["ampel"] == "GRÜN" and b["verletzungen"] == 1 and b["streng"] == {"0": True, "5": True}
    assert {k: v["beta_stern"] for k, v in b["beta_stern"].items()} == {"gleichlaufend|0": 110, "unabhaengig|0": 125, "gegenlaeufig|0": 200,
                                                                         "gleichlaufend|5": 110, "unabhaengig|5": 130, "gegenlaeufig|5": 150}
    assert R.beta_stern("gleichlaufend", 0) == 110 and R.beta_stern("gegenlaeufig", 5) == 150
    p = R.uebergangs_punkt("unabhaengig", 0, 115)
    assert p is not None and 0 <= p["ueber"] <= 1
    assert R.uebergangs_punkt("unabhaengig", 0, 111) is None
    assert len(b["punkte"]) == 3 * 2 * 10 and b["n_neue"] == 1008
    n1 = {x["beta"]: x for x in b["n1_alle_rho"]}
    assert (n1[100]["ueber"], n1[115]["ueber"], n1[150]["ueber"], n1[200]["ueber"]) == (0.8854, 0.375, 0.0208, 0.0)


def test_suche_bei_40_kunden_c1_und_orakel_c2():
    c1, c2 = RES["suche_n40"], RES["orakel_c2"]
    assert c1["ampel"] == "GELB" and (c1["n"], c1["konsistent"], c1["klassenwechsel"], c1["zellen"], c1["lauf_c_n"], c1["lauf_c_besser"]) == (60, 60, 4, 18, 12, 1)
    assert (c1["verbesserung_s2"], c1["verbesserung_s2_max"], c1["lauf_c_abweichung_mittel"], c1["ueber_0_5"]) == (0.2076, 4.4899, 0.1166, 7)
    assert (c2["n"], c2["luecke_s2_mittel"], c2["luecke_s2_max"], c2["unter_orakel"], c2["luecke_haupt_max"]) == (48, 0.0232, 1.1115, 0, 0.0)


def test_rechenzeit_d_und_plattform_e():
    d = RES["rechenzeit"]
    assert (d["ampel_wand"], d["ampel_cpu"]) == ("GRÜN", "GRÜN")
    it = d["iters"]["1000"]
    assert (it["n"], it["wand40_mittel"], it["wand40_max"], it["wand_max_alle"], it["cpu40_mittel"]) == (20, 5.72, 6.6, 21.87, 5.16)
    assert it["wand_max_alle"] > it["cpu40_max"]                                                       # die Wanduhr ist unter fremder Last eine Obergrenze
    e = RES["plattform"]
    assert (e["ampel"], e["n"], e["identisch"], e["kosten_identisch"], e["strom_identisch"]) == ("GRÜN", 24, 24, 24, True)
    assert e["windows_python"].startswith("3.14") and e["linux_python"].startswith("3.12")


# ------------------------------------------------------------------------------------------------ Presets

def test_fuenf_presets_mit_verschiedenen_zufalls_seeds():
    ps = RES["presets"]["presets"]
    assert [p["preset"] for p in ps] == [1, 2, 3, 4, 5]
    assert tuple(p["seed"] for p in ps) == M.PRESET_SEEDS == (850002, 850000, 850001, 850003, 850004)
    assert len({p["seed"] for p in ps}) == 5                                                           # kein Zufalls-Seed in zwei Presets
    assert [(p["n"], p["k"], p["rho"], p["beta"]) for p in ps] == [(pr["n"], pr["k"], pr["rho"], pr["beta"]) for pr in M.PRESET_PARAMS]
    assert [p["kandidat_nr"] for p in ps] == [3, 1, 2, 4, 5]
    assert R.preset(3)["n"] == 40 and R.preset_by_seed(850004)["preset"] == 5 and R.preset(6) is None


def test_preset_suche_datei_stimmt_mit_den_festgehaltenen_seeds():
    spec = json.loads((R.PATH.parent.parent / "tools" / "preset_suche.json").read_text(encoding="utf-8"))
    assert [g["seed"] for g in spec["gewaehlt"]] == list(M.PRESET_SEEDS)
    assert spec["bereich"] == [850000, 850199]
    for g in spec["gewaehlt"]:
        assert g["seed"] == g["ok_seeds"][0] or g["seed"] in g["ok_seeds"]
    # Preset 1 bis 3 nehmen den ersten Treffer, wie in AP 0 (f); Preset 4 und 5 den nächsten freien
    assert [g["ok_seeds"][0] for g in spec["gewaehlt"][:3]] == [850002, 850000, 850001]
    assert RES["preset_seeds_ap0"]["ampel"] == "GRÜN" and [x["seed"] for x in RES["preset_seeds_ap0"]["ap0_treffer"]] == [850002, 850000, 850001, 850000, 850002]


def test_preset_kennzahlen_und_kriterien_sind_erfuellt():
    ps = RES["presets"]["presets"]
    for p in ps:
        assert not p["pruefer_fehler"]
        for nm, s in p["loesungen"].items():
            assert s["V"] == len(s["tours"]) and sorted(c for t in s["tours"] for c in t) == list(range(1, p["n"] + 1)), (p["preset"], nm)
    p1, p2, p3, p4, p5 = ps
    assert (p1["d2"], p1["rep_luecke"], p1["fracht_luecke"], p1["neben_ueberlast"]) == (3.3898, 0.0, 1.6393, 2)
    assert (p2["d2"], p2["rep_luecke"], p2["fracht_luecke"]) == (12.7761, 22.2333, 15.2464) and p2["loesungen"]["S2"]["V"] - p2["loesungen"]["haupt"]["V"] == 1
    assert (p3["d2"], p3["fracht_luecke"], p3["neben_ueberlast"]) == (0.0, 6.3753, 0)
    assert p4["rangkorrelation"] >= 0.8 and p4["neben_ueberlast"] == 0 and p4["streuung_der_dichte"] == 0.181
    assert p5["rangkorrelation"] <= -0.8 and p5["neben_ueberlast"] > 0 and p5["d2"] >= 1.0
    # die Haupt-Lösung ist nie teurer als S2 (Warmstart), die Reparatur nie billiger als S2 außer durch Suchrauschen
    assert all(p["loesungen"]["haupt"]["cost"] <= p["loesungen"]["S2"]["cost"] for p in ps)


def test_zelle_und_verteilung_zugriffe():
    c = R.zelle(20, 3, "unabhaengig", 100, 0)
    assert c is not None and c["klasse"]["m1"] == "oft" and c["klasse"]["m2"] == "relevant"
    assert R.zelle(20, 3, "unabhaengig", 100, 0, depot="rand")["klasse"]["m2"] == "relevant"
    assert R.zelle(30, 3, "unabhaengig", 100, 0) is None
    assert R.verteilung("fast")["B1"] is False and R.verteilung("weit")["n"] == 144


# ------------------------------------------------------------------------------------------------ Felder aus der Aussagenprüfung (neu)

def test_felder_der_aussagenpruefung():
    h = RES["hauptraster"]
    # Anteil Δ2 = 0 und Überlast je Stufe: aus den Zellen nachgerechnet
    for b in (100, 125, 200):
        zz = [c for c in h["zellen"] if c["beta"] == b]
        null = sum(1 for c in zz for x in c["d2_je_instanz"] if abs(x) < 1e-9) / sum(len(c["d2_je_instanz"]) for c in zz)
        assert abs(null - h["delta2"]["anteil_null_bei_beta"][str(b)]) < 1e-3
        for rho in ("gleichlaufend", "unabhaengig", "gegenlaeufig"):
            cc = [c for c in zz if c["rho"] == rho]
            assert abs(sum(c["ueber"] for c in cc) / len(cc) - h["ueber_je_rho_beta"][f"{rho}|{b}"]["ueber"]) < 1e-3
            assert h["ueber_je_rho_beta"][f"{rho}|{b}"]["n"] == 64
    assert [h["delta2"]["anteil_null_bei_beta"][b] for b in ("100", "125", "200")] == [0.1146, 0.7396, 0.9583]
    assert h["fahrzeuge_ueber_k"] == {"3": {"hoechstens_k": 46, "mittel": 3.681, "n": 144}, "5": {"hoechstens_k": 19, "mittel": 5.868, "n": 144}}
    assert h["fahrzeuge_ueber_k_reserve5"] == {"3": {"hoechstens_k": 138, "n": 144}, "5": {"hoechstens_k": 126, "n": 144}}
    assert RES["hauptdimension"] == {"masse": 2976, "n": 2976}                         # in allen gemessenen Instanzen ist die Hauptdimension die Masse (β ≥ 1)
    for key, k, s, beta_, opt, luecken in (("orakel_m6", 2, 0, [100, 200], 57, [1.01, 1.47, 2.17]), ("orakel_c2", 3, 5, [100, 200], 47, [1.11])):
        o = RES[key]
        assert (o["k"], o["reserve"], o["beta"], o["n_kunden"], o["bei_optimum"], o["luecken_ueber_null"], o["luecken_ueber_null_n_kunden"]) == (k, s, beta_, [10, 12], opt, luecken, [12])
    sd = RES["mengenverteilungen"]["streuung_der_dichte"]
    assert [t["verteilung"] for t in sd["terzile"]] == [{"fast": 48, "schief": 0, "weit": 0}, {"fast": 0, "schief": 27, "weit": 21}, {"fast": 0, "schief": 21, "weit": 27}]
    assert [t["zusammenhang"] for t in sd["terzile"]] == [{"gegenlaeufig": 16, "gleichlaufend": 16, "unabhaengig": 16}, {"gegenlaeufig": 2, "gleichlaufend": 32, "unabhaengig": 14},
                                                         {"gegenlaeufig": 30, "gleichlaufend": 0, "unabhaengig": 18}]
    hv = sd["haelften_je_verteilung"]
    assert [(hv[d]["n_je_haelfte"], hv[d]["ueber_niedrig"], hv[d]["ueber_hoch"]) for d in ("weit", "schief", "fast")] == [(24, 0.9167, 1.0), (24, 0.9167, 1.0), (24, 0.125, 0.2917)]
    for v in RES["mengenverteilungen"]["verteilungen"].values():
        assert v["n100"] == 48 and all("d2_anteil_ge1" in g for g in v["je_rho_beta"].values())
    c = RES["suche_n40"]
    assert (c["lauf_c_n"], c["lauf_c_gleich"], c["lauf_c_besser"], c["lauf_c_schlechter"], c["lauf_c_k"]) == (12, 10, 1, 1, {"3": 6, "5": 6})
    assert RES["plattform"]["windows_platform"].startswith("Windows") and "WSL2" in RES["plattform"]["linux_platform"] and RES["plattform"]["cpu_count"] == RES["plattform"]["cpu_count_linux"]
