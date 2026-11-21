"""Plotly-Figuren: Tourenkarte, Auslastung je Tour in Masse und Volumen, Verteilung des Preises, Übergang über β, Zellenkarte, Verfahren gegen die Suche, Terzile der Dichte-Streuung.
Alle Achsen fest (fixedrange), damit Touch-Scrollen auf der Seite nicht am Chart hängen bleibt. Parallele Strukturen (Masse/Volumen, drei Zusammenhänge) sind gleich gezeichnet."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import bdg_constants as K
import bdg_evaluation as E

RHO_COLOR = {"unabhaengig": "#4c78a8", "gleichlaufend": "#54a24b", "gegenlaeufig": "#e45756"}


def _fixed(fig, height, **layout):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), **layout)
    return fig


# ------------------------------------------------------------------------------------------------ Tourenkarte und Auslastung

def fig_routen(xy, entry, main, titel):
    """Depot, Kunden und Touren einer Lösung; Touren, die die Nebendimension überladen, sind rot gezeichnet (nur bei der Haupt-Lösung kommt das vor)."""
    fig = go.Figure()
    for ti, (tour, info) in enumerate(zip(entry["tours"], entry["routes"])):
        neben = info["uv"] if main == "m" else info["um"]
        over = neben > 1.0
        pts = [xy[0]] + [xy[c] for c in tour] + [xy[0]]
        fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers", marker=dict(size=6),
                                 name=f"Tour {ti + 1}" + (" (Nebendimension überladen)" if over else ""),
                                 line=dict(color=K.COLOR_BAD if over else K.TOUR_COLORS[ti % len(K.TOUR_COLORS)], width=3 if over else 2),
                                 hovertemplate=f"Tour {ti + 1}: Masse {E.fshare(info['um'])}, Volumen {E.fshare(info['uv'])}, {info['nc']} Kunden<extra></extra>"))
    fig.add_trace(go.Scatter(x=[xy[0][0]], y=[xy[0][1]], mode="markers", name="Depot", marker=dict(symbol="square", size=12, color="black"), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[-5, 105], y=[-5, 105], mode="markers", marker=dict(opacity=0), showlegend=False, hoverinfo="skip"))
    _fixed(fig, 380, title=dict(text=titel, font=dict(size=14)), legend=dict(orientation="h", y=-0.05), yaxis=dict(scaleanchor="x"))
    fig.update_xaxes(showgrid=False, zeroline=False, visible=False)
    fig.update_yaxes(showgrid=False, zeroline=False, visible=False)
    return fig


def fig_auslastung(entry, main, titel):
    """Je Tour die Auslastung in Masse und Volumen (zwei Balken, Marke bei 1,0 = volle Kapazität); über 1,0 ist die Tour in dieser Dimension überladen."""
    routes = entry["routes"]
    labels = [f"Tour {i + 1}" for i in range(len(routes))]
    fig = go.Figure()
    for key, name, color in (("um", "Masse", K.COLOR_MASS), ("uv", "Volumen", K.COLOR_VOL)):
        vals = [t[key] for t in routes]
        fig.add_trace(go.Bar(y=labels, x=vals, name=name, orientation="h", marker_color=color,
                             text=[E.fshare(v) for v in vals], textposition="outside", cliponaxis=False,
                             hovertemplate="%{y}: " + name + " %{x:.1%}<extra></extra>"))
    top = max([1.0] + [max(t["um"], t["uv"]) for t in routes])
    fig.add_vline(x=1.0, line=dict(color="black", width=2, dash="dash"))
    _fixed(fig, 70 + 46 * len(routes), title=dict(text=titel, font=dict(size=14)), barmode="group", legend=dict(orientation="h", y=-0.12),
           xaxis=dict(range=[0, top * 1.25], tickformat=".0%"), yaxis=dict(autorange="reversed"))
    return fig


# ------------------------------------------------------------------------------------------------ Preis und Übergang

def fig_d2_verteilung(hist, mittel, median):
    """Verteilung des Preises Δ2 über die Instanzen des Hauptrasters (Klassen in Prozent), die drei Stufen von β (1,00; 1,25; 2,00) mit gleichem Gewicht zusammen: Median und Mittel stehen im Titel,
    weil die Verteilung schief ist. Der Anteil der Instanzen bei null hängt an der Wahl der Stufen (bei β = 1,00 deutlich kleiner als bei 2,00)."""
    total = sum(h["n"] for h in hist)
    fig = go.Figure(go.Bar(x=[h["klasse"] for h in hist], y=[h["n"] / total * 100 for h in hist], marker_color=K.COLOR_MASS,
                           text=[f"{h['n']}" for h in hist], textposition="outside", cliponaxis=False,
                           hovertemplate="Δ2 %{x} %: %{y:.1f} % der Instanzen<extra></extra>"))
    _fixed(fig, 320, title=dict(text=f"Preis Δ2 über die drei Stufen von β zusammen (Prozent der Kosten der Haupt-Lösung): Median {E.fpct(median)}, Mittel {E.fpct(mittel)}", font=dict(size=13)),
           yaxis=dict(title="Anteil der Instanzen (%)", range=[0, 75]), xaxis=dict(title="Δ2 in Prozent (Zahl über dem Balken: Instanzen)"))
    return fig


def _punkte(punkte, rho, s):
    pts = sorted((p for p in punkte if p["rho"] == rho and p["s"] == s), key=lambda p: p["beta"])
    return pts


def fig_uebergang(punkte, s, beta_sel, kennzahl="ueber"):
    """Anteil der Instanzen mit überladener Nebendimension (kennzahl="ueber") bzw. mittleres Δ2 (kennzahl="d2_mittel") über β, je Zusammenhang eine Linie (n und k zusammengelegt).
    Die gewählte β-Stufe ist markiert."""
    fig = go.Figure()
    for rho in K.RHO_CHOICES:
        pts = _punkte(punkte, rho, s)
        ys = [p[kennzahl] * (100 if kennzahl == "ueber" else 1) for p in pts]
        fig.add_trace(go.Scatter(x=[p["beta"] / 100 for p in pts], y=ys, mode="lines+markers", name=K.RHO_LABEL[rho], line=dict(color=RHO_COLOR[rho], width=2),
                                 hovertemplate="β %{x:.2f}: %{y:.1f} %<extra>" + K.RHO_LABEL[rho] + "</extra>"))
    fig.add_vline(x=beta_sel / 100, line=dict(color="black", width=1, dash="dot"))
    titel = "Anteil der Instanzen mit überladener Nebendimension" if kennzahl == "ueber" else "Mittleres Δ2 (Preis der zweiten Kapazität)"
    _fixed(fig, 320, title=dict(text=f"{titel} (Reserve {s} %)", font=dict(size=14)), legend=dict(orientation="h", y=-0.2),
           xaxis=dict(title="β: das Volumen ist β-mal so locker wie die Masse"), yaxis=dict(title="Prozent"))
    return fig


def fig_zellenkarte(zellen, rho, s, depot_label="Mitte"):
    """Anteil der Instanzen mit überladener Nebendimension je Zelle des Hauptrasters (Zeilen: n, k; Spalten: β) für den gewählten Zusammenhang und die Reserve."""
    rows = [(20, 3), (20, 5), (40, 3), (40, 5)]
    cols = list(K.BETA_GRID)
    z, text = [], []
    for n, k in rows:
        zr, tr = [], []
        for b in cols:
            c = next((c for c in zellen if (c["n"], c["k"], c["rho"], c["beta"], c["s"]) == (n, k, rho, b, s)), None)
            zr.append(None if c is None else c["ueber"] * 100)
            tr.append("nicht gemessen" if c is None else f"{E.fshare(c['ueber'])}<br>{c['klasse']['m1']}")
        z.append(zr)
        text.append(tr)
    fig = go.Figure(go.Heatmap(z=z, x=[E.beta_text(b) for b in cols], y=[f"{n} Kunden, {k} Ladungen" for n, k in rows], text=text, texttemplate="%{text}", zmin=0, zmax=100,
                               colorscale=[[0, "#2F6B65"], [0.1, "#a8c9c5"], [0.5, "#f2d98c"], [1, "#B5493A"]], colorbar=dict(title="%"),
                               hovertemplate="β %{x}, %{y}: %{z:.0f} %<extra></extra>"))
    _fixed(fig, 300, title=dict(text=f"Überlast der Nebendimension je Zelle ({K.RHO_LABEL[rho]}, Reserve {s} %, Depot {depot_label}; 8 Instanzen je Zelle)", font=dict(size=14)),
           xaxis=dict(title="β"), yaxis=dict(autorange="reversed"))
    return fig


# ------------------------------------------------------------------------------------------------ Verfahren gegen die Suche, Dichte, Kennzahlen

def fig_wege(steps):
    """Kosten der Verfahren auf einer Instanz; `steps`: Liste (Name, Kosten, Fahrzeuge, Farbe). Die Suche mit beiden Kapazitäten ist die Referenz."""
    fig = go.Figure(go.Bar(x=[s[0] for s in steps], y=[s[1] for s in steps], marker_color=[s[3] for s in steps], text=[f"{s[1]}<br>{s[2]} Fahrzeuge" for s in steps], textposition="outside",
                           cliponaxis=False, hovertemplate="%{x}: Kosten %{y}<extra></extra>"))
    lo = min(s[1] for s in steps)
    hi = max(s[1] for s in steps)
    _fixed(fig, 340, title=dict(text="Kosten der Verfahren auf dieser Instanz (Länge + 250 je Fahrzeug; Ordinate beginnt nicht bei null)", font=dict(size=14)),
           yaxis=dict(range=[lo * 0.9, hi * 1.08], title="Kosten (Entfernungseinheiten)"))
    return fig


def _zusammensetzung(t):
    """Welche Mengenverteilungen die Gruppe bilden: „fast gleich 48“ oder „weit 21, schief 27“ (Instanzen)."""
    teile = [f"{K.DIST_LABEL[d]} {t['verteilung'][d]}" for d in ("fast", "weit", "schief") if t["verteilung"].get(d)]
    return ", ".join(teile)


def fig_terzile(terzile):
    """Streuung der Dichte (Standardabweichung von ln(Masse/Volumen) über die Kunden) in drei gleich großen Gruppen: Überlast und mittleres Δ2 bei β = 1,00. Die Gruppen sind zugleich
    die Mengenverteilungen (unten „fast gleich“, darüber „weit“ und „schief“): die Beschriftung nennt die Zusammensetzung, die Aufstellung trennt die Streuung nicht von der Verteilung."""
    names = [f"{t['name']}<br>(Streuung {E.fz(t['sd_von'], 2)} bis {E.fz(t['sd_bis'], 2)})<br>{_zusammensetzung(t)}" for t in terzile]
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Instanzen mit überladener Nebendimension (%)", "Mittleres Δ2 (%)"))
    fig.add_trace(go.Bar(x=names, y=[t["ueber"] * 100 for t in terzile], marker_color=K.COLOR_BAD, text=[E.fshare(t["ueber"]) for t in terzile], textposition="outside",
                         cliponaxis=False, showlegend=False), row=1, col=1)
    fig.add_trace(go.Bar(x=names, y=[t["d2_mittel"] for t in terzile], marker_color=K.COLOR_MASS, text=[E.fpct(t["d2_mittel"]) for t in terzile], textposition="outside",
                        cliponaxis=False, showlegend=False), row=1, col=2)
    fig.update_yaxes(range=[0, 120], row=1, col=1)
    fig.update_yaxes(range=[0, 6.5], row=1, col=2)
    _fixed(fig, 380)
    return fig


def fig_kennzahlen(m3b):
    """Kennzahl-Test: Anteil der Instanzen mit Rangwechsel und Anteil, in dem die nach der Kennzahl beste Lösung mindestens 1 % mehr kostet (Instanzen ohne Gleichstand)."""
    names = ["Masse-Füllgrad", "Volumen-Füllgrad", "bindende Auslastung"]
    w = [E.kennzahl_anteile(m3b, nm)[0] * 100 for nm in names]
    i = [E.kennzahl_anteile(m3b, nm)[1] * 100 for nm in names]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=names, y=w, name="Rangwechsel (nach Kennzahl beste ≠ kostenbeste)", marker_color=K.COLOR_WARN, text=[E.fpct(v, 0) for v in w], textposition="outside", cliponaxis=False))
    fig.add_trace(go.Bar(x=names, y=i, name="beste Kennzahl kostet ≥ 1 % mehr", marker_color=K.COLOR_BAD, text=[E.fpct(v, 0) for v in i], textposition="outside", cliponaxis=False))
    _fixed(fig, 320, title=dict(text="Wie oft weicht die nach einer Auslastungskennzahl beste Lösung von der kostenbesten ab?", font=dict(size=14)), barmode="group", legend=dict(orientation="h", y=-0.15),
           yaxis=dict(title="Anteil der Instanzen (%)", range=[0, 60]))
    return fig
