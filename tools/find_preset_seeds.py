"""Sucht die Zufalls-Seeds der fünf Presets (AP 0 Punkt f, Plan Abschnitt 7) im Bereich 850000 bis 850199 und schreibt tools/preset_suche.json.

  python tools/find_preset_seeds.py [Prozesse]

Regel (vor der Suche festgelegt, siehe tools/PRESET_SWEEP.md):
  1. Je Preset werden die Kandidaten 850000, 850001, ... der Reihe nach mit dem Kern der Demo gerechnet (Depot Mitte, Reserve 0 %, Fixkosten 250, 1 000 Iterationen) und gegen das
     Kriterium des Presets (bdg_messreihe.preset_ok) geprüft; die Suche eines Presets endet nach fünf Treffern oder nach 200 Kandidaten.
  2. Ein Preset nimmt den ersten Treffer, dessen Zufalls-Seed in keinem Preset mit kleinerer Nummer vorkommt (jeder Zufalls-Seed erscheint in höchstens einem Preset, damit nicht zwei
     Presets dieselben Orte und Massen zeigen).
  3. „Kandidatennummer“ ist die Stelle des gewählten Zufalls-Seeds in der Reihe der Kandidaten (850000 = 1)."""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import bdg_core as C  # noqa: E402
import bdg_messreihe as M  # noqa: E402

SEED0, N_CAND, MAX_OK = 850000, 200, 5
OUT = ROOT / "tools" / "preset_suche.json"


def scan(idx):
    pr = M.PRESET_PARAMS[idx]
    tried, oks = [], []
    for j in range(N_CAND):
        seed = SEED0 + j
        inst = C.make_instance(pr["n"], "mitte", seed, pr["k"], pr["rho"], pr["s"], pr["beta"])
        r = C.pipeline(inst, C.F0, C.ITERS, kind="f")
        ok = M.preset_ok(idx, r)
        tried.append({"seed": seed, "ok": ok, "over": C.neben_ueberlast(r) > 0, "d2": round(C.d2_of(r), 3), "gap_rep": round(C.gap_rep(r), 3), "gap_fracht": round(C.gap_fracht(r), 3),
                      "dV": r["S2"]["V"] - r["haupt"]["V"], "spearman": r["spearman"], "zul": sum(r["haupt"]["ov"]) == 0})
        if ok:
            oks.append(seed)
            if len(oks) >= MAX_OK:
                break
    return {"preset": idx + 1, "name": pr["name"], "ok_seeds": oks, "tried": tried}      # keine Zeiten in der Datei: die Datei soll bei jedem Lauf gleich sein


def choose(scans):
    chosen, used = [], set()
    for s in sorted(scans, key=lambda x: x["preset"]):
        pick = next((x for x in s["ok_seeds"] if x not in used), None)
        chosen.append(None if pick is None else {"preset": s["preset"], "name": s["name"], "seed": pick, "kandidat_nr": pick - SEED0 + 1, "ok_seeds": s["ok_seeds"]})
        if pick is not None:
            used.add(pick)
    return chosen


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")        # Windows-Konsole (cp1252) verträgt die Umlaute der Preset-Namen sonst nicht
    except (AttributeError, ValueError):
        pass
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    with ProcessPoolExecutor(max_workers=procs) as ex:
        scans = list(ex.map(scan, range(len(M.PRESET_PARAMS))))
    chosen = choose(scans)
    out = {"regel": __doc__.split("Regel")[1].strip(), "bereich": [SEED0, SEED0 + N_CAND - 1], "gewaehlt": chosen, "suche": scans}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for c in chosen:
        print(c)


if __name__ == "__main__":
    main()
