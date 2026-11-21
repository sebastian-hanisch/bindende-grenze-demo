"""Unabhängige Gegenprobe für die Tests: Aufzählung aller Zerlegungen und Reihenfolgen (n <= 7), eigene Entfernungen aus den Orten.

Sie benutzt nichts aus bdg_core außer den Daten der Instanz (Orte, Massen, Volumen, Kapazitäten); die Rundung der Entfernungen ist die des Modells (Einheit 0,1 Längeneinheiten)."""
import itertools
import math


def brute_force(inst, route_feasible, F):
    """Kleinste Gesamtkosten (Länge + F je Tour) über alle Zerlegungen der Kunden in zulässige Touren und alle Reihenfolgen."""
    n = inst.n

    def dist(a, b):
        return int(round(10 * math.hypot(inst.xy[a][0] - inst.xy[b][0], inst.xy[a][1] - inst.xy[b][1])))

    def tour_len(order):
        pts = [0, *order, 0]
        return sum(dist(a, b) for a, b in zip(pts, pts[1:]))

    best = [float("inf")]

    def rec(rest, cost):
        if not rest:
            best[0] = min(best[0], cost)
            return
        first, others = rest[0], rest[1:]
        for r in range(len(others) + 1):
            for comb in itertools.combinations(others, r):
                group = (first, *comb)
                if not route_feasible(group):
                    continue
                left = [c for c in others if c not in comb]
                rec(left, cost + F + min(tour_len(p) for p in itertools.permutations(group)))

    rec(list(range(1, n + 1)), 0)
    return best[0]


def feasible_both(inst):
    return lambda g: sum(inst.m[c] for c in g) <= inst.Qm and sum(inst.v[c] for c in g) <= inst.Qv


def feasible_main(inst, main):
    if main == "m":
        return lambda g: sum(inst.m[c] for c in g) <= inst.Qm
    return lambda g: sum(inst.v[c] for c in g) <= inst.Qv
