"""Auswertungsregeln der Messreihen (erste und zweite Messreihe) als reine Funktionen: Raster, Zellenklassen, Ampeln, Preset-Kriterien.

Die Regeln und Schwellen sind die der Messreihen (tourenplanung-planung/messplan_kapazitaeten.md Abschnitt 4 und messreihe_kapazitaeten*/ERGEBNIS.md Teil 1); sie wurden dort
vor den Läufen festgelegt und hier nur übernommen. Die Funktionen nehmen die Datensätze der Messreihen (ein Dict je Instanz, Schlüssel wie bdg_core.pipeline) und geben Klassen,
Anteile und Ampeln zurück; tools/dump_results.py ruft sie auf, die Tests prüfen sie an künstlichen Werten.
"""
from __future__ import annotations

import itertools
from collections import defaultdict

from bdg_core import RHOS, d2_of, gap_fracht, gap_rep, neben_ueberlast

# ------------------------------------------------------------------------------------------------ Raster und Zufalls-Seeds der Messreihen

NS = (20, 40)
KS = (3, 5)
BETAS = (100, 125, 200)                                  # Prozent: das Volumen ist beta/100-mal so locker wie die Masse
BETAS_ALL = (100, 105, 110, 115, 120, 125, 130, 140, 150, 200)
SS = (0, 5)                                              # Reserve in Prozent
N_INST = 8
SEED_MAIN = 800000                                       # Hauptraster: 800000 + Zelle * 8 + i
SEED_K6 = 830000                                         # Depot Rand, k = 3
SEED_N1 = 840000                                         # Nachmessung feinere β-Stufen: 840000 + Zelle * 4 + i
SEEDS_AP0 = {"f": (850000, 850199), "g": (860000, 860287), "a1": (870000, 870431), "b": (880000, 881007), "c2": (890000, 890047), "d": (895000, 895019), "e": (896000, 896023)}


def main_cells():
    """Zellen des Hauptrasters in fester Reihenfolge; die Zellnummer bestimmt die Zufalls-Seeds (800000 + Zelle * 8 + i)."""
    return list(itertools.product(NS, KS, RHOS, BETAS, SS))


# ------------------------------------------------------------------------------------------------ Hilfsfunktionen

def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def median(xs):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def cellkey(r):
    return (r["n"], r["k"], r["rho"], r["beta"], r["s"])


def cells_of(rows):
    d = defaultdict(list)
    for r in rows:
        d[cellkey(r)].append(r)
    return d


FACTORS = {
    "ρ": lambda c: c[2],
    "β": lambda c: c[3],
    "Reserve s": lambda c: c[4],
    "(n, k)": lambda c: (c[0], c[1]),
}


def separating(classes, pos):
    """Trennender Faktor: Anteil der Zellen der Klasse `pos` ≥ 60 % auf einer und ≤ 20 % auf einer anderen Stufe desselben Faktors."""
    found = []
    detail = {}
    for fname, fn in FACTORS.items():
        lv = defaultdict(list)
        for c, cl in classes.items():
            lv[fn(c)].append(cl == pos)
        sh = {k: sum(v) / len(v) for k, v in lv.items()}
        detail[fname] = sh
        if any(v >= 0.6 for v in sh.values()) and any(v <= 0.2 for v in sh.values()):
            found.append(fname)
    return found, detail


def ampel(classes, pos, neg, extra_ok=True, red_needs_both=False):
    """Ampel einer Frage aus den Zellenklassen: Grün braucht mindestens 6 Zellen je Klasse, einen trennenden Faktor und (falls verlangt) die Kontrolle; Gelb mindestens eine Zelle der Klasse pos."""
    npos = sum(1 for v in classes.values() if v == pos)
    nneg = sum(1 for v in classes.values() if v == neg)
    sep, detail = separating(classes, pos)
    if npos >= 6 and nneg >= 6 and bool(sep) and extra_ok:
        a = "GRÜN"
    elif red_needs_both and (npos == 0 or nneg == 0):
        a = "ROT" if npos == 0 else ("GELB/ROT (Auslegung: Rot)" if nneg == 0 else "ROT")
    elif npos >= 1:
        a = "GELB"
    else:
        a = "ROT"
    return a, npos, nneg, sep, detail


def count_classes(cl):
    d = defaultdict(int)
    for v in cl.values():
        d[v] += 1
    return dict(d)


def gesamt_ampel(a1, a2, a3):
    """Gesamt-Ampel aus M1, M2, M3: Grün nur bei M1 Grün und (M2 oder M3 Grün); Gelb, wenn mindestens eine Frage Gelb oder besser ist; sonst Rot."""
    order = {"GRÜN": 2, "GELB": 1, "ROT": 0}
    ok = lambda a: order.get(a.split()[0], 0)  # noqa: E731
    if ok(a1) == 2 and (ok(a2) == 2 or ok(a3) == 2):
        return "GRÜN"
    if max(ok(a1), ok(a2), ok(a3)) >= 1:
        return "GELB"
    return "ROT"


# ------------------------------------------------------------------------------------------------ Klassen je Zelle (M1 bis M5)

def m1_classes(rows):
    """M1: Anteil der Instanzen mit Überlast der Nebendimension in S_haupt; „nie“ bis 10 %, „oft“ ab 50 %."""
    cl, shares = {}, {}
    for c, rs in cells_of(rows).items():
        p = sum(1 for r in rs if neben_ueberlast(r) > 0) / len(rs)
        shares[c] = p
        cl[c] = "nie" if p <= 0.10 else ("oft" if p >= 0.5 else "dazwischen")
    return cl, shares


def m2_classes(rows):
    """M2: Δ2 je Zelle; „relevant“ bei Mittel ≥ 2 % und mindestens der Hälfte der Instanzen ≥ 1 %, „nicht relevant“ bei Mittel < 0,5 %."""
    cl, mu = {}, {}
    for c, rs in cells_of(rows).items():
        ds = [d2_of(r) for r in rs]
        m = mean(ds)
        mu[c] = m
        share = sum(1 for d in ds if d >= 1.0) / len(ds)
        cl[c] = "relevant" if (m >= 2.0 and share >= 0.5) else ("nicht relevant" if m < 0.5 else "dazwischen")
    return cl, mu


def bind_flags(r):
    """In S2 bindet (Auslastung ≥ 0,95 und größer als die der anderen Dimension) mindestens eine Tour in der Masse bzw. im Volumen."""
    mb = vb = False
    for t in r["S2"]["routes"]:
        if t["um"] >= 0.95 and t["um"] > t["uv"]:
            mb = True
        if t["uv"] >= 0.95 and t["uv"] > t["um"]:
            vb = True
    return mb, vb


def m3_classes(rows):
    """M3: Anteil der Instanzen, in denen beide Dimensionen binden; „gemischt“ ab 50 %, „einheitlich“ bis 10 %."""
    cl, sh = {}, {}
    for c, rs in cells_of(rows).items():
        both = sum(1 for r in rs if all(bind_flags(r)))
        s = both / len(rs)
        sh[c] = s
        cl[c] = "gemischt" if s >= 0.5 else ("einheitlich" if s <= 0.10 else "dazwischen")
    return cl, sh


def m4_classes(rows):
    """M4: Reparatur (mit lokaler Suche) gegen S2; „reicht“ bei Lücke ≤ 1 % und ΔV ≤ 0,1, „reicht nicht“ bei Lücke ≥ 3 % oder ΔV ≥ 0,3."""
    cl, mu = {}, {}
    for c, rs in cells_of(rows).items():
        g = mean(gap_rep(r) for r in rs)
        dv = mean(r["repp"]["V"] - r["S2"]["V"] for r in rs)
        mu[c] = (g, dv)
        cl[c] = "reicht" if (g <= 1.0 and dv <= 0.1) else ("reicht nicht" if (g >= 3.0 or dv >= 0.3) else "dazwischen")
    return cl, mu


def m5_classes(rows):
    """M5: Faustregel „größte normierte Last“ gegen S2; „reicht“ bei mittleren Mehrkosten ≤ 1 %, „reicht nicht“ ab 3 %."""
    cl, mu = {}, {}
    for c, rs in cells_of(rows).items():
        g = mean(gap_fracht(r) for r in rs)
        mu[c] = g
        cl[c] = "reicht" if g <= 1.0 else ("reicht nicht" if g >= 3.0 else "dazwischen")
    return cl, mu


def m1b(rows):
    """Kontrolle auf Tour-Ebene (Konfundierung): Touren der Hauptdimension mit Auslastung ≥ 0,95 und mindestens zwei Kunden, nach der Streuung der Dichte in zwei Hälften geteilt;
    erfüllt, wenn beide Hälften mindestens 30 Touren haben und sich der Anteil überladener Touren um mindestens 0,30 unterscheidet."""
    tours = []
    for r in rows:
        mm = r["main"]
        for t in r["haupt"]["routes"]:
            um, uv = t["um"], t["uv"]
            mu_, ou_ = (um, uv) if mm == "m" else (uv, um)
            if t["nc"] >= 2 and t["sd"] is not None and mu_ >= 0.95:
                tours.append((t["sd"], ou_ > 1.0))
    med = median([t[0] for t in tours])
    lo = [t for t in tours if t[0] <= med]
    hi = [t for t in tours if t[0] > med]
    plo = mean(1.0 if t[1] else 0.0 for t in lo)
    phi = mean(1.0 if t[1] else 0.0 for t in hi)
    ok = len(lo) >= 30 and len(hi) >= 30 and abs(phi - plo) >= 0.30
    return {"erfuellt": ok, "niedrig": [len(lo), plo], "hoch": [len(hi), phi], "median": med, "touren": len(tours)}


# ------------------------------------------------------------------------------------------------ Zweite Messreihe: Ampeln als reine Funktionen

def ampel_a1(kenn):
    """kenn: Liste (je Verteilung) von Dict mit B1, B2, B3 (Wahrheitswerte). Grün: alle drei in allen Verteilungen; Gelb: in mindestens zwei Verteilungen alle drei,
    in der dritten mindestens B1; Rot: sonst."""
    full = [all(k[x] for x in ("B1", "B2", "B3")) for k in kenn]
    if all(full):
        return "GRÜN"
    n_full = sum(full)
    rest = [k for k, f in zip(kenn, full) if not f]
    if n_full >= 2 and all(k["B1"] for k in rest):
        return "GELB"
    return "ROT"


def ampel_a2(wechsel_je_f, mono_je_f):
    """wechsel_je_f: Klassenwechsel von 12 je F-Stufe; mono_je_f: je F-Stufe, ob Mittel Δ2 bei β = 1,00 > bei β = 1,25."""
    if all(w <= 3 for w in wechsel_je_f) and all(mono_je_f):
        return "GRÜN"
    if all(w <= 6 for w in wechsel_je_f):
        return "GELB"
    return "ROT"


def beta_star(shares, betas):
    """Kleinste Stufe, ab der der Anteil bei allen größeren Stufen ≤ 0,10 bleibt (shares: Dict beta → Anteil); None, wenn schon die größte Stufe darüber liegt."""
    bs = sorted(betas)
    for i, b in enumerate(bs):
        if all(shares[x] <= 0.10 + 1e-12 for x in bs[i:]):
            return b
    return None


def mono_violations(shares, betas):
    """Stufenschritte, bei denen der Anteil um mehr als 10 Prozentpunkte steigt."""
    bs = sorted(betas)
    return sum(1 for a, b in zip(bs, bs[1:]) if shares[b] - shares[a] > 0.10 + 1e-12)


def _key(b):
    return float("inf") if b is None else b


def ampel_b(bstar, viol_total, betas):
    """bstar: Dict (rho, s) → β* (None = nie); viol_total: Monotonieverletzungen von 54.
    Grün: β*(gleichlaufend) < β*(unabhängig) < β*(gegenläufig) für beide Reserven, β* je ρ unterscheidet sich zwischen Reserve 0 und 5 um höchstens eine Stufe, ≤ 3 Verletzungen.
    Gelb: die Reihenfolge gilt nur mit ≤ in höchstens einer Reserve und ≤ 6 Verletzungen. Rot: sonst."""
    bs = sorted(betas)
    idx = {b: i for i, b in enumerate(bs)}
    idx[None] = len(bs) + 5

    def order(s, strict):
        g, u, e = (_key(bstar[(r, s)]) for r in ("gleichlaufend", "unabhaengig", "gegenlaeufig"))
        return (g < u < e) if strict else (g <= u <= e)

    def shift_ok():
        for r in RHOS:
            a, b = bstar[(r, 0)], bstar[(r, 5)]
            if a is None and b is None:
                continue
            if abs(idx[a] - idx[b]) > 1:
                return False
        return True

    strict0, strict5 = order(0, True), order(5, True)
    if strict0 and strict5 and shift_ok() and viol_total <= 3:
        return "GRÜN"
    weak = [order(0, False), order(5, False)]
    n_strict_fail = (0 if strict0 else 1) + (0 if strict5 else 1)
    if all(weak) and n_strict_fail <= 1 and viol_total <= 6:
        return "GELB"
    return "ROT"


def ampel_c1(impr_mean, changes, c_mean):
    if impr_mean <= 1.0 and changes <= 3 and c_mean <= 1.0:
        return "GRÜN"
    if impr_mean <= 2.5 and changes <= 5 and c_mean <= 2.5:
        return "GELB"
    return "ROT"


def ampel_c2(gap_mean, below):
    if gap_mean <= 1.5 and below == 0:
        return "GRÜN"
    if gap_mean <= 3.0 and below == 0:
        return "GELB"
    return "ROT"


def ampel_d(mean40, max_all):
    if mean40 <= 12.0 and max_all <= 30.0:
        return "GRÜN"
    if mean40 <= 30.0:
        return "GELB"
    return "ROT"


def ampel_e(n_identisch, n_gesamt, kosten_identisch, kostenabw_mean, strom_identisch):
    if n_identisch == n_gesamt and strom_identisch:
        return "GRÜN"
    if kosten_identisch >= 20 and kostenabw_mean <= 0.5 and strom_identisch:
        return "GELB"
    return "ROT"


def ampel_f(kandidaten):
    """kandidaten: je Preset die Zahl der Kandidaten bis zum ersten Treffer (None = keiner in 200)."""
    if any(k is None for k in kandidaten):
        return "ROT"
    if all(k <= 100 for k in kandidaten):
        return "GRÜN"
    return "GELB"


def ampel_g(wechsel_von_72):
    if wechsel_von_72 <= 12:
        return "GRÜN"
    if wechsel_von_72 <= 24:
        return "GELB"
    return "ROT"


# ------------------------------------------------------------------------------------------------ Presets: Parameter und Kriterien (zweite Messreihe, Punkt f)

PRESET_PARAMS = [
    {"name": "Grenzfall (unabhängig, β = 1,15)", "n": 20, "k": 3, "rho": "unabhaengig", "beta": 115, "s": 0},
    {"name": "Beide Grenzen gleich knapp (gegenläufig, β = 1,00)", "n": 20, "k": 5, "rho": "gegenlaeufig", "beta": 100, "s": 0},
    {"name": "Eine Grenze reicht (β = 2,00)", "n": 40, "k": 3, "rho": "unabhaengig", "beta": 200, "s": 0},
    {"name": "Gleichlauf (β = 1,15)", "n": 20, "k": 3, "rho": "gleichlaufend", "beta": 115, "s": 0},
    {"name": "Gegenläufig (β = 1,15)", "n": 20, "k": 3, "rho": "gegenlaeufig", "beta": 115, "s": 0},
]


def preset_ok(idx, r):
    """Kriterium der Instanz je Preset (festgelegt vor der Suche; r = Datensatz aus bdg_core.pipeline)."""
    over = neben_ueberlast(r) > 0
    zul = sum(r["haupt"]["ov"]) == 0
    d2 = d2_of(r)
    if idx == 0:
        return over and gap_rep(r) <= 1.0 + 1e-9
    if idx == 1:
        return d2 >= 3.0 - 1e-9 and (r["S2"]["V"] - r["haupt"]["V"]) >= 1
    if idx == 2:
        return zul and abs(d2) < 1e-9 and gap_fracht(r) >= 1.0 - 1e-9
    if idx == 3:
        return r["spearman"] >= 0.8 - 1e-12 and zul
    if idx == 4:
        return r["spearman"] <= -0.8 + 1e-12 and over and d2 >= 1.0 - 1e-9
    raise ValueError(idx)


# Zufalls-Seeds der fünf Presets: das Ergebnis von tools/find_preset_seeds.py (tools/preset_suche.json); Regel in tools/PRESET_SWEEP.md.
# Preset 1 und 2 sowie 3 behalten die ersten Treffer der zweiten Messreihe (Punkt f) (850002, 850000, 850001); Preset 4 und 5 hatten dort 850000 und 850002 (schon vergeben) und nehmen den nächsten Treffer.
PRESET_SEEDS = (850002, 850000, 850001, 850003, 850004)
