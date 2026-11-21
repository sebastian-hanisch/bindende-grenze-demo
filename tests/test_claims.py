"""Jede Zahl der README wird hier aus data/bdg_results.json nachgerechnet (DEMO-PLAYBOOK §11a). Die Spalte „Test“ der README nennt den Test.

Das Format der Zahlen (Dezimalkomma, Stellen) ist das der README und der App (bdg_evaluation.fz/fpct/fshare); ein Test schlägt fehl, wenn die README eine andere Zahl nennt als die Datei.
Rechnungen, die sich aus den Zellen der Datei ergeben, werden dort neu gemacht (nicht aus den Aggregaten der Datei gelesen); was nur als Aggregat vorliegt (Terzile, Kontrolle M1b,
Orakel), prüft tests/test_reproduktion.py gegen die Rohdaten, wenn sie neben dem Demo-Ordner liegen."""

import ast
import re
from pathlib import Path

import bdg_constants as K
import bdg_evaluation as E
import bdg_messreihe as M
import bdg_results as R

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
TEXTS = (ROOT / "bdg_texts.py").read_text(encoding="utf-8")
LIVE = (ROOT / "tools" / "MESSUNG_LIVE.md").read_text(encoding="utf-8")
RES = R.load()
H = RES["hauptraster"]
VERT = RES["mengenverteilungen"]["verteilungen"]
REF = RES["mengenverteilungen"]["referenz_std"]
Z = H["zellen"]


def enthalten(*teile, quelle=None, name="README"):
    text = README if quelle is None else quelle
    fehlt = [t for t in teile if t not in text]
    assert not fehlt, f"nicht in der {name}: {fehlt}"


def mittel(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def alle_d2():
    return [x for c in Z for x in c["d2_je_instanz"]]


# ------------------------------------------------------------------------------------------------ Aufbau des Rasters

def test_claim_raster():
    assert H["n_zellen"] == len(Z) == 72 and H["n_instanzen"] == 576 and all(c["m"] == 8 for c in Z)
    assert RES["raster"]["instanzen_je_zelle"] == 8 and RES["raster"]["fixkosten"] == 250 and RES["raster"]["iterationen"] == 1000 and K.F_FIX / K.SCALE == 25
    assert list(RES["raster"]["beta"]) == [100, 125, 200] and len(RES["raster"]["beta_fein"]) == 10 and list(RES["raster"]["reserve"]) == [0, 5]
    enthalten("das **Hauptraster** hat 72 Zellen und 576 Instanzen", "β ∈ {1,00; 1,25; 2,00}, Reserve 0 % und 5 %", "zehn Stufen von 1,00 bis 2,00", "Fixkosten 25 Längeneinheiten", "1 000 Iterationen")
    punkte = RES["uebergang"]["punkte"]
    assert (min(p["n"] for p in punkte), max(p["n"] for p in punkte)) == (24, 32)
    enthalten("24 bis 32 Instanzen je Punkt")
    assert all(v["n"] == 144 for v in VERT.values())
    assert all(g["n"] == 16 for v in VERT.values() for g in v["je_rho_beta"].values()) and len(VERT["weit"]["je_rho_beta"]) == 9
    enthalten("16 Instanzen je Verteilung, Zusammenhang und β", "20 Kunden mit 3 Ladungen und 40 Kunden mit 5 Ladungen (Depot Mitte, Reserve 0 %")


# ------------------------------------------------------------------------------------------------ Frage 1: Reicht eine Kapazität?

def test_claim_reicht_zellenklassen():
    klassen = {}
    for c in Z:
        klassen[c["klasse"]["m1"]] = klassen.get(c["klasse"]["m1"], 0) + 1
    assert klassen == {"nie": 35, "oft": 29, "dazwischen": 8} and H["ampel"]["m1"]["klassen"] == klassen
    enthalten("Von den 72 Zellen sind 35 „nie überladen“", "29 „oft“", "und 8 dazwischen")
    # „nie“/„oft“ aus den Überlast-Anteilen der Zellen (Schwellen 10 % und 50 %)
    assert all((c["klasse"]["m1"] == "nie") == (c["ueber"] <= K.M1_NIE) and (c["klasse"]["m1"] == "oft") == (c["ueber"] >= K.M1_OFT) for c in Z)
    je_beta = {b: mittel(1.0 if c["klasse"]["m1"] == "oft" else 0.0 for c in Z if c["beta"] == b) for b in (100, 125, 200)}
    assert [E.fshare(je_beta[b]) for b in (100, 125, 200)] == ["100 %", "21 %", "0 %"] and H["ampel"]["m1"]["trennend"] == ["β"]
    enthalten("Trennend (auf einer Stufe „oft“ in mindestens 60 % der Zellen, auf einer anderen in höchstens 20 %) ist nur β: „oft“ in 100 % der Zellen bei β = 1,00, in 21 % bei β = 1,25 und in 0 % bei β = 2,00")


def test_claim_reicht_beta_und_m1b():
    m1b = H["m1b"]
    assert m1b["touren"] == 1435 and m1b["hoch"][0] == 717 and m1b["niedrig"][0] == 718 and not m1b["erfuellt"]
    diff = (m1b["hoch"][1] - m1b["niedrig"][1]) * 100
    enthalten(f"von {m1b['touren']:,}".replace(",", " ") + " Touren der Hauptdimension", f"in der Hälfte mit hoher Streuung {E.fshare(m1b['hoch'][1], 1)} überladen ({m1b['hoch'][0]} Touren)",
              f"in der mit niedriger {E.fshare(m1b['niedrig'][1], 1)} ({m1b['niedrig'][0]} Touren)", f"Der Unterschied von {E.fz(diff, 1)} Prozentpunkten liegt unter der gesetzten Schwelle von 30")
    assert diff < 30
    assert "Schwelle von 30 Prozentpunkten" in APP                                      # dieselbe Schwelle im App-Text
    enthalten("Auslastung ab 0,95 und mindestens zwei Kunden")


def test_claim_uebergang_beta_stern():
    bs = {rho: [R.beta_stern(rho, s) for s in (0, 5)] for rho in K.RHO_CHOICES}
    assert bs == {"gleichlaufend": [110, 110], "unabhaengig": [125, 130], "gegenlaeufig": [200, 150]}
    verletzungen = {k: v["monotonie_verletzungen"] for k, v in RES["uebergang"]["beta_stern"].items()}
    assert sum(verletzungen.values()) == 1 and verletzungen["unabhaengig|0"] == 1
    enthalten("bei Reserve 0 % trifft die Überlast ab β = 1,10 (gleichlaufend), 1,25 (unabhängig) und 2,00 (gegenläufig) höchstens noch 10 % der Instanzen und bei keiner größeren Stufe mehr",
              "bei Reserve 5 % ab 1,10, 1,30 und 1,50", "Eine Monotonieverletzung bei unabhängiger Ware und Reserve 0 %")
    assert [E.beta_text(b) for b in (110, 125, 200, 130, 150)] == ["1,10", "1,25", "2,00", "1,30", "1,50"]


# ------------------------------------------------------------------------------------------------ Frage 2: Preis

def test_claim_preis_verteilung():
    d2 = alle_d2()
    assert len(d2) == 576
    s = sorted(d2)
    median = (s[287] + s[288]) / 2
    D = H["delta2"]
    assert abs(mittel(d2) - D["mittel"]) < 0.01 and abs(median - D["median"]) < 1e-9 and abs(max(d2) - D["max"]) < 0.01
    assert abs(sum(1 for x in d2 if x < 1e-9) / 576 - D["anteil_null"]) < 1e-3 and abs(sum(1 for x in d2 if x >= 1.0) / 576 - D["anteil_ge1"]) < 1e-3 and abs(sum(1 for x in d2 if x >= 5.0) / 576 - D["anteil_ge5"]) < 1e-3
    enthalten(f"in {E.fshare(D['anteil_null'], 1)} der Instanzen null", f"im Mittel {E.fpct(D['mittel'], 2)}", f"im Median {E.fpct(D['median'], 2)}", f"im größten Fall {E.fpct(D['max'], 2)}",
              f"mindestens 1 % in {E.fshare(D['anteil_ge1'], 1)}", f"mindestens 5 % in {E.fshare(D['anteil_ge5'], 1)}")
    mb = {b: mittel(x for c in Z if c["beta"] == b for x in c["d2_je_instanz"]) for b in (100, 125, 200)}
    assert all(abs(mb[b] - D["mittel_bei_beta"][str(b)]) < 0.01 for b in mb)
    enthalten(f"Mittleres Δ2 bei β = 1,00: {E.fpct(mb[100], 2)}, bei 1,25: {E.fpct(mb[125], 2)}, bei 2,00: {E.fpct(mb[200], 2)}")
    k2 = H["ampel"]["m2"]["klassen"]
    zellen = {}
    for c in Z:
        zellen[c["klasse"]["m2"]] = zellen.get(c["klasse"]["m2"], 0) + 1
    assert zellen == k2 == {"relevant": 17, "nicht relevant": 41, "dazwischen": 14}
    enthalten("17 „spürbar“ (Mittel ab 2 % und bei mindestens der Hälfte der Instanzen ab 1 %)", "41 „kaum“ (Mittel unter 0,5 %)", "14 dazwischen")
    assert (K.M2_REL_MEAN, K.M2_REL_SHARE1, K.M2_NON_MEAN) == (2.0, 0.5, 0.5)
    for c in Z:
        sp = c["d2_mittel"] >= K.M2_REL_MEAN and c["d2_anteil_ge1"] >= K.M2_REL_SHARE1
        assert (c["klasse"]["m2"] == "relevant") == sp


def test_claim_mengenverteilungen():
    assert REF["n"] == 144 and VERT["weit"]["n"] == VERT["schief"]["n"] == VERT["fast"]["n"] == 144
    ueber = [E.fshare(REF["ueber100"]), E.fshare(VERT["weit"]["ueber100"]), E.fshare(VERT["schief"]["ueber100"]), E.fshare(VERT["fast"]["ueber100"])]
    assert ueber == ["92 %", "96 %", "96 %", "21 %"]
    assert REF["ueber200"] == 0 and all(VERT[d]["ueber200"] == 0 for d in VERT)
    enthalten("bei „Standard“ (5 bis 25) 92 %, bei „weit“ (1 bis 40) 96 %, bei „schief“ (80 % mit 3 bis 10, 20 % mit 25 bis 45) 96 % und bei „fast gleich“ (14 bis 16) 21 % der je 144 Instanzen",
              "(bei β = 2,00 überall 0 %)")
    m = [E.fpct(REF["mittel_d2_100"], 2), E.fpct(VERT["weit"]["mittel_d2_100"], 2), E.fpct(VERT["schief"]["mittel_d2_100"], 2), E.fpct(VERT["fast"]["mittel_d2_100"], 2)]
    assert m == ["3,93 %", "3,14 %", "4,68 %", "0,38 %"]
    nul = {d: E.fshare(VERT[d]["d2"]["anteil_null"], 1) for d in VERT}
    med = {d: E.fpct(VERT[d]["d2"]["median"], 2) for d in VERT}
    assert (nul["weit"], nul["schief"], nul["fast"]) == ("55,6 %", "44,4 %", "90,3 %") and (med["weit"], med["schief"], med["fast"]) == ("0,00 %", "0,45 %", "0,00 %")
    assert E.fpct(VERT["fast"]["d2"]["max"], 2) == "5,46 %" and E.fshare(H["delta2"]["anteil_null"], 1) == "60,4 %"
    enthalten("mittleres Δ2 bei β = 1,00: 3,93 %, 3,14 %, 4,68 % und 0,38 %",
              "Über alle β ist Δ2 bei „weit“ in 55,6 % der Instanzen null (Median 0,00 %), bei „schief“ nur in 44,4 % (Median 0,45 %), bei „fast gleich“ in 90,3 % (Median 0,00 %, größter Wert 5,46 %)",
              "gilt also im Standard (Hauptraster: 60,4 % null) und bei „weit“, bei „schief“ nicht, und bei „fast gleich“ ist er auch bei β = 1,00 klein")
    # „meist null“ nur dort, wo mehr als die Hälfte der Instanzen null ist
    assert VERT["weit"]["d2"]["anteil_null"] > 0.5 > VERT["schief"]["d2"]["anteil_null"]
    # „Standard“ (Hauptraster-Referenz) stimmt mit den Zellen bei Reserve 0 und Depot Mitte überein: nur die Verteilung „fast gleich“ hat bei β = 1,00 deutlich weniger Überlast
    assert VERT["fast"]["ueber100"] < 0.5 < min(REF["ueber100"], VERT["weit"]["ueber100"], VERT["schief"]["ueber100"])
    assert K.DIST_HELP["weit"] == "Mengen gleichverteilt von 1 bis 40." and "80 % der Kunden mit 3 bis 10, 20 % mit 25 bis 45" in K.DIST_HELP["schief"] and "14 bis 16" in K.DIST_HELP["fast"]


def test_claim_streuung_terzile():
    tz = RES["mengenverteilungen"]["streuung_der_dichte"]["terzile"]
    assert RES["mengenverteilungen"]["streuung_der_dichte"]["n"] == 144 and [t["n"] for t in tz] == [48, 48, 48]
    assert [E.fshare(t["ueber"]) for t in tz] == ["21 %", "92 %", "100 %"] and [E.fpct(t["d2_mittel"], 2) for t in tz] == ["0,38 %", "3,04 %", "4,78 %"]
    enthalten("ordnet man die 144 Instanzen der Mengenverteilungen „weit“, „schief“ und „fast gleich“ (20 Kunden mit 3 und 40 Kunden mit 5 Ladungen, Depot Mitte, Reserve 0 %) bei β = 1,00 in drei Gruppen nach der Streuung der Dichte",
              "überladen im unteren Drittel 21 %, im mittleren 92 % und im oberen 100 % der Instanzen die zweite Grenze, mittleres Δ2 0,38 %, 3,04 % und 4,78 %", "**nicht vorab festgelegt**")
    enthalten("die Aufstellung beschreibt, sie belegt keine Ursache")
    assert "nicht vorab festgelegt" in APP and "kein Beleg für eine Ursache" in APP     # derselbe Vorbehalt in der App


# ------------------------------------------------------------------------------------------------ Frage 3: Reparatur und Faustregel

def test_claim_reparatur():
    rp = H["reparatur"]
    roh = mittel(c["rep_roh_luecke"] for c in Z) if "rep_roh_luecke" in Z[0] else None
    if roh is not None:
        assert abs(roh - rp["roh_mittel"]) < 0.01
    assert rp["haupt_schon_zulaessig"] == 365 and rp["billiger_als_s2_lokal"] == 18
    enthalten(f"roh im Mittel {E.fpct(rp['roh_mittel'], 2)} teurer", f"mit lokaler Suche {E.fpct(rp['lokal_mittel'], 2)} (Median {E.fpct(rp['lokal_median'], 2)})", "in 365 der 576 Instanzen ist die Haupt-Lösung schon zulässig",
              "In 18 Instanzen ist die Reparatur billiger als S2")
    k4 = H["ampel"]["m4"]["klassen"]
    assert k4 == {"reicht": 39, "reicht nicht": 17, "dazwischen": 16} and sum(k4.values()) == 72
    enthalten("39 „reicht“ (höchstens 1 % und höchstens 0,1 Fahrzeuge mehr)", "17 „reicht nicht“ (ab 3 % oder ab 0,3 Fahrzeugen mehr)", "16 dazwischen")
    assert (K.M4_OK_REP, K.M4_BAD_REP, K.M4_OK_DV, K.M4_BAD_DV) == (1.0, 3.0, 0.1, 0.3)
    for c in Z:
        assert c["klasse"]["m4"] == E.klasse_m4(c["rep_luecke"], c["rep_dV"])


def test_claim_faustregel():
    fr = H["faustregel"]
    enthalten(f"im Mittel {E.fpct(fr['mehrkosten_mittel'], 2)} über S2 (Median {E.fpct(fr['mehrkosten_median'], 2)}, größter Wert {E.fpct(fr['mehrkosten_max'], 2)})",
              f"braucht in {fr['mehr_fahrzeuge']} der 576 Instanzen mehr Fahrzeuge", f"nur in {fr['summe_zulaessig']} der 576 Instanzen zulässig", f"In {fr['billiger_als_s2']} Instanzen ist die Faustregel billiger als S2")
    assert (fr["mehr_fahrzeuge"], fr["summe_zulaessig"], fr["billiger_als_s2"]) == (303, 28, 4) and fr["summe_unzulaessig_n"] + fr["summe_zulaessig"] == 576
    k5 = H["ampel"]["m5"]["klassen"]
    assert k5 == {"reicht": 12, "reicht nicht": 43, "dazwischen": 17} and sum(k5.values()) == 72
    enthalten("12 „reicht“ (höchstens 1 %)", "43 „reicht nicht“ (ab 3 %)", "17 dazwischen")
    for c in Z:
        assert c["klasse"]["m5"] == E.klasse_m5(c["fracht_luecke"])
    enthalten("Der Praxisbegriff „frachtpflichtiges Gewicht“", "kommt aus der Luftfracht", "Gleichheit wird nicht behauptet", "Literatur zu Routing mit mehreren Kapazitäten wurde nicht gelesen")
    assert "Luftfracht" in TEXTS and "behauptet keine Gleichheit" in TEXTS                # dieselbe Einordnung in der App


def test_claim_kennzahlen():
    m3b = H["m3b"]
    w_b, i_b = E.kennzahl_anteile(m3b, "bindende Auslastung")
    w_m, i_m = E.kennzahl_anteile(m3b, "Masse-Füllgrad")
    w_v, i_v = E.kennzahl_anteile(m3b, "Volumen-Füllgrad")
    n_b, n_m, n_v = (m3b[k]["n"] for k in ("bindende Auslastung", "Masse-Füllgrad", "Volumen-Füllgrad"))
    assert (n_b, n_m, n_v) == (188, 126, 130)
    enthalten(f"bei der mittleren bindenden Auslastung in {E.fshare(w_b)} von {n_b} Instanzen (die gewählte Lösung kostet in {E.fshare(i_b)} der Instanzen mindestens 1 % mehr)",
              f"beim Masse-Füllgrad in {E.fshare(w_m)} von {n_m} ({E.fshare(i_m)})", f"beim Volumen-Füllgrad in {E.fshare(w_v)} von {n_v} ({E.fshare(i_v)})")
    assert [E.fshare(x) for x in (w_b, i_b, w_m, i_m, w_v, i_v)] == ["41 %", "33 %", "31 %", "26 %", "22 %", "15 %"]


def test_claim_bindung_der_touren():
    t = H["touren"]
    assert t["s2"] == 2551 and sum(v["touren"] for v in t["je_rho"].values()) == 2551
    a, b, c = (E.fshare(t[k] / t["s2"]) for k in ("masse_bindend", "volumen_bindend", "verdeckter_leerraum"))
    assert (a, b, c) == ("45 %", "9 %", "25 %")
    enthalten("In S2 (2 551 Touren des Hauptrasters) bindet bei Schwelle 0,95 die Masse in 45 % der Touren, das Volumen in 9 %", "(eine Dimension ab 90 %, die andere höchstens 60 %) kommt in 25 % der Touren vor",
              "Folge von β ≥ 1, keine Aussage über echte Waren")
    assert "Folge des Rasters" in APP and "keine Aussage über echte Waren" in APP


# ------------------------------------------------------------------------------------------------ Depot, Fixkosten

def test_claim_depot():
    dr = RES["depot_rand"]
    assert dr["wechsel_m2"] == 15 and dr["zellen_n"] == 72 and dr["ampel_g"] == "GELB"
    assert sum(1 for w in dr["wechsel_liste"]) == 15
    enthalten(f"Mittleres Δ2 am Rand {E.fpct(dr['d2_rand'], 2)} gegen {E.fpct(dr['d2_mitte'], 2)} in der Mitte", "15 von 72 Zellen wechseln die Klasse des Preises (Kontrolle „Depot Rand“: gelb)")
    assert "wechseln 15 von 72 Zellen die Klasse" in APP                                # App-Text: dieselbe Zahl wie die Datei
    assert abs(mittel(x for c in R.load()["depot_rand"]["zellen"] for x in c["d2_je_instanz"]) - dr["d2_rand"]) < 0.01


def test_claim_fixkosten():
    fx = RES["fixkosten"]["je_fixkosten"]
    assert [E.fpct(fx[f]["m100"], 2) for f in ("50", "250", "1000")] == ["2,46 %", "3,34 %", "9,53 %"]
    assert [fx[f]["klassen"].get("relevant", 0) for f in ("50", "250", "1000")] == [4, 4, 7] and all(fx[f]["zellen"] == 12 and fx[f]["n"] == 96 for f in fx)
    enthalten("Hauptraster mit 12 Zellen je Stufe und 96 Instanzen", "bei 5, 25 und 100 Längeneinheiten je Fahrzeug: 2,46 %, 3,34 % und 9,53 %", "„spürbar“ in 4, 4 und 7 von 12 Zellen")
    assert "Hauptraster mit 12 Zellen je Stufe, 96 Instanzen; 5, 25 und 100 Längeneinheiten" in APP
    # die Stufe 250 ist die des Hauptrasters (Mittel Δ2 bei β = 1,00 aus den Zellen)
    assert abs(mittel(x for c in Z for x in c["d2_je_instanz"] if c["beta"] == 100) - RES["hauptraster"]["delta2"]["mittel_bei_beta"]["100"]) < 0.01
    assert fx["250"]["m100"] != RES["hauptraster"]["delta2"]["mittel_bei_beta"]["100"]  # die Gruppe der Fixkosten-Messreihe ist nicht das ganze Hauptraster (nur Reserve 0 %, Depot Mitte, β ∈ {1,00; 1,25})


# ------------------------------------------------------------------------------------------------ Suche, Plattform, Zeit, Presets

def test_claim_suche_orakel():
    m6, c2 = RES["orakel_m6"], RES["orakel_c2"]
    assert (m6["n"], c2["n"]) == (60, 48) and m6["unter_orakel"] == 0 and c2["unter_orakel"] == 0 and m6["pruefer_fehler"] == c2["pruefer_fehler"] == 0
    enthalten(f"mittlere Lücke von S2 {E.fpct(m6['luecke_s2_mittel'], 3)} (60 Instanzen der ersten Messreihe, größte {E.fpct(m6['luecke_s2_max'], 2)})",
              f"und {E.fpct(c2['luecke_s2_mittel'], 3)} (48 Instanzen der zweiten, größte {E.fpct(c2['luecke_s2_max'], 2)}), in keiner dieser Instanzen unter dem Optimum")
    assert "bis 12 Kunden" in README and K.N_CHOICES == (20, 40)


def test_claim_suche_n40():
    k2, n40 = RES["suche_k2"], RES["suche_n40"]
    assert (k2["n"], n40["n_k5"], n40["lauf_c_n"], n40["lauf_c_besser"], n40["ueber_0_5"]) == (54, 54, 12, 1, 7)
    enthalten(f"im Mittel um {E.fpct(k2['verbesserung_s2'], 2)} (k = 3, 54 Instanzen, größte {E.fpct(k2['verbesserung_s2_max'], 2)})",
              f"bzw. {E.fpct(n40['verbesserung_s2'], 2)} (k = 5, 54 Instanzen, größte {E.fpct(n40['verbesserung_s2_max'], 2)}; 7 Instanzen um mehr als 0,5 %)",
              f"lag in 12 Instanzen im Mittel {E.fpct(n40['lauf_c_abweichung_mittel'], 2)} neben dem langen Lauf und unterbot ihn in einer Instanz (um {E.fpct(n40['lauf_c_beste_ersparnis'], 2)})",
              "Die Kosten bei 40 Kunden sind Obergrenzen der Kosten des Optimums")


def test_claim_plattform():
    pl = RES["plattform"]
    assert (pl["identisch"], pl["n"], pl["windows_python"], pl["linux_python"], pl["strom_identisch"]) == (24, 24, "3.14.6", "3.12.14", True)
    enthalten("Windows (Python 3.14.6) und Linux (Python 3.12.14) liefern bei 24 von 24 Instanzen identische Lösungen")


def test_claim_rechenzeit():
    rz = RES["rechenzeit"]["iters"]["1000"]
    enthalten(f"Prozesszeit im Mittel {E.fz(rz['cpu40_mittel'], 2)} s", "Python 3.14.6, Last 15 %, 6 Läufe je Zeile", "auf Streamlit Cloud **nicht gemessen**")
    enthalten("Kern bei 20 Kunden im Mittel 1,9 s, bei 40 Kunden 4,5 s (4,1 bis 5,3 s); Faustregeln bei 20 Kunden 1,8 s, bei 40 Kunden 4,7 s")
    for teil in ("| 20 | Kern", "1,9 s | 1,8 s / 2,0 s", "| 40 | Kern", "4,5 s | 4,1 s / 5,3 s", "1,8 s | 1,7 s / 2,0 s", "4,7 s | 4,2 s / 5,6 s", "Python 3.14.6", "15 %", "| 6 |"):
        enthalten(teil, quelle=LIVE, name="MESSUNG_LIVE.md")
    assert K.LIVE_ZEIT == {20: "lokal gemessen etwa 2 Sekunden", 40: "lokal gemessen etwa 4 bis 5 Sekunden"} and K.FAUST_ZEIT[40] == "lokal gemessen etwa 4 bis 6 Sekunden"


def test_claim_presets():
    seeds = [p["seed"] for p in K.PRESETS.values()]
    assert seeds == [850002, 850000, 850001, 850003, 850004] and len(set(seeds)) == 5 and tuple(seeds) == M.PRESET_SEEDS
    assert [p["seed"] for p in RES["presets"]["presets"]] == seeds and RES["presets"]["bereich"] == [850000, 850199]
    enthalten("Zufalls-Seeds 850002, 850000, 850001, 850003 und 850004", "jeder Zufalls-Seed kommt höchstens in einem Preset vor")


# ------------------------------------------------------------------------------------------------ Struktur der README

def _test_namen_in(pfad):
    return {n.name for n in ast.walk(ast.parse(pfad.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef)}


def test_readme_testverweise_zeigen_auf_existierende_tests():
    defined = {n for n in _test_namen_in(Path(__file__)) if n.startswith("test_claim_")}
    referenced = set(re.findall(r"`(test_claim_\w+)`", README))
    assert referenced, "README nennt keine Tests"
    assert referenced <= defined, f"README verweist auf fehlende Tests: {sorted(referenced - defined)}"
    # jeder Claims-Test steht in der README (keine toten Tests); test_claim_raster belegt die Zähleinheiten im Absatz über der Tabelle
    assert defined - referenced <= {"test_claim_raster"}, f"Tests ohne README-Zeile: {sorted(defined - referenced)}"


def test_readme_hat_keine_platzhalter_und_die_livelink_adresse():
    assert "TODO" not in README
    assert "https://sebastianhanisch-bindende-grenze-demo.streamlit.app/" in README    # vor dem Deploy als Kommentar, danach als sichtbarer Link


def test_readme_nennt_die_grenzen():
    enthalten("Folge dieser Rasterwahl", "Δ2 ≥ 0 ist Bauart, kein Befund", "kein Vergleich bei gleichem Rechenaufwand", "nicht vorab festgelegt", "Zeiten sind lokal gemessen", "Streamlit Cloud sind sie nicht gemessen")


# ------------------------------------------------------------------------------------------------ Texte der App und der README: Planungswörter, fest eingetippte Zahlen

SICHTBAR = ("app.py", "bdg_texts.py", "bdg_constants.py", "bdg_evaluation.py", "bdg_stories.py", "bdg_pdf_export.py", "README.md")


def test_keine_planungswoerter_in_sichtbaren_texten():
    """DEMO-PLAYBOOK §11a Punkt 16: Begriffe aus der eigenen Planung (Vormessung, Restmessung, AP 0, M1b, Phase 0) stehen nicht in Texten, die Leser sehen."""
    for fn in SICHTBAR:
        text = (ROOT / fn).read_text(encoding="utf-8")
        for wort in ("Vormessung", "Restmessung", "AP 0", "M1b", "Phase 0", "Messreihe vor dem Bau"):
            assert wort not in text, f"{fn} enthält „{wort}“"


def test_fest_eingetippte_zahlen_der_app_stimmen_mit_den_daten():
    assert "alle 576 Instanzen" in APP and H["n_instanzen"] == 576
    assert "Gruppen bei β ∈ {1,00; 1,25; 2,00}" in (ROOT / "bdg_evaluation.py").read_text(encoding="utf-8") or "gibt es nur Gruppen bei β ∈ {{1,00; 1,25; 2,00}}" in (ROOT / "bdg_evaluation.py").read_text(encoding="utf-8")
    # „bindend“ ab Auslastung 0,95 und „verdeckter Leerraum“ (eine Dimension mindestens 90 %, die andere höchstens 60 %): Grenzfälle der Funktionen, auf die sich App und README beziehen
    assert E.bindend_dim({"um": 0.95, "uv": 0.5}) == "Masse" and E.bindend_dim({"um": 0.9499, "uv": 0.5}) == "–"
    assert M.bind_flags({"S2": {"routes": [{"um": 0.95, "uv": 0.5}]}}) == (True, False) and M.bind_flags({"S2": {"routes": [{"um": 0.9499, "uv": 0.5}]}}) == (False, False)
    assert E.verdeckter_leerraum({"um": 0.90, "uv": 0.60}) and not E.verdeckter_leerraum({"um": 0.8999, "uv": 0.60}) and not E.verdeckter_leerraum({"um": 0.90, "uv": 0.6001})
    assert "Schwelle 0,95" in README and "ab 90 %, die andere höchstens 60 %" in README and "mindestens 90 %, die andere höchstens 6" in APP
    # Schwellen der Klassen („nie/oft“, „spürbar/kaum“, „reicht“): README und Konstanten
    assert (K.M1_NIE, K.M1_OFT) == (0.10, 0.50) and "höchstens 10 % der Instanzen überladen die zweite Grenze" in README and "mindestens die Hälfte" in README


def test_app_nennt_die_grenzen_der_preise_und_der_zeiten():
    for teil in ("Δ2 ≥ 0 ist Bauart, kein Befund", "Obergrenzen der Kosten des Optimums", "lokal gemessen"):
        assert teil in APP or teil in TEXTS or teil in K.LIVE_NOTE or teil in README
    assert "Folge des Rasters" in APP and "nicht vorab festgelegt" in APP and "kein Beleg für eine Ursache" in APP
    assert "Streamlit Cloud" in K.LIVE_NOTE and "nicht" in K.LIVE_NOTE
