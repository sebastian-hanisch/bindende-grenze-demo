"""Presets: Vollständigkeit, gültige Werte, Zufalls-Seeds, Permalink einrasten, zustandslose Hervorhebung, gespeicherte Lösungen je Preset."""

import pytest

import bdg_constants as C
import bdg_live as L
import bdg_messreihe as M
import bdg_presets as P
import bdg_results as R


def test_jedes_preset_hat_hilfetext_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP) and len(C.PRESETS) == 5
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_auf_gemessenen_stufen():
    for name, p in C.PRESETS.items():
        assert p["n"] in C.N_CHOICES and p["k"] in C.K_CHOICES and p["rho"] in C.RHO_CHOICES and p["beta"] in C.BETA_STEPS, name
        assert p["s"] in C.RESERVE_CHOICES and p["depot"] in C.DEPOT_CHOICES and p["dist"] in C.DIST_CHOICES and 0 <= p["seed"] <= C.SEED_MAX, name


def test_zufalls_seeds_stimmen_mit_der_suche_der_messreihe_ueberein_und_sind_verschieden():
    seeds = [p["seed"] for p in C.PRESETS.values()]
    assert tuple(seeds) == M.PRESET_SEEDS
    assert len(set(seeds)) == 5                                     # jeder Zufalls-Seed kommt in höchstens einem Preset vor (Regel in tools/PRESET_SWEEP.md)
    assert all(850000 <= s <= 850199 for s in seeds)
    assert C.DEFAULT_SEED == seeds[0]


def test_standard_preset_gleich_den_standardeinstellungen():
    p = next(iter(C.PRESETS.values()))
    assert (p["n"], p["k"], p["rho"], p["beta"], p["s"], p["depot"], p["dist"], p["seed"]) == (C.DEFAULT_N, C.DEFAULT_K, C.DEFAULT_RHO, C.DEFAULT_BETA, C.DEFAULT_S, C.DEFAULT_DEPOT,
                                                                                               C.DEFAULT_DIST, C.DEFAULT_SEED)


def test_die_regler_stufen_sind_die_gemessenen():
    assert C.BETA_STEPS == M.BETAS_ALL and C.BETA_GRID == M.BETAS and C.N_CHOICES == M.NS and C.K_CHOICES == M.KS and C.RESERVE_CHOICES == M.SS


def test_setting_specs_decken_jeden_preset_schluessel_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_snap_rastet_auf_die_naechste_gemessene_stufe_ein():
    spec = P.SETTING_SPECS["beta_select"]
    assert P.snap(spec, "1.15") == 115 and P.snap(spec, "115") == 115 and P.snap(spec, "1.17") == 115 and P.snap(spec, "1.9") == 200 and P.snap(spec, "3") == 200
    assert P.snap(spec, "abc") is None
    spec_n = P.SETTING_SPECS["n_radio"]
    assert P.snap(spec_n, "33") == 40 and P.snap(spec_n, "25") == 20
    spec_rho = P.SETTING_SPECS["rho_radio"]
    assert P.snap(spec_rho, "gleichlaufend") == "gleichlaufend" and P.snap(spec_rho, "quer") is None
    spec_seed = P.SETTING_SPECS["seed_input"]
    assert P.snap(spec_seed, "-5") == 0 and P.snap(spec_seed, "99999999") == C.SEED_MAX and P.snap(spec_seed, "850002") == 850002


def test_aktives_preset_vergleicht_jeden_regler_zustandslos():
    name = "Gleichlauf (β = 1,15)"
    values = {state_key: C.PRESETS[name][key] for key, state_key in P.PRESET_KEYS.items()}
    assert P.aktives_preset(values) == name
    for state_key in values:
        veraendert = dict(values)
        spec = P.SETTING_SPECS[state_key]
        veraendert[state_key] = next(c for c in spec.choices if c != values[state_key]) if spec.choices else values[state_key] + 1
        assert P.aktives_preset(veraendert) != name, state_key
    assert P.aktives_preset({}) is None or P.aktives_preset({}) in C.PRESETS


def test_jedes_preset_hat_gespeicherte_loesungen_mit_dem_kriterium_der_suche():
    res = R.load()
    for i, (name, p) in enumerate(C.PRESETS.items()):
        data = R.preset(i + 1, res)
        assert data["seed"] == p["seed"] and data["n"] == p["n"] and data["k"] == p["k"] and data["rho"] == p["rho"] and data["beta"] == p["beta"] and data["s"] == p["s"]
        assert data["depot"] == p["depot"] and data["pruefer_fehler"] in ([], 0) or not data["pruefer_fehler"]
        assert L.stored_preset(L.settings_from_preset(p))["preset"] == i + 1
        assert C.PRESET_INDEX[name] == i + 1


def test_preset_mit_geaendertem_regler_ist_nicht_gespeichert():
    p = dict(next(iter(C.PRESETS.values())))
    assert L.stored_preset(L.settings_from_preset(p)) is not None
    for feld, wert in (("seed", 5), ("beta", 120), ("dist", "weit"), ("depot", "rand")):
        assert L.stored_preset(L.settings_from_preset(dict(p, **{feld: wert}))) is None, feld


@pytest.mark.parametrize("idx", [1, 2, 3, 4, 5])
def test_kriterium_jedes_presets_gilt_fuer_die_gespeicherte_instanz(idx):
    """Die Kriterien (vor der Suche der Zufalls-Seeds festgelegt) gelten für die gespeicherten Lösungen: nachgerechnet aus den Aggregaten des Presets, nicht aus der App."""
    p = R.preset(idx)
    ov_neben = p["neben_ueberlast"]
    d2 = p["d2"]
    zul = ov_neben == 0
    if idx == 1:
        assert ov_neben > 0 and p["rep_luecke"] <= 1.0 + 1e-9
    elif idx == 2:
        assert d2 >= 3.0 - 1e-9 and p["loesungen"]["S2"]["V"] - p["loesungen"]["haupt"]["V"] >= 1
    elif idx == 3:
        assert zul and abs(d2) < 1e-9 and p["fracht_luecke"] >= 1.0 - 1e-9
    elif idx == 4:
        assert p["rangkorrelation"] >= 0.8 - 1e-9 and zul
    else:
        assert p["rangkorrelation"] <= -0.8 + 1e-9 and ov_neben > 0 and d2 >= 1.0 - 1e-9
