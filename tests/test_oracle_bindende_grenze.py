"""Orakel-Tests (DEMO-PLAYBOOK §12): Routen und Kapazitäten gegen einen anderen Rechenweg.

1. Das Orakel der Demo (Held-Karp je Menge, Partitions-DP über die Mengen) gegen die Aufzählung aller Zerlegungen und Reihenfolgen (tests/refs.py, eigene Entfernungen, eigene
   Zulässigkeit) bei fünf und sieben Kunden, für beide Kapazitäten und für die Haupt-Dimension allein.
2. Die Suche gegen das Orakel bei zehn und zwölf Kunden (Messreihe M6: k = 2, Reserve 0 %; AP 0 (c2): k = 3, Reserve 5 %): Die Zeilen unten stehen in den Rohdaten der Messreihen
   (sweep_m6.jsonl, sweep_c2.jsonl); Orakel und Suche rechnen hier neu und müssen sie wiederholen; die Lücke der Suche liegt unter 1,5 % und nie unter dem Orakel.
3. Eigenschaften: die Relaxation (nur die Haupt-Dimension) ist nie teurer als beide Kapazitäten; die Faustregel „größte normierte Last“ ist eine Einschränkung und nie billiger."""

import pytest
from refs import brute_force, feasible_both, feasible_main

import bdg_core as C

F = C.F0

# (n, k, Reserve, ρ, β, Zufalls-Seed, Orakel S2, Orakel Haupt, Suche S2, Suche Haupt) aus sweep_m6.jsonl und sweep_c2.jsonl
ZEILEN = [
    (10, 2, 0, "unabhaengig", 100, 810000, 4397, 4397, 4397, 4397),
    (10, 2, 0, "gleichlaufend", 100, 810011, 4909, 4909, 4909, 4909),
    (12, 2, 0, "gegenlaeufig", 200, 810055, 4536, 4536, 4536, 4536),
    (12, 2, 0, "unabhaengig", 100, 810030, 4370, 4058, 4414, 4058),      # die Suche liegt hier 1,0 % über dem Orakel
    (12, 2, 0, "unabhaengig", 100, 810031, 4197, 3710, 4197, 3710),      # exaktes Δ2 = 13,1 %
    (12, 3, 5, "unabhaengig", 100, 890025, 4727, 4228, 4727, 4228),      # AP 0 (c2)
    (12, 3, 5, "gleichlaufend", 100, 890033, 5578, 5300, 5640, 5300),    # AP 0 (c2): die Suche liegt 1,1 % über dem Orakel
]


@pytest.mark.parametrize("n,k,s,rho,beta,seed,o2,oh,s2,sh", ZEILEN)
def test_orakel_und_suche_wiederholen_die_zeilen_der_messreihen(n, k, s, rho, beta, seed, o2, oh, s2, sh):
    inst = C.make_instance(n, "mitte", seed, k, rho, s, beta)
    P2, Ph = C.problem(inst, "S2"), C.problem(inst, "haupt")
    assert (C.oracle(P2, F), C.oracle(Ph, F)) == (o2, oh)
    r2 = C.solve(P2, C.ITERS, 1, F)
    rh = C.solve(Ph, C.ITERS, 1, F, starts=[r2])
    assert (C.stats(inst, r2, F)[2], C.stats(inst, rh, F)[2]) == (s2, sh)
    assert C.verify(inst, r2, "S2") == [] and C.verify(inst, rh, C.main_dim(inst)) == []
    for opt, found in ((o2, s2), (oh, sh)):
        assert found >= opt                                              # nie unter dem Orakel
        assert (found - opt) / opt * 100 <= 1.5                          # Schwelle der Messreihe (mittlere Lücke ≤ 1,5 %); hier jede einzeln


def test_exaktes_delta2_zeigt_den_preis_der_zweiten_kapazitaet_ohne_suche():
    """Mit dem Orakel allein (keine Heuristik): die zweite Kapazität kostet in Zeile 5 exakt 13,1 %, in Zeile 1 nichts."""
    d2 = [(o2 - oh) / oh * 100 for (_n, _k, _s, _rho, _b, _seed, o2, oh, _a, _b2) in ZEILEN]
    assert d2[0] == 0.0 and d2[4] == pytest.approx(13.12, abs=0.01)
    assert all(x >= 0 for x in d2)                                       # die Relaxation ist nie teurer


@pytest.mark.parametrize("rho", C.RHOS)
def test_orakel_gleicht_der_aufzaehlung_bei_sieben_kunden(rho):
    inst = C.make_instance(7, "mitte", 21, 2, rho, 0, 100)
    s2 = brute_force(inst, feasible_both(inst), F)
    hd = brute_force(inst, feasible_main(inst, C.main_dim(inst)), F)
    assert C.oracle(C.problem(inst, "S2"), F) == s2
    assert C.oracle(C.problem(inst, "haupt"), F) == hd


def test_aufzaehlung_und_orakel_bei_knapper_zweiter_kapazitaet_unterscheiden_sich():
    """Eine Instanz, in der die Aufzählung (unabhängig von der Demo) ein echtes Δ2 > 0 zeigt: gegenläufig, β = 1,00."""
    for seed in range(40, 60):
        inst = C.make_instance(7, "mitte", seed, 2, "gegenlaeufig", 0, 100)
        s2 = brute_force(inst, feasible_both(inst), F)
        hd = brute_force(inst, feasible_main(inst, C.main_dim(inst)), F)
        if s2 > hd:
            assert C.oracle(C.problem(inst, "S2"), F) == s2 and C.oracle(C.problem(inst, "haupt"), F) == hd
            return
    pytest.fail("keine Instanz mit Δ2 > 0 unter 20 Zufalls-Seeds: der Test prüft nichts")


@pytest.mark.parametrize("seed", range(5))
def test_suche_liegt_nahe_am_orakel_bei_acht_kunden(seed):
    inst = C.make_instance(8, "mitte", 500 + seed, 2, "gegenlaeufig", 0, 100)
    for kind in ("S2", "haupt"):
        pb = C.problem(inst, kind)
        opt = C.oracle(pb, F)
        found = C.stats(inst, C.solve(pb, 300, 1, F), F)[2]
        assert found >= opt
        assert (found - opt) / opt <= 0.03                               # kurze Suche (300 Iterationen): höchstens 3 %


def test_eigenschaften_der_relaxation_und_der_faustregel():
    for seed in range(3):
        inst = C.make_instance(8, "mitte", 600 + seed, 2, "unabhaengig", 0, 100)
        o2 = C.oracle(C.problem(inst, "S2"), F)
        oh = C.oracle(C.problem(inst, "haupt"), F)
        of = C.oracle(C.problem(inst, "fracht"), F)
        assert oh <= o2 <= of                                            # Relaxation ≤ beide Kapazitäten ≤ Faustregel (die Faustregel ist eine Einschränkung)
