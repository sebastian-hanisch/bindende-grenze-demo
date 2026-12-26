"""Gewicht oder Volumen: welche Grenze bindet? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Fahrzeug ist durch Masse und Volumen begrenzt. Plant man nur mit der einen Zahl, kann die andere Grenze verletzt sein, oder es kostet nichts: die Demo zeigt an einer Instanz und an
vorgerechneten Messreihen (data/bdg_results.json), wovon das abhängt (β, Zusammenhang von Masse und Volumen, Streuung der Dichte) und was Reparatur und Faustregeln kosten.

Lauffähig mit: streamlit run app.py
"""

import pandas as pd
import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import bdg_constants as K
import bdg_evaluation as E
import bdg_layout as LAY
import bdg_live as L
import bdg_pdf_export as PDF
import bdg_presets as PR
import bdg_results as R
import bdg_stories as ST
import bdg_texts as T
import bdg_visualization as V

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gewicht oder Volumen – Sebastian Hanisch", layout="wide")

RES = R.load()
H = RES["hauptraster"]
D2 = H["delta2"]
TOUREN = H["touren"]
PUNKTE = RES["uebergang"]["punkte"]
GRP_N = [p["n"] for p in PUNKTE]
VERT = RES["mengenverteilungen"]
FK = H["fahrzeuge_ueber_k"]
RS = H["ampel"]["m1"]["anteile_je_stufe"]["Reserve s"]


def klassen(a, key):
    return a["klassen"].get(key, 0)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in bdg_layout.py).
st.html(LAY.kopf_css(LAY.dunkles_design()))
with st.container(key="kopf"):
    st.title("⚖️ Gewicht oder Volumen: welche Grenze bindet?")
st.markdown(
    f"""
Ein Fahrzeug ist durch **Masse** und **Volumen** begrenzt. Plant man nur mit einer der beiden Zahlen, kann die andere Grenze verletzt sein, oder es kostet nichts.
Die Demo zeigt, womit der Preis in den Messreihen zusammenhängt: mit dem Verhältnis der beiden Lockerheiten (**β**), dem **Zusammenhang** von Masse und Volumen der Ware und, als Beschreibung ohne belegte Ursache, mit der **Streuung der Dichte**.
In den vorgerechneten Messreihen ist der Preis, die zweite Kapazität zu ignorieren, schief verteilt: über die drei Stufen β = 1,00; 1,25 und 2,00 zusammen (gleiches Gewicht) in {E.fshare(D2['anteil_null'])} der {D2['n']} Instanzen
des Hauptrasters null, im Mittel {E.fpct(D2['mittel'])}, im Median {E.fpct(D2['median'])}, im größten Fall {E.fpct(D2['max'])} (Depot Mitte, 5 bis 25 Mengeneinheiten je Kunde, erzeugte Daten). Der Anteil bei null hängt an der Wahl der Stufen:
bei β = 1,00 liegt er bei {E.fshare(D2['anteil_null_bei_beta']['100'], 1)}, bei β = 2,00 bei {E.fshare(D2['anteil_null_bei_beta']['200'], 1)}. In allen gemessenen Instanzen ist die Hauptdimension die Masse (β ≥ 1): gemessen ist der Preis,
das Volumen zu ignorieren, nicht der Preis, die Masse zu ignorieren.

Weiter unten: die **Kernfragen** („Reicht eine Kapazität?“, „Was kostet die zweite?“, „Reparatur oder Suche?“, „Welche Kennzahl führt in die Irre?“) und die Expander
**🔧 Wie wir das erreichen**, **Wie funktioniert diese Demo?** und **📐 Mathematische Formulierung**. Nachbarn: [Vektor-Packen](https://sebastianhanisch-vektor-packen-demo.streamlit.app/)
(dieselben zwei Maße ohne Entfernungen), [Packen und Routen](https://sebastianhanisch-packrouten-demo.streamlit.app/) (Fläche mit Geometrie),
[Fahrzeuge oder Kilometer](https://sebastianhanisch-fahrzeuggroesse-demo.streamlit.app/) (eine skalare Kapazität).
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gewicht-oder-volumen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Lieferwagen hat zwei Grenzen: Er darf nur ein bestimmtes Gewicht tragen, und im Laderaum ist nur begrenzt Platz. Wer Fahrten allein nach dem Gewicht plant, kann erst beim Beladen merken, dass sperrige Ware nicht mehr hineinpasst. Diese Demo plant an erzeugten Aufträgen Fahrten einmal mit beiden Grenzen und einmal nur mit dem Gewicht. Sie zeigt, wann die zweite Grenze verletzt wird, was es kostet, sie mitzuplanen, und wie gut Nachbessern oder eine einfache Faustregel abschneiden. Die Ergebnisse hängen vor allem davon ab, wie knapp der Platz im Vergleich zum Gewicht ist und ob schwere Sachen auch groß sind. Die Aufträge sind erzeugt, keine echten Lieferungen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/gewicht-oder-volumen-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

PR.load_permalink_settings()
PR.init_session_state_defaults()

with st.sidebar:
    PR.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Instanz**")
    n = st.radio("Kunden n", K.N_CHOICES, key="n_radio", horizontal=True,
                 help="Instanzgröße. Beide Größen rechnet die App live (Suche mit beiden Kapazitäten, Haupt-Lösung, Reparatur); die Faustregeln auf Knopfdruck. "
                      "Zeiten stehen unter der Hauptansicht, lokal gemessen, auf Streamlit Cloud nicht.")
    k = st.radio("Ladungen k", K.K_CHOICES, key="k_radio", horizontal=True,
                 help=f"Die Summe der Massen füllt k Fahrzeuge (ohne Reserve) rechnerisch, ohne Verluste durch das Zuordnen der Kunden. In den Messreihen braucht die Suche mit beiden Kapazitäten bei Reserve 0 % "
                      f"in {E.fshare(1 - FK['3']['hoechstens_k'] / FK['3']['n'])} (k = 3) bzw. {E.fshare(1 - FK['5']['hoechstens_k'] / FK['5']['n'])} (k = 5) der Instanzen mehr als k Fahrzeuge.")
    st.markdown("**Ware**")
    beta = st.select_slider("β: das Volumen ist β-mal so locker wie die Masse", options=list(K.BETA_STEPS), key="beta_select", format_func=E.beta_text,
                            help="Q_v wird aus β gebildet: bei β = 1,00 sind Masse und Volumen gleich knapp, bei β = 2,00 ist das Volumen doppelt so locker. β ≥ 1: die Masse ist die engere oder gleich enge "
                                 "Kapazität. Gemessen sind zehn Stufen; Zellen mit 8 Instanzen gibt es nur bei 1,00, 1,25 und 2,00, sonst Gruppen mit n und k zusammengelegt.")
    rho = st.radio("Zusammenhang von Masse und Volumen", K.RHO_CHOICES, key="rho_radio", format_func=lambda x: K.RHO_LABEL[x],
                   help="; ".join(f"{K.RHO_LABEL[r]}: {K.RHO_HELP[r]}" for r in K.RHO_CHOICES))
    dist = st.radio("Mengenverteilung", K.DIST_CHOICES, key="dist_radio", format_func=lambda x: K.DIST_LABEL[x],
                    help="; ".join(f"{K.DIST_LABEL[d]}: {K.DIST_HELP[d]}" for d in K.DIST_CHOICES) + " Außer „Standard“ sind nur Gruppen bei β ∈ {1,00; 1,25; 2,00}, Reserve 0 % und Depot Mitte gemessen.")
    s = st.radio("Reserve", K.RESERVE_CHOICES, key="reserve_radio", horizontal=True, format_func=lambda x: f"{x} %",
                 help=f"Zuschlag auf die Kapazität beider Dimensionen. Die Reserve ändert den Anteil der Zellen mit häufiger Überlast kaum ({E.fshare(RS['0'], 1)} bei 0 %, {E.fshare(RS['5'], 1)} bei 5 %), "
                      "verschiebt aber die Stufe von β, ab der die Überlast selten wird (Kernfrage 1).")
    depot = st.radio("Depot", K.DEPOT_CHOICES, key="depot_radio", horizontal=True, format_func=lambda x: K.DEPOT_LABEL[x],
                     help="Lage des Depots im 100 × 100-Gebiet (Mitte oder Rand). Das Depot beeinflusst die Höhe des Preises: in der Messreihe wechseln 15 von 72 Zellen die Klasse.")
    st.markdown("**Zufalls-Seed**")
    seed = st.number_input("Zufalls-Seed der Instanz", 0, K.SEED_MAX, key="seed_input", step=1,
                           help="Bestimmt Orte und Mengen der Instanz. Die Zufalls-Seeds ab 800000 gehören zu Messreihen, die fünf Presets zu 850000 bis 850004; „Neue Instanz“ würfelt 0 bis 299.")
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=PR.new_seed)

PR.sync_query_params({"n_radio": int(n), "k_radio": int(k), "rho_radio": rho, "beta_select": int(beta), "reserve_radio": int(s), "depot_radio": depot, "dist_radio": dist, "seed_input": int(seed)})
S = L.Settings(int(n), int(k), rho, int(beta), int(s), depot, dist, int(seed))
EV = E.evidenz(RES, S.n, S.k, S.rho, S.beta, S.s, S.depot, S.dist)
active = PR.aktives_preset()
stored = L.stored_preset(S) is not None
faust_ready = st.session_state.get("faust_for") == S.key()

# --- Eine Instanz --------------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚖️ Eine Instanz")
st.info(f"**Eine Instanz belegt nichts:** sie streut. Die Meldungen der Kernfragen stützen sich auf vorgerechnete Zellen der Messreihen (8 Instanzen je Zelle im Hauptraster) oder Gruppen "
        f"mit n und k zusammengelegt ({min(GRP_N)} bis {max(GRP_N)} Instanzen im feinen β-Raster, 16 je Mengenverteilung).", icon="ℹ️")
if stored:
    rec, quelle = L.record(S, faust_ready)
else:
    with st.spinner(f"Rechne Suche mit beiden Kapazitäten, Haupt-Lösung und Reparatur ({K.LIVE_ZEIT[S.n]}" + (", dazu die Faustregeln" if faust_ready else "") + ") …"):
        rec, quelle = L.record(S, faust_ready)
inst = L.inst_of(S)
xy = inst.xy
main = rec["main"]
ha, s2 = rec["haupt"], rec["S2"]
over = E.neben_ueber(rec, "haupt")

c1, c2 = st.columns(2)
c1.metric("Fahrzeuge mit beiden Kapazitäten (S2)", s2["V"], delta=f"Kosten {s2['cost']}", delta_color="off")
c2.metric("Fahrzeuge nur mit der Hauptdimension", ha["V"], delta=f"{ha['V'] - s2['V']:+d} gegen S2 · Kosten {ha['cost']}", delta_color="off")
c3, c4 = st.columns(2)
c3.metric(f"Touren mit überladener Nebendimension ({E.neben_text(rec)})", f"{len(over)} von {ha['V']}", delta="in der Haupt-Lösung", delta_color="off")
c4.metric("Preis der zweiten Kapazität Δ2", E.fpct(E.d2_of(rec), 2), delta=f"Basis: Kosten der Haupt-Lösung ({ha['cost']})", delta_color="off")
st.caption(f"Hauptdimension: **{E.dim_text(main)}** (Mindestfahrzeuge: Masse {rec['kmin_m']}, Volumen {rec['kmin_v']}); Kapazität je Fahrzeug Q_m = {rec['Qm']}, Q_v = {rec['Qv']}; "
           f"Summe Masse {rec['sm']}, Summe Volumen {rec['sv']}; Rangkorrelation von Masse und Volumen {E.fz(rec['spearman'], 2)}, Streuung der Dichte {E.fz(rec['sd'], 2)}.")
kind, text = E.verdict_instanz(rec)
getattr(st, kind)(text)
if active is not None and stored:
    idx = K.PRESET_INDEX[active]
    st.info(ST.story(idx, R.preset(idx)), icon="🎯")

thr_pct = st.slider("Ab welcher Auslastung heißt eine Tour in einer Dimension „bindend“?", 80, 100, 95, step=5, format="%d %%", key="bind_slider",
                    help="Nur für die Tabellen unter den Karten. Die Zählungen der Messreihe (Kernfrage 4) benutzen 95 %; „verdeckter Leerraum“ heißt dort: eine Dimension mindestens 90 %, die andere höchstens 60 %.")
thr = thr_pct / 100.0

col_a, col_b = st.columns(2)
with col_a:
    st.plotly_chart(V.fig_routen(xy, s2, main, "Touren mit beiden Kapazitäten (S2)"), width="stretch", key="routen_s2")
    st.plotly_chart(V.fig_auslastung(s2, main, "Auslastung je Tour (S2)"), width="stretch", key="ausl_s2")
with col_b:
    st.plotly_chart(V.fig_routen(xy, ha, main, "Touren nur mit der Hauptdimension"), width="stretch", key="routen_haupt")
    st.plotly_chart(V.fig_auslastung(ha, main, "Auslastung je Tour (nur Hauptdimension geplant)"), width="stretch", key="ausl_haupt")


def tour_rows(entry):
    return [{"Tour": i + 1, "Kunden": t["nc"], "Masse": E.fshare(t["um"]), "Volumen": E.fshare(t["uv"]), "bindet": E.bindend_dim(t, thr),
             "verdeckter Leerraum": "ja" if E.verdeckter_leerraum(t) else "nein"} for i, t in enumerate(entry["routes"])]


t_a, t_b = st.columns(2)
with t_a:
    st.markdown("**Touren mit beiden Kapazitäten (S2)**")
    st.dataframe(pd.DataFrame(tour_rows(s2)), hide_index=True, width="stretch")
with t_b:
    st.markdown("**Touren nur mit der Hauptdimension**")
    st.dataframe(pd.DataFrame(tour_rows(ha)), hide_index=True, width="stretch")
st.caption("Rot gezeichnet sind Touren der Haupt-Lösung, die die Nebendimension überladen. Balken über der gestrichelten Marke 100 % sind in dieser Dimension überladen. "
           f"Quelle: {quelle}." + (f" Rechenzeit der Suche, der Haupt-Lösung und der Reparatur auf diesem Rechner: {E.fz(rec['sek'], 1)} s (Wanduhr); " + K.LIVE_NOTE if "sek" in rec else " " + K.LIVE_NOTE))
pdf_slot = st.container()      # der PDF-Knopf steht direkt unter der Hauptansicht

st.markdown("---")

# --- Kernfrage 1 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage 1: Reicht eine Kapazität?")
kind, text = E.verdict_reicht(EV)
getattr(st, kind)(text)
if EV["hinweis"]:
    st.caption(EV["hinweis"])
m1 = H["ampel"]["m1"]
dr1 = RES["depot_rand"]["m1_klassen"]
d1, d2c, d3 = st.columns(3)
d1.metric("Zellen „eine Kapazität reicht meist“ (nie überladen)", f"{klassen(m1, 'nie')} von {H['n_zellen']}", delta="Depot Mitte", delta_color="off")
d2c.metric("Zellen „oft überladen“", f"{klassen(m1, 'oft')} von {H['n_zellen']}", delta="Depot Mitte", delta_color="off")
d3.metric("Dazwischen", f"{klassen(m1, 'dazwischen')} von {H['n_zellen']}", delta="Depot Mitte", delta_color="off")
st.caption(f"„Nie“ heißt: höchstens 10 % der 8 Instanzen einer Zelle überladen die zweite Grenze (bei 8 Instanzen also keine), „oft“: mindestens die Hälfte. Depot Rand ({len(RES['depot_rand']['zellen'])} Zellen): "
           f"{dr1.get('nie', 0)} nie, {dr1.get('oft', 0)} oft, {dr1.get('dazwischen', 0)} dazwischen. Die Schwellen sind gesetzt, nicht hergeleitet.")
za, zb = st.columns(2)
with za:
    zellen = RES["depot_rand"]["zellen"] if S.depot == "rand" else H["zellen"]
    st.plotly_chart(V.fig_zellenkarte(zellen, S.rho, S.s, K.DEPOT_LABEL[S.depot]), width="stretch", key="zellenkarte")
with zb:
    st.plotly_chart(V.fig_uebergang(PUNKTE, S.s, S.beta, "ueber"), width="stretch", key="uebergang_ueber")
bs = {r: R.beta_stern(r, S.s) for r in K.RHO_CHOICES}


def _bs(b):
    return "nie im Raster" if b is None else E.beta_text(b)


def _darunter(rho):
    """Die gemessene Stufe unter β* mit ihrer Überlast: zwischen ihr und β* ist nichts gemessen."""
    v = E.vor_beta_stern(PUNKTE, rho, S.s, bs[rho])
    return "" if v is None else f" (bei β = {E.beta_text(v[0])} noch {E.fshare(v[1], 1)}; dazwischen ist nichts gemessen)"


st.markdown(
    f"**Wo der Übergang liegt (Reserve {S.s} %, Gruppen mit n und k zusammengelegt, Depot Mitte, {min(GRP_N)} bis {max(GRP_N)} Instanzen je Punkt):** die Überlast der Nebendimension trifft ab "
    f"β = {_bs(bs['gleichlaufend'])}{_darunter('gleichlaufend')} bei gleichlaufender, β = {_bs(bs['unabhaengig'])}{_darunter('unabhaengig')} bei unabhängiger und β = {_bs(bs['gegenlaeufig'])}{_darunter('gegenlaeufig')} "
    "bei gegenläufiger Ware höchstens noch 10 % der Instanzen und bei keiner größeren Stufe mehr. Bei gleichlaufender Ware (schwere Stücke sind groß) ist die zweite Grenze also früher unproblematisch, bei gegenläufiger später.")
tz = VERT["streuung_der_dichte"]["terzile"]
hv = VERT["streuung_der_dichte"]["haelften_je_verteilung"]
st.markdown(
    f"**Beschreibung, nicht vorab festgelegt:** Ordnet man die {VERT['streuung_der_dichte']['n']} Instanzen der drei Mengenverteilungen und drei Zusammenhänge bei β = 1,00 nach der Streuung der Dichte "
    f"(Standardabweichung von ln(Masse/Volumen) über die Kunden), überladen im unteren Drittel {E.fshare(tz[0]['ueber'])}, im mittleren {E.fshare(tz[1]['ueber'])} und im oberen {E.fshare(tz[2]['ueber'])} "
    f"der Instanzen die zweite Grenze. Die Drittel sind aber im Kern die Gruppen selbst: das untere besteht ausschließlich aus der Verteilung „fast gleich“ ({tz[0]['verteilung']['fast']} von {tz[0]['n']}), "
    f"das mittlere und das obere aus „weit“ und „schief“; zwischen dem mittleren und dem oberen trennt der Zusammenhang (gleichlaufend {tz[1]['zusammenhang']['gleichlaufend']} von {tz[1]['n']} im mittleren, "
    f"gegenläufig {tz[2]['zusammenhang']['gegenlaeufig']} von {tz[2]['n']} im oberen). Innerhalb einer Verteilung ist der Unterschied zwischen niedriger und hoher Streuung klein: bei „weit“ überladen "
    f"{E.fshare(hv['weit']['ueber_niedrig'], 1)} gegen {E.fshare(hv['weit']['ueber_hoch'], 1)}, bei „schief“ {E.fshare(hv['schief']['ueber_niedrig'], 1)} gegen {E.fshare(hv['schief']['ueber_hoch'], 1)}, "
    f"bei „fast gleich“ {E.fshare(hv['fast']['ueber_niedrig'], 1)} gegen {E.fshare(hv['fast']['ueber_hoch'], 1)} (je {hv['weit']['n_je_haelfte']} Instanzen je Hälfte). Die Aufstellung unterscheidet die Gruppen; "
    "sie trennt die Streuung nicht von Verteilung und Zusammenhang und ist kein Beleg für eine Ursache.")
m1b = H["m1b"]
st.markdown(
    f"**Kontrolle auf Tour-Ebene:** Teilt man die {m1b['touren']} Touren der Hauptdimension mit Auslastung von mindestens 0,95 und mindestens zwei Kunden nach der Streuung der Dichte in zwei Hälften, "
    f"sind in der Hälfte mit hoher Streuung {E.fshare(m1b['hoch'][1], 1)} überladen ({m1b['hoch'][0]} Touren), in der mit niedriger {E.fshare(m1b['niedrig'][1], 1)} ({m1b['niedrig'][0]} Touren). "
    f"Der Unterschied liegt unter der gesetzten Schwelle von 30 Prozentpunkten (die Kontrolle ist {'erfüllt' if m1b['erfuellt'] else 'nicht erfüllt'}): "
    "auf der Ebene einzelner Touren stützt das die Rolle der Dichte-Streuung nur schwach.")
st.caption(f"Bindung in der Suche mit beiden Kapazitäten (alle {TOUREN['s2']} Touren des Hauptrasters, Schwelle 0,95): Masse bindet in {E.fshare(TOUREN['masse_bindend'] / TOUREN['s2'])} der Touren, "
           f"Volumen in {E.fshare(TOUREN['volumen_bindend'] / TOUREN['s2'])}. Das ist eine Folge des Rasters (β ≥ 1: die Masse ist die engere Kapazität) und keine Aussage über echte Waren.")

# --- Kernfrage 2 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage 2: Was kostet es, die zweite Kapazität zu ignorieren?")
kind, text = E.verdict_preis(EV)
getattr(st, kind)(text)
m2 = H["ampel"]["m2"]
e1, e2, e3, e4 = st.columns(4)
e1.metric("Mittel Δ2", E.fpct(D2["mittel"]), delta="alle 576 Instanzen, drei Stufen von β, Depot Mitte", delta_color="off")
e2.metric("Median Δ2", E.fpct(D2["median"]), delta=f"in {E.fshare(D2['anteil_null'])} der Instanzen null", delta_color="off")
e3.metric("Instanzen mit Δ2 ≥ 5 %", E.fshare(D2["anteil_ge5"]), delta=f"≥ 1 %: {E.fshare(D2['anteil_ge1'])}", delta_color="off")
e4.metric("Größter Wert", E.fpct(D2["max"]), delta="eine Instanz", delta_color="off")
pa, pb = st.columns(2)
with pa:
    st.plotly_chart(V.fig_d2_verteilung(D2["histogramm"], D2["mittel"], D2["median"]), width="stretch", key="d2_verteilung")
with pb:
    st.plotly_chart(V.fig_uebergang(PUNKTE, S.s, S.beta, "d2_mittel"), width="stretch", key="uebergang_d2")
mb = D2["mittel_bei_beta"]
st.caption(f"Zellen im Hauptraster: {klassen(m2, 'relevant')} „spürbar“, {klassen(m2, 'nicht relevant')} „kaum“, {klassen(m2, 'dazwischen')} dazwischen (Depot Mitte, je 8 Instanzen). Mittleres Δ2 bei β = 1,00: "
           f"{E.fpct(mb['100'])}, bei 1,25: {E.fpct(mb['125'])}, bei 2,00: {E.fpct(mb['200'])}; der Anteil der Instanzen mit Δ2 = 0 liegt dort bei {E.fshare(D2['anteil_null_bei_beta']['100'], 1)}, "
           f"{E.fshare(D2['anteil_null_bei_beta']['125'], 1)} und {E.fshare(D2['anteil_null_bei_beta']['200'], 1)}: die {E.fshare(D2['anteil_null'], 1)} über die drei Stufen zusammen sind eine Folge der Stufenwahl. "
           "Basis von Δ2 sind die Kosten der Haupt-Lösung; sie startet aus der besseren von Savings-Lösung und S2-Lösung und ist deshalb nie teurer: Δ2 ≥ 0 ist Bauart, kein Befund. "
           "Beide Lösungen sind Näherungen (Reiter „Messreihe“: Güte der Suche).")
tz_a, tz_b = st.columns(2)
with tz_a:
    st.plotly_chart(V.fig_terzile(tz), width="stretch", key="terzile")
with tz_b:
    rows = []
    ref = VERT["referenz_std"]
    rows.append({"Mengenverteilung": "Standard (5 bis 25)", "Instanzen (alle β)": ref["n"], "Instanzen bei β = 1,00": ref["n100"], "Überlast bei β = 1,00": E.fshare(ref["ueber100"]), "bei β = 2,00": E.fshare(ref["ueber200"]),
                 "Δ2 bei β = 1,00 (Mittel)": E.fpct(ref["mittel_d2_100"]), "Median Δ2 (alle β)": E.fpct(ref["median_d2"])})
    for d in ("weit", "schief", "fast"):
        v = VERT["verteilungen"][d]
        rows.append({"Mengenverteilung": K.DIST_LABEL[d] + {"weit": " (1 bis 40)", "schief": " (80 % 3 bis 10, 20 % 25 bis 45)", "fast": " (14 bis 16)"}[d], "Instanzen (alle β)": v["n"], "Instanzen bei β = 1,00": v["n100"],
                     "Überlast bei β = 1,00": E.fshare(v["ueber100"]), "bei β = 2,00": E.fshare(v["ueber200"]), "Δ2 bei β = 1,00 (Mittel)": E.fpct(v["mittel_d2_100"]),
                     "Median Δ2 (alle β)": E.fpct(v["median_d2"])})
    st.markdown("**Andere Mengenverteilungen** (nur 20 Kunden mit 3 und 40 Kunden mit 5 Ladungen, Depot Mitte, Reserve 0 %, β ∈ {1,00; 1,25; 2,00}):")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.caption("Bei „fast gleich“ liegen alle Kunden bei 14 bis 16 Mengeneinheiten: dort überladen bei β = 1,00 deutlich weniger Instanzen die zweite Grenze und der Preis ist klein. "
           f"Über alle β ist Δ2 bei „weit“ in {E.fshare(VERT['verteilungen']['weit']['d2']['anteil_null'], 1)} der Instanzen null (Median {E.fpct(VERT['verteilungen']['weit']['d2']['median'], 2)}), "
           f"bei „schief“ nur in {E.fshare(VERT['verteilungen']['schief']['d2']['anteil_null'], 1)} (Median {E.fpct(VERT['verteilungen']['schief']['d2']['median'], 2)}), "
           f"bei „fast gleich“ in {E.fshare(VERT['verteilungen']['fast']['d2']['anteil_null'], 1)} (größter Wert {E.fpct(VERT['verteilungen']['fast']['d2']['max'], 2)}). "
           f"„Meist null und manchmal groß“ gilt im Standard erst ab β = 1,25 (bei β = 1,00 ist Δ2 nur in {E.fshare(D2['anteil_null_bei_beta']['100'], 1)} der Instanzen null) und über alle β bei „weit“, "
           "bei „schief“ nicht und bei „fast gleich“ nur klein: nicht für jede Mengenverteilung und nicht für jedes β.")

# --- Kernfrage 3 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage 3: Reparatur oder Suche, und was taugt die Faustregel?")
kind, text = E.verdict_reparatur(EV)
getattr(st, kind)(text)
kind, text = E.verdict_faustregel(EV)
getattr(st, kind)(text)
if "fracht" not in rec:
    st.caption(f"Die Faustregeln („größte normierte Last“ und „halbe Summe“, je eine weitere Suche) rechnet die App auf Knopfdruck ({K.FAUST_ZEIT[S.n]}; {K.LIVE_NOTE}).")
    if st.button("🧰 Faustregeln dieser Instanz rechnen", key="faust_btn"):
        st.session_state["faust_for"] = S.key()
        st.rerun()
rows = E.verfahren_rows(rec)
steps = []
colors = {"haupt": K.COLOR_WARN, "rep": K.COLOR_BAD, "repp": K.COLOR_BAD, "fracht": K.COLOR_MASS, "summe": K.COLOR_MASS, "repsumme": K.COLOR_MASS, "S2": K.COLOR_OK}
for r in rows:
    steps.append((r["Verfahren"].replace(" (", "<br>("), r["Kosten"], r["Fahrzeuge"], colors[r["key"]]))
st.plotly_chart(V.fig_wege(steps), width="stretch", key="wege")
st.dataframe(pd.DataFrame([{"Verfahren": r["Verfahren"], "Kosten": r["Kosten"], "Fahrzeuge": r["Fahrzeuge"], "Lücke zu S2": "–" if r["Lücke zu S2"] is None else E.fpct(r["Lücke zu S2"], 2),
                            "zulässig in beiden Kapazitäten": r["zulässig in beiden Kapazitäten"]} for r in rows]), hide_index=True, width="stretch")
bad = E.pruefer_beanstandungen(rec)
if bad:
    st.warning("Der unabhängige Prüfer beanstandet: " + "; ".join(f"{n_}: {', '.join(e)}" for n_, e in bad.items()))
else:
    st.caption("Der unabhängige Prüfer hat an den gezeigten Lösungen nichts auszusetzen (jeder Kunde genau einmal; die Haupt-Lösung nur in ihrer Dimension geprüft, die Summen-Faustregel nur als Kundenpartition).")
rp, fr = H["reparatur"], H["faustregel"]
st.caption(f"Lücke = (Kosten des Verfahrens − Kosten von S2) / Kosten von S2. Messreihe (Hauptraster, {H['n_instanzen']} Instanzen, Depot Mitte): die Reparatur mit lokaler Suche liegt im Mittel "
           f"{E.fpct(rp['lokal_mittel'], 2)} über S2 (Median {E.fpct(rp['lokal_median'], 2)}, roh im Mittel {E.fpct(rp['roh_mittel'], 2)}); in {rp['haupt_schon_zulaessig']} Instanzen ist die Haupt-Lösung schon zulässig. "
           f"Die Faustregel „größte normierte Last“ liegt im Mittel {E.fpct(fr['mehrkosten_mittel'], 2)} über S2 (Median {E.fpct(fr['mehrkosten_median'], 2)}); sie braucht in {fr['mehr_fahrzeuge']} Instanzen mehr Fahrzeuge. "
           f"Die „halbe Summe“ ist nur in {fr['summe_zulaessig']} von {H['n_instanzen']} Instanzen zulässig. In {rp['billiger_als_s2_lokal']} (Reparatur) bzw. {fr['billiger_als_s2']} (Faustregel) Instanzen ist das Verfahren billiger als S2: "
           "dort war S2 nicht optimal (die Suche ist nicht exakt). Die Verfahren hatten nicht denselben Rechenaufwand (die Reparatur startet aus der Haupt-Lösung, S2 und die Faustregeln starten kalt), eine Rangfolge ist das nicht. Die Haupt-Lösung startet ihrerseits aus der besseren von Savings- und S2-Lösung; wie sehr die Reparatur davon profitiert, ist nicht gemessen. "
           "Der Praxisbegriff „frachtpflichtiges Gewicht“ (das größere von Gewicht und volumetrischem Gewicht, so in der Luftfracht) ist nicht dasselbe; die Faustregel hier normiert je Kunde und begrenzt die Summe.")

# --- Kernfrage 4 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage 4: Welche Auslastungskennzahl führt in die Irre?")
m3b = H["m3b"]
w_b, i_b = E.kennzahl_anteile(m3b, "bindende Auslastung")
w_m, i_m = E.kennzahl_anteile(m3b, "Masse-Füllgrad")
w_v, i_v = E.kennzahl_anteile(m3b, "Volumen-Füllgrad")
N_ALL = H["n_instanzen"]
st.info(f"Wer Lösungen nach einer Auslastungszahl wählt, wählt nicht immer die billigste. Bezugsgröße sind die Instanzen, in denen genau eine der drei Lösungen die billigste ist und genau eine den höchsten Wert der Kennzahl hat "
        f"({m3b['bindende Auslastung']['n']} bei der bindenden Auslastung, {m3b['Masse-Füllgrad']['n']} beim Masse-Füllgrad, {m3b['Volumen-Füllgrad']['n']} beim Volumen-Füllgrad von {N_ALL}): "
        f"nach der mittleren bindenden Auslastung ist die beste Lösung in {E.fshare(w_b)} dieser Instanzen nicht die kostenbeste ({E.fshare(m3b['bindende Auslastung']['wechsel'] / N_ALL)} aller {N_ALL}), "
        f"nach dem Masse-Füllgrad in {E.fshare(w_m)}, nach dem Volumen-Füllgrad in {E.fshare(w_v)} (Rangwechsel); sie kostet dabei in {E.fshare(i_b)}, {E.fshare(i_m)} bzw. {E.fshare(i_v)} dieser Instanzen "
        "mindestens 1 % mehr als die kostenbeste.", icon="📊")
st.plotly_chart(V.fig_kennzahlen(m3b), width="stretch", key="kennzahlen")
st.caption(f"Zähleinheit: Instanzen des Hauptrasters ohne Gleichstand ({m3b['bindende Auslastung']['n']} bei der bindenden Auslastung, {m3b['Masse-Füllgrad']['n']} beim Masse-Füllgrad, {m3b['Volumen-Füllgrad']['n']} beim Volumen-Füllgrad); "
           "verglichen werden drei Lösungen (S2, Reparatur mit lokaler Suche, Faustregel „größte normierte Last“). Die Füllgrade hängen an der Fahrzeugzahl: mehr Fahrzeuge senken den Füllgrad, ohne dass das schlechter sein muss. "
           f"Die Haupt-Lösung hat in {m3b['haupt_hoechster_masse_fuellgrad_ueberladen']} von {H['n_instanzen']} Instanzen den höchsten mittleren Masse-Füllgrad der vier Lösungen und überlädt dabei die Nebendimension. "
           f"„Verdeckter Leerraum“ (eine Dimension mindestens 90 %, die andere höchstens 60 %) kommt in {E.fshare(TOUREN['verdeckter_leerraum'] / TOUREN['s2'])} der Touren von S2 vor.")

st.markdown("---")

# --- Expander ------------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – Hauptdimension, Reparatur, Faustregeln, Suche mit beiden Kapazitäten"):
    tab_v, tab_z, tab_b, tab_d, tab_m = st.tabs(["📋 Verfahren", "🔎 Zellen", "🧰 Billige Wege", "📍 Depot und Fixkosten", "📈 Messreihe"])
    with tab_v:
        st.dataframe(pd.DataFrame(T.METHODS_ROWS, columns=["Verfahren", "Was es tut", "Wo gemessen"]), hide_index=True, width="stretch")
        st.caption("Reparatur und Faustregeln haben nicht denselben Rechenaufwand wie die Suche; die Tabelle ist keine Rangfolge.")
    with tab_z:
        st.markdown(f"**Anteil der Zellen „oft überladen“ je Stufe** (Hauptraster, {H['n_zellen']} Zellen, Depot Mitte; „trennend“ ist ein Faktor, wenn der Anteil auf einer Stufe mindestens 60 % und auf einer anderen höchstens 20 % beträgt):")
        rows = []
        for fac, vals in m1["anteile_je_stufe"].items():
            for lvl, share in vals.items():
                rows.append({"Faktor": fac, "Stufe": E.beta_text(int(lvl)) if fac == "β" else (K.RHO_LABEL.get(lvl, lvl)), "Anteil „oft“": E.fshare(share)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        ur = H["ueber_je_rho_beta"]
        st.caption(f"Über alle Stufen gemittelt trennt nur {', '.join(m1['trennend'])} im Sinne dieser Definition. Bei gegebenem β hängt die Überlast auch vom Zusammenhang ab: bei β = 1,25 überladen "
                   f"{E.fshare(ur['gleichlaufend|125']['ueber'], 1)}, {E.fshare(ur['unabhaengig|125']['ueber'], 1)} und {E.fshare(ur['gegenlaeufig|125']['ueber'], 1)} der je {ur['gleichlaufend|125']['n']} Instanzen "
                   "bei gleichlaufender, unabhängiger und gegenläufiger Ware. Die Kontrolle auf Tour-Ebene (Kernfrage 1) ist nicht erfüllt: die Rolle der Dichte-Streuung je Tour ist nur schwach belegt.")
        st.markdown("**Preis und Reparatur je Zelle des gewählten Zusammenhangs und der Reserve** (Depot " + K.DEPOT_LABEL[S.depot] + ", je 8 Instanzen):")
        zz = [c for c in zellen if c["rho"] == S.rho and c["s"] == S.s]
        st.dataframe(pd.DataFrame([{"n": c["n"], "k": c["k"], "β": E.beta_text(c["beta"]), "Überlast": E.fshare(c["ueber"]), "Δ2 Mittel": E.fpct(c["d2_mittel"]), "Δ2 Median": E.fpct(c["d2_median"]),
                                    "Reparatur gegen S2": E.fpct(c["rep_luecke"]), "Faustregel gegen S2": E.fpct(c["fracht_luecke"]), "Klasse Überlast": c["klasse"]["m1"], "Klasse Preis": c["klasse"]["m2"]}
                                   for c in zz]), hide_index=True, width="stretch")
    with tab_b:
        m4, m5 = H["ampel"]["m4"], H["ampel"]["m5"]
        st.markdown(f"**Reparatur gegen Suche über die {H['n_zellen']} Zellen** (Depot Mitte; „reicht“: Lücke höchstens 1 % und höchstens 0,1 Fahrzeuge mehr; „reicht nicht“: ab 3 % oder ab 0,3 Fahrzeugen mehr; gesetzt, nicht hergeleitet): "
                    f"{klassen(m4, 'reicht')} reicht, {klassen(m4, 'reicht nicht')} reicht nicht, {klassen(m4, 'dazwischen')} dazwischen. "
                    f"**Faustregel „größte normierte Last“** („reicht“: höchstens 1 %; „reicht nicht“: ab 3 %): {klassen(m5, 'reicht')} reicht, {klassen(m5, 'reicht nicht')} reicht nicht, {klassen(m5, 'dazwischen')} dazwischen.")
        st.dataframe(pd.DataFrame([{"Faktor": fac, "Stufe": (E.beta_text(int(lvl)) if fac == "β" else K.RHO_LABEL.get(lvl, lvl)), "Anteil Zellen „Reparatur reicht nicht“": E.fshare(share)}
                                   for fac, vals in m4["anteile_je_stufe"].items() for lvl, share in vals.items()]), hide_index=True, width="stretch")
        st.caption(f"Trennender Faktor: {', '.join(m4['trennend'])}. Mittlerer Mehrpreis der Reparatur ohne lokale Suche: {E.fpct(rp['roh_mittel'], 2)}, mit lokaler Suche {E.fpct(rp['lokal_mittel'], 2)} (Median {E.fpct(rp['lokal_median'], 2)}).")
    with tab_d:
        dr = RES["depot_rand"]
        st.markdown(f"**Depot Rand gegen Depot Mitte** (je {dr['m2_klassen']['relevant'] + dr['m2_klassen']['nicht relevant'] + dr['m2_klassen']['dazwischen']} Zellen): mittleres Δ2 {E.fpct(dr['d2_rand'], 2)} am Rand gegen {E.fpct(dr['d2_mitte'], 2)} in der Mitte; "
                    f"{dr['wechsel_m2']} Zellen wechseln die Klasse des Preises (Schwelle der Messreihe: höchstens 12 von 72). Der Preis hängt also am Depot, in einem Teil der Zellen.")
        st.dataframe(pd.DataFrame([{"n": w["zelle"][0], "k": w["zelle"][1], "Zusammenhang": K.RHO_LABEL[w["zelle"][2]], "β": E.beta_text(w["zelle"][3]), "Reserve": f"{w['zelle'][4]} %",
                                    "Klasse Mitte": w["mitte"], "Klasse Rand": w["rand"]} for w in dr["wechsel_liste"]]), hide_index=True, width="stretch")
        st.markdown("**Fixkosten je Fahrzeug** (nur Zellen mit 3 Ladungen, Reserve 0 % und β = 1,00 oder 1,25: 12 Zellen je Stufe, 96 Instanzen, dieselben Zufalls-Seeds; 5, 25 und 100 Längeneinheiten):")
        fx = RES["fixkosten"]["je_fixkosten"]
        st.dataframe(pd.DataFrame([{"Fixkosten": E.fz(int(f) / 10, 0) + " Längeneinheiten", "Mittel Δ2 bei β = 1,00": E.fpct(fx[f]["m100"], 2), "bei β = 1,25": E.fpct(fx[f]["m125"], 2),
                                    "Zellen „spürbar“": f"{fx[f]['klassen'].get('relevant', 0)} von {fx[f]['zellen']}", "Klassenwechsel gegen 25 Längeneinheiten": ("–" if f == "250" else f"{fx[f]['wechsel']} von {fx[f]['zellen']}")}
                                   for f in ("50", "250", "1000")]), hide_index=True, width="stretch")
        st.caption(f"Die Fixkosten sind kein Regler: das Hauptraster rechnet mit 25 Längeneinheiten je Fahrzeug. In den drei gemessenen Stufen ist der Preis bei höheren Fixkosten größer (Deutung, nicht gemessen: jedes zusätzliche "
                   f"Fahrzeug wird teurer). Der Wert für 25 Längeneinheiten bei β = 1,00 ({E.fpct(fx['250']['m100'], 2)}) ist das Mittel dieser Teilmenge, nicht das des Hauptrasters ({E.fpct(mb['100'], 2)}). "
                   "Für 5 Ladungen, Reserve 5 % und andere Mengenverteilungen sind die Fixkosten nicht gemessen. Von den 12 Zellen wechseln bei 5 und bei 100 Längeneinheiten einige die Klasse (Spalte rechts).")
    with tab_m:
        r_ = RES["raster"]
        st.markdown(f"**Raster:** n ∈ {{{', '.join(str(x) for x in r_['n'])}}}, k ∈ {{{', '.join(str(x) for x in r_['k'])}}}, drei Zusammenhänge, β ∈ {{{', '.join(E.beta_text(b) for b in r_['beta'])}}}, "
                    f"Reserve ∈ {{{', '.join(str(x) for x in r_['reserve'])}}} %, {r_['instanzen_je_zelle']} Instanzen je Zelle ({H['n_zellen']} Zellen, {H['n_instanzen']} Instanzen je Depot), Fixkosten {r_['fixkosten']}, "
                    f"{r_['iterationen']} Iterationen der Suche; feines β-Raster mit zehn Stufen als Gruppen; Zufalls-Seeds ab 800000.")
        m6, c2o, k2, n40 = RES["orakel_m6"], RES["orakel_c2"], RES["suche_k2"], RES["suche_n40"]
        luecken = sorted(m6["luecken_ueber_null"] + c2o["luecken_ueber_null"])
        n_or = m6["n"] + c2o["n"]
        st.markdown(f"**Kontrolle der Suche gegen das exakte Verfahren** (nur bis 12 Kunden; Depot Mitte; β = 1,00 und 2,00; Mengen 5 bis 25): erste Reihe {m6['n']} Instanzen mit {m6['k']} Ladungen und Reserve {m6['reserve']} %, "
                    f"zweite Reihe {c2o['n']} Instanzen mit {c2o['k']} Ladungen und Reserve {c2o['reserve']} %. Die Suche mit beiden Kapazitäten trifft das Optimum in {m6['bei_optimum'] + c2o['bei_optimum']} von {n_or} Instanzen; "
                    f"in den {len(luecken)} anderen (alle mit {', '.join(str(x) for x in sorted(set(m6['luecken_ueber_null_n_kunden'] + c2o['luecken_ueber_null_n_kunden'])))} Kunden) liegt sie {E.fpct(luecken[0], 2)} bis {E.fpct(luecken[-1], 2)} darüber "
                    f"({', '.join(E.fpct(x, 2) for x in luecken)}), nie darunter ({m6['unter_orakel']} und {c2o['unter_orakel']} Instanzen unter dem Optimum). Mittlere Lücke {E.fpct(m6['luecke_s2_mittel'], 3)} (erste Reihe) "
                    f"und {E.fpct(c2o['luecke_s2_mittel'], 3)} (zweite Reihe). Das gilt nur für diese Kombinationen; bei 20 und 40 Kunden gibt es kein exaktes Verfahren.")
        st.markdown(f"**Wie stark hängen die Kosten der Suche bei 40 Kunden am Budget und am Start?** Ein fünffach längerer Lauf mit Start aus der kürzeren Suche senkt die Kosten von S2 bei k = 3 im Mittel um "
                    f"{E.fpct(k2['verbesserung_s2'], 2)} (größte {E.fpct(k2['verbesserung_s2_max'], 2)}, {k2['n']} Instanzen, erste Messreihe) und bei k = 5 um {E.fpct(n40['verbesserung_s2'], 2)} "
                    f"(größte {E.fpct(n40['verbesserung_s2_max'], 2)}, {n40['ueber_0_5']} von {n40['n_k5']} Instanzen um mehr als 0,5 %; {n40['klassenwechsel']} von {n40['zellen']} Zellen wechseln die Klasse des Preises, zweite Messreihe). "
                    f"Ein kalt gestarteter Lauf mit gleichem Budget ({n40['lauf_c_n']} Instanzen, je {n40['lauf_c_k']['3']} mit k = 3 und k = 5) lag in {n40['lauf_c_gleich']} genau auf dem langen Lauf, in {n40['lauf_c_besser']} um "
                    f"{E.fpct(n40['lauf_c_beste_ersparnis'], 2)} darunter und in {n40['lauf_c_schlechter']} um {E.fpct(n40['lauf_c_schlechter_max'], 2)} darüber; der mittlere Abstand von {E.fpct(n40['lauf_c_abweichung_mittel'], 2)} "
                    "besteht aus diesen beiden Instanzen. Die Kosten bei 40 Kunden sind deshalb Obergrenzen der Kosten des Optimums, kein garantierter Wert.")
        pl, rz = RES["plattform"], RES["rechenzeit"]["iters"]["1000"]
        st.markdown(f"**Plattform:** Windows (Python {pl['windows_python']}) und Linux (Python {pl['linux_python']}) liefern bei {pl['identisch']} von {pl['n']} Instanzen identische Lösungen (n = 20 und 40, β = 1,00 und 1,25; Linux unter WSL2 auf demselben Rechner wie Windows, andere Hardware nicht geprüft). "
                    f"**Rechenzeit** (lokal, ein Prozess; auf Streamlit Cloud nicht gemessen): Prozesszeit der Live-Rechnung bei 40 Kunden im Mittel {E.fz(rz['cpu40_mittel'], 1)} s (höchstens {E.fz(rz['cpu40_max'], 1)} s), "
                    f"Wanduhr {E.fz(rz['wand40_mittel'], 1)} s im Mittel; bei 20 Kunden Prozesszeit im Mittel {E.fz(rz['cpu20_mittel'], 1)} s, Wanduhr {E.fz(rz['wand20_mittel'], 1)} s im Mittel. "
                    f"Der Rechner war bei den Messungen teils ausgelastet (größter Wanduhrwert über alle Instanzen {E.fz(rz['wand_max_alle'], 1)} s): unter Last dauerte dieselbe Rechnung bei 20 Kunden deutlich länger als bei freiem Prozessor.")
        st.caption(f"Prüfer-Fehler in der Messreihe: {len(H['pruefer_fehler'])} im Hauptraster. Nullspalten-Wache: " + (", ".join(H["nullspalten"]) if H["nullspalten"] else "keine") + ".")

with st.expander("Wie funktioniert diese Demo?"):
    st.markdown("**Was die Demo rechnet.** Aus Kunden mit Masse und Volumen und einem Depot entsteht eine Instanz. Die **Suche mit beiden Kapazitäten** plant Touren, die Masse und Volumen einhalten (Referenz). "
                "Die **Haupt-Lösung** plant nur mit der Hauptdimension und ignoriert die andere Kapazität; die **Reparatur** macht sie nachträglich zulässig; die **Faustregeln** ersetzen beide Zahlen "
                "durch eine. Der Preis der zweiten Kapazität ist der Unterschied der Kosten.")
    st.markdown("**🚧 Wo die Annahmen enden**")
    st.markdown(T.ASSUMPTIONS_MARKDOWN)
    st.markdown("**" + T.NOT_MEASURED + "**")
    st.markdown("**Verwandte Demos:** [Vektor-Packen](https://sebastianhanisch-vektor-packen-demo.streamlit.app/) (dieselben zwei Maße ohne Entfernungen, Sortierschlüssel), "
                "[Packen und Routen](https://sebastianhanisch-packrouten-demo.streamlit.app/) (Fläche mit Geometrie), [Fahrzeuge oder Kilometer](https://sebastianhanisch-fahrzeuggroesse-demo.streamlit.app/) "
                "(eine skalare Kapazität und Fixkosten), `vrp-demo` (Tourenplanung ohne zweite Kapazität).")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gewicht-oder-volumen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Kunden mit Masse $m_i$ und Volumen $v_i$ und Fahrzeuge mit den Kapazitäten $Q_m$ und $Q_v$. Gesucht sind Touren, die jeden Kunden genau einmal besuchen, beide Kapazitäten einhalten und wenig kosten (Weg plus Fixkosten je Fahrzeug). $\Delta_2$ ist der relative Mehraufwand gegenüber einer Planung, die nur die Hauptdimension beachtet.

| Symbol | Bedeutung |
|---|---|
| $m_i$, $v_i$ | Masse und Volumen des Kunden $i$ |
| $Q_m$, $Q_v$ | Kapazität eines Fahrzeugs in Masse und Volumen |
| $k$ | Zahl der Fahrzeuge, die die Gesamtmenge rechnerisch füllt |
| $s$ | Reserve in Prozent auf beide Kapazitäten |
| $\beta$ | wie viel lockerer das Volumen gegenüber der Masse ist |
| $R$, $F$ | eine Tour, Fixkosten je Fahrzeug |
| $\Delta_2$ | Preis der zweiten Kapazität |
| $w_i$ | normierte Last des Kunden $i$ in den Faustregeln |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/gewicht-oder-volumen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Lesehilfe.** Gegeben sind Kunden mit Masse und Volumen, Fahrzeuge mit zwei Kapazitäten und Kosten je Tour; gesucht sind Touren, die jeden Kunden genau einmal besuchen und beide Kapazitäten einhalten. Die Symbole:")
    st.markdown(T.SYMBOLS_MARKDOWN)
    for f in T.FORMULAS:
        st.latex(f)
    st.markdown(T.FORMULAS_NOTE)

with pdf_slot:
    st.download_button("📄 Tourenplan als PDF", data=PDF.build_pdf(S, rec, quelle), file_name="tourenplan_bindende_grenze.pdf", mime="application/pdf", key="pdf_download")
st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Transporte kombinieren](https://sebastianhanisch.net/transporte-kombinieren.html)."
)
