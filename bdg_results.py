"""Laden und Auswerten von data/bdg_results.json (Aggregate der Messreihen und gespeicherte Lösungen der fünf Presets).

Die Datei erzeugt tools/dump_results.py aus den Rohdaten (nicht im Repo). Zähleinheiten: Hauptraster 576 Instanzen in 72 Zellen zu je 8 Instanzen (Depot Mitte), Depot Rand 576 Instanzen in
72 Zellen, feines β-Raster (zweite Messreihe, Punkt b) je Punkt 24 bis 32 Instanzen (n und k zusammengelegt), Mengenverteilungen 432 Instanzen (144 je Verteilung)."""

from __future__ import annotations

import json
import pathlib
from functools import lru_cache

PATH = pathlib.Path(__file__).resolve().parent / "data" / "bdg_results.json"


@lru_cache(maxsize=1)
def load():
    return json.loads(PATH.read_text(encoding="utf-8"))


def zelle(n, k, rho, beta, s, depot="mitte", res=None):
    """Zelle des Rasters (Depot × n × k × ρ × β × Reserve) aus dem Hauptraster (Mitte) oder aus der Messreihe Depot Rand; None, wenn es sie nicht gibt."""
    r = res or load()
    zs = r["hauptraster"]["zellen"] if depot == "mitte" else r["depot_rand"]["zellen"]
    for c in zs:
        if (c["n"], c["k"], c["rho"], c["beta"], c["s"]) == (n, k, rho, beta, s):
            return c
    return None


def uebergangs_punkt(rho, s, beta, res=None):
    """Punkt des feinen β-Rasters (zweite Messreihe, Punkt b), n und k zusammengelegt: Anteil mit Überlast der Nebendimension, mittleres Δ2 usw.; None, wenn nicht gemessen."""
    for p in (res or load())["uebergang"]["punkte"]:
        if p["rho"] == rho and p["s"] == s and p["beta"] == beta:
            return p
    return None


def beta_stern(rho, s, res=None):
    """Kleinste β-Stufe, ab der die Überlast der Nebendimension bei allen größeren Stufen höchstens 10 % der Instanzen trifft; None = nie im Raster."""
    return (res or load())["uebergang"]["beta_stern"][f"{rho}|{s}"]["beta_stern"]


def preset(idx, res=None):
    """Gespeicherter Datensatz des Presets idx (1 bis 5): Instanz-Parameter, Zufalls-Seed und die Lösungen der sieben Planer (mit Touren)."""
    for p in (res or load())["presets"]["presets"]:
        if p["preset"] == idx:
            return p
    return None


def preset_by_seed(seed, res=None):
    for p in (res or load())["presets"]["presets"]:
        if p["seed"] == seed:
            return p
    return None


def verteilung(name, res=None):
    """Kennzahlen einer Mengenverteilung (weit, schief, fast) aus der zweiten Messreihe (Punkt a1)."""
    return (res or load())["mengenverteilungen"]["verteilungen"][name]
