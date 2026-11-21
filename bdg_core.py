"""Rechenkern der Demo „Gewicht oder Volumen: welche Grenze bindet?“ (Präfix bdg_): CVRP mit zwei Kapazitäten, Planer, Prüfer, Orakel.

Der Kern ist der der Messreihen (messreihe_kapazitaeten/kp_core.py und messreihe_kapazitaeten_ap0/ap0_core.py), hier in einer Datei und ohne Rückgriff auf andere Ordner.
Er rechnet nur mit Ganzzahlen und dem plattformfesten Zufall aus bdg_rng.py; die Suche ist deterministisch.

Modell: Depot 0, Kunden 1..n gleichverteilt im 100 x 100-Gebiet, Entfernungen ganzzahlig (SCALE = 10, 1 Einheit = 0,1 Längeneinheit), je Kunde Masse m_i und Volumen v_i,
je Fahrzeug zwei Kapazitäten (Q_m, Q_v), Ziel Gesamtkosten = Länge + F * Fahrzeuge. Keine Geometrie der Ware: nur zwei Summen je Tour.

Planer (alle mit derselben Suche: Ruin-and-Recreate, Relocate, Swap, 2-opt, 2-opt*, Verschmelzen):
  S2        beide Kapazitäten gleichzeitig zulässig (Referenz)
  S_haupt   nur die Hauptdimension (die mit der größeren Mindestfahrzeugzahl ceil(Summe/Q), bei Gleichstand die Masse); die andere wird ignoriert
  S_rep     S_haupt, dann Reparatur (nicht zulässige Touren verlieren den Kunden mit der größten normierten Last, Einfügen am billigsten zulässig), roh oder mit lokaler Suche
  S_fracht  Faustregel „größte normierte Last“: w_i = max(m_i/Q_m, v_i/Q_v), Kapazität 1 (ganzzahlig: w_i = max(m_i*Q_v, v_i*Q_m), Kapazität Q_m*Q_v)
  S_summe   Faustregel „halbe Summe der normierten Größen“: w_i = (m_i/Q_m + v_i/Q_v)/2, Kapazität 1 (ganzzahlig: m_i*Q_v + v_i*Q_m, Kapazität 2*Q_m*Q_v);
            die Lösung kann in beiden Kapazitäten unzulässig sein (die Regel garantiert nichts)

API: make_instance, custom_instance, problem, solve, repair, verify, overloads, route_info, stats, oracle, pipeline, ceil_div.
"""
from __future__ import annotations

import hashlib
import math

from bdg_rng import SplitMix64

SCALE = 10
EPS = 1e-9
RHOS = ("unabhaengig", "gleichlaufend", "gegenlaeufig")
DEPOTS = {"mitte": (50.0, 50.0), "rand": (50.0, 0.0)}
F0 = 250        # Fixkosten je Fahrzeug in Entfernungseinheiten (25 Längeneinheiten), wie in den Messreihen
ITERS = 1000    # Iterationen der Suche, wie in den Messreihen

# Mengenverteilungen (zweite Messreihe, Punkt a1): std (5 bis 25, wie die erste Messreihe), weit (1 bis 40), schief (80 % 3 bis 10, 20 % 25 bis 45), fast (14 bis 16)
DISTS = {
    "std": {"lo": 5, "hi": 25, "mix": None},
    "weit": {"lo": 1, "hi": 40, "mix": None},
    "schief": {"lo": 3, "hi": 45, "mix": (80, (3, 10), (25, 45))},
    "fast": {"lo": 14, "hi": 16, "mix": None},
}


def ceil_div(a, b):
    return -((-a) // b)


# ------------------------------------------------------------------------------------------------ Entfernungen, Instanzen

def _dist_matrix(xy):
    n = len(xy)
    D = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = int(round(SCALE * math.hypot(xy[i][0] - xy[j][0], xy[i][1] - xy[j][1])))
            D[i][j] = D[j][i] = d
    return D


def route_len(D, r):
    if not r:
        return 0
    s = D[0][r[0]] + D[r[-1]][0]
    for a, b in zip(r, r[1:]):
        s += D[a][b]
    return s


class Base:
    """Orte und ganzzahlige Entfernungsmatrix; Index 0 ist das Depot."""

    def __init__(self, xy):
        self.n = len(xy) - 1
        self.xy = list(xy)
        self.D = _dist_matrix(xy)
        self._nbr = {}

    def neighbors(self, K=10):
        if K not in self._nbr:
            nb = [[]]
            for i in range(1, self.n + 1):
                order = sorted((j for j in range(1, self.n + 1) if j != i), key=lambda j: (self.D[i][j], j))
                nb.append(order[:K])
            self._nbr[K] = nb
        return self._nbr[K]


class Inst:
    def __init__(self, base, m, v, Qm, Qv, meta):
        self.base = base
        self.n = base.n
        self.D = base.D
        self.xy = base.xy
        self.m = m          # m[0] = 0
        self.v = v
        self.Qm, self.Qv = Qm, Qv
        self.meta = meta

    def neighbors(self, K=10):
        return self.base.neighbors(K)

    def swapped(self):
        """Masse und Volumen vertauscht (Spiegelung, Kontrolle K4 der ersten Messreihe)."""
        return Inst(self.base, list(self.v), list(self.m), self.Qv, self.Qm, dict(self.meta))


def capacities(m, v, k, s_pct, beta_pct):
    """Ganzzahlig: Q_m = max(ceil(Summe m * (100 + s) / (100 k)), größtes m);
    Q_v = max(ceil(Summe v * beta * (100 + s) / (100 * 100 * k)), größtes v), beta = beta_pct/100 (das Volumen ist beta-mal so locker wie die Masse)."""
    sm, sv = sum(m), sum(v)
    qm = max(ceil_div(sm * (100 + s_pct), 100 * k), max(m))
    qv = max(ceil_div(sv * beta_pct * (100 + s_pct), 100 * 100 * k), max(v))
    return qm, qv


def _draw(rng, d):
    """Eine Menge aus der Verteilung d (gleichverteilt ganzzahlig lo..hi oder die Mischung 80 %/20 % bei „schief“)."""
    if d["mix"] is None:
        return d["lo"] + rng.below(d["hi"] - d["lo"] + 1)
    pct, (a, b), (c, e) = d["mix"]
    if rng.below(100) < pct:
        return a + rng.below(b - a + 1)
    return c + rng.below(e - c + 1)


def _noise_q(d):
    """Rauschen ± ein Viertel der Spanne (abgerundet): std 20/4 = 5."""
    return (d["hi"] - d["lo"]) // 4


def make_instance(n, depot, seed, k, rho, s_pct, beta_pct, dist="std"):
    """Orte und Massen hängen nur vom Zufalls-Seed ab (drei getrennte Ströme seed*8+1..3), das Volumen je Kunde von rho:
    unabhaengig = zweite Ziehung aus derselben Verteilung; gleichlaufend = m + Rauschen; gegenlaeufig = (lo + hi) - m + Rauschen, beide auf lo..hi begrenzt."""
    d = DISTS[dist]
    lo, hi, q = d["lo"], d["hi"], _noise_q(d)
    rx = SplitMix64(seed * 8 + 1)
    rm = SplitMix64(seed * 8 + 2)
    rv = SplitMix64(seed * 8 + 3)
    xy = [DEPOTS[depot] if isinstance(depot, str) else depot]
    m, v = [0], [0]
    for _ in range(n):
        u1, u2 = rx.uniform(), rx.uniform()
        xy.append((100.0 * u1, 100.0 * u2))
        mi = _draw(rm, d)
        if rho == "unabhaengig":
            vi = _draw(rv, d)
        elif rho == "gleichlaufend":
            vi = min(hi, max(lo, mi + rv.below(2 * q + 1) - q))
        elif rho == "gegenlaeufig":
            vi = min(hi, max(lo, (lo + hi) - mi + rv.below(2 * q + 1) - q))
        else:
            raise ValueError(rho)
        m.append(mi)
        v.append(vi)
    qm, qv = capacities(m[1:], v[1:], k, s_pct, beta_pct)
    meta = {"n": n, "depot": depot if isinstance(depot, str) else "frei", "seed": seed, "k": k, "rho": rho, "s": s_pct, "beta": beta_pct, "dist": dist}
    return Inst(Base(xy), m, v, qm, qv, meta)


def custom_instance(xy, m, v, Qm, Qv):
    """Handbeispiele: xy[0] = Depot, m[0] = v[0] = 0."""
    return Inst(Base(list(xy)), list(m), list(v), Qm, Qv, {})


def main_dim(inst):
    """Hauptdimension: die mit der größeren Mindestfahrzeugzahl; bei Gleichstand die Masse."""
    km = ceil_div(sum(inst.m), inst.Qm)
    kv = ceil_div(sum(inst.v), inst.Qv)
    return "m" if km >= kv else "v"


def density_sd(inst):
    """Streuung der Dichte: Standardabweichung von ln(Masse/Volumen) über die Kunden einer Instanz."""
    xs = [math.log(inst.m[c] / inst.v[c]) for c in range(1, inst.n + 1)]
    mu = sum(xs) / len(xs)
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / len(xs))


# ------------------------------------------------------------------------------------------------ Probleme (Lastvektoren)

class Prob:
    """Kapazitätsprüfung nur über Summen je Menge: zwei Lastgrößen d1 (Grenze c1), d2 (Grenze c2); ungenutzte Dimension: d2 = 0, c2 = 0."""

    def __init__(self, inst, d1, c1, d2, c2, name):
        self.inst, self.n, self.D = inst, inst.n, inst.D
        self.d1, self.c1, self.d2, self.c2, self.name = d1, c1, d2, c2, name

    def ok_load(self, a1, a2):
        return a1 <= self.c1 and a2 <= self.c2

    def route_ok(self, r):
        return self.ok_load(sum(self.d1[c] for c in r), sum(self.d2[c] for c in r))


def problem(inst, kind):
    n = inst.n
    z = [0] * (n + 1)
    if kind == "S2":
        return Prob(inst, inst.m, inst.Qm, inst.v, inst.Qv, kind)
    if kind == "haupt":
        return Prob(inst, inst.m, inst.Qm, z, 0, kind) if main_dim(inst) == "m" else Prob(inst, inst.v, inst.Qv, z, 0, kind)
    if kind == "fracht":
        w = [0] + [max(inst.m[c] * inst.Qv, inst.v[c] * inst.Qm) for c in range(1, n + 1)]
        return Prob(inst, w, inst.Qm * inst.Qv, z, 0, kind)
    if kind == "summe":
        w = [0] + [inst.m[c] * inst.Qv + inst.v[c] * inst.Qm for c in range(1, n + 1)]
        return Prob(inst, w, 2 * inst.Qm * inst.Qv, z, 0, kind)
    raise ValueError(kind)


# ------------------------------------------------------------------------------------------------ Suche (Ruin-and-Recreate mit Vektorlast)

def _ins_cost(D, r, q, c):
    p = r[q - 1] if q > 0 else 0
    nx = r[q] if q < len(r) else 0
    return D[p][c] + D[c][nx] - D[p][nx]


def _rem_gain(D, r, idx):
    c = r[idx]
    p = r[idx - 1] if idx > 0 else 0
    nx = r[idx + 1] if idx + 1 < len(r) else 0
    return D[p][c] + D[c][nx] - D[p][nx]


class _St:
    def __init__(self, pb, routes, F):
        self.pb, self.inst, self.F = pb, pb.inst, F
        self.routes = [list(r) for r in routes if r]
        self.l1, self.l2, self.len, self.where = [], [], [], {}
        for ri in range(len(self.routes)):
            self.l1.append(0)
            self.l2.append(0)
            self.len.append(0)
            self.refresh(ri)

    def refresh(self, ri):
        pb = self.pb
        r = self.routes[ri]
        self.l1[ri] = sum(pb.d1[c] for c in r)
        self.l2[ri] = sum(pb.d2[c] for c in r)
        self.len[ri] = route_len(pb.D, r)
        for idx, c in enumerate(r):
            self.where[c] = (ri, idx)

    def add_route(self):
        self.routes.append([])
        self.l1.append(0)
        self.l2.append(0)
        self.len.append(0)
        return len(self.routes) - 1

    def compact(self):
        keep = [r for r in self.routes if r]
        self.__init__(self.pb, keep, self.F)

    def cost(self):
        return sum(self.len[i] + self.F for i in range(len(self.routes)) if self.routes[i])


def _local_search(st):
    pb, D, F = st.pb, st.pb.D, st.F
    d1, d2 = pb.d1, pb.d2
    nbr = st.inst.neighbors(10)
    custs = list(range(1, pb.n + 1))
    improved = True
    guard = 0
    while improved and guard < 200:
        guard += 1
        improved = False
        # --- Relocate
        for c in custs:
            ri, idx = st.where[c]
            r = st.routes[ri]
            gain = _rem_gain(D, r, idx)
            cands = []
            for v in nbr[c]:
                rj, jdx = st.where[v]
                if rj == ri:
                    tmp = r[:idx] + r[idx + 1:]
                    pv = jdx if jdx < idx else jdx - 1
                    for q in (pv, pv + 1):
                        if q == idx:
                            continue
                        delta = (-gain + _ins_cost(D, tmp, q, c))
                        if delta < -EPS:
                            cands.append((delta, rj, q))
                else:
                    if not pb.ok_load(st.l1[rj] + d1[c], st.l2[rj] + d2[c]):
                        continue
                    rv = st.routes[rj]
                    for q in (jdx, jdx + 1):
                        delta = _ins_cost(D, rv, q, c) - gain - (F if len(r) == 1 else 0)
                        if delta < -EPS:
                            cands.append((delta, rj, q))
            if len(r) > 1:
                delta = (2 * D[0][c] + F) - gain
                if delta < -EPS:
                    cands.append((delta, -1, 0))
            cands.sort()
            done = False
            for delta, rj, q in cands[:6]:
                if rj == ri:
                    newr = (r[:idx] + r[idx + 1:])
                    newr.insert(q, c)
                    st.routes[ri] = newr
                    st.refresh(ri)
                elif rj == -1:
                    st.routes[ri] = r[:idx] + r[idx + 1:]
                    nr = st.add_route()
                    st.routes[nr].append(c)
                    st.refresh(nr)
                    st.refresh(ri)
                else:
                    rv = st.routes[rj][:]
                    rv.insert(q, c)
                    st.routes[ri] = r[:idx] + r[idx + 1:]
                    st.routes[rj] = rv
                    st.refresh(ri)
                    st.refresh(rj)
                done = True
                break
            if done:
                improved = True
                if not st.routes[ri]:
                    st.compact()
                    break
        # --- Swap
        for c in custs:
            for v in nbr[c]:
                ri, idx = st.where[c]
                rj, jdx = st.where[v]
                if rj == ri:
                    continue
                r, rv = st.routes[ri], st.routes[rj]
                if not pb.ok_load(st.l1[ri] - d1[c] + d1[v], st.l2[ri] - d2[c] + d2[v]):
                    continue
                if not pb.ok_load(st.l1[rj] - d1[v] + d1[c], st.l2[rj] - d2[v] + d2[c]):
                    continue
                p1 = r[idx - 1] if idx > 0 else 0
                n1 = r[idx + 1] if idx + 1 < len(r) else 0
                p2 = rv[jdx - 1] if jdx > 0 else 0
                n2 = rv[jdx + 1] if jdx + 1 < len(rv) else 0
                di = D[p1][v] + D[v][n1] - D[p1][c] - D[c][n1]
                dj = D[p2][c] + D[c][n2] - D[p2][v] - D[v][n2]
                if di + dj < -EPS:
                    a = r[:]
                    b = rv[:]
                    a[idx], b[jdx] = v, c
                    st.routes[ri], st.routes[rj] = a, b
                    st.refresh(ri)
                    st.refresh(rj)
                    improved = True
                    break
        # --- 2-opt innerhalb einer Route
        for ri in range(len(st.routes)):
            r = st.routes[ri]
            if len(r) < 2:
                continue
            changed = True
            while changed:
                changed = False
                for i in range(len(r) - 1):
                    a = r[i - 1] if i > 0 else 0
                    for j in range(i + 1, len(r)):
                        b = r[j + 1] if j + 1 < len(r) else 0
                        delta = D[a][r[j]] + D[r[i]][b] - D[a][r[i]] - D[r[j]][b]
                        if delta < 0:
                            r = r[:i] + r[i:j + 1][::-1] + r[j + 1:]
                            st.routes[ri] = r
                            changed = improved = True
                            break
                    if changed:
                        break
            st.refresh(ri)
        # --- 2-opt* (Endstücke tauschen)
        for c in custs:
            for v in nbr[c]:
                ri, idx = st.where[c]
                rj, jdx = st.where[v]
                if ri == rj:
                    continue
                r1, r2 = st.routes[ri], st.routes[rj]
                a, b = idx + 1, jdx
                n1 = r1[:a] + r2[b:]
                n2 = r2[:b] + r1[a:]
                if not n1 or not n2:
                    continue
                delta = route_len(D, n1) + route_len(D, n2) - st.len[ri] - st.len[rj]
                if delta < -EPS and pb.route_ok(n1) and pb.route_ok(n2):
                    st.routes[ri], st.routes[rj] = n1, n2
                    st.refresh(ri)
                    st.refresh(rj)
                    improved = True
                    break
        # --- Verschmelzen zweier Routen
        merged = False
        R = len(st.routes)
        for i in range(R):
            if merged:
                break
            for j in range(i + 1, R):
                if not pb.ok_load(st.l1[i] + st.l1[j], st.l2[i] + st.l2[j]):
                    continue
                ri_, rj_ = st.routes[i], st.routes[j]
                opts = []
                for a in (ri_, ri_[::-1]):
                    for b in (rj_, rj_[::-1]):
                        cand = a + b
                        opts.append((route_len(D, cand), cand))
                opts.sort(key=lambda t: t[0])
                if opts[0][0] - F >= st.len[i] + st.len[j] - EPS:
                    continue
                st.routes[i] = list(opts[0][1])
                st.routes[j] = []
                st.refresh(i)
                st.compact()
                improved = merged = True
                break
    st.compact()
    return st


def _recreate(st, removed, rng, noise):
    pb, D, F = st.pb, st.pb.D, st.F
    d1, d2 = pb.d1, pb.d2
    for c in removed:
        cands = []
        for ri, r in enumerate(st.routes):
            if not pb.ok_load(st.l1[ri] + d1[c], st.l2[ri] + d2[c]):
                continue
            for q in range(len(r) + 1):
                delta = _ins_cost(D, r, q, c)
                key = delta * (1.0 + noise * (rng.uniform() - 0.5))
                cands.append((key, ri, q))
        cands.sort()
        new_key = (2 * D[0][c] + F) * (1.0 + noise * (rng.uniform() - 0.5))
        placed = False
        if cands and cands[0][0] < new_key:
            key, ri, q = cands[0]
            st.routes[ri].insert(q, c)
            st.refresh(ri)
            placed = True
        if not placed:
            ri = st.add_route()
            st.routes[ri].append(c)
            st.refresh(ri)


def _savings(pb, F):
    D = pb.D
    n = pb.n
    cust = list(range(1, n + 1))
    rt = {c: [c] for c in cust}
    rid = {c: c for c in cust}
    pairs = sorted((-(D[0][i] + D[0][j] - D[i][j]), i, j) for i in cust for j in cust if i < j)
    for _, i, j in pairs:
        ri, rj = rid[i], rid[j]
        if ri == rj:
            continue
        a, b = rt[ri], rt[rj]
        if a[-1] == i and b[0] == j:
            new = a + b
        elif a[0] == i and b[-1] == j:
            new = b + a
        elif a[-1] == i and b[-1] == j:
            new = a + b[::-1]
        elif a[0] == i and b[0] == j:
            new = a[::-1] + b
        else:
            continue
        if not pb.route_ok(new):
            continue
        rt[ri] = list(new)
        del rt[rj]
        for c in b:
            rid[c] = ri
    return [r[:] for r in rt.values()]


def _ils(pb, iters, seed, start, F):
    rng = SplitMix64(seed * 1000003 + 29)
    st = _local_search(_St(pb, start, F))
    best = [r[:] for r in st.routes]
    best_c = st.cost()
    cur = [r[:] for r in best]
    stale = 0
    n = pb.n
    nbr = pb.inst.neighbors(10)
    for _ in range(iters):
        s2 = _St(pb, cur, F)
        kmax = max(4, n // 3)
        k = min(n, 2 + rng.below(kmax - 1))
        u = rng.uniform()
        if u < 0.34:
            pool = list(range(1, n + 1))
            removed = [pool.pop(rng.below(len(pool))) for _j in range(k)]
        elif u < 0.67:
            seed_c = 1 + rng.below(n)
            removed = [seed_c] + nbr[seed_c][:k - 1]
        else:
            ri0 = rng.below(len(s2.routes))
            removed = s2.routes[ri0][:]
            if rng.uniform() < 0.5 and len(s2.routes) > 1:
                c0 = removed[rng.below(len(removed))]
                for v in nbr[c0]:
                    if s2.where[v][0] != ri0:
                        removed += s2.routes[s2.where[v][0]]
                        break
        for c in removed:
            ri, _ = s2.where[c]
            s2.routes[ri].remove(c)
            s2.refresh(ri)
        s2.compact()
        order = removed[:]
        for i in range(len(order) - 1, 0, -1):
            j = rng.below(i + 1)
            order[i], order[j] = order[j], order[i]
        _recreate(s2, order, rng, 0.3)
        s2.compact()
        _local_search(s2)
        c2 = s2.cost()
        if c2 < best_c - EPS:
            best_c = c2
            best = [r[:] for r in s2.routes]
            stale = 0
        else:
            stale += 1
        if c2 <= best_c * 1.004:
            cur = [r[:] for r in s2.routes]
        if stale >= 80:
            cur = [r[:] for r in best]
            stale = 0
    return best


def stats(inst, routes, F):
    """(Fahrzeuge, Länge in Längeneinheiten, Gesamtkosten in Entfernungseinheiten)."""
    D = inst.D
    ln = sum(route_len(D, r) for r in routes if r)
    V = sum(1 for r in routes if r)
    return V, ln / SCALE, ln + F * V


def solve(pb, iters, seed, F, starts=None):
    """Beste Suche aus Savings und Warmstarts (Warmstarts müssen unter pb zulässig sein), danach ILS."""
    cands = []
    sv = _savings(pb, F)
    cands.append((stats(pb.inst, sv, F)[2], sv))
    for s in (starts or []):
        s2 = [r for r in s if r]
        if all(pb.route_ok(r) for r in s2):
            cands.append((stats(pb.inst, s2, F)[2], s2))
    cands.sort(key=lambda t: t[0])
    return _ils(pb, iters, seed, cands[0][1], F)


# ------------------------------------------------------------------------------------------------ Prüfer, Kennzahlen

def verify(inst, routes, mode="S2"):
    """Unabhängiger Prüfer (rechnet aus Instanz und Routen neu, kennt keinen Löser): jeder Kunde genau einmal, keine leere Route,
    mode 'S2': Masse <= Q_m und Volumen <= Q_v je Tour; 'm' oder 'v': nur die genannte Dimension; 'none': nur die Kundenpartition."""
    errs = []
    seen = []
    for r in routes:
        if not r:
            errs.append("leere Route")
            continue
        seen.extend(r)
        if mode in ("S2", "m") and sum(inst.m[c] for c in r) > inst.Qm:
            errs.append("Masse")
        if mode in ("S2", "v") and sum(inst.v[c] for c in r) > inst.Qv:
            errs.append("Volumen")
    if sorted(seen) != list(range(1, inst.n + 1)):
        errs.append("Kunden nicht genau einmal")
    return errs


def overloads(inst, routes):
    """(Anzahl Touren mit Massenüberlast, Anzahl Touren mit Volumenüberlast)."""
    om = sum(1 for r in routes if r and sum(inst.m[c] for c in r) > inst.Qm)
    ov = sum(1 for r in routes if r and sum(inst.v[c] for c in r) > inst.Qv)
    return om, ov


def route_info(inst, r):
    """Auslastung in Masse und Volumen, Zahl der Kunden und Streuung der Dichte (Standardabweichung von ln(m/v) über die Kunden der Tour; None bei einem Kunden)."""
    um = sum(inst.m[c] for c in r) / inst.Qm
    uv = sum(inst.v[c] for c in r) / inst.Qv
    sd = None
    if len(r) >= 2:
        xs = [math.log(inst.m[c] / inst.v[c]) for c in r]
        mu = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / len(xs))
    return {"um": round(um, 4), "uv": round(uv, 4), "nc": len(r), "sd": None if sd is None else round(sd, 4)}


def spearman(xs, ys):
    """Rangkorrelation (Mittelrang bei Gleichstand); 0 bei konstanter Reihe."""
    def ranks(a):
        order = sorted(range(len(a)), key=lambda i: a[i])
        rk = [0.0] * len(a)
        i = 0
        while i < len(a):
            j = i
            while j + 1 < len(a) and a[order[j + 1]] == a[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for t in range(i, j + 1):
                rk[order[t]] = avg
            i = j + 1
        return rk
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 0 else 0.0


# ------------------------------------------------------------------------------------------------ Reparatur

def repair(inst, routes, F, polish=False):
    """Reparatur einer Lösung für die volle Zulässigkeit (beide Kapazitäten): je nicht zulässiger Tour wird der Kunde mit der größten normierten Last
    max(m*Q_v, v*Q_m) entfernt (bei Gleichstand der größere Index), bis sie zulässig ist; die Entfernten (größte normierte Last zuerst) werden an der
    billigsten zulässigen Stelle eingefügt, wenn diese billiger ist als eine eigene Tour (2 mal die Entfernung zum Depot plus Fixkosten), sonst bekommen sie eine eigene Tour. polish: danach eine lokale Suche ohne Neustarts (S2-Zulässigkeit)."""
    pb = problem(inst, "S2")
    D = inst.D
    nl = lambda c: (max(inst.m[c] * inst.Qv, inst.v[c] * inst.Qm), c)  # noqa: E731
    out, removed = [], []
    for r in routes:
        cur = list(r)
        while not pb.route_ok(cur):
            if len(cur) == 1:
                break
            big = max(cur, key=nl)
            cur.remove(big)
            removed.append(big)
        out.append(cur)
    removed.sort(key=nl, reverse=True)
    for c in removed:
        placed = False
        cands = []
        for ri, r in enumerate(out):
            if not pb.ok_load(sum(pb.d1[x] for x in r) + pb.d1[c], sum(pb.d2[x] for x in r) + pb.d2[c]):
                continue
            for q in range(len(r) + 1):
                cands.append((_ins_cost(D, r, q, c), ri, q))
        cands.sort()
        newcost = 2 * D[0][c] + F
        for delta, ri, q in cands[:12]:
            if delta >= newcost:
                break
            out[ri].insert(q, c)
            placed = True
            break
        if not placed:
            out.append([c])
    if polish:
        st = _local_search(_St(pb, out, F))
        out = [r[:] for r in st.routes]
    return [r for r in out if r]


def zero_columns(rows):
    """Nullspalten-Wache: Schlüssel, deren Werte in allen Zeilen 0 sind (Bug-Signal, siehe Memory feedback_all_zero_result_column_is_a_bug_signal)."""
    keys = {k for r in rows for k in r}
    return sorted(k for k in keys if all((r.get(k, 0) == 0) for r in rows))


# ------------------------------------------------------------------------------------------------ Orakel (n <= 12)

def oracle(pb, F):
    """Exaktes Optimum unter den Kapazitäten von pb: Held-Karp je Menge, Partitions-DP über Mengen; Kosten = Länge + F * Touren."""
    n = pb.n
    D = pb.D
    INF = float("inf")
    dp = [[INF] * n for _ in range(1 << n)]
    for j in range(n):
        dp[1 << j][j] = D[0][j + 1]
    for S in range(1, 1 << n):
        for j in range(n):
            if not (S >> j) & 1 or dp[S][j] == INF:
                continue
            base = dp[S][j]
            for k in range(n):
                if (S >> k) & 1:
                    continue
                T = S | (1 << k)
                val = base + D[j + 1][k + 1]
                if val < dp[T][k]:
                    dp[T][k] = val
    tour = [INF] * (1 << n)
    for S in range(1, 1 << n):
        cs = [j + 1 for j in range(n) if (S >> j) & 1]
        if not pb.route_ok(cs):
            continue
        tour[S] = min(dp[S][j] + D[j + 1][0] for j in range(n) if (S >> j) & 1) + F
    best = [INF] * (1 << n)
    best[0] = 0.0
    for S in range(1, 1 << n):
        low = S & -S
        T = S
        while T:
            if T & low and tour[T] < INF:
                val = tour[T] + best[S ^ T]
                if val < best[S]:
                    best[S] = val
            T = (T - 1) & S
    return best[(1 << n) - 1]


# ------------------------------------------------------------------------------------------------ Planer-Reihe auf einer Instanz

def _rec(inst, routes, F, with_routes=False):
    V, D, cost = stats(inst, routes, F)
    r = {"V": V, "D": D, "cost": cost, "routes": [route_info(inst, x) for x in routes], "ov": list(overloads(inst, routes))}
    if with_routes:
        r["tours"] = [list(x) for x in routes]
    return r


def pipeline(inst, F=F0, iters=ITERS, all_routes=False, kind="live"):
    """Alle Planer auf einer Instanz (Warmstart S_haupt aus S2) mit dem Datensatz der Messreihen (Schlüssel wie dort).
    all_routes: die Touren aller sieben Lösungen (für den Plattformvergleich und die gespeicherten Presets)."""
    P2, Ph, Pf, Ps = (problem(inst, k) for k in ("S2", "haupt", "fracht", "summe"))
    md = main_dim(inst)
    out = {"kind": kind, "depot": inst.meta["depot"], "n": inst.n, "k": inst.meta["k"], "rho": inst.meta["rho"], "s": inst.meta["s"],
           "beta": inst.meta["beta"], "seed": inst.meta["seed"], "dist": inst.meta.get("dist", "std"), "F": F, "Qm": inst.Qm, "Qv": inst.Qv,
           "sm": sum(inst.m), "sv": sum(inst.v), "kmin_m": ceil_div(sum(inst.m), inst.Qm), "kmin_v": ceil_div(sum(inst.v), inst.Qv), "main": md,
           "spearman": round(spearman(inst.m[1:], inst.v[1:]), 4)}
    r2 = solve(P2, iters, 1, F)
    rh = solve(Ph, iters, 1, F, starts=[r2])
    rf = solve(Pf, iters, 1, F)
    rs = solve(Ps, iters, 1, F)
    rep = repair(inst, rh, F, False)
    repp = repair(inst, rh, F, True)
    reps = repair(inst, rs, F, True)
    for nm, rr in (("S2", r2), ("haupt", rh), ("rep", rep), ("repp", repp), ("fracht", rf), ("summe", rs), ("repsumme", reps)):
        out[nm] = _rec(inst, rr, F, all_routes)
    out["err"] = {"S2": verify(inst, r2, "S2"), "haupt": verify(inst, rh, md), "rep": verify(inst, rep, "S2"), "repp": verify(inst, repp, "S2"),
                  "fracht": verify(inst, rf, "S2"), "repsumme": verify(inst, reps, "S2"), "summe_ids": verify(inst, rs, "none")}
    out["routes"] = {"S2": r2, "haupt": rh}
    return out


def neben_ueberlast(r):
    """Überlast der Nebendimension in S_haupt: Zahl überladener Touren in der Dimension, die nicht die Hauptdimension ist."""
    om, ov = r["haupt"]["ov"]
    return ov if r["main"] == "m" else om


def d2_of(r):
    """Δ2 in Prozent: (Kosten S2 − Kosten S_haupt) / Kosten S_haupt, der Preis, die zweite Kapazität nicht zu ignorieren (nie negativ durch den Warmstart)."""
    return (r["S2"]["cost"] - r["haupt"]["cost"]) / r["haupt"]["cost"] * 100


def gap_rep(r):
    """Lücke der Reparatur (mit lokaler Suche) gegen S2 in Prozent."""
    return (r["repp"]["cost"] - r["S2"]["cost"]) / r["S2"]["cost"] * 100


def gap_fracht(r):
    """Mehrkosten der Faustregel „größte normierte Last“ gegen S2 in Prozent."""
    return (r["fracht"]["cost"] - r["S2"]["cost"]) / r["S2"]["cost"] * 100


def stream_hash(seed, count=1000):
    """SHA-256 über die ersten `count` Werte der drei Ströme eines Zufalls-Seeds (Orte: uniform, Massen und Volumen: below(21)); plattformunabhängig, wenn der Strom es ist."""
    h = hashlib.sha256()
    rx, rm, rv = SplitMix64(seed * 8 + 1), SplitMix64(seed * 8 + 2), SplitMix64(seed * 8 + 3)
    for _ in range(count):
        h.update(repr((rx.uniform(), rm.below(21), rv.below(21))).encode())
    return h.hexdigest()
