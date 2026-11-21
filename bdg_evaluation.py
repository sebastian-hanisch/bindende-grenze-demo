"""Kennzahlen und Verdikte (reine Funktionen; die App ruft `getattr(st, art)(text)`).

Jedes Verdikt beruht auf der vorgerechneten Zelle oder Gruppe der Messreihen (Hauptraster: 8 Instanzen je Zelle; feines β-Raster und Mengenverteilungen: Gruppen mit n und k zusammengelegt),
nie auf dem einen gezeigten Lauf. Schwellen: bdg_constants (gesetzt, nicht hergeleitet).
"""

from __future__ import annotations

import bdg_constants as K

# ------------------------------------------------------------------------------------------------ Format


def fz(x, d=1):
    """Zahl mit Dezimalkomma."""
    return f"{x:.{d}f}".replace(".", ",")


def fpct(x, d=1):
    """Prozentzahl (Wert schon in Prozent) mit Dezimalkomma."""
    return f"{fz(x, d)} %"


def fshare(x, d=0):
    """Anteil 0 bis 1 als Prozent."""
    return fpct(x * 100.0, d)


def beta_text(beta):
    """β als Dezimalzahl (β in Prozent: 115 gibt „1,15“)."""
    return fz(beta / 100.0, 2)


def rel(a, b):
    """(a − b) / b in Prozent; Nenner 0 gibt 0 zurück (keine Aussage)."""
    return (a - b) / b * 100.0 if b else 0.0


# ------------------------------------------------------------------------------------------------ Klassen (wie bdg_messreihe, für Gruppen ohne gespeicherte Klasse)


def klasse_m1(share):
    return "nie" if share <= K.M1_NIE else ("oft" if share >= K.M1_OFT else "dazwischen")


def klasse_m2(mean, share_ge1):
    if mean >= K.M2_REL_MEAN and share_ge1 >= K.M2_REL_SHARE1:
        return "relevant"
    return "nicht relevant" if mean < K.M2_NON_MEAN else "dazwischen"


def klasse_m4(gap, dv=None):
    if gap <= K.M4_OK_REP and (dv is None or dv <= K.M4_OK_DV):
        return "reicht"
    if gap >= K.M4_BAD_REP or (dv is not None and dv >= K.M4_BAD_DV):
        return "reicht nicht"
    return "dazwischen"


def klasse_m5(gap):
    return "reicht" if gap <= K.M5_OK else ("reicht nicht" if gap >= K.M5_BAD else "dazwischen")


# ------------------------------------------------------------------------------------------------ Evidenz der Messreihe zu einer Einstellung


def _find(zellen, n, k, rho, beta, s):
    for c in zellen:
        if (c["n"], c["k"], c["rho"], c["beta"], c["s"]) == (n, k, rho, beta, s):
            return c
    return None


def _punkt(res, rho, s, beta):
    for p in res["uebergang"]["punkte"]:
        if (p["rho"], p["s"], p["beta"]) == (rho, s, beta):
            return p
    return None


def evidenz(res, n, k, rho, beta, s, depot, dist):
    """Was die Messreihe zu dieser Einstellung hergibt: eine Zelle (8 Instanzen), eine Gruppe (n und k zusammengelegt) oder nichts.

    Rückgabe: {"art": "zelle" | "gruppe" | "verteilung" | "keine", "m": Instanzen, "beschreibung": Text, "hinweis": Text, "ueber", "d2_mittel", "d2_median", "d2_ge1",
    "rep_luecke", "rep_dV", "fracht_luecke", "klasse": {"m1", "m2", "m4", "m5"}}; fehlende Größen sind None."""
    leer = {"art": "keine", "m": 0, "beschreibung": "", "hinweis": "", "ueber": None, "d2_mittel": None, "d2_median": None, "d2_ge1": None, "rep_luecke": None, "rep_dV": None,
            "fracht_luecke": None, "klasse": {"m1": None, "m2": None, "m4": None, "m5": None}}
    out = dict(leer)
    if dist != "std":
        if beta in K.BETA_GRID and s == 0:
            v = res["mengenverteilungen"]["verteilungen"][dist]["je_rho_beta"].get(f"{rho}|{beta}")
            if v:
                out.update(art="verteilung", m=v["n"], ueber=v["ueber"], d2_mittel=v["d2_mittel"], d2_median=v["d2_median"], d2_ge1=v["d2_anteil_ge1"],
                           beschreibung=f"Gruppe der Mengenverteilung „{K.DIST_LABEL[dist]}“ ({K.RHO_LABEL[rho]}, β = {beta_text(beta)}, Reserve 0 %, Depot Mitte; nur 20 Kunden mit 3 und 40 Kunden mit 5 Ladungen, {v['n']} Instanzen)",
                           hinweis="Für die Mengenverteilung liegen nur Überlast und Preis vor, nicht die Reparatur und die Faustregel." + (" Die Gruppe gilt für Depot Mitte." if depot != "mitte" else ""))
                out["klasse"] = {"m1": klasse_m1(v["ueber"]), "m2": klasse_m2(v["d2_mittel"], v["d2_anteil_ge1"]), "m4": None, "m5": None}
                return out
        out["hinweis"] = (f"Für die Mengenverteilung „{K.DIST_LABEL[dist]}“ gibt es nur Gruppen bei β ∈ {{1,00; 1,25; 2,00}}, Reserve 0 % und Depot Mitte; "
                          "für diese Einstellung gibt es keine Zelle der Messreihe.")
        return out
    depot_gemessen = depot
    hinweis = ""
    if beta in K.BETA_GRID:
        zellen = res["depot_rand"]["zellen"] if depot_gemessen == "rand" else res["hauptraster"]["zellen"]
        c = _find(zellen, n, k, rho, beta, s)
        if c is not None:
            out.update(art="zelle", m=c["m"], ueber=c["ueber"], d2_mittel=c["d2_mittel"], d2_median=c["d2_median"], d2_ge1=c["d2_anteil_ge1"], rep_luecke=c["rep_luecke"],
                       rep_dV=c["rep_dV"], fracht_luecke=c["fracht_luecke"], hinweis=hinweis,
                       beschreibung=f"Zelle ({n} Kunden, {k} Ladungen, {K.RHO_LABEL[rho]}, β = {beta_text(beta)}, Reserve {s} %, Depot {K.DEPOT_LABEL[depot_gemessen]}; {c['m']} Instanzen)")
            out["klasse"] = {"m1": c["klasse"]["m1"], "m2": c["klasse"]["m2"], "m4": c["klasse"]["m4"], "m5": c["klasse"]["m5"]}
            return out
    p = _punkt(res, rho, s, beta)
    if p is not None:
        out.update(art="gruppe", m=p["n"], ueber=p["ueber"], d2_mittel=p["d2_mittel"], d2_ge1=p["d2_anteil_ge1"], rep_luecke=p["rep_luecke"], fracht_luecke=p["fracht_luecke"],
                   hinweis=(hinweis + " " if hinweis else "") + "Bei dieser β-Stufe gibt es nur die Gruppe mit n und k zusammengelegt (Depot Mitte), nicht die Zelle." + (" Die Gruppe gilt für Depot Mitte." if depot == "rand" and not hinweis else ""),
                   beschreibung=f"Gruppe ({K.RHO_LABEL[rho]}, β = {beta_text(beta)}, Reserve {s} %, Depot Mitte; n und k zusammengelegt, {p['n']} Instanzen)")
        out["klasse"] = {"m1": klasse_m1(p["ueber"]), "m2": klasse_m2(p["d2_mittel"], p["d2_anteil_ge1"]), "m4": klasse_m4(p["rep_luecke"]), "m5": klasse_m5(p["fracht_luecke"])}
        return out
    out["hinweis"] = (hinweis + " " if hinweis else "") + "Für diese Einstellung gibt es keine Zelle und keine Gruppe der Messreihe."
    return out


# ------------------------------------------------------------------------------------------------ Kennzahlen einer Lösung (Datensatz aus bdg_live)


def d2_of(rec):
    """Δ2 in Prozent: (Kosten S2 − Kosten S_haupt) / Kosten S_haupt (nie negativ durch den Warmstart der Haupt-Lösung aus S2)."""
    return rel(rec["S2"]["cost"], rec["haupt"]["cost"])


def gap_to_s2(rec, name):
    """Lücke eines Verfahrens zur Suche mit beiden Kapazitäten in Prozent: (K − K_S2) / K_S2."""
    return rel(rec[name]["cost"], rec["S2"]["cost"])


def neben_ueber(rec, name="haupt"):
    """Touren der Lösung `name`, die die Nebendimension (die nicht die Hauptdimension ist) überladen: Liste von (Tournummer ab 1, Auslastung der Nebendimension)."""
    out = []
    for i, t in enumerate(rec[name]["routes"]):
        u = t["uv"] if rec["main"] == "m" else t["um"]
        if u > 1.0:
            out.append((i + 1, u))
    return out


def zulaessig(rec, name):
    """Hat der unabhängige Prüfer an der Lösung nichts auszusetzen (beide Kapazitäten)?"""
    return not rec["err"][name]


def dim_text(d):
    return "Masse" if d == "m" else "Volumen"


def neben_text(rec):
    return "Volumen" if rec["main"] == "m" else "Masse"


def bindend_flags(rec, name="S2"):
    """In der Lösung `name` bindet (Auslastung ≥ 0,95 und größer als die der anderen Dimension) mindestens eine Tour in der Masse bzw. im Volumen."""
    mb = vb = False
    for t in rec[name]["routes"]:
        if t["um"] >= 0.95 and t["um"] > t["uv"]:
            mb = True
        if t["uv"] >= 0.95 and t["uv"] > t["um"]:
            vb = True
    return mb, vb


def verdeckter_leerraum(t):
    """Eine Dimension ≥ 0,90 und die andere ≤ 0,60: die volle Dimension verdeckt Leerraum in der anderen."""
    hi, lo = max(t["um"], t["uv"]), min(t["um"], t["uv"])
    return hi >= 0.90 and lo <= 0.60


# ------------------------------------------------------------------------------------------------ Verdikte (reine Funktionen: Art und Text)


def _quelle(ev):
    return f" Grundlage: {ev['beschreibung']}."


def verdict_instanz(rec):
    """Meldung zur einen gezeigten Instanz (kein Beleg: eine Instanz streut)."""
    over = neben_ueber(rec, "haupt")
    V = rec["haupt"]["V"]
    neben = neben_text(rec)
    d2 = d2_of(rec)
    if over:
        worst = max(u for _, u in over)
        return ("warning", f"Plant man nur mit der Hauptdimension ({dim_text(rec['main'])}), überlädt die Lösung in **{len(over)} von {V} Touren** die Nebendimension ({neben}), im ungünstigsten Fall "
                           f"mit {fshare(worst, 0)} der Kapazität. Mit beiden Kapazitäten kostet die Lösung {fpct(d2)} mehr (Δ2; {rec['S2']['V'] - rec['haupt']['V']:+d} Fahrzeuge).")
    if d2 > 1e-9:
        return ("info", f"In dieser Instanz ist die Lösung der Hauptdimension ({dim_text(rec['main'])}) auch in der Nebendimension ({neben}) zulässig; die Suche mit beiden Kapazitäten fand aber eine um "
                        f"{fpct(d2)} teurere Lösung (Δ2). Das ist Streuung der Suche, kein Preis der zweiten Kapazität. Das sagt über andere Instanzen nichts.")
    return ("success", f"In dieser Instanz ist die Lösung der Hauptdimension ({dim_text(rec['main'])}) auch in der Nebendimension ({neben}) zulässig: die zweite Kapazität kostet hier nichts "
                       f"(Δ2 = {fpct(d2)}). Das sagt über andere Instanzen nichts.")


def verdict_reicht(ev):
    """Kernfrage 1: Reicht eine Kapazität? Aus dem Anteil der Instanzen, in denen die Haupt-Lösung die zweite Grenze überlädt."""
    if ev["art"] == "keine" or ev["ueber"] is None:
        return ("info", ev["hinweis"] or "Für diese Einstellung gibt es keine Zelle der Messreihe.")
    p, m = ev["ueber"], ev["m"]
    k = ev["klasse"]["m1"]
    zahl = f"in {fshare(p, 1)} der {m} Instanzen überlädt die Lösung der Hauptdimension die zweite Grenze"
    if k == "oft":
        return ("warning", f"**Eine Kapazität reicht hier oft nicht:** {zahl} (mindestens die Hälfte der Instanzen heißt „oft“).{_quelle(ev)}")
    if k == "nie":
        return ("success", f"**Eine Kapazität reicht hier meist:** {zahl} (höchstens 10 % heißt „nie“).{_quelle(ev)}")
    return ("info", f"**Zwischen „nie“ und „oft“:** {zahl}.{_quelle(ev)}")


def verdict_preis(ev):
    """Kernfrage 2: Was kostet es, die zweite Kapazität zu ignorieren (Δ2, Basis: Kosten der Haupt-Lösung)? Mittel und Median stehen nebeneinander: die Verteilung ist schief."""
    if ev["art"] == "keine" or ev["d2_mittel"] is None:
        return ("info", ev["hinweis"] or "Für diese Einstellung gibt es keine Zelle der Messreihe.")
    k = ev["klasse"]["m2"]
    med = f" (Median {fpct(ev['d2_median'])})" if ev["d2_median"] is not None else ""
    ge1 = f", in {fshare(ev['d2_ge1'], 1)} der Instanzen mindestens 1 %" if ev["d2_ge1"] is not None else ""
    zahl = f"mittleres Δ2 {fpct(ev['d2_mittel'])}{med}{ge1}"
    if k == "relevant":
        return ("warning", f"**Die zweite Kapazität zu ignorieren kostet hier spürbar:** {zahl} (spürbar heißt: Mittel mindestens 2 % und in mindestens der Hälfte der Instanzen mindestens 1 %).{_quelle(ev)}")
    if k == "nicht relevant":
        return ("success", f"**Die zweite Kapazität zu ignorieren kostet hier kaum:** {zahl} (unter 0,5 % im Mittel).{_quelle(ev)}")
    return ("info", f"**Der Preis liegt dazwischen:** {zahl}.{_quelle(ev)}")


def verdict_reparatur(ev):
    """Kernfrage 3: Reicht es, die Lösung der Hauptdimension nachträglich zu reparieren (mit lokaler Suche), statt gleich mit beiden Kapazitäten zu suchen?"""
    if ev["art"] == "keine" or ev["rep_luecke"] is None:
        return ("info", (ev["hinweis"] + " " if ev["hinweis"] else "") + "Zur Reparatur gibt es für diese Einstellung keine Zelle der Messreihe.")
    k = ev["klasse"]["m4"]
    dv = f" und {fz(ev['rep_dV'], 2)} Fahrzeuge mehr" if ev["rep_dV"] is not None else ""
    zahl = f"die Reparatur mit lokaler Suche liegt im Mittel {fpct(ev['rep_luecke'])}{dv} über der Suche mit beiden Kapazitäten"
    if k == "reicht":
        return ("success", f"**Die Reparatur genügt hier:** {zahl} (höchstens 1 %).{_quelle(ev)}")
    if k == "reicht nicht":
        return ("warning", f"**Die Reparatur genügt hier nicht:** {zahl} (ab 3 % oder ab 0,3 Fahrzeugen mehr).{_quelle(ev)}")
    return ("info", f"**Die Reparatur liegt dazwischen:** {zahl}.{_quelle(ev)}")


def verdict_faustregel(ev):
    """Kernfrage 3 (Teil): die Faustregel „größte normierte Last“ gegen die Suche mit beiden Kapazitäten."""
    if ev["art"] == "keine" or ev["fracht_luecke"] is None:
        return ("info", (ev["hinweis"] + " " if ev["hinweis"] else "") + "Zur Faustregel gibt es für diese Einstellung keine Zelle der Messreihe.")
    k = ev["klasse"]["m5"]
    zahl = f"die Faustregel „größte normierte Last“ liegt im Mittel {fpct(ev['fracht_luecke'])} über der Suche mit beiden Kapazitäten"
    if k == "reicht":
        return ("success", f"**Die Faustregel genügt hier:** {zahl} (höchstens 1 %).{_quelle(ev)}")
    if k == "reicht nicht":
        return ("warning", f"**Die Faustregel genügt hier nicht:** {zahl} (ab 3 %).{_quelle(ev)}")
    return ("info", f"**Die Faustregel liegt dazwischen:** {zahl}.{_quelle(ev)}")


def kennzahl_anteile(m3b, name):
    """Kennzahl-Test M3b: (Anteil der Instanzen mit Rangwechsel, Anteil der Instanzen, in denen die nach der Kennzahl beste Lösung mindestens 1 % teurer ist als die kostenbeste).
    Zähleinheit: Instanzen ohne Gleichstand, verglichen werden drei Lösungen (S2, Reparatur mit lokaler Suche, Faustregel „größte normierte Last“)."""
    d = m3b[name]
    return d["wechsel"] / d["n"], d["irre"] / d["n"]


def bindend_dim(t, thr=0.95):
    """Welche Dimension bindet in der Tour: die mit Auslastung ≥ thr, die größer ist als die andere („Masse“, „Volumen“), sonst „–“."""
    if t["um"] >= thr and t["um"] > t["uv"]:
        return "Masse"
    if t["uv"] >= thr and t["uv"] > t["um"]:
        return "Volumen"
    return "–"


def zulaessig_beide(rec, name):
    """Hält die Lösung beide Kapazitäten ein (keine überladene Tour in Masse oder Volumen)?"""
    return sum(rec[name]["ov"]) == 0


def ueberlast_text(rec, name):
    om, ov = rec[name]["ov"]
    if om + ov == 0:
        return "ja"
    teile = []
    if om:
        teile.append(f"Masse in {om} Touren")
    if ov:
        teile.append(f"Volumen in {ov} Touren")
    return "nein: " + ", ".join(teile) + " überladen"


def pruefer_beanstandungen(rec):
    """Lösungen, an denen der unabhängige Prüfer etwas auszusetzen hat: {Name: Liste der Befunde}; leer, wenn alles in Ordnung ist."""
    return {name: errs for name, errs in rec["err"].items() if errs}


VERFAHREN = (("haupt", "Haupt-Lösung (nur die Hauptdimension)"), ("rep", "Reparatur roh"), ("repp", "Reparatur mit lokaler Suche"), ("fracht", "Faustregel „größte normierte Last“"),
             ("summe", "Faustregel „halbe Summe“"), ("repsumme", "Reparatur der Summen-Lösung"), ("S2", "Suche mit beiden Kapazitäten (S2)"))


def verfahren_rows(rec):
    """Zeilen der Verfahrenstabelle einer Instanz (nur die berechneten Verfahren): Name, Kosten, Fahrzeuge, Lücke zu S2 in Prozent (None bei S2), zulässig in beiden Kapazitäten."""
    rows = []
    for key, name in VERFAHREN:
        if key in rec:
            rows.append({"key": key, "Verfahren": name, "Kosten": rec[key]["cost"], "Fahrzeuge": rec[key]["V"], "Lücke zu S2": None if key == "S2" else gap_to_s2(rec, key),
                         "zulässig in beiden Kapazitäten": ueberlast_text(rec, key)})
    return rows


def vor_beta_stern(punkte, rho, s, bstar):
    """Die gemessene Stufe unmittelbar unter β* (Prozent) für den Zusammenhang `rho` und die Reserve `s`: (β, Anteil mit Überlast, Instanzen) oder None.
    Zwischen dieser Stufe und β* ist nichts gemessen; der Übergang kann dazwischen liegen."""
    if bstar is None:
        return None
    unter = [p for p in punkte if p["rho"] == rho and p["s"] == s and p["beta"] < bstar]
    if not unter:
        return None
    p = max(unter, key=lambda q: q["beta"])
    return p["beta"], p["ueber"], p["n"]
