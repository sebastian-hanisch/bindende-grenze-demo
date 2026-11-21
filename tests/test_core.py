"""Kern der Demo (bdg_core.py): Instanzen, Kapazitäten, Planer, Prüfer, Reparatur, Kennzahlen, an Handbeispielen und gegen die Aufzeichnungen der Messreihen.

Das Handbeispiel (drei Kunden auf einer Geraden) ist von Hand gerechnet: Depot (0, 0), Kunden bei x = 10, 20, 30, Entfernungen in Einheiten zu 0,1 (Faktor 10), je Kunde Masse 5 und
Volumen 9, Kapazität Masse 10 und Volumen 14, Fixkosten 250 je Fahrzeug:
  nur die Masse zählt: ein Kunde und ein Paar passen (5 + 5 = 10), beste Lösung {1}, {2, 3}: 200 + (200 + 100 + 300) + 2 * 250 = 1 300
  beide Kapazitäten:   zwei Kunden brauchen Volumen 18 > 14, also ein Kunde je Tour: 200 + 400 + 600 + 3 * 250 = 1 950, das Mehr der zweiten Kapazität ist 50 %."""

import math

import pytest
from refs import brute_force

import bdg_core as C

XY = [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (30.0, 0.0)]


def hand():
    return C.custom_instance(XY, [0, 5, 5, 5], [0, 9, 9, 9], 10, 14)


# ------------------------------------------------------------------------------------------------ Kapazitäten, Instanzen

def test_kapazitaeten_von_hand():
    assert C.capacities([10, 10, 10, 10], [5, 5, 5, 5], 2, 0, 100) == (20, 10)       # Q_m = 40 / 2; Q_v = 20 / 2
    assert C.capacities([10, 10, 10, 10], [5, 5, 5, 5], 2, 5, 100) == (21, 11)       # 5 % Reserve: 40 * 1,05 / 2 = 21; 20 * 1,05 / 2 = 10,5 → 11
    assert C.capacities([10, 10, 10, 10], [5, 5, 5, 5], 2, 0, 125) == (20, 13)       # β = 1,25: 20 * 1,25 / 2 = 12,5 → 13
    assert C.capacities([25, 1], [1, 25], 4, 0, 100) == (25, 25)                     # nie kleiner als der größte Kunde


def test_entfernungen_sind_ganzzahlig_symmetrisch_und_gerundet_wie_im_modell():
    inst = hand()
    assert inst.D[0][1] == 100 and inst.D[0][3] == 300 and inst.D[1][2] == 100 and inst.D[2][3] == 100
    assert all(inst.D[i][j] == inst.D[j][i] and isinstance(inst.D[i][j], int) for i in range(4) for j in range(4))
    assert all(inst.D[i][i] == 0 for i in range(4))
    tri = C.custom_instance([(0.0, 0.0), (3.0, 4.0)], [0, 1], [0, 1], 5, 5)
    assert tri.D[0][1] == 50                                                         # 5,0 Längeneinheiten = 50 Einheiten


def test_nachbarn_sind_nach_entfernung_und_index_geordnet():
    nb = hand().neighbors(2)
    assert nb[1] == [2, 3] and nb[2] == [1, 3] and nb[3] == [2, 1]


@pytest.mark.parametrize("seed,sm,sv,qm,qv,kmin_m,kmin_v,main,rho,n,k,s,beta,depot,dist", [
    (800000, 313, 326, 105, 109, 3, 3, "m", "unabhaengig", 20, 3, 0, 100, "mitte", "std"),
    (800217, 367, 379, 78, 100, 5, 4, "m", "gleichlaufend", 20, 5, 5, 125, "mitte", "std"),
    (800130, 305, 307, 102, 205, 3, 2, "m", "gegenlaeufig", 20, 3, 0, 200, "mitte", "std"),
    (800288, 540, 556, 180, 186, 3, 3, "m", "unabhaengig", 40, 3, 0, 100, "mitte", "std"),
    (870241, 213, 733, 71, 245, 3, 3, "m", "gegenlaeufig", 20, 3, 0, 100, "mitte", "schief"),
    (870288, 301, 298, 101, 100, 3, 3, "m", "unabhaengig", 20, 3, 0, 100, "mitte", "fast"),
])
def test_instanzen_stimmen_mit_den_aufzeichnungen_der_messreihen(seed, sm, sv, qm, qv, kmin_m, kmin_v, main, rho, n, k, s, beta, depot, dist):
    """Summen, Kapazitäten und Hauptdimension der Instanz stehen in den Zeilen der Sweeps (sweep_main.jsonl, sweep_a1.jsonl); sie sind unabhängig vom Quelltext der Demo."""
    inst = C.make_instance(n, depot, seed, k, rho, s, beta, dist)
    assert (sum(inst.m), sum(inst.v), inst.Qm, inst.Qv) == (sm, sv, qm, qv)
    assert (C.ceil_div(sm, qm), C.ceil_div(sv, qv)) == (kmin_m, kmin_v)
    assert C.main_dim(inst) == main


def test_instanz_ist_deterministisch_und_haengt_nur_am_zufalls_seed():
    a = C.make_instance(20, "mitte", 800000, 3, "unabhaengig", 0, 100)
    b = C.make_instance(20, "mitte", 800000, 3, "unabhaengig", 0, 100)
    c = C.make_instance(20, "mitte", 800001, 3, "unabhaengig", 0, 100)
    assert a.m == b.m and a.v == b.v and a.xy == b.xy and a.D == b.D
    assert a.m != c.m or a.xy != c.xy
    # Orte und Massen hängen nicht von ρ, β, Reserve und k ab (getrennte Ströme), das Volumen schon von ρ
    d = C.make_instance(20, "mitte", 800000, 5, "gegenlaeufig", 5, 200)
    assert d.m == a.m and d.xy == a.xy and d.v != a.v


@pytest.mark.parametrize("dist,lo,hi", [("std", 5, 25), ("weit", 1, 40), ("fast", 14, 16)])
def test_mengen_liegen_im_bereich_der_verteilung(dist, lo, hi):
    for rho in C.RHOS:
        inst = C.make_instance(40, "mitte", 870000, 3, rho, 0, 100, dist)
        assert all(lo <= x <= hi for x in inst.m[1:]) and all(lo <= x <= hi for x in inst.v[1:])
        assert inst.m[0] == inst.v[0] == 0


def test_schiefe_verteilung_hat_zwei_baender():
    inst = C.make_instance(40, "mitte", 870146, 3, "unabhaengig", 0, 100, "schief")
    assert all((3 <= x <= 10) or (25 <= x <= 45) for x in inst.m[1:] + inst.v[1:] if x)
    assert any(x >= 25 for x in inst.m[1:]) and any(x <= 10 for x in inst.m[1:])


def test_zusammenhang_der_dichten_folgt_rho_und_die_streuung_der_dichte_der_verteilung():
    rs = {rho: [C.spearman(inst.m[1:], inst.v[1:]) for inst in (C.make_instance(40, "mitte", 900000 + i, 3, rho, 0, 100) for i in range(8))] for rho in C.RHOS}
    assert sum(rs["gleichlaufend"]) / 8 > 0.7 and sum(rs["gegenlaeufig"]) / 8 < -0.7 and abs(sum(rs["unabhaengig"]) / 8) < 0.3
    # „fast gleich, gleichlaufend“: Volumen gleich Masse, Streuung der Dichte null (AP 0 Nachauswertung: 0,000)
    f = C.make_instance(20, "mitte", 870288, 3, "gleichlaufend", 0, 100, "fast")
    assert f.m == f.v and C.density_sd(f) == pytest.approx(0.0, abs=1e-12)
    w = C.make_instance(20, "mitte", 870002, 3, "unabhaengig", 0, 100, "weit")
    assert C.density_sd(w) > 0.5


def test_spiegelung_vertauscht_masse_und_volumen():
    a = C.make_instance(20, "mitte", 800000, 3, "unabhaengig", 0, 100)
    s = a.swapped()
    assert s.m == a.v and s.v == a.m and (s.Qm, s.Qv) == (a.Qv, a.Qm) and s.D is a.D


def test_unbekannte_rho_und_verteilung_werfen_fehler():
    with pytest.raises(ValueError):
        C.make_instance(5, "mitte", 1, 2, "quer", 0, 100)
    with pytest.raises(KeyError):
        C.make_instance(5, "mitte", 1, 2, "unabhaengig", 0, 100, "gauss")


def test_spearman_von_hand():
    assert C.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert C.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert C.spearman([1, 1, 1], [1, 2, 3]) == 0.0                                    # konstante Reihe: keine Korrelation


# ------------------------------------------------------------------------------------------------ Probleme, Orakel, Planer an Handbeispielen

def test_hauptdimension_und_lasten_der_probleme_von_hand():
    inst = hand()
    assert C.main_dim(inst) == "m"                                                   # Mindestfahrzeuge Masse 2, Volumen 2: bei Gleichstand die Masse
    fr, su = C.problem(inst, "fracht"), C.problem(inst, "summe")
    assert fr.d1 == [0, 90, 90, 90] and fr.c1 == 140                                # w = max(5 * 14, 9 * 10) = 90, Kapazität 10 * 14
    assert su.d1 == [0, 160, 160, 160] and su.c1 == 280                             # w = 5 * 14 + 9 * 10 = 160, Kapazität 2 * 10 * 14
    assert C.problem(inst, "S2").route_ok([1]) and not C.problem(inst, "S2").route_ok([1, 2])
    assert C.problem(inst, "haupt").route_ok([1, 2]) and not C.problem(inst, "haupt").route_ok([1, 2, 3])


def test_orakel_des_handbeispiels_ist_von_hand_gerechnet():
    inst = hand()
    assert C.oracle(C.problem(inst, "haupt"), 250) == 1300
    assert C.oracle(C.problem(inst, "S2"), 250) == 1950
    assert (1950 - 1300) / 1300 * 100 == pytest.approx(50.0)                         # Preis der zweiten Kapazität im Handbeispiel
    assert C.oracle(C.problem(inst, "fracht"), 250) == 1950                         # die Faustregel „größte normierte Last“ trifft hier das S2-Optimum
    assert C.oracle(C.problem(inst, "summe"), 250) == 1950


def test_suche_findet_im_handbeispiel_beide_optima_und_der_pruefer_bestaetigt():
    inst = hand()
    r2 = C.solve(C.problem(inst, "S2"), 100, 1, 250)
    rh = C.solve(C.problem(inst, "haupt"), 100, 1, 250, starts=[r2])
    assert C.stats(inst, r2, 250)[2] == 1950 and C.stats(inst, rh, 250)[2] == 1300
    assert C.verify(inst, r2, "S2") == [] and C.verify(inst, rh, "m") == []
    assert C.verify(inst, rh, "S2") == ["Volumen"]                                  # die Haupt-Lösung überlädt das Volumen: {2, 3} hat 18 > 14
    assert C.overloads(inst, rh) == (0, 1)


@pytest.mark.parametrize("rho", C.RHOS)
@pytest.mark.parametrize("seed", [11, 12])
def test_orakel_gleicht_der_aufzaehlung_bei_fuenf_kunden(rho, seed):
    inst = C.make_instance(5, "mitte", seed, 2, rho, 0, 100)
    F = 250
    s2 = brute_force(inst, lambda g: sum(inst.m[c] for c in g) <= inst.Qm and sum(inst.v[c] for c in g) <= inst.Qv, F)
    hd = brute_force(inst, (lambda g: sum(inst.m[c] for c in g) <= inst.Qm) if C.main_dim(inst) == "m" else (lambda g: sum(inst.v[c] for c in g) <= inst.Qv), F)
    assert C.oracle(C.problem(inst, "S2"), F) == s2
    assert C.oracle(C.problem(inst, "haupt"), F) == hd
    assert hd <= s2                                                                  # die Relaxation ist nie teurer


def test_suche_liegt_bei_sechs_kunden_auf_dem_optimum_und_ist_deterministisch():
    inst = C.make_instance(6, "mitte", 31, 2, "gegenlaeufig", 0, 100)
    pb = C.problem(inst, "S2")
    a, b = C.solve(pb, 300, 1, 250), C.solve(pb, 300, 1, 250)
    assert a == b
    assert C.stats(inst, a, 250)[2] == C.oracle(pb, 250)


def test_loesungen_sind_zulaessig_und_besuchen_jeden_kunden_einmal():
    inst = C.make_instance(20, "mitte", 800000, 3, "gegenlaeufig", 0, 100)
    for kind in ("S2", "haupt", "fracht"):
        pb = C.problem(inst, kind)
        routes = C.solve(pb, 50, 1, 250)
        assert sorted(c for r in routes for c in r) == list(range(1, 21))
        assert all(pb.route_ok(r) for r in routes), kind


# ------------------------------------------------------------------------------------------------ Prüfer, Reparatur, Kennzahlen

def test_pruefer_erkennt_ueberlast_doppelte_und_fehlende_kunden():
    inst = hand()
    assert C.verify(inst, [[1], [2], [3]], "S2") == []
    assert C.verify(inst, [[1, 2], [3]], "S2") == ["Volumen"]
    assert C.verify(inst, [[1, 2, 3]], "S2") == ["Masse", "Volumen"]
    assert C.verify(inst, [[1, 2, 3]], "v") == ["Volumen"] and C.verify(inst, [[1, 2, 3]], "m") == ["Masse"]
    assert "Kunden nicht genau einmal" in C.verify(inst, [[1], [2], [2]], "S2")
    assert "Kunden nicht genau einmal" in C.verify(inst, [[1], [2]], "S2")
    assert "leere Route" in C.verify(inst, [[1], [], [2], [3]], "S2")
    assert C.verify(inst, [[1, 2, 3]], "none") == []                                # nur die Partition


def test_reparatur_macht_die_haupt_loesung_zulaessig_und_nie_billiger_als_das_optimum():
    inst = hand()
    haupt = [[1], [2, 3]]
    for polish in (False, True):
        rep = C.repair(inst, haupt, 250, polish)
        assert C.verify(inst, rep, "S2") == []
        assert sorted(c for r in rep for c in r) == [1, 2, 3]
        assert C.stats(inst, rep, 250)[2] >= C.oracle(C.problem(inst, "S2"), 250) == 1950


def test_reparatur_laesst_zulaessige_loesungen_unveraendert():
    inst = hand()
    ok = [[1], [2], [3]]
    assert C.repair(inst, ok, 250, False) == ok


def test_tourkennzahlen_von_hand():
    inst = hand()
    t = C.route_info(inst, [2, 3])
    assert t == {"um": 1.0, "uv": 1.2857, "nc": 2, "sd": 0.0}                      # 10 / 10, 18 / 14 = 1,2857; gleiche Dichte, keine Streuung
    assert C.route_info(inst, [1])["sd"] is None and C.route_info(inst, [1])["nc"] == 1
    mixed = C.custom_instance(XY, [0, 5, 5, 5], [0, 5, 10, 20], 20, 40)
    assert C.route_info(mixed, [1, 2])["sd"] == pytest.approx(abs(math.log(1.0) - math.log(0.5)) / 2, abs=1e-4)


def test_stats_zaehlt_fahrzeuge_laenge_und_kosten():
    inst = hand()
    assert C.stats(inst, [[1], [2, 3]], 250) == (2, 80.0, 800 + 500)               # Länge 800 Einheiten = 80 Längeneinheiten; leere Routen zählen nicht
    assert C.stats(inst, [[1], [], [2, 3]], 250)[0] == 2


def test_kennzahlen_aus_dem_datensatz():
    r = {"main": "m", "haupt": {"ov": [0, 2], "cost": 1000}, "S2": {"cost": 1100}, "repp": {"cost": 1210}, "fracht": {"cost": 1155}}
    assert C.neben_ueberlast(r) == 2
    assert C.neben_ueberlast({**r, "main": "v", "haupt": {"ov": [3, 0], "cost": 1000}}) == 3
    assert C.d2_of(r) == pytest.approx(10.0) and C.gap_rep(r) == pytest.approx(10.0) and C.gap_fracht(r) == pytest.approx(5.0)


def test_nullspalten_wache():
    assert C.zero_columns([{"a": 0, "b": 1}, {"a": 0, "b": 0}]) == ["a"]
    assert C.zero_columns([{"a": 0}, {"a": 0.5}]) == []


def test_planerreihe_liefert_die_sieben_loesungen_mit_pruefung():
    inst = C.make_instance(8, "mitte", 77, 2, "gegenlaeufig", 0, 100)
    r = C.pipeline(inst, C.F0, 60, all_routes=True)
    for nm in ("S2", "haupt", "rep", "repp", "fracht", "summe", "repsumme"):
        assert nm in r and r[nm]["V"] == len(r[nm]["tours"]) and r[nm]["cost"] > 0
    assert not r["err"]["S2"] and not r["err"]["rep"] and not r["err"]["repp"] and not r["err"]["fracht"] and not r["err"]["summe_ids"]
    assert r["haupt"]["cost"] <= r["S2"]["cost"]                                      # Warmstart: die Relaxation ist nie teurer
    assert r["repp"]["cost"] >= 0 and r["n"] == 8 and r["main"] in ("m", "v")
