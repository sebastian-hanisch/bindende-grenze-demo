"""Neu-Rechnen und Reproduktion (DEMO-PLAYBOOK §5).

1. Neu-Rechnen: Instanzen der Messreihen werden mit dem Kern der Demo neu gelöst; Fahrzeuge und Kosten stehen in den Zeilen der Sweeps (sweep_main.jsonl, sweep_k6.jsonl, sweep_a1.jsonl).
   Alles rechnet mit Ganzzahlen und dem plattformfesten Zufall; AP 0 (e) fand zwischen Windows (Python 3.14) und Linux (Python 3.12) bei 24 Instanzen und je sieben Lösungen
   keine Abweichung (Touren, Kosten, Zufallsströme). Die Tests verlangen deshalb Gleichheit, nicht ein Band; scheitert einer unter einer anderen Plattform, ist das ein Befund.
2. Presets: die gespeicherten Lösungen der fünf Presets werden neu gerechnet und müssen Touren, Fahrzeuge und Kosten wiederholen.
3. Rohdaten: liegen die Sweeps neben dem Demo-Ordner (tourenplanung-planung), wird die Ergebnisdatei daraus byte-gleich erzeugt und gegen analyse.json beider Messreihen verglichen."""
import json
import pathlib
import sys

import pytest

import bdg_core as C
import bdg_results as R

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT.parent / "tourenplanung-planung"
F = C.F0

# (Zufalls-Seed, Depot, n, k, ρ, Reserve, β, Verteilung, S2 (V, Kosten), Haupt, Reparatur lokal, Faustregel) aus den Rohdaten der Sweeps
ZEILEN_20 = [
    (800000, "mitte", 20, 3, "unabhaengig", 0, 100, "std", (4, 6384), (3, 6059), (4, 6401), (4, 6551)),
    (800217, "mitte", 20, 5, "gleichlaufend", 5, 125, "std", (5, 7558), (5, 7558), (5, 7558), (5, 7558)),
    (800130, "mitte", 20, 3, "gegenlaeufig", 0, 200, "std", (3, 6272), (3, 6272), (3, 6272), (4, 6409)),
    (870241, "mitte", 20, 3, "gegenlaeufig", 0, 100, "schief", (4, 6127), (4, 6045), (4, 6260), (5, 7150)),
    (870288, "mitte", 20, 3, "unabhaengig", 0, 100, "fast", (4, 6209), (4, 6209), (4, 6209), (4, 6209)),
    (830000, "rand", 20, 3, "unabhaengig", 0, 100, "std", (4, 7113), (3, 6730), (4, 7312), (4, 7828)),
]


@pytest.mark.parametrize("seed,depot,n,k,rho,s,beta,dist,s2,haupt,repp,fracht", ZEILEN_20)
def test_neu_rechnen_20_kunden_wiederholt_die_zeilen_der_messreihen(seed, depot, n, k, rho, s, beta, dist, s2, haupt, repp, fracht):
    inst = C.make_instance(n, depot, seed, k, rho, s, beta, dist)
    r = C.pipeline(inst, F, C.ITERS)
    got = tuple((r[nm]["V"], r[nm]["cost"]) for nm in ("S2", "haupt", "repp", "fracht"))
    assert got == (s2, haupt, repp, fracht)
    assert not any(r["err"][k_] for k_ in ("S2", "haupt", "rep", "repp", "fracht", "summe_ids"))


def test_neu_rechnen_40_kunden_wiederholt_die_zeile_des_hauptrasters():
    """Hauptraster, Zufalls-Seed 800288 (n = 40, k = 3, unabhängig, β = 1,00, Reserve 0 %): S2, Haupt und Reparatur (V, Kosten) (4, 7219), (4, 7219), (4, 7219)."""
    inst = C.make_instance(40, "mitte", 800288, 3, "unabhaengig", 0, 100)
    P2, Ph = C.problem(inst, "S2"), C.problem(inst, "haupt")
    r2 = C.solve(P2, C.ITERS, 1, F)
    rh = C.solve(Ph, C.ITERS, 1, F, starts=[r2])
    rep = C.repair(inst, rh, F, True)
    for routes in (r2, rh, rep):
        assert C.stats(inst, routes, F)[0] == 4 and C.stats(inst, routes, F)[2] == 7219
    assert C.verify(inst, r2, "S2") == [] and C.verify(inst, rep, "S2") == []


# ------------------------------------------------------------------------------------------------ Presets

@pytest.mark.parametrize("idx", [1, 2, 3, 4, 5])
def test_presets_neu_gerechnet_stimmen_mit_der_gespeicherten_loesung(idx):
    p = R.preset(idx)
    inst = C.make_instance(p["n"], p["depot"], p["seed"], p["k"], p["rho"], 0, p["beta"])
    r = C.pipeline(inst, p["F"], p["iterationen"], all_routes=True)
    assert (inst.Qm, inst.Qv, sum(inst.m), sum(inst.v), r["main"]) == (p["Qm"], p["Qv"], p["sm"], p["sv"], p["haupt_dim"])
    for nm, stored in p["loesungen"].items():
        assert r[nm]["tours"] == stored["tours"], (idx, nm)
        assert (r[nm]["V"], r[nm]["cost"], round(r[nm]["D"], 1), r[nm]["ov"]) == (stored["V"], stored["cost"], stored["D"], stored["ov"]), (idx, nm)
        assert r[nm]["routes"] == stored["routes"]
    assert round(C.d2_of(r), 4) == p["d2"] and round(C.gap_rep(r), 4) == p["rep_luecke"] and round(C.gap_fracht(r), 4) == p["fracht_luecke"]


# ------------------------------------------------------------------------------------------------ Rohdaten (nur wenn vorhanden)

roh = pytest.mark.skipif(not (SRC / "messreihe_kapazitaeten" / "sweep_main.jsonl").exists() or not (SRC / "messreihe_kapazitaeten_ap0" / "sweep_a1.jsonl").exists(),
                         reason="Die Rohdaten der Messreihen liegen nicht neben dem Demo-Ordner (tourenplanung-planung)")


def _dump_module():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import dump_results
    finally:
        sys.path.remove(str(ROOT / "tools"))
    return dump_results


@roh
def test_ergebnisdatei_wird_aus_den_rohdaten_byte_gleich_erzeugt():
    d = _dump_module()
    old = json.loads(R.PATH.read_text(encoding="utf-8"))
    assert d.dump(d.build(SRC, "datei", old)) == R.PATH.read_text(encoding="utf-8")


@roh
def test_dump_results_check_meldet_gleich():
    d = _dump_module()
    assert d.main(["--quelle", str(SRC), "--check", "--presets-aus-datei"]) == 0


@roh
def test_zahlen_der_ergebnisdatei_stimmen_mit_analyse_json_beider_messreihen():
    v = json.loads((SRC / "messreihe_kapazitaeten" / "analyse.json").read_text(encoding="utf-8"))
    a = json.loads((SRC / "messreihe_kapazitaeten_ap0" / "analyse.json").read_text(encoding="utf-8"))
    res = R.load()
    h = res["hauptraster"]
    for q in ("m1", "m2", "m3", "m4", "m5"):
        assert h["ampel"][q]["ampel"] == v[q]["ampel"] and h["ampel"][q]["klassen"] == v[q]["klassen"] and h["ampel"][q]["trennend"] == v[q]["trennend"], q
    assert h["ampel"]["gesamt"] == v["gesamt"]
    assert h["delta2"]["mittel"] == pytest.approx(v["m2"]["mittel"], abs=1e-4) and h["delta2"]["median"] == v["m2"]["median"]
    assert (h["touren"]["s2"], h["touren"]["masse_bindend"], h["touren"]["volumen_bindend"], h["touren"]["verdeckter_leerraum"]) == (v["m3"]["touren"], v["m3"]["masse_bindend"], v["m3"]["volumen_bindend"], v["m3"]["leerraum"])
    assert h["reparatur"]["lokal_mittel"] == pytest.approx(v["m4"]["luecke_lokal_mittel"], abs=1e-4)
    assert h["faustregel"]["mehrkosten_mittel"] == pytest.approx(v["m5"]["mehrkosten_mittel"], abs=1e-4)
    assert res["orakel_m6"]["luecke_s2_mittel"] == pytest.approx(v["m6"]["luecke_S2_mittel"], abs=1e-3) and res["suche_k2"]["klassenwechsel"] == v["k2"]["klassenwechsel"]
    assert res["depot_rand"]["wechsel_m1_k3"] == v["k6"]["wechsel_m1"] and res["depot_rand"]["wechsel_m2_k3"] == v["k6"]["wechsel_m2"]
    assert res["mengenverteilungen"]["ampel"] == a["a1"]["ampel"] and res["fixkosten"]["ampel"] == a["a2"]["ampel"] and res["uebergang"]["ampel"] == a["b"]["ampel"]
    for dist, x in a["a1"]["dist"].items():
        y = res["mengenverteilungen"]["verteilungen"][dist]
        assert (y["B1"], y["B2"], y["B3"]) == (x["B1"], x["B2"], x["B3"]) and y["ueber100"] == pytest.approx(x["ueber100"], abs=1e-4) and y["mittel_d2_100"] == pytest.approx(x["mittel_d2_100"], abs=1e-4)
    for k, x in a["b"]["bstar"].items():
        rho, s = k.split("|")
        assert res["uebergang"]["beta_stern"][f"{rho}|{s}"]["beta_stern"] == x
    assert res["suche_n40"]["klassenwechsel"] == a["c1"]["wechsel"] and res["orakel_c2"]["luecke_s2_mittel"] == pytest.approx(a["c2"]["luecke_S2"], abs=1e-3)
    assert res["plattform"]["identisch"] == a["e"]["identisch"] and res["depot_rand"]["wechsel_m2"] == a["g"]["wechsel"]
