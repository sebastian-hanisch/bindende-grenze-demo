"""Konstanten: Regler-Stufen, feste Annahmen, Schwellen der Meldungen, Farben, Beschriftungen und Presets.

Die Stufen sind die gemessenen Zellen der Messreihen (messreihe_kapazitaeten, messreihe_kapazitaeten_ap0); es gibt keinen Regler, der bei einer anderen Stufe zum No-Op wird.
"""

# --- Regler: nur gemessene Stufen
N_CHOICES = (20, 40)
K_CHOICES = (3, 5)
RHO_CHOICES = ("unabhaengig", "gleichlaufend", "gegenlaeufig")
RHO_LABEL = {"unabhaengig": "unabhängig", "gleichlaufend": "gleichlaufend", "gegenlaeufig": "gegenläufig"}
RHO_HELP = {
    "unabhaengig": "Masse und Volumen eines Kunden sind unabhängig voneinander (zwei Ziehungen aus derselben Verteilung).",
    "gleichlaufend": "Schwere Stücke sind auch groß: das Volumen folgt der Masse (plus Rauschen).",
    "gegenlaeufig": "Schwere Stücke sind klein und leichte groß: das Volumen läuft der Masse entgegen (plus Rauschen).",
}
BETA_STEPS = (100, 105, 110, 115, 120, 125, 130, 140, 150, 200)    # Prozent: das Volumen ist β/100-mal so locker wie die Masse
BETA_GRID = (100, 125, 200)                                        # Hauptraster: nur hier gibt es Zellen (n, k, ρ, β, Reserve) mit je 8 Instanzen
RESERVE_CHOICES = (0, 5)
DEPOT_CHOICES = ("mitte", "rand")
DEPOT_LABEL = {"mitte": "Mitte", "rand": "Rand"}
DIST_CHOICES = ("std", "weit", "schief", "fast")
DIST_LABEL = {"std": "Standard", "weit": "weit", "schief": "schief", "fast": "fast gleich"}
DIST_HELP = {
    "std": "Mengen gleichverteilt von 5 bis 25 (das Hauptraster).",
    "weit": "Mengen gleichverteilt von 1 bis 40.",
    "schief": "80 % der Kunden mit 3 bis 10, 20 % mit 25 bis 45.",
    "fast": "Mengen gleichverteilt von 14 bis 16: fast alle Kunden gleich groß.",
}
DEFAULT_N, DEFAULT_K, DEFAULT_RHO, DEFAULT_BETA, DEFAULT_S, DEFAULT_DEPOT, DEFAULT_DIST = 20, 3, "unabhaengig", 115, 0, "mitte", "std"
DEFAULT_SEED = 850002
SEED_MAX = 999999
OWN_SEED_MAX = 299                         # „Neue Instanz“ würfelt einen Zufalls-Seed aus 0 bis 299 (kein Seed der Messreihen: die liegen ab 800000)

F_FIX = 250                                # Fixkosten je Fahrzeug in Entfernungseinheiten = 25 Längeneinheiten (wie in den Messreihen)
SCALE = 10
ITERS = 1000                               # Iterationen der Suche, wie in den Messreihen
LIVE_ZEIT = {20: "bei freiem Prozessor lokal gemessen etwa 2 Sekunden, unter Last länger", 40: "bei freiem Prozessor lokal gemessen etwa 4 bis 5 Sekunden, unter Last länger"}          # Kern: Messung tools/MESSUNG_LIVE.md
FAUST_ZEIT = {20: "bei freiem Prozessor lokal gemessen etwa 2 Sekunden, unter Last länger", 40: "bei freiem Prozessor lokal gemessen etwa 4 bis 6 Sekunden, unter Last länger"}
LIVE_NOTE = "Die Rechenzeiten sind lokal gemessen (Wanduhr, ein Prozess; die Angabe „etwa 2 Sekunden“ gilt bei freiem Prozessor, unter Last dauerte dieselbe Rechnung deutlich länger, siehe Reiter „Messreihe“), auf Streamlit Cloud nicht."

# --- Schwellen der Meldungen (gesetzt, nicht hergeleitet; messplan_kapazitaeten.md Abschnitt 4)
M1_NIE, M1_OFT = 0.10, 0.50                # „reicht eine Kapazität“: nie bis 10 % der Instanzen mit überladener Nebendimension, oft ab 50 %
M2_REL_MEAN, M2_REL_SHARE1 = 2.0, 0.5      # Preis „relevant“: mittleres Δ2 ≥ 2 % und bei mindestens der Hälfte der Instanzen ≥ 1 %
M2_NON_MEAN = 0.5                          # „nicht relevant“: mittleres Δ2 < 0,5 %
M4_OK_REP, M4_BAD_REP = 1.0, 3.0           # Reparatur reicht: Lücke ≤ 1 %; reicht nicht: ≥ 3 %
M4_OK_DV, M4_BAD_DV = 0.1, 0.3             # oder mindestens 0,3 Fahrzeuge mehr (nur Zellen mit 8 Instanzen)
M5_OK, M5_BAD = 1.0, 3.0                   # Faustregel: Mehrkosten ≤ 1 % / ≥ 3 %

# --- Farben
COLOR_OK = "#2F6B65"
COLOR_BAD = "#B5493A"
COLOR_WARN = "#C9A227"
COLOR_MASS = "#4c78a8"
COLOR_VOL = "#f58518"
COLOR_GREY = "rgba(150,150,150,0.55)"
TOUR_COLORS = ("#4c78a8", "#f58518", "#54a24b", "#b279a2", "#e45756", "#72b7b2", "#eeca3b", "#9d755d", "#bab0ac", "#ff9da6")

# --- Presets: Zelle der Messreihe und Zufalls-Seed (Suche: tools/find_preset_seeds.py, Regel und Kennzahlen: tools/PRESET_SWEEP.md)
PRESETS = {
    "Grenzfall (unabhängig, β = 1,15)": {"n": 20, "k": 3, "rho": "unabhaengig", "beta": 115, "s": 0, "depot": "mitte", "dist": "std", "seed": 850002},
    "Beide Grenzen gleich knapp (gegenläufig, β = 1,00)": {"n": 20, "k": 5, "rho": "gegenlaeufig", "beta": 100, "s": 0, "depot": "mitte", "dist": "std", "seed": 850000},
    "Eine Grenze reicht (β = 2,00)": {"n": 40, "k": 3, "rho": "unabhaengig", "beta": 200, "s": 0, "depot": "mitte", "dist": "std", "seed": 850001},
    "Gleichlauf (β = 1,15)": {"n": 20, "k": 3, "rho": "gleichlaufend", "beta": 115, "s": 0, "depot": "mitte", "dist": "std", "seed": 850003},
    "Gegenläufig (β = 1,15)": {"n": 20, "k": 3, "rho": "gegenlaeufig", "beta": 115, "s": 0, "depot": "mitte", "dist": "std", "seed": 850004},
}
PRESET_INDEX = {name: i + 1 for i, name in enumerate(PRESETS)}
PRESET_HELP = {
    "Grenzfall (unabhängig, β = 1,15)": "20 Kunden, 3 Ladungen, Masse und Volumen unabhängig, das Volumen 1,15-mal so locker wie die Masse: der Ausgangspunkt der App, kein typischer Fall. "
                                       "Die Instanz wurde danach gewählt, dass die Haupt-Lösung die zweite Grenze überlädt und die Reparatur höchstens 1 % über der Suche mit beiden Kapazitäten liegt.",
    "Beide Grenzen gleich knapp (gegenläufig, β = 1,00)": "20 Kunden, 5 Ladungen, Masse und Volumen gegenläufig, β = 1,00: beide Grenzen gleich knapp. "
                                                         "Gewählt nach dem Kriterium: Δ2 mindestens 3 % und mindestens ein Fahrzeug mehr, wenn beide Grenzen gelten.",
    "Eine Grenze reicht (β = 2,00)": "40 Kunden, 3 Ladungen, das Volumen doppelt so locker wie die Masse. Gewählt nach dem Kriterium: Die Haupt-Lösung ist in beiden Kapazitäten zulässig "
                                    "(Δ2 = 0), und die Faustregel „größte normierte Last“ liegt mindestens 1 % über der Suche mit beiden Kapazitäten.",
    "Gleichlauf (β = 1,15)": "Gleichlaufende Ware (schwere Stücke sind groß) bei demselben β wie der Grenzfall. Gewählt nach dem Kriterium: Rangkorrelation von Masse und Volumen mindestens 0,8 "
                            "und die Haupt-Lösung in beiden Kapazitäten zulässig.",
    "Gegenläufig (β = 1,15)": "Gegenläufige Ware (schwere Stücke sind klein) bei demselben β wie der Grenzfall. Gewählt nach dem Kriterium: Rangkorrelation höchstens −0,8, "
                             "die Nebendimension in der Haupt-Lösung überladen und Δ2 mindestens 1 %.",
}
