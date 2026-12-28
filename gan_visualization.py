"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import gan_constants as C
from gan_evaluation import Ansicht, zahl


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def linien(eintrag: dict) -> tuple[list, list]:
    """(Grenzkurve, Kurve der günstigsten Mischung) als Punkte [Mehrgewinn, Ausnutzbarkeit], nach Mehrgewinn sortiert: die 41
    Stützstellen und dazu die Mehrgewinne aller Regler-Stufen. So liegt die Raute auf der grünen Linie und die gepunktete Strecke endet
    auf der orangen; zwischen den Punkten sind es Geraden."""
    stufen = eintrag["stufen"].values()
    front = sorted([list(p) for p in eintrag["front"]] + [list(s["rnr"]) for s in stufen])
    misch = sorted([list(p) for p in eintrag["mischkurve"]] + [[s["rnr"][0], s["mix_gleich"]] for s in stufen])
    return front, misch


def build_kurve(eintrag: dict, v: Ansicht) -> go.Figure:
    """Mehrgewinn (nach oben) über Ausnutzbarkeit (nach rechts): Grenzkurve der beschränkten Antwort und Mischkurve mit den gewählten Punkten."""
    front, misch = linien(eintrag)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[p[1] for p in front], y=[p[0] for p in front], mode="lines", line=dict(color=C.COLOR_RNR, width=3),
                             name="Beschränkte Antwort (beste erreichbare Grenze)",
                             hovertemplate="Ausnutzbarkeit %{x:.3f}<br>Mehrgewinn %{y:.3f}<extra>Beschränkte Antwort</extra>"))
    fig.add_trace(go.Scatter(x=[p[1] for p in misch], y=[p[0] for p in misch], mode="lines", line=dict(color=C.COLOR_MIX, width=3, dash="dash"),
                             name="Günstigste Mischung von Gleichgewicht und bester Antwort",
                             hovertemplate="Ausnutzbarkeit %{x:.3f}<br>Mehrgewinn %{y:.3f}<extra>Mischen</extra>"))
    if v.gewinn > 5e-4 and v.gewinn < v.voll - 1e-5:
        fig.add_trace(go.Scatter(x=[v.ausnutz, v.gleich_ausnutz], y=[v.gewinn, v.gewinn], mode="lines", line=dict(color="gray", width=1, dash="dot"),
                                 name="Gleicher Mehrgewinn", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[v.ausnutz], y=[v.gewinn], mode="markers", marker=dict(size=15, symbol="diamond", color=C.COLOR_RNR,
                             line=dict(width=1, color="white")), name=f"Ihr Punkt (a = {zahl(v.a)})",
                             hovertemplate="Ausnutzbarkeit %{x:.3f}<br>Mehrgewinn %{y:.3f}<extra>Ihr Punkt</extra>"))
    fig.add_trace(go.Scatter(x=[v.misch_ausnutz], y=[v.misch_gewinn], mode="markers", marker=dict(size=13, color=C.COLOR_MIX,
                             line=dict(width=1, color="white")), name=f"Mischen mit Münze a = {zahl(v.a)}",
                             hovertemplate="Ausnutzbarkeit %{x:.3f}<br>Mehrgewinn %{y:.3f}<extra>Mischen</extra>"))
    fig.add_hline(y=v.voll, line=dict(color=C.COLOR_FULL, width=1, dash="dot"), annotation_text="voller Mehrgewinn",
                  annotation_position="bottom right")
    fig.update_xaxes(title_text="Ausnutzbarkeit (Chips je Hand)", rangemode="tozero")
    fig.update_yaxes(title_text="Mehrgewinn (Chips je Hand)", rangemode="tozero")
    fig.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22, yanchor="top"),
                      plot_bgcolor="rgba(0,0,0,0)", separators=",.")
    return lock_axes(fig)
