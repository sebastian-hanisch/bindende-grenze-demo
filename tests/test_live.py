"""Live-Rechnung: dieselben Lösungen wie die gespeicherten Presets und wie die Planer-Reihe des Kerns; Zwischenspeicher; Faustregeln nur auf Anforderung."""

import pytest

import bdg_constants as K
import bdg_core as C
import bdg_live as L
import bdg_results as R


def _preset(i):
    return L.settings_from_preset(list(K.PRESETS.values())[i])


def test_stored_record_hat_alle_sieben_planer_und_keine_beanstandung():
    rec = L.stored_record(_preset(0))
    for name in ("S2", "haupt", "rep", "repp", "fracht", "summe", "repsumme"):
        assert rec[name]["tours"] and rec[name]["cost"] > 0
    assert not any(rec["err"].values())
    assert rec["main"] in ("m", "v") and rec["Qm"] > 0 and rec["Qv"] > 0
    assert L.stored_record(L.Settings(20, 3, "unabhaengig", 120, 0, "mitte", "std", 850002)) is None


@pytest.mark.parametrize("idx", [0, 1])
def test_live_rechnung_gleicht_den_gespeicherten_loesungen_des_presets(idx):
    st = _preset(idx)
    stored = L.stored_record(st)
    kern = L.kern(*st.key())
    fa = L.faust(*st.key())
    for name in ("S2", "haupt", "rep", "repp"):
        assert kern[name]["cost"] == stored[name]["cost"] and kern[name]["tours"] == stored[name]["tours"], name
    for name in ("fracht", "summe", "repsumme"):
        assert fa[name]["cost"] == stored[name]["cost"] and fa[name]["tours"] == stored[name]["tours"], name


def test_live_rechnung_gleicht_der_planer_reihe_des_kerns_auf_einer_kleinen_instanz():
    st = L.Settings(12, 3, "gegenlaeufig", 110, 0, "mitte", "std", 995001)
    inst = L.inst_of(st)
    ref = C.pipeline(inst, iters=K.ITERS, all_routes=True)
    kern = L.kern(*st.key())
    fa = L.faust(*st.key())
    for name in ("S2", "haupt", "rep", "repp"):
        assert kern[name]["cost"] == ref[name]["cost"] and kern[name]["tours"] == ref[name]["tours"], name
    for name in ("fracht", "summe", "repsumme"):
        assert fa[name]["cost"] == ref[name]["cost"] and fa[name]["tours"] == ref[name]["tours"], name
    assert kern["err"]["S2"] == [] and kern["err"]["haupt"] == []


def test_record_mit_und_ohne_faustregeln_fuer_eine_live_instanz():
    st = L.Settings(12, 3, "unabhaengig", 105, 5, "rand", "weit", 995002)
    rec, quelle = L.record(st, mit_faust=False)
    assert "fracht" not in rec and "live" in quelle and "sek" in rec
    rec2, _ = L.record(st, mit_faust=True)
    assert {"fracht", "summe", "repsumme"} <= set(rec2) and rec2["err"]["fracht"] == [] and rec2["err"]["repsumme"] == []
    assert "fracht" not in L.record(st, mit_faust=False)[0]       # der Zwischenspeicher verändert den Datensatz ohne Faustregeln nicht


def test_record_eines_presets_ist_gespeichert_und_enthaelt_die_faustregeln():
    rec, quelle = L.record(_preset(2), mit_faust=False)
    assert "gespeichert" in quelle and "fracht" in rec and "sek" not in rec


def test_alle_loesungen_haben_gleiche_zahlen_wie_die_ergebnisdatei():
    p = R.preset(1)
    rec = L.stored_record(_preset(0))
    for name in ("S2", "haupt"):
        assert rec[name]["cost"] == p["loesungen"][name]["cost"] and rec[name]["V"] == p["loesungen"][name]["V"]


def test_instanz_ist_eine_reine_funktion_der_einstellungen():
    a = L.instance(20, 3, "unabhaengig", 115, 0, "mitte", "std", 850002)
    assert L.instance(20, 3, "unabhaengig", 115, 0, "mitte", "std", 850002) is a
    b = C.make_instance(20, "mitte", 850002, 3, "unabhaengig", 0, 115, "std")
    assert (a.m, a.v, a.Qm, a.Qv, a.xy) == (b.m, b.v, b.Qm, b.Qv, b.xy)


def test_beta_aendert_nur_die_volumenkapazitaet():
    a = L.instance(20, 3, "unabhaengig", 100, 0, "mitte", "std", 850002)
    b = L.instance(20, 3, "unabhaengig", 200, 0, "mitte", "std", 850002)
    assert a.m == b.m and a.v == b.v and a.xy == b.xy and a.Qm == b.Qm and b.Qv > a.Qv
