"""Live-Rechnung der App: die Planer auf einer Instanz (Hauptdimension, Suche mit beiden Kapazitäten, Reparatur, Faustregeln) und die gespeicherten Lösungen der fünf Presets.

Alles ist eine reine Funktion der Einstellungen (Zwischenspeicher mit lru_cache über die Argumente); der Zufall ist SplitMix64, die Suche deterministisch (1 000 Iterationen wie in den Messreihen).
Rechenzeit (lokal gemessen, Wanduhr, ein Prozess; Messung und Bedingungen: tools/MESSUNG_LIVE.md; auf Streamlit Cloud nicht gemessen): Kern (Suche S2, Haupt-Lösung, Reparatur roh und mit lokaler
Suche) bei 20 Kunden im Mittel 1,9 s (1,8 bis 2,0 s), bei 40 Kunden 4,5 s (4,1 bis 5,3 s); die Faustregeln (zwei weitere Suchen und die Reparatur) bei 20 Kunden 1,8 s (1,7 bis 2,0 s), bei 40 Kunden 4,7 s (4,2 bis 5,6 s).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from functools import lru_cache

import bdg_constants as K
import bdg_core as C
import bdg_results as R


@dataclass(frozen=True)
class Settings:
    n: int
    k: int
    rho: str
    beta: int
    s: int
    depot: str
    dist: str
    seed: int

    def key(self):
        return (self.n, self.k, self.rho, self.beta, self.s, self.depot, self.dist, self.seed)


def settings_from_preset(p):
    return Settings(p["n"], p["k"], p["rho"], p["beta"], p["s"], p["depot"], p["dist"], p["seed"])


@lru_cache(maxsize=16)
def instance(n, k, rho, beta, s, depot, dist, seed):
    return C.make_instance(n, depot, seed, k, rho, s, beta, dist)


def inst_of(st: Settings):
    return instance(*st.key())


def _entry(inst, routes):
    V, D, cost = C.stats(inst, routes, K.F_FIX)
    return {"V": V, "D": D, "cost": cost, "ov": list(C.overloads(inst, routes)), "routes": [C.route_info(inst, r) for r in routes], "tours": [list(r) for r in routes]}


def _mode(inst, name):
    """Prüfmodus des unabhängigen Prüfers je Lösung: die Haupt-Lösung nur in ihrer Dimension, die Summen-Faustregel nur als Kundenpartition (sie garantiert keine Zulässigkeit)."""
    if name == "haupt":
        return C.main_dim(inst)
    return "none" if name == "summe" else "S2"


def _meta(inst):
    return {"main": C.main_dim(inst), "Qm": inst.Qm, "Qv": inst.Qv, "sm": sum(inst.m), "sv": sum(inst.v), "kmin_m": C.ceil_div(sum(inst.m), inst.Qm),
            "kmin_v": C.ceil_div(sum(inst.v), inst.Qv), "spearman": round(C.spearman(inst.m[1:], inst.v[1:]), 4), "sd": round(C.density_sd(inst), 4)}


def _with_errors(inst, rec):
    rec["err"] = {name: C.verify(inst, rec[name]["tours"], _mode(inst, name)) for name in ("S2", "haupt", "rep", "repp", "fracht", "summe", "repsumme") if name in rec}
    return rec


@lru_cache(maxsize=12)
def kern(n, k, rho, beta, s, depot, dist, seed):
    """Suche mit beiden Kapazitäten (S2), Haupt-Lösung (nur die Hauptdimension, Warmstart aus S2), Reparatur roh und mit lokaler Suche. Wie `bdg_core.pipeline`, ohne die Faustregeln."""
    inst = instance(n, k, rho, beta, s, depot, dist, seed)
    t0 = time.perf_counter()
    r2 = C.solve(C.problem(inst, "S2"), K.ITERS, 1, K.F_FIX)
    rh = C.solve(C.problem(inst, "haupt"), K.ITERS, 1, K.F_FIX, starts=[r2])
    rep = C.repair(inst, rh, K.F_FIX, False)
    repp = C.repair(inst, rh, K.F_FIX, True)
    rec = {"S2": _entry(inst, r2), "haupt": _entry(inst, rh), "rep": _entry(inst, rep), "repp": _entry(inst, repp)}
    rec.update(_meta(inst))
    rec["sek"] = round(time.perf_counter() - t0, 1)
    return _with_errors(inst, rec)


@lru_cache(maxsize=12)
def faust(n, k, rho, beta, s, depot, dist, seed):
    """Faustregeln „größte normierte Last“ und „halbe Summe“ (je eine Suche mit einer skalaren Last) und die Reparatur der Summen-Lösung."""
    inst = instance(n, k, rho, beta, s, depot, dist, seed)
    t0 = time.perf_counter()
    rf = C.solve(C.problem(inst, "fracht"), K.ITERS, 1, K.F_FIX)
    rs = C.solve(C.problem(inst, "summe"), K.ITERS, 1, K.F_FIX)
    reps = C.repair(inst, rs, K.F_FIX, True)
    return {"fracht": _entry(inst, rf), "summe": _entry(inst, rs), "repsumme": _entry(inst, reps), "sek_faust": round(time.perf_counter() - t0, 1)}


def stored_preset(st: Settings):
    """Der gespeicherte Datensatz, wenn die Einstellungen genau einem der fünf Presets entsprechen (gleiche Instanz: Zufalls-Seed und alle Parameter), sonst None."""
    if st.dist != "std":
        return None
    for p in R.load()["presets"]["presets"]:
        if (p["n"], p["k"], p["rho"], p["beta"], p["s"], p["depot"], p["seed"]) == (st.n, st.k, st.rho, st.beta, st.s, st.depot, st.seed):
            return p
    return None


def stored_record(st: Settings):
    """Die gespeicherten Lösungen eines Presets in der Form der Live-Datensätze (alle sieben Planer, mit Touren und dem Urteil des Prüfers)."""
    p = stored_preset(st)
    if p is None:
        return None
    inst = inst_of(st)
    rec = {name: {kk: v for kk, v in p["loesungen"][name].items()} for name in ("S2", "haupt", "rep", "repp", "fracht", "summe", "repsumme")}
    rec.update(_meta(inst))
    return _with_errors(inst, rec)


def record(st: Settings, mit_faust: bool = False):
    """(Datensatz, Quelle): gespeichert (Preset) oder live gerechnet; die Faustregeln nur mit `mit_faust` (Knopf), bei einem Preset immer."""
    rec = stored_record(st)
    if rec is not None:
        return rec, "gespeichert (Preset-Instanz, 1 000 Iterationen, wie in der Messreihe)"
    rec = dict(kern(*st.key()))
    quelle = "live gerechnet (1 000 Iterationen, wie in der Messreihe)"
    if mit_faust:
        inst = inst_of(st)
        f = faust(*st.key())
        rec.update(f)
        rec["err"] = dict(rec["err"])
        for name in ("fracht", "summe", "repsumme"):
            rec["err"][name] = C.verify(inst, rec[name]["tours"], _mode(inst, name))
    return rec, quelle


def clear_caches():
    for fn in (instance, kern, faust):
        fn.cache_clear()
