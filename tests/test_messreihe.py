"""Auswertungsregeln der Messreihen (bdg_messreihe.py) an künstlichen Werten: jede Schwelle an ihrer Grenze (die Schwellen stehen in messplan_kapazitaeten.md Abschnitt 4 und in
Teil 1 der ERGEBNIS.md der Messreihen, vor den Läufen festgelegt)."""

import pytest

import bdg_messreihe as M


def row(n=20, k=3, rho="unabhaengig", beta=100, s=0, main="m", ov=(0, 0), c_haupt=1000, c_s2=1000, c_repp=1000, c_fracht=1000, v_s2=3, v_repp=3, routes=(), spearman=0.0, i=0):
    return {"n": n, "k": k, "rho": rho, "beta": beta, "s": s, "main": main, "i": i, "spearman": spearman,
            "haupt": {"ov": list(ov), "cost": c_haupt, "V": 3, "routes": []}, "S2": {"cost": c_s2, "V": v_s2, "routes": list(routes)},
            "repp": {"cost": c_repp, "V": v_repp}, "fracht": {"cost": c_fracht, "V": v_s2}}


def tour(um, uv):
    return {"um": um, "uv": uv, "nc": 3, "sd": 0.1}


def cell(**kw):
    return [row(i=i, **kw) for i in range(8)]


# ------------------------------------------------------------------------------------------------ Raster

def test_hauptraster_hat_72_zellen_in_fester_reihenfolge():
    cells = M.main_cells()
    assert len(cells) == 72 == 2 * 2 * 3 * 3 * 2
    assert cells[0] == (20, 3, "unabhaengig", 100, 0) and cells[-1] == (40, 5, "gegenlaeufig", 200, 5)
    assert len(set(cells)) == 72
    assert M.N_INST * 72 == 576


def test_seedbereiche_ueberlappen_nicht():
    rngs = [(M.SEED_MAIN, M.SEED_MAIN + 575), (M.SEED_K6, M.SEED_K6 + 287), (M.SEED_N1, M.SEED_N1 + 191), *M.SEEDS_AP0.values()]
    rngs.sort()
    assert all(a[1] < b[0] for a, b in zip(rngs, rngs[1:]))


# ------------------------------------------------------------------------------------------------ Klassen je Zelle

@pytest.mark.parametrize("n_over,klasse", [(0, "nie"), (1, "dazwischen"), (3, "dazwischen"), (4, "oft"), (8, "oft")])
def test_m1_klassen_an_den_grenzen(n_over, klasse):
    rs = [row(i=i, ov=(0, 1) if i < n_over else (0, 0)) for i in range(8)]
    cl, sh = M.m1_classes(rs)
    assert cl[(20, 3, "unabhaengig", 100, 0)] == klasse and sh[(20, 3, "unabhaengig", 100, 0)] == n_over / 8


def test_m1_zaehlt_die_nebendimension_je_nach_hauptdimension():
    nur_haupt = [row(main="m", ov=(2, 0)) for _ in range(8)]                     # Überlast nur in der Hauptdimension: keine Überlast der Nebendimension
    assert M.m1_classes(nur_haupt)[0][(20, 3, "unabhaengig", 100, 0)] == "nie"
    neben = [row(main="v", ov=(2, 0)) for _ in range(8)]                         # Hauptdimension Volumen, Überlast in der Masse
    assert M.m1_classes(neben)[0][(20, 3, "unabhaengig", 100, 0)] == "oft"


def test_m2_klassen_an_den_grenzen():
    key = (20, 3, "unabhaengig", 100, 0)
    # alle Instanzen 2 % teurer: Mittel 2 % und Anteil ≥ 1 % ist 1 → relevant
    assert M.m2_classes([row(c_s2=1020) for _ in range(8)])[0][key] == "relevant"
    # Mittel 1,9 %: dazwischen
    assert M.m2_classes([row(c_s2=1019) for _ in range(8)])[0][key] == "dazwischen"
    # Mittel 0,4 %: nicht relevant
    assert M.m2_classes([row(c_s2=1004) for _ in range(8)])[0][key] == "nicht relevant"
    # Mittel 0,5 % ist nicht mehr „nicht relevant“
    assert M.m2_classes([row(c_s2=1005) for _ in range(8)])[0][key] == "dazwischen"
    # Mittel ≥ 2 %, aber weniger als die Hälfte der Instanzen ≥ 1 % (ein Ausreißer): dazwischen
    assert M.m2_classes([row(c_s2=1200, i=0)] + [row(c_s2=1000, i=i) for i in range(1, 8)])[0][key] == "dazwischen"


def test_m3_bindende_dimensionen():
    key = (20, 3, "unabhaengig", 100, 0)
    beide = [tour(0.97, 0.5), tour(0.5, 0.96)]
    nur_m = [tour(0.97, 0.5), tour(0.99, 0.6)]
    assert M.bind_flags(row(routes=beide)) == (True, True) and M.bind_flags(row(routes=nur_m)) == (True, False)
    assert M.bind_flags(row(routes=[tour(0.95, 0.95)])) == (False, False)        # Gleichstand bindet keine Dimension allein
    assert M.m3_classes([row(routes=beide) for _ in range(8)])[0][key] == "gemischt"
    assert M.m3_classes([row(routes=nur_m) for _ in range(8)])[0][key] == "einheitlich"
    assert M.m3_classes([row(routes=beide, i=i) if i < 2 else row(routes=nur_m, i=i) for i in range(8)])[0][key] == "dazwischen"


def test_m4_und_m5_klassen_an_den_grenzen():
    key = (20, 3, "unabhaengig", 100, 0)
    assert M.m4_classes([row(c_repp=1010) for _ in range(8)])[0][key] == "reicht"                    # Lücke 1,0 % und ΔV 0
    assert M.m4_classes([row(c_repp=1011) for _ in range(8)])[0][key] == "dazwischen"
    assert M.m4_classes([row(c_repp=1030) for _ in range(8)])[0][key] == "reicht nicht"              # Lücke 3 %
    assert M.m4_classes([row(c_repp=1000, v_repp=4) for _ in range(8)])[0][key] == "reicht nicht"    # ΔV 1 ≥ 0,3
    assert M.m4_classes([row(c_repp=1000, v_repp=3)] * 7 + [row(c_repp=1000, v_repp=4)])[0][key] == "dazwischen"  # ΔV 0,125 > 0,1
    assert M.m5_classes([row(c_fracht=1010) for _ in range(8)])[0][key] == "reicht"
    assert M.m5_classes([row(c_fracht=1020) for _ in range(8)])[0][key] == "dazwischen"
    assert M.m5_classes([row(c_fracht=1030) for _ in range(8)])[0][key] == "reicht nicht"


def test_m1b_kontrolle_verlangt_30_touren_je_haelfte_und_30_prozentpunkte():
    def instanz(sd, ueber, i):
        r = row(main="m", i=i)
        r["haupt"]["routes"] = [{"um": 0.97, "uv": 1.1 if ueber else 0.8, "nc": 3, "sd": sd}]
        return r
    rs = [instanz(0.1, False, i) for i in range(40)] + [instanz(0.9, True, 40 + i) for i in range(40)]
    b = M.m1b(rs)
    assert b["erfuellt"] and b["niedrig"] == [40, 0.0] and b["hoch"] == [40, 1.0]
    rs2 = [instanz(0.1, i % 2 == 0, i) for i in range(40)] + [instanz(0.9, i % 2 == 0, 40 + i) for i in range(40)]
    assert not M.m1b(rs2)["erfuellt"]                                            # gleicher Anteil in beiden Hälften
    assert not M.m1b(rs[:20] + rs[40:60])["erfuellt"]                            # zu wenige Touren je Hälfte


# ------------------------------------------------------------------------------------------------ trennender Faktor, Ampel

def _klassen(fn):
    return {c: fn(c) for c in M.main_cells()}


def test_trennender_faktor_braucht_60_prozent_auf_einer_und_hoechstens_20_auf_einer_anderen_stufe():
    cl = _klassen(lambda c: "oft" if c[3] == 100 else "nie")                      # nur β = 1,00 „oft“: β trennt
    sep, detail = M.separating(cl, "oft")
    assert sep == ["β"] and detail["β"][100] == 1.0 and detail["β"][200] == 0.0
    sep2, _ = M.separating(_klassen(lambda c: "oft"), "oft")                      # überall „oft“: nichts trennt
    assert sep2 == []
    sep3, _ = M.separating(_klassen(lambda c: "oft" if c[4] == 0 else "dazwischen"), "oft")
    assert sep3 == ["Reserve s"]


def test_ampel_gruen_gelb_rot():
    cl = _klassen(lambda c: "oft" if c[3] == 100 else "nie")
    a, npos, nneg, sep, _ = M.ampel(cl, "oft", "nie")
    assert (a, sep) == ("GRÜN", ["β"]) and npos == 24 and nneg == 48
    assert M.ampel(cl, "oft", "nie", extra_ok=False)[0] == "GELB"                 # Kontrolle M1b nicht erfüllt: nur Gelb
    wenig = _klassen(lambda c: "oft" if c == M.main_cells()[0] else "nie")
    assert M.ampel(wenig, "oft", "nie")[0] == "GELB"                              # weniger als 6 Zellen der Klasse
    assert M.ampel(_klassen(lambda c: "nie"), "oft", "nie")[0] == "ROT"
    assert M.ampel(_klassen(lambda c: "nie"), "oft", "nie", red_needs_both=True)[0] == "ROT"
    assert M.ampel(_klassen(lambda c: "oft"), "oft", "nie", red_needs_both=True)[0].startswith("GELB/ROT")


@pytest.mark.parametrize("a1,a2,a3,erwartet", [
    ("GRÜN", "GRÜN", "ROT", "GRÜN"), ("GRÜN", "ROT", "GRÜN", "GRÜN"), ("GRÜN", "GELB", "GELB", "GELB"), ("GELB", "GRÜN", "GRÜN", "GELB"),
    ("ROT", "ROT", "ROT", "ROT"), ("ROT", "GELB", "ROT", "GELB"), ("GELB/ROT (Auslegung: Rot)", "ROT", "ROT", "ROT"),
])
def test_gesamt_ampel(a1, a2, a3, erwartet):
    assert M.gesamt_ampel(a1, a2, a3) == erwartet


def test_count_classes():
    assert M.count_classes({1: "a", 2: "b", 3: "a"}) == {"a": 2, "b": 1}


# ------------------------------------------------------------------------------------------------ AP 0: Ampeln

def test_ampel_a1():
    ok = {"B1": True, "B2": True, "B3": True}
    nb = {"B1": False, "B2": True, "B3": False}
    assert M.ampel_a1([ok, ok, ok]) == "GRÜN"
    assert M.ampel_a1([ok, ok, nb]) == "ROT"                                       # B1 der dritten Verteilung fehlt (so war es bei „fast gleich“)
    assert M.ampel_a1([ok, ok, {"B1": True, "B2": False, "B3": True}]) == "GELB"
    assert M.ampel_a1([ok, nb, nb]) == "ROT"


def test_ampel_a2_und_g():
    assert M.ampel_a2([3, 3], [True, True]) == "GRÜN"
    assert M.ampel_a2([3, 3], [True, False]) == "GELB"
    assert M.ampel_a2([2, 5], [True, True]) == "GELB"                              # 2 und 5 von 12 (AP 0: Gelb)
    assert M.ampel_a2([2, 7], [True, True]) == "ROT"
    assert [M.ampel_g(x) for x in (12, 13, 24, 25)] == ["GRÜN", "GELB", "GELB", "ROT"]


def test_beta_stern_und_monotonie():
    sh = {100: 0.9, 105: 0.8, 110: 0.3, 115: 0.1, 120: 0.05, 125: 0.0}
    assert M.beta_star(sh, sorted(sh)) == 115                                      # ab 1,15 höchstens 10 %
    assert M.beta_star({100: 0.9, 200: 0.5}, [100, 200]) is None                   # auch die größte Stufe liegt darüber
    assert M.beta_star({100: 0.0, 200: 0.0}, [100, 200]) == 100
    assert M.beta_star({100: 0.0, 150: 0.5, 200: 0.0}, [100, 150, 200]) == 200     # später wieder darüber: erst die letzte Stufe zählt
    assert M.mono_violations({100: 0.1, 105: 0.25, 110: 0.3}, [100, 105, 110]) == 1  # Anstieg um 15 Punkte
    assert M.mono_violations({100: 0.1, 105: 0.2, 110: 0.3}, [100, 105, 110]) == 0  # genau 10 Punkte zählen noch nicht


def test_ampel_b():
    betas = (100, 110, 125, 150, 200)
    gut = {("gleichlaufend", 0): 110, ("unabhaengig", 0): 125, ("gegenlaeufig", 0): 200, ("gleichlaufend", 5): 110, ("unabhaengig", 5): 150, ("gegenlaeufig", 5): 150}
    assert M.ampel_b({**gut, ("gegenlaeufig", 5): 200}, 1, betas) == "GRÜN"
    assert M.ampel_b(gut, 4, betas) == "GELB"                                       # Reihenfolge nur schwach (150 = 150 bei Reserve 5 %), 4 Verletzungen
    assert M.ampel_b({**gut, ("gegenlaeufig", 5): 200}, 4, betas) == "GELB"
    assert M.ampel_b({**gut, ("gegenlaeufig", 5): 200}, 7, betas) == "ROT"
    falsch = {**gut, ("gleichlaufend", 0): 200}
    assert M.ampel_b(falsch, 0, betas) == "ROT"
    nie = {**gut, ("gegenlaeufig", 0): None, ("gegenlaeufig", 5): None}
    assert M.ampel_b(nie, 0, betas) == "GRÜN"                                       # „nie im Raster“ ist die größte Stufe der Reihenfolge


def test_ampel_c1_c2_d_e_f():
    assert M.ampel_c1(1.0, 3, 1.0) == "GRÜN" and M.ampel_c1(1.1, 3, 1.0) == "GELB" and M.ampel_c1(2.6, 3, 1.0) == "ROT" and M.ampel_c1(0.2, 4, 0.5) == "GELB"
    assert M.ampel_c2(1.5, 0) == "GRÜN" and M.ampel_c2(1.6, 0) == "GELB" and M.ampel_c2(0.1, 1) == "ROT" and M.ampel_c2(3.1, 0) == "ROT"
    assert M.ampel_d(12.0, 30.0) == "GRÜN" and M.ampel_d(12.1, 20.0) == "GELB" and M.ampel_d(5.0, 31.0) == "GELB" and M.ampel_d(30.1, 40.0) == "ROT"
    assert M.ampel_e(24, 24, 24, 0.0, True) == "GRÜN" and M.ampel_e(24, 24, 24, 0.0, False) == "ROT"
    assert M.ampel_e(20, 24, 20, 0.5, True) == "GELB" and M.ampel_e(10, 24, 19, 0.1, True) == "ROT"
    assert M.ampel_f([3, 1, 2, 1, 3]) == "GRÜN" and M.ampel_f([3, 1, 101, 1, 3]) == "GELB" and M.ampel_f([3, None, 2, 1, 3]) == "ROT"


# ------------------------------------------------------------------------------------------------ Presets

def _p(ov_neben=0, haupt_ov=(0, 0), main="m", c_haupt=1000, c_s2=1000, c_repp=1000, c_fracht=1000, v_s2=3, v_haupt=3, spearman=0.0):
    ov = (0, ov_neben) if main == "m" else (ov_neben, 0)
    if sum(haupt_ov):
        ov = haupt_ov
    return {"main": main, "spearman": spearman, "haupt": {"ov": list(ov), "cost": c_haupt, "V": v_haupt}, "S2": {"cost": c_s2, "V": v_s2}, "repp": {"cost": c_repp, "V": v_s2}, "fracht": {"cost": c_fracht}}


def test_preset_parameter_und_seeds():
    assert len(M.PRESET_PARAMS) == 5 and len(M.PRESET_SEEDS) == 5 and len(set(M.PRESET_SEEDS)) == 5     # jeder Zufalls-Seed in höchstens einem Preset
    lo, hi = M.SEEDS_AP0["f"]
    assert all(lo <= s <= hi for s in M.PRESET_SEEDS)
    assert [p["n"] for p in M.PRESET_PARAMS] == [20, 20, 40, 20, 20]


def test_preset_kriterien():
    # 1 Grenzfall: Nebendimension überladen und Reparatur (lokal) höchstens 1 % über S2
    assert M.preset_ok(0, _p(ov_neben=1, c_repp=1010)) and not M.preset_ok(0, _p(ov_neben=1, c_repp=1011)) and not M.preset_ok(0, _p(ov_neben=0))
    # 2 beide Grenzen knapp: Δ2 ≥ 3 % und mindestens ein Fahrzeug mehr in S2
    assert M.preset_ok(1, _p(c_haupt=1000, c_s2=1030, v_s2=4, v_haupt=3)) and not M.preset_ok(1, _p(c_s2=1030, v_s2=3, v_haupt=3)) and not M.preset_ok(1, _p(c_s2=1029, v_s2=4))
    # 3 eine Grenze reicht: Haupt-Lösung zulässig, Δ2 = 0 und die Faustregel mindestens 1 % teurer
    assert M.preset_ok(2, _p(c_fracht=1010)) and not M.preset_ok(2, _p(c_fracht=1009)) and not M.preset_ok(2, _p(c_s2=1001, c_fracht=1100)) and not M.preset_ok(2, _p(ov_neben=1, c_fracht=1100))
    # 4 Gleichlauf: Rangkorrelation ≥ 0,8 und Haupt-Lösung zulässig
    assert M.preset_ok(3, _p(spearman=0.8)) and not M.preset_ok(3, _p(spearman=0.79)) and not M.preset_ok(3, _p(spearman=0.9, ov_neben=1))
    # 5 gegenläufig: Rangkorrelation ≤ −0,8, Nebendimension überladen, Δ2 ≥ 1 %
    assert M.preset_ok(4, _p(spearman=-0.8, ov_neben=1, c_s2=1010)) and not M.preset_ok(4, _p(spearman=-0.8, ov_neben=1, c_s2=1009)) and not M.preset_ok(4, _p(spearman=-0.7, ov_neben=1, c_s2=1020))
    with pytest.raises(ValueError):
        M.preset_ok(5, _p())
