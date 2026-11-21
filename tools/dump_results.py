"""Erzeugt data/bdg_results.json aus den Rohdaten der Messreihen (Sweeps als JSONL, nicht im Repo) und der gespeicherten Suche der Presets.

  python tools/dump_results.py [--quelle ORDNER] [--out DATEI] [--check] [--presets-aus-datei]

Die Rohdaten liegen im Ordner `tourenplanung-planung` neben dem Demo-Ordner: messreihe_kapazitaeten (erste Messreihe: sweep_main, sweep_k6, sweep_m6, sweep_k2, sweep_n1) und
messreihe_kapazitaeten_ap0 (zweite Messreihe: sweep_a1, a2, b, c1, c2, d, f, g, docker_win.json, docker_linux.json). Die Datei enthält nur Aggregate (Klassen und Anteile je Zelle des Rasters,
Kennzahlen der Kontrollen) und die gespeicherten Lösungen der fünf Presets (Größe unter 300 kB). Schwellen und Zählungen sind die der Messreihen (messplan_kapazitaeten.md
Abschnitt 4; ERGEBNIS.md je Messreihe); bdg_messreihe.py enthält die Regeln als reine Funktionen.

  --check             erzeugt die Datei im Speicher und vergleicht sie Byte für Byte mit data/bdg_results.json (Rückgabewert 1 bei Abweichung)
  --presets-aus-datei der Block „presets“ (Neuberechnung der fünf Preset-Instanzen, gut eine Minute) wird aus der vorhandenen Datei übernommen"""
import argparse
import json
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import bdg_core as C  # noqa: E402
import bdg_messreihe as M  # noqa: E402

DEFAULT_SRC = ROOT.parent / "tourenplanung-planung"
VOR = "messreihe_kapazitaeten"
AP0 = "messreihe_kapazitaeten_ap0"
OUT = ROOT / "data" / "bdg_results.json"
PRESET_FILE = ROOT / "tools" / "preset_suche.json"
SOL = ("S2", "haupt", "rep", "repp", "fracht", "summe", "repsumme")


def load(path):
    """Zeilen einer JSONL-Datei; bei doppeltem Schlüssel gilt die erste Zeile (wie in den Auswertungen der Messreihen)."""
    rows, seen = [], set()
    p = pathlib.Path(path)
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("_key") in seen:
            continue
        seen.add(r.get("_key"))
        rows.append(r)
    return rows


def rd(x, d=4):
    return None if x is None else round(x, d)


def share(rows, pred):
    return sum(1 for r in rows if pred(r)) / len(rows) if rows else float("nan")


def d2s(rows):
    return [C.d2_of(r) for r in rows]


def d2_block(rows):
    """Verteilung von Δ2 über Instanzen (Zähleinheit: Instanzen)."""
    ds = d2s(rows)
    n = len(ds)
    return {"n": n, "mittel": rd(M.mean(ds)), "median": rd(M.median(ds)), "max": rd(max(ds)),
            "anteil_null": rd(sum(1 for d in ds if abs(d) < 1e-9) / n), "anteil_ge1": rd(sum(1 for d in ds if d >= 1) / n), "anteil_ge5": rd(sum(1 for d in ds if d >= 5) / n)}


def ckey(c):
    return "|".join(str(x) for x in c)


def classes_json(cl):
    return {ckey(c): v for c, v in cl.items()}


def detail_json(detail):
    return {f: {str(k): rd(v) for k, v in sh.items()} for f, sh in detail.items()}


def ampel_json(classes, pos, neg, extra_ok=True, red_needs_both=False):
    a, npos, nneg, sep, detail = M.ampel(classes, pos, neg, extra_ok, red_needs_both)
    return {"ampel": a, "klassen": M.count_classes(classes), "pos": npos, "neg": nneg, "trennend": sep, "anteile_je_stufe": detail_json(detail)}


# ------------------------------------------------------------------------------------------------ Hauptraster (erste Messreihe)

def cell_record(c, rs, cls):
    """Eine Zelle (n, k, ρ, β, Reserve) mit den Zählungen und Klassen; rs = Instanzen der Zelle in der Reihenfolge i."""
    ds = d2s(rs)
    return {
        "n": c[0], "k": c[1], "rho": c[2], "beta": c[3], "s": c[4], "m": len(rs),
        "ueber": rd(share(rs, lambda r: C.neben_ueberlast(r) > 0)),
        "d2_mittel": rd(M.mean(ds)), "d2_median": rd(M.median(ds)), "d2_anteil_ge1": rd(sum(1 for d in ds if d >= 1) / len(ds)), "d2_je_instanz": [rd(d) for d in ds],
        "dV": rd(M.mean(r["S2"]["V"] - r["haupt"]["V"] for r in rs)),
        "bind_beide": rd(share(rs, lambda r: all(M.bind_flags(r)))),
        "rep_luecke": rd(M.mean(C.gap_rep(r) for r in rs)), "rep_dV": rd(M.mean(r["repp"]["V"] - r["S2"]["V"] for r in rs)),
        "fracht_luecke": rd(M.mean(C.gap_fracht(r) for r in rs)),
        "klasse": cls,
    }


def zellen(rows, order):
    by = M.cells_of(rows)
    for c in by:
        by[c].sort(key=lambda r: r["i"])
    c1, _ = M.m1_classes(rows)
    c2, _ = M.m2_classes(rows)
    c3, _ = M.m3_classes(rows)
    c4, _ = M.m4_classes(rows)
    c5, _ = M.m5_classes(rows)
    out = []
    for c in order:
        if c in by:
            out.append(cell_record(c, by[c], {"m1": c1[c], "m2": c2[c], "m3": c3[c], "m4": c4[c], "m5": c5[c]}))
    return out, (c1, c2, c3, c4, c5)


def hauptraster(rows):
    z, (c1, c2, c3, c4, c5) = zellen(rows, M.main_cells())
    b1 = M.m1b(rows)
    a1 = ampel_json(c1, "oft", "nie", extra_ok=b1["erfuellt"], red_needs_both=True)
    a2 = ampel_json(c2, "relevant", "nicht relevant")
    a3 = ampel_json(c3, "gemischt", "einheitlich")
    a4 = ampel_json(c4, "reicht nicht", "reicht")
    a5 = ampel_json(c5, "reicht nicht", "reicht")
    errs = defaultdict(int)
    for r in rows:
        for nm, e in r["err"].items():
            if e:
                errs[nm] += 1
    flat = []
    for r in rows:
        mm = r["main"]
        om, ov = r["haupt"]["ov"]
        flat.append({"haupt_ueberlast_neben": ov if mm == "m" else om, "haupt_ueberlast_haupt": om if mm == "m" else ov, "S2_ueberlast": sum(r["S2"]["ov"]),
                     "rep_ueberlast": sum(r["rep"]["ov"]), "repp_ueberlast": sum(r["repp"]["ov"]), "fracht_ueberlast": sum(r["fracht"]["ov"]), "summe_ueberlast": sum(r["summe"]["ov"]),
                     "repsumme_ueberlast": sum(r["repsumme"]["ov"]), "d2": C.d2_of(r), "dV_S2_haupt": r["S2"]["V"] - r["haupt"]["V"], "dV_repp": r["repp"]["V"] - r["S2"]["V"],
                     "gap_rep": r["rep"]["cost"] - r["S2"]["cost"], "gap_repp": r["repp"]["cost"] - r["S2"]["cost"], "gap_fracht": r["fracht"]["cost"] - r["S2"]["cost"],
                     "dV_fracht": r["fracht"]["V"] - r["S2"]["V"], "gap_repsumme": r["repsumme"]["cost"] - r["S2"]["cost"],
                     "bindend_m": int(M.bind_flags(r)[0]), "bindend_v": int(M.bind_flags(r)[1])})
    zc = C.zero_columns(flat)
    allt = [t for r in rows for t in r["S2"]["routes"]]
    mb = sum(1 for t in allt if t["um"] >= 0.95 and t["um"] > t["uv"])
    vb = sum(1 for t in allt if t["uv"] >= 0.95 and t["uv"] > t["um"])
    leer = sum(1 for t in allt if max(t["um"], t["uv"]) >= 0.90 and min(t["um"], t["uv"]) <= 0.60)
    # Kennzahl-Test M3b (S2, S_rep lokal, S_fracht; Zähleinheit: Instanzen ohne Gleichstand)
    mets = {"Masse-Füllgrad": lambda rr: M.mean(t["um"] for t in rr["routes"]), "Volumen-Füllgrad": lambda rr: M.mean(t["uv"] for t in rr["routes"]),
            "bindende Auslastung": lambda rr: M.mean(max(t["um"], t["uv"]) for t in rr["routes"])}
    m3b = {}
    for nm, fn in mets.items():
        n_ok = wechsel = irre = 0
        for r in rows:
            sols = {"S2": r["S2"], "repp": r["repp"], "fracht": r["fracht"]}
            mv = {k: fn(v) for k, v in sols.items()}
            cv = {k: v["cost"] for k, v in sols.items()}
            mt = sorted(mv.values(), reverse=True)
            ct = sorted(cv.values())
            if mt[0] - mt[1] < 1e-9 or ct[1] - ct[0] < 1e-9:
                continue
            bm, bc = max(mv, key=mv.get), min(cv, key=cv.get)
            n_ok += 1
            if bm != bc:
                wechsel += 1
                if cv[bm] >= 1.01 * cv[bc]:
                    irre += 1
        m3b[nm] = {"n": n_ok, "wechsel": wechsel, "irre": irre}
    hc = 0
    for r in rows:
        four = {"S2": r["S2"], "haupt": r["haupt"], "repp": r["repp"], "fracht": r["fracht"]}
        mv = {k: M.mean(t["um"] for t in v["routes"]) for k, v in four.items()}
        if max(mv, key=mv.get) == "haupt" and sum(r["haupt"]["ov"]) > 0:
            hc += 1
    m3b["haupt_hoechster_masse_fuellgrad_ueberladen"] = hc
    gp = [C.gap_rep(r) for r in rows]
    gr = [(r["rep"]["cost"] - r["S2"]["cost"]) / r["S2"]["cost"] * 100 for r in rows]
    gf = [C.gap_fracht(r) for r in rows]
    gs = [(r["repsumme"]["cost"] - r["S2"]["cost"]) / r["S2"]["cost"] * 100 for r in rows if sum(r["summe"]["ov"]) > 0]
    d2 = d2s(rows)
    bins = [("0", lambda d: abs(d) < 1e-9), ("über 0 bis 0,5", lambda d: 1e-9 <= d <= 0.5), ("über 0,5 bis 1", lambda d: 0.5 < d <= 1), ("über 1 bis 2", lambda d: 1 < d <= 2),
            ("über 2 bis 5", lambda d: 2 < d <= 5), ("über 5 bis 10", lambda d: 5 < d <= 10), ("über 10", lambda d: d > 10)]
    hist = [{"klasse": nm, "n": sum(1 for d in d2 if fn(d))} for nm, fn in bins]
    return {
        "n_instanzen": len(rows), "n_zellen": len(z), "zellen": z,
        "ampel": {"m1": a1, "m2": a2, "m3": a3, "m4": a4, "m5": a5, "gesamt": M.gesamt_ampel(a1["ampel"], a2["ampel"], a3["ampel"])},
        "m1b": {k: (rd(v) if isinstance(v, float) else ([v[0], rd(v[1])] if isinstance(v, list) else v)) for k, v in b1.items()},
        "delta2": {**d2_block(rows), "histogramm": hist, "mittel_bei_beta": {str(b): rd(M.mean(d2s([r for r in rows if r["beta"] == b]))) for b in M.BETAS},
                   "anteil_null_bei_beta": {str(b): rd(sum(1 for d in d2s([r for r in rows if r["beta"] == b]) if abs(d) < 1e-9) / len([r for r in rows if r["beta"] == b])) for b in M.BETAS},
                   "median_bei_beta": {str(b): rd(M.median(d2s([r for r in rows if r["beta"] == b]))) for b in M.BETAS},
                   "dV_mittel": rd(M.mean(r["S2"]["V"] - r["haupt"]["V"] for r in rows)), "anteil_dV_ge1": rd(share(rows, lambda r: r["S2"]["V"] - r["haupt"]["V"] >= 1)),
                   "anteil_haupt_ueberladen": rd(share(rows, lambda r: sum(r["haupt"]["ov"]) > 0))},
        "touren": {"s2": len(allt), "masse_bindend": mb, "volumen_bindend": vb, "verdeckter_leerraum": leer,
                   "je_rho": {rho: {"touren": len(ts), "masse_bindend": sum(1 for t in ts if t["um"] >= 0.95 and t["um"] > t["uv"]), "volumen_bindend": sum(1 for t in ts if t["uv"] >= 0.95 and t["uv"] > t["um"]),
                                    "verdeckter_leerraum": sum(1 for t in ts if max(t["um"], t["uv"]) >= 0.90 and min(t["um"], t["uv"]) <= 0.60)}
                              for rho in C.RHOS for ts in [[t for r in rows if r["rho"] == rho for t in r["S2"]["routes"]]]}},
        "m3b": m3b,
        "ueber_je_rho_beta": {f"{rho}|{b}": {"n": len(rr), "ueber": rd(over_share(rr))} for rho in C.RHOS for b in M.BETAS for rr in [[r for r in rows if r["rho"] == rho and r["beta"] == b]]},
        "fahrzeuge_ueber_k": {str(k): {"n": len(rr), "hoechstens_k": sum(1 for r in rr if r["S2"]["V"] <= k), "mittel": rd(M.mean(r["S2"]["V"] for r in rr), 3)}
                              for k in M.KS for rr in [[r for r in rows if r["k"] == k and r["s"] == 0]]},
        "fahrzeuge_ueber_k_reserve5": {str(k): {"n": len(rr), "hoechstens_k": sum(1 for r in rr if r["S2"]["V"] <= k)} for k in M.KS for rr in [[r for r in rows if r["k"] == k and r["s"] == 5]]},
        "reparatur": {"roh_mittel": rd(M.mean(gr)), "roh_median": rd(M.median(gr)), "lokal_mittel": rd(M.mean(gp)), "lokal_median": rd(M.median(gp)), "lokal_max": rd(max(gp)),
                      "dV_lokal": rd(M.mean(r["repp"]["V"] - r["S2"]["V"] for r in rows)), "billiger_als_s2_roh": sum(1 for r in rows if r["rep"]["cost"] < r["S2"]["cost"] - 1e-9),
                      "billiger_als_s2_lokal": sum(1 for r in rows if r["repp"]["cost"] < r["S2"]["cost"] - 1e-9), "haupt_schon_zulaessig": sum(1 for r in rows if sum(r["haupt"]["ov"]) == 0)},
        "faustregel": {"mehrkosten_mittel": rd(M.mean(gf)), "mehrkosten_median": rd(M.median(gf)), "mehrkosten_max": rd(max(gf)), "mehr_fahrzeuge": sum(1 for r in rows if r["fracht"]["V"] > r["S2"]["V"]),
                       "billiger_als_s2": sum(1 for r in rows if r["fracht"]["cost"] < r["S2"]["cost"] - 1e-9),
                       "summe_zulaessig": sum(1 for r in rows if sum(r["summe"]["ov"]) == 0), "summe_reparatur_mittel": rd(M.mean(gs)) if gs else None,
                       "summe_reparatur_median": rd(M.median(gs)) if gs else None, "summe_unzulaessig_n": len(gs)},
        "pruefer_fehler": dict(sorted(errs.items())),
        "nullspalten": zc,
        "rangkorrelation": {rho: rd(M.mean(r["spearman"] for r in rows if r["rho"] == rho), 3) for rho in C.RHOS},
        "mindestfahrzeuge": {str(b): {"masse": rd(M.mean(r["kmin_m"] for r in rows if r["beta"] == b), 3), "volumen": rd(M.mean(r["kmin_v"] for r in rows if r["beta"] == b), 3),
                                       "haupt_masse_anteil": rd(share([r for r in rows if r["beta"] == b], lambda r: r["main"] == "m"), 3)} for b in M.BETAS},
        "rechenzeit_s": {"je_instanz": rd(M.mean(r["t"] for r in rows), 2), "n40": rd(M.mean(r["t"] for r in rows if r["n"] == 40), 2), "n20": rd(M.mean(r["t"] for r in rows if r["n"] == 20), 2)},
    }


# ------------------------------------------------------------------------------------------------ Kontrollen der ersten Messreihe: M6, K2, K6 (Depot Rand)

def orakel_block(rows, k, s):
    """Kontrolle gegen das exakte Verfahren; k und Reserve gelten für die ganze Reihe (kp_sweep.job_m6: k = 2, Reserve 0 %; ap0_sweep.job_c2: k = 3, Reserve 5 %)."""
    g2 = [(r["S2"] - r["oracle_S2"]) / r["oracle_S2"] * 100 for r in rows]
    gh = [(r["haupt"] - r["oracle_haupt"]) / r["oracle_haupt"] * 100 for r in rows]
    below = sum(1 for r in rows if r["S2"] < r["oracle_S2"] - 1e-6) + sum(1 for r in rows if r["haupt"] < r["oracle_haupt"] - 1e-6)
    ex = [(r["oracle_S2"] - r["oracle_haupt"]) / r["oracle_haupt"] * 100 for r in rows]
    return {"n": len(rows), "luecke_s2_mittel": rd(M.mean(g2), 4), "luecke_s2_max": rd(max(g2), 4), "luecke_haupt_mittel": rd(M.mean(gh), 4), "luecke_haupt_max": rd(max(gh), 4),
            "unter_orakel": below, "luecke_gt0": sum(1 for g in g2 if g > 1e-9), "delta2_exakt_mittel": rd(M.mean(ex)), "delta2_exakt_gt0": sum(1 for e in ex if e > 1e-9),
            "pruefer_fehler": sum(1 for r in rows if r["err"]),
            "k": k, "reserve": s, "n_kunden": sorted({r["n"] for r in rows}), "beta": sorted({r["beta"] for r in rows}), "bei_optimum": sum(1 for g in g2 if g <= 1e-9),
            "luecken_ueber_null": sorted(rd(g, 2) for g in g2 if g > 1e-9), "luecken_ueber_null_n_kunden": sorted({r["n"] for r, g in zip(rows, g2) if g > 1e-9})}


def cl3(vals):
    return "relevant" if (M.mean(vals) >= 2.0 and sum(1 for v in vals if v >= 1.0) / len(vals) >= 0.5) else ("nicht relevant" if M.mean(vals) < 0.5 else "dazwischen")


def k2_block(rows):
    imp2 = [(r["S2"] - r["S2_long"]) / r["S2"] * 100 for r in rows]
    imph = [(r["haupt"] - r["haupt_long"]) / r["haupt"] * 100 for r in rows]
    ds = [(r["S2"] - r["haupt"]) / r["haupt"] * 100 for r in rows]
    dl = [(r["S2_long"] - r["haupt_long"]) / r["haupt_long"] * 100 for r in rows]
    byc = defaultdict(list)
    for r in rows:
        byc[(r["rho"], r["beta"], r["s"])].append(r)
    chg = sum(1 for rs in byc.values() if cl3([(r["S2"] - r["haupt"]) / r["haupt"] * 100 for r in rs]) != cl3([(r["S2_long"] - r["haupt_long"]) / r["haupt_long"] * 100 for r in rs]))
    stable = M.mean(imp2) <= 1.0 and chg <= 3
    return {"n": len(rows), "stabil": stable, "verbesserung_s2": rd(M.mean(imp2), 4), "verbesserung_s2_max": rd(max(imp2), 4), "verbesserung_haupt": rd(M.mean(imph), 4),
            "klassenwechsel": chg, "zellen": len(byc), "delta2_kurz": rd(M.mean(ds)), "delta2_lang": rd(M.mean(dl)), "pruefer_fehler": sum(1 for r in rows if r["err"])}


def depot_block(main, k6, g):
    """Depot Rand gegen Mitte: 72 Zellen (k = 3 aus der ersten Messreihe K6, k = 5 aus der zweiten, Punkt g), M2-Klassenwechsel."""
    rand = g + k6
    cells = [c for c in M.main_cells() if c in {M.cellkey(r) for r in rand}]
    z, (c1, c2, _c3, _c4, _c5) = zellen(rand, cells)
    mid = [r for r in main if (r["n"], r["k"], r["rho"], r["beta"], r["s"]) in set(cells)]
    cm1, _ = M.m1_classes(mid)
    cm2, _ = M.m2_classes(mid)
    ch2 = [c for c in c2 if c2[c] != cm2.get(c)]
    ch1_k3 = [c for c in c1 if c[1] == 3 and c1[c] != cm1.get(c)]
    ch2_k3 = [c for c in ch2 if c[1] == 3]
    ch2_k5 = [c for c in ch2 if c[1] == 5]
    return {"zellen": z, "m1_klassen": M.count_classes(c1), "m2_klassen": M.count_classes(c2), "m2_klassen_mitte": M.count_classes({c: cm2[c] for c in c2}),
            "wechsel_m2": len(ch2), "wechsel_m2_k3": len(ch2_k3), "wechsel_m2_k5": len(ch2_k5), "wechsel_m1_k3": len(ch1_k3), "zellen_n": len(c2),
            "ampel_g": M.ampel_g(len(ch2)) if len(c2) == 72 else "unvollständig",
            "k6_haengt_nicht_am_depot": len(ch1_k3) <= 6 and len(ch2_k3) <= 6,
            "d2_rand": rd(M.mean(d2s(rand))), "d2_mitte": rd(M.mean(d2s(mid))), "d2_rand_k5": rd(M.mean(d2s(g))), "d2_rand_k3": rd(M.mean(d2s(k6))),
            "ueber_rand": rd(share(rand, lambda r: C.neben_ueberlast(r) > 0)), "ueber_mitte": rd(share(mid, lambda r: C.neben_ueberlast(r) > 0)),
            "wechsel_liste": [{"zelle": list(c), "mitte": cm2.get(c), "rand": c2[c]} for c in sorted(ch2)]}


# ------------------------------------------------------------------------------------------------ Zweite Messreihe: Mengenverteilungen (a1), Fixkosten (a2), Übergang (b), Suche (c1), Zeit (d), Plattform (e)

def over_share(rows):
    return share(rows, lambda r: C.neben_ueberlast(r) > 0)


def a1_block(a1, main):
    ref_rows = [r for r in main if r["s"] == 0 and (r["n"], r["k"]) in ((20, 3), (40, 5))]
    ref = {"n": len(ref_rows), "n100": len([r for r in ref_rows if r["beta"] == 100]), "ueber100": rd(over_share([r for r in ref_rows if r["beta"] == 100])), "ueber200": rd(over_share([r for r in ref_rows if r["beta"] == 200])),
           "median_d2": rd(M.median(d2s(ref_rows))), "mittel_d2_100": rd(M.mean(d2s([r for r in ref_rows if r["beta"] == 100])))}
    kenn, dist = [], {}
    for name in ("weit", "schief", "fast"):
        rs = [r for r in a1 if r["dist"] == name]
        b100 = [r for r in rs if r["beta"] == 100]
        b200 = [r for r in rs if r["beta"] == 200]
        s100, s200 = over_share(b100), over_share(b200)
        med, m100 = M.median(d2s(rs)), M.mean(d2s(b100))
        k = {"B1": bool(b100 and s100 >= 0.6 and s200 <= 0.10), "B2": bool(med <= 0.5), "B3": bool(m100 >= 2.0)}
        kenn.append(k)
        je = {}
        for rho in C.RHOS:
            for beta in (100, 125, 200):
                rr = [r for r in rs if r["rho"] == rho and r["beta"] == beta]
                je[f"{rho}|{beta}"] = {"n": len(rr), "ueber": rd(over_share(rr)), "d2_mittel": rd(M.mean(d2s(rr))), "d2_median": rd(M.median(d2s(rr))),
                                       "d2_anteil_ge1": rd(sum(1 for d in d2s(rr) if d >= 1) / len(rr))}
        dist[name] = {**k, "n": len(rs), "n100": len(b100), "ueber100": rd(s100), "ueber200": rd(s200), "median_d2": rd(med), "mittel_d2_100": rd(m100), "d2": d2_block(rs),
                      "rangkorrelation": {rho: rd(M.mean(r["spearman"] for r in rs if r["rho"] == rho), 3) for rho in C.RHOS},
                      "rep_luecke": rd(M.mean(C.gap_rep(r) for r in rs)), "fracht_luecke": rd(M.mean(C.gap_fracht(r) for r in rs)), "haupt_ueberladen": rd(share(rs, lambda r: sum(r["haupt"]["ov"]) > 0)),
                      "je_rho_beta": je}
    # Streuung der Dichte (Beschreibung, nicht vorab festgelegt): aus den Instanzen neu erzeugt
    def sd_of(r):
        return C.density_sd(C.make_instance(r["n"], r["depot"], r["seed"], r["k"], r["rho"], r["s"], r["beta"], r.get("dist", "std")))
    je_dist = {}
    for name in ("weit", "schief", "fast"):
        for rho in C.RHOS:
            rs = [r for r in a1 if r["dist"] == name and r["rho"] == rho and r["beta"] == 100]
            sds = [sd_of(r) for r in rs]
            je_dist[f"{name}|{rho}"] = {"n": len(rs), "sd_mittel": rd(M.mean(sds), 3), "ueber": rd(over_share(rs)), "d2_mittel": rd(M.mean(d2s(rs)))}
    for rho in C.RHOS:
        rs = [r for r in ref_rows if r["beta"] == 100 and r["rho"] == rho]
        sds = [sd_of(r) for r in rs]
        je_dist[f"std|{rho}"] = {"n": len(rs), "sd_mittel": rd(M.mean(sds), 3), "ueber": rd(over_share(rs)), "d2_mittel": rd(M.mean(d2s(rs)))}
    pool = [(sd_of(r), C.neben_ueberlast(r) > 0, C.d2_of(r), r["dist"], r["rho"]) for r in a1 if r["beta"] == 100]
    pool.sort(key=lambda t: t[0])
    t = len(pool) // 3
    terz = []
    for ti, nm in enumerate(("unteres Drittel", "mittleres Drittel", "oberes Drittel")):
        part = pool[ti * t:(ti + 1) * t] if ti < 2 else pool[2 * t:]
        terz.append({"name": nm, "n": len(part), "sd_von": rd(min(x[0] for x in part), 3), "sd_bis": rd(max(x[0] for x in part), 3),
                     "ueber": rd(sum(1 for x in part if x[1]) / len(part)), "d2_mittel": rd(M.mean(x[2] for x in part)),
                     "verteilung": {d_: sum(1 for x in part if x[3] == d_) for d_ in ("weit", "schief", "fast")},
                     "zusammenhang": {rho: sum(1 for x in part if x[4] == rho) for rho in C.RHOS}})
    # Innerhalb jeder Verteilung: untere gegen obere Hälfte der Streuung (Beschreibung, nicht vorab festgelegt)
    haelften = {}
    for name in ("weit", "schief", "fast"):
        part = sorted((x for x in pool if x[3] == name), key=lambda x: x[0])
        h = len(part) // 2
        low, high = part[:h], part[h:]
        haelften[name] = {"n_je_haelfte": h, "ueber_niedrig": rd(sum(1 for x in low if x[1]) / len(low)), "ueber_hoch": rd(sum(1 for x in high if x[1]) / len(high)),
                          "d2_niedrig": rd(M.mean(x[2] for x in low)), "d2_hoch": rd(M.mean(x[2] for x in high))}
    return {"ampel": M.ampel_a1(kenn), "referenz_std": ref, "verteilungen": dist, "streuung_der_dichte": {"je_verteilung_rho": je_dist, "terzile": terz, "n": len(pool), "haelften_je_verteilung": haelften},
            "pruefer_fehler": sum(1 for r in a1 if any(r["err"].values()))}


def a2_block(a2, main):
    ref_rows = [r for r in main if r["k"] == 3 and r["s"] == 0 and r["n"] in (20, 40) and r["beta"] in (100, 125)]
    cref, _ = M.m2_classes(ref_rows)
    out, wechsel, mono = {}, [], []
    for fx in (50, 1000):
        rs = [r for r in a2 if r["F"] == fx]
        cl, mu = M.m2_classes(rs)
        ch = sum(1 for c in cl if c in cref and cl[c] != cref[c])
        m100 = M.mean(d2s([r for r in rs if r["beta"] == 100]))
        m125 = M.mean(d2s([r for r in rs if r["beta"] == 125]))
        wechsel.append(ch)
        mono.append(m100 > m125)
        out[str(fx)] = {"n": len(rs), "zellen": len(cl), "klassen": M.count_classes(cl), "wechsel": ch, "m100": rd(m100), "m125": rd(m125), "d2": d2_block(rs),
                        "fahrzeuge_s2": rd(M.mean(r["S2"]["V"] for r in rs), 3), "fahrzeuge_haupt": rd(M.mean(r["haupt"]["V"] for r in rs), 3)}
    out["250"] = {"n": len(ref_rows), "zellen": len(cref), "klassen": M.count_classes(cref), "m100": rd(M.mean(d2s([r for r in ref_rows if r["beta"] == 100]))),
                  "m125": rd(M.mean(d2s([r for r in ref_rows if r["beta"] == 125])))}
    return {"ampel": M.ampel_a2(wechsel, mono), "je_fixkosten": out}


def b_block(b, main, n1):
    rows = b + main
    punkte = []
    shares = {}
    for rho in C.RHOS:
        for s in M.SS:
            for beta in M.BETAS_ALL:
                rr = [r for r in rows if r["rho"] == rho and r["s"] == s and r["beta"] == beta]
                if not rr:
                    continue
                shares[(rho, s, beta)] = over_share(rr)
                d2 = d2s(rr)
                punkte.append({"rho": rho, "s": s, "beta": beta, "n": len(rr), "ueber": rd(shares[(rho, s, beta)]), "d2_mittel": rd(M.mean(d2)), "d2_anteil_ge1": rd(sum(1 for d in d2 if d >= 1) / len(d2)),
                               "rep_luecke": rd(M.mean(C.gap_rep(r) for r in rr)), "fracht_luecke": rd(M.mean(C.gap_fracht(r) for r in rr))})
    bstar, viol, je = {}, 0, {}
    for s in M.SS:
        for rho in C.RHOS:
            sh = {bb: shares[(rho, s, bb)] for bb in M.BETAS_ALL if (rho, s, bb) in shares}
            bs = sorted(sh)
            bstar[(rho, s)] = M.beta_star(sh, bs)
            v = M.mono_violations(sh, bs)
            viol += v
            je[f"{rho}|{s}"] = {"beta_stern": bstar[(rho, s)], "monotonie_verletzungen": v}
    streng = {str(s): (M._key(bstar[("gleichlaufend", s)]) < M._key(bstar[("unabhaengig", s)]) < M._key(bstar[("gegenlaeufig", s)])) for s in M.SS}
    # Nachmessung N1 (Reserve 0 %, Hauptraster plus N1): Übergang je (ρ, β)
    n1rows = [r for r in main if r["s"] == 0] + n1
    n1tab = []
    for beta in sorted({r["beta"] for r in n1rows}):
        for rho in C.RHOS:
            rs = [r for r in n1rows if r["beta"] == beta and r["rho"] == rho]
            if rs:
                d2 = d2s(rs)
                n1tab.append({"beta": beta, "rho": rho, "n": len(rs), "ueber": rd(over_share(rs)), "d2_mittel": rd(M.mean(d2)), "d2_anteil_ge1": rd(sum(1 for d in d2 if d >= 1) / len(d2)),
                              "rep_luecke": rd(M.mean(C.gap_rep(r) for r in rs)), "fracht_luecke": rd(M.mean(C.gap_fracht(r) for r in rs))})
    n1all = []
    for beta in sorted({r["beta"] for r in n1rows}):
        rs = [r for r in n1rows if r["beta"] == beta]
        n1all.append({"beta": beta, "n": len(rs), "ueber": rd(over_share(rs)), "d2_mittel": rd(M.mean(d2s(rs))), "fracht_luecke": rd(M.mean(C.gap_fracht(r) for r in rs))})
    return {"ampel": M.ampel_b(bstar, viol, M.BETAS_ALL), "betas": list(M.BETAS_ALL), "beta_stern": je, "verletzungen": viol, "streng": streng, "punkte": punkte,
            "n1_je_rho": n1tab, "n1_alle_rho": n1all, "n_neue": len(b), "pruefer_fehler_neue": sum(1 for r in b if any(r["err"].values()))}


def c1_block(c1, main):
    mainx = {r["seed"]: r for r in main}
    same = sum(1 for r in c1 if r["seed"] in mainx and abs(mainx[r["seed"]]["S2"]["cost"] - r["A_S2"]) < 1e-9 and abs(mainx[r["seed"]]["haupt"]["cost"] - r["A_haupt"]) < 1e-9)
    k5 = [r for r in c1 if r["k"] == 5]
    impr = [(r["A_S2"] - r["B_S2"]) / r["A_S2"] * 100 for r in k5]
    imph = [(r["A_haupt"] - r["B_haupt"]) / r["A_haupt"] * 100 for r in k5]
    byc = defaultdict(list)
    for r in k5:
        byc[(r["rho"], r["beta"], r["s"])].append(r)
    chg = sum(1 for rs in byc.values() if cl3([(r["A_S2"] - r["A_haupt"]) / r["A_haupt"] * 100 for r in rs]) != cl3([(r["B_S2"] - r["B_haupt"]) / r["B_haupt"] * 100 for r in rs]))
    cs = [r for r in c1 if r.get("run_c")]
    cdev = [abs(r["C_S2"] - r["B_S2"]) / r["B_S2"] * 100 for r in cs]
    cbetter = sum(1 for r in cs if r["C_S2"] < r["B_S2"] - 1e-9)
    cmax = max((r["B_S2"] - r["C_S2"]) / r["B_S2"] * 100 for r in cs)
    k3 = [r for r in c1 if r["k"] == 3]
    return {"ampel": M.ampel_c1(M.mean(impr), chg, M.mean(cdev)) if len(k5) == 54 and cs else "unvollständig", "n": len(c1), "n_k5": len(k5), "konsistent": same,
            "verbesserung_s2": rd(M.mean(impr), 4), "verbesserung_s2_max": rd(max(impr), 4), "verbesserung_haupt": rd(M.mean(imph), 4), "ueber_0_5": sum(1 for x in impr if x > 0.5),
            "klassenwechsel": chg, "zellen": len(byc), "lauf_c_n": len(cs), "lauf_c_abweichung_mittel": rd(M.mean(cdev), 4), "lauf_c_besser": cbetter, "lauf_c_beste_ersparnis": rd(cmax, 2),
            "lauf_c_gleich": sum(1 for r in cs if abs(r["C_S2"] - r["B_S2"]) < 1e-9), "lauf_c_schlechter": sum(1 for r in cs if r["C_S2"] > r["B_S2"] + 1e-9),
            "lauf_c_schlechter_max": rd(max((r["C_S2"] - r["B_S2"]) / r["B_S2"] * 100 for r in cs), 2), "lauf_c_k": {str(kk): sum(1 for r in cs if r["k"] == kk) for kk in (3, 5)},
            "k3_verbesserung_s2": rd(M.mean((r["A_S2"] - r["B_S2"]) / r["A_S2"] * 100 for r in k3), 4) if k3 else None, "pruefer_fehler": sum(1 for r in c1 if r["err"])}


def d_block(rows, meta):
    out = {"iters": {}}
    for it in (1000, 400, 200):
        rs = [r for r in rows if r["iters"] == it]
        if not rs:
            continue
        r40 = [r for r in rs if r["n"] == 40]
        r20 = [r for r in rs if r["n"] == 20]
        out["iters"][str(it)] = {"n": len(rs), "wand40_mittel": rd(M.mean(r["live_wall"] for r in r40), 2), "wand40_max": rd(max(r["live_wall"] for r in r40), 2),
                                 "wand20_mittel": rd(M.mean(r["live_wall"] for r in r20), 2), "wand_max_alle": rd(max(r["live_wall"] for r in rs), 2),
                                 "cpu40_mittel": rd(M.mean(r["live_cpu"] for r in r40), 2), "cpu40_max": rd(max(r["live_cpu"] for r in r40), 2), "cpu20_mittel": rd(M.mean(r["live_cpu"] for r in r20), 2),
                                 "schritte40": {k: rd(M.mean(r["wall"][k] for r in r40), 2) for k in ("i", "ii", "iii", "iv", "v")}}
    r1000 = [r for r in rows if r["iters"] == 1000]
    if len(r1000) == 20:
        out["ampel_wand"] = M.ampel_d(M.mean(r["live_wall"] for r in r1000 if r["n"] == 40), max(r["live_wall"] for r in r1000))
        out["ampel_cpu"] = M.ampel_d(M.mean(r["live_cpu"] for r in r1000 if r["n"] == 40), max(r["live_cpu"] for r in r1000))
    out["luecke_rep_1000"] = rd(M.mean((r["cost_repp"] - r["cost_S2"]) / r["cost_S2"] * 100 for r in r1000)) if r1000 else None
    if meta:
        out["messumgebung"] = {"python": meta[0]["python"], "platform": meta[0]["platform"], "cpu_count": meta[0]["cpu_count"]}
    return out


def e_block(src):
    wp, lp = src / AP0 / "docker_win.json", src / AP0 / "docker_linux.json"
    if not (wp.exists() and lp.exists()):
        return None
    W, L = json.loads(wp.read_text(encoding="utf-8")), json.loads(lp.read_text(encoding="utf-8"))
    keys = sorted(set(W["rows"]) & set(L["rows"]))
    ident = kosten_ident = 0
    dev, stream_ok = [], True
    for k in keys:
        a, b = W["rows"][k], L["rows"][k]
        stream_ok &= a["stream"] == b["stream"]
        same_all = same_cost = True
        for nm in a["sol"]:
            sa, sb = a["sol"][nm], b["sol"][nm]
            if not (sa["V"] == sb["V"] and sa["D"] == sb["D"] and sa["cost"] == sb["cost"] and sa["tours"] == sb["tours"]):
                same_all = False
            if sa["cost"] != sb["cost"]:
                same_cost = False
            dev.append(abs(sb["cost"] - sa["cost"]) / sa["cost"] * 100)
        ident += same_all
        kosten_ident += same_cost
    kd = M.mean(dev) if dev else 0.0
    return {"ampel": M.ampel_e(ident, len(keys), kosten_ident, kd, stream_ok) if len(keys) == 24 else "unvollständig", "n": len(keys), "identisch": ident, "kosten_identisch": kosten_ident,
            "kostenabweichung_mittel": rd(kd, 4), "strom_identisch": stream_ok, "windows_python": W["python"], "linux_python": L["python"], "windows_platform": W["platform"], "linux_platform": L["platform"], "cpu_count": W["cpu_count"],
            "cpu_count_linux": L["cpu_count"]}


def f_block(rows):
    out, kand = [], [None] * 5
    for r in sorted(rows, key=lambda x: x["preset"]):
        kand[r["preset"]] = r["kandidaten"]
        out.append({"preset": r["preset"] + 1, "name": r["name"], "seed": r["seed"], "kandidaten": r["kandidaten"]})
    return {"ampel": M.ampel_f(kand) if len(rows) == 5 else "unvollständig", "ap0_treffer": out}


# ------------------------------------------------------------------------------------------------ Presets (gespeicherte Lösungen, Neuberechnung mit dem Kern der Demo)

def preset_block():
    spec = json.loads(PRESET_FILE.read_text(encoding="utf-8"))
    out = []
    for g in spec["gewaehlt"]:
        pr = M.PRESET_PARAMS[g["preset"] - 1]
        inst = C.make_instance(pr["n"], "mitte", g["seed"], pr["k"], pr["rho"], pr["s"], pr["beta"])
        r = C.pipeline(inst, C.F0, C.ITERS, all_routes=True, kind="preset")
        sol = {}
        for nm in SOL:
            x = r[nm]
            sol[nm] = {"V": x["V"], "D": rd(x["D"], 1), "cost": x["cost"], "ov": x["ov"], "tours": x["tours"], "routes": x["routes"]}
        out.append({"preset": g["preset"], "name": g["name"], "seed": g["seed"], "kandidat_nr": g["kandidat_nr"], "n": pr["n"], "k": pr["k"], "rho": pr["rho"], "beta": pr["beta"], "s": pr["s"],
                    "depot": "mitte", "F": C.F0, "iterationen": C.ITERS, "Qm": inst.Qm, "Qv": inst.Qv, "sm": sum(inst.m), "sv": sum(inst.v), "haupt_dim": r["main"], "rangkorrelation": r["spearman"],
                    "streuung_der_dichte": rd(C.density_sd(inst), 3), "d2": rd(C.d2_of(r), 4), "rep_luecke": rd(C.gap_rep(r), 4), "fracht_luecke": rd(C.gap_fracht(r), 4),
                    "neben_ueberlast": C.neben_ueberlast(r), "loesungen": sol, "pruefer_fehler": {k: v for k, v in r["err"].items() if v}})
    return {"regel": spec["regel"], "bereich": spec["bereich"], "presets": out}


# ------------------------------------------------------------------------------------------------ Zusammenbau

def build(src, presets="rechnen", old=None):
    src = pathlib.Path(src)
    vor, ap0 = src / VOR, src / AP0
    main = [r for r in load(vor / "sweep_main.jsonl") if r["kind"] == "main"]
    k6 = [r for r in load(vor / "sweep_k6.jsonl") if r["kind"] == "k6"]
    n1 = [r for r in load(vor / "sweep_n1.jsonl") if r["kind"] == "n1"]
    m6 = load(vor / "sweep_m6.jsonl")
    k2 = load(vor / "sweep_k2.jsonl")
    a1 = [r for r in load(ap0 / "sweep_a1.jsonl") if r["kind"] == "a1"]
    a2 = [r for r in load(ap0 / "sweep_a2.jsonl") if r["kind"] == "a2"]
    b = [r for r in load(ap0 / "sweep_b.jsonl") if r["kind"] == "b"]
    c1 = [r for r in load(ap0 / "sweep_c1.jsonl") if r["kind"] == "c1"]
    c2 = [r for r in load(ap0 / "sweep_c2.jsonl") if r["kind"] == "c2"]
    drows = load(ap0 / "sweep_d.jsonl")
    dd = [r for r in drows if r["kind"] == "d"]
    dmeta = [r for r in drows if r["kind"] == "d_meta"]
    f = [r for r in load(ap0 / "sweep_f.jsonl") if r["kind"] == "f"]
    g = [r for r in load(ap0 / "sweep_g.jsonl") if r["kind"] == "g"]
    haupt = hauptraster(main)
    res = {
        "version": 1,
        "quelle": "erste Messreihe (Ordner messreihe_kapazitaeten) und zweite Messreihe (Ordner messreihe_kapazitaeten_ap0) in tourenplanung-planung; Rohdaten liegen nicht im Repo; erzeugt von tools/dump_results.py",
        "zaehlung": {"hauptraster": len(main), "depot_rand_k3": len(k6), "n1": len(n1), "m6": len(m6), "k2": len(k2), "a1": len(a1), "a2": len(a2), "b": len(b), "c1": len(c1), "c2": len(c2),
                     "d": len(dd), "f": len(f), "g": len(g)},
        "raster": {"n": list(M.NS), "k": list(M.KS), "rho": list(C.RHOS), "beta": list(M.BETAS), "beta_fein": list(M.BETAS_ALL), "reserve": list(M.SS), "instanzen_je_zelle": M.N_INST,
                   "fixkosten": C.F0, "iterationen": C.ITERS, "seed_hauptraster": M.SEED_MAIN},
        "hauptraster": haupt,
        "hauptdimension": {"masse": sum(1 for r in main + k6 + n1 + a1 + a2 + b + g if r["main"] == "m"), "n": len(main + k6 + n1 + a1 + a2 + b + g)},
        "depot_rand": depot_block(main, k6, g),
        "orakel_m6": orakel_block(m6, 2, 0),
        "orakel_c2": orakel_block(c2, 3, 5),
        "suche_k2": k2_block(k2),
        "mengenverteilungen": a1_block(a1, main),
        "fixkosten": a2_block(a2, main),
        "uebergang": b_block(b, main, n1),
        "suche_n40": c1_block(c1, main),
        "rechenzeit": d_block(dd, dmeta),
        "plattform": e_block(src),
        "preset_seeds_ap0": f_block(f),
    }
    if presets == "rechnen":
        res["presets"] = preset_block()
    else:
        res["presets"] = (old or {}).get("presets")
    return res


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quelle", default=str(DEFAULT_SRC))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--presets-aus-datei", action="store_true")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    obj = build(a.quelle, "datei" if a.presets_aus_datei else "rechnen", old)
    text = dump(obj)
    if a.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print("bdg_results.json: gleich" if same else "bdg_results.json: ABWEICHUNG")
        return 0 if same else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"{out}: {len(text) / 1000:.1f} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
