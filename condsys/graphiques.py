"""Graphiques Plotly : courbes multi-horizons, diagramme de Mollier côté condenseur, bilans."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from condsys import proprietes as prop
from condsys.charte import BLEU, BLEU_FONCE, COULEURS_ETAT, GRIS, LIBELLES_ETAT, ORANGE, ROUGE, VERT
from condsys.equipements import CondenseurEvaporatif
from condsys.parametres import Parametres

FENETRES = {
    "24 heures": pd.Timedelta(hours=24),
    "1 semaine": pd.Timedelta(days=7),
    "1 mois": pd.Timedelta(days=30),
    "3 mois": pd.Timedelta(days=91),
    "6 mois": pd.Timedelta(days=182),
    "1 an": pd.Timedelta(days=365),
}
AGREGATIONS = {"Par heure": "h", "Par jour": "D", "Par semaine": "W"}

GABARIT = dict(
    template="plotly_white",
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    font=dict(family="Segoe UI, system-ui, sans-serif", color="#0E2236", size=12),
    margin=dict(l=12, r=12, t=48, b=12),
    hovermode="x unified",
    separators=", ",
    hoverlabel=dict(bgcolor="#fff", font_color="#0E2236", bordercolor="#D9E1EA"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11, color="#5A6B7E")),
)


def barres_comparaison(tableau: pd.DataFrame) -> go.Figure:
    """Surcoût et heures d'alarme par jeu de données."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Surcoût sur la période (TND)", "Heures en alarme"))
    fig.add_trace(go.Bar(x=tableau["Jeu de données"], y=tableau["Surcoût (TND)"], marker_color=BLEU, name="Surcoût",
                         text=tableau["Surcoût (TND)"], textposition="outside"), 1, 1)
    fig.add_trace(go.Bar(x=tableau["Jeu de données"], y=tableau["Heures en alarme"], marker_color=ROUGE, name="Alarme",
                         text=tableau["Heures en alarme"], textposition="outside"), 1, 2)
    fig.update_layout(height=380, showlegend=False, **{**GABARIT, "hovermode": "closest"})
    fig.update_yaxes(gridcolor="#E6ECF2")
    return fig


def fenetre(df: pd.DataFrame, fin: pd.Timestamp, nom: str) -> pd.DataFrame:
    return df[(df["horodatage"] > fin - FENETRES[nom]) & (df["horodatage"] <= fin)]


def agreger(df: pd.DataFrame, pas: str) -> pd.DataFrame:
    if pas == "h":
        return df
    numeriques = df.select_dtypes("number").columns
    return df.set_index("horodatage")[numeriques].resample(pas).mean().dropna(how="all").reset_index()


def _seuils(fig: go.Figure, avert: float, alarme: float, ligne: int) -> None:
    for valeur, couleur, nom in ((avert, ORANGE, "Avertissement"), (alarme, ROUGE, "Alarme")):
        fig.add_hline(y=valeur, line=dict(color=couleur, dash="dash", width=1.5), row=ligne, col=1,
                      annotation_text=f"{nom} {valeur:g}", annotation_font_color=couleur,
                      annotation_position="top left")


def tendances(df: pd.DataFrame, p: Parametres) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("Approche thermique ΔT app (°C)", "Dérive thermique (°C)"))
    fig.add_trace(go.Scatter(x=df["horodatage"], y=df["dT_app"], name="ΔT app", line=dict(color=BLEU, width=1.6)),
                  1, 1)
    fig.add_hline(y=p.dt_app_nom, line=dict(color=VERT, dash="dot"), row=1, col=1,
                  annotation_text=f"Référence propre {p.dt_app_nom:g}", annotation_font_color=VERT,
                  annotation_position="bottom left")
    _seuils(fig, p.app_avert, p.app_alarme, 1)
    fig.add_trace(go.Scatter(x=df["horodatage"], y=df["derive"], name="Dérive", fill="tozeroy",
                             line=dict(color=BLEU_FONCE, width=1.4), fillcolor="rgba(11,79,140,0.15)"), 2, 1)
    _seuils(fig, p.derive_avert, p.derive_alarme, 2)
    fig.update_layout(height=520, showlegend=False, **GABARIT)
    return fig


def auxiliaires(df: pd.DataFrame, p: Parametres) -> go.Figure:
    fig = make_subplots(rows=2, cols=2, vertical_spacing=0.16, horizontal_spacing=0.08,
                        subplot_titles=("Pression de pulvérisation (bar)", "Ventilation : puissance mesurée / attendue (kW)",
                                        "Conductivité de l'eau (µS/cm)", "Débits d'appoint et de purge (m³/h)"))
    x = df["horodatage"]
    fig.add_trace(go.Scatter(x=x, y=df["P_pulv"], name="P pulv", line=dict(color=BLEU)), 1, 1)
    fig.add_hline(y=p.p_pulv_nom * (1 - p.pulv_tolerance / 100), line=dict(color=ORANGE, dash="dash"), row=1, col=1)
    fig.add_hline(y=p.p_pulv_nom * (1 - p.pulv_alarme / 100), line=dict(color=ROUGE, dash="dash"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=df["P_vent"], name="P vent mesurée", line=dict(color=BLEU)), 1, 2)
    fig.add_trace(go.Scatter(x=x, y=df["P_vent_att"], name="P vent attendue", line=dict(color=GRIS, dash="dot")), 1, 2)
    fig.add_trace(go.Scatter(x=x, y=df["sigma"], name="σ", line=dict(color=BLEU)), 2, 1)
    fig.add_hline(y=p.sigma_cons, line=dict(color=VERT, dash="dot"), row=2, col=1)
    fig.add_hline(y=p.sigma_cons * (1 + p.sigma_avert / 100), line=dict(color=ORANGE, dash="dash"), row=2, col=1)
    fig.add_hline(y=p.sigma_cons * (1 + p.sigma_alarme / 100), line=dict(color=ROUGE, dash="dash"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=df["Q_appoint"], name="Appoint", line=dict(color=BLEU)), 2, 2)
    fig.add_trace(go.Scatter(x=x, y=df["Q_purge"], name="Purge mesurée", line=dict(color=BLEU_FONCE)), 2, 2)
    fig.add_trace(go.Scatter(x=x, y=df["Q_purge_att"], name="Purge attendue", line=dict(color=GRIS, dash="dot")), 2, 2)
    fig.update_layout(height=560, **GABARIT)
    return fig


def mollier(analyse: pd.DataFrame, instant: pd.Series, p: Parametres) -> go.Figure:
    """Diagramme (ln P, h) de l'ammoniac centré sur le condenseur (§ 4.3.2)."""
    fig = go.Figure()
    cloche = prop.cloche_saturation()
    fig.add_trace(go.Scatter(x=np.concatenate([cloche["h_liq"], cloche["h_vap"][::-1]]),
                             y=np.concatenate([cloche["p"], cloche["p"][::-1]]),
                             name="Courbe de saturation", line=dict(color=BLEU_FONCE, width=2.5), hoverinfo="skip"))
    for t, iso in prop.isothermes([0, 20, 40, 60, 80, 100]).items():
        fig.add_trace(go.Scatter(x=iso["h"], y=iso["p"], mode="lines", line=dict(color=GRIS, width=0.8, dash="dot"),
                                 showlegend=False, hoverinfo="skip"))
        fig.add_annotation(x=iso["h"].iloc[-1], y=np.log10(iso["p"].iloc[-1]), text=f"{t} °C", showarrow=False,
                           font=dict(size=10, color=GRIS), xanchor="left")

    # Historique : condensation moyenne journalière sur les 30 derniers jours (variations de la HP)
    passe = analyse[analyse["horodatage"] > instant["horodatage"] - pd.Timedelta(days=30)]
    journalier = passe.set_index("horodatage")[["P_cond", "T_ref", "T_liq", "dT_sr"]].resample("D").mean().dropna()
    for i, (_, j) in enumerate(journalier.iterrows()):
        pts = CondenseurEvaporatif.points_mollier(j)
        fig.add_trace(go.Scatter(x=[pts["h_entree"], pts["h_sortie"]], y=[pts["p"], pts["p"]], mode="lines",
                                 line=dict(color=BLEU, width=1), opacity=0.08 + 0.4 * i / max(len(journalier), 1),
                                 showlegend=i == len(journalier) - 1, name="30 derniers jours (moyennes journalières)",
                                 hoverinfo="skip"))

    # Référence : condensation de l'échangeur propre aux mêmes conditions de bulbe humide
    p_ref = float(prop.p_saturation(instant["T_bh"] + p.dt_app_nom))
    h_l_ref, h_v_ref = prop.enthalpies_saturation(p_ref)
    fig.add_trace(go.Scatter(x=[h_v_ref + 150, h_l_ref], y=[p_ref, p_ref], mode="lines", name="Référence échangeur propre",
                             line=dict(color=VERT, dash="dash", width=2)))

    # Instant courant
    pts = CondenseurEvaporatif.points_mollier(instant)
    couleur = COULEURS_ETAT[int(instant["s_thermique"])]
    noms = ["Entrée vapeur", "Vapeur saturée", "Liquide saturé", "Sortie liquide"]
    xs = [pts["h_entree"], pts["h_vap"], pts["h_liq"], pts["h_sortie"]]
    fig.add_trace(go.Scatter(
        x=xs, y=[pts["p"]] * 4, mode="lines+markers", name="Condensation à l'instant choisi",
        line=dict(color=couleur, width=4), marker=dict(size=11, color=couleur, line=dict(color="#fff", width=2)),
        customdata=noms, hovertemplate="<b>%{customdata}</b><br>h = %{x:.0f} kJ/kg<br>P = %{y:.2f} bar<extra></extra>"))

    # Étiquettes décalées et fléchées : les points d'un même côté sont presque confondus
    # (désurchauffe et sous-refroidissement faibles), on les écarte en haut et en bas.
    t_cond, t_ref, t_liq = float(instant["T_cond"]), float(instant["T_ref"]), float(instant["T_liq"])
    etiquettes = [
        (xs[0], f"<b>Entrée vapeur</b><br>{t_ref:.1f} °C · {xs[0]:.0f} kJ/kg", 55, 48),
        (xs[1], f"<b>Vapeur saturée</b><br>{t_cond:.1f} °C · {xs[1]:.0f} kJ/kg", -55, -52),
        (xs[2], f"<b>Liquide saturé</b><br>{t_cond:.1f} °C · {xs[2]:.0f} kJ/kg", 60, -52),
        (xs[3], f"<b>Sortie liquide</b><br>{t_liq:.1f} °C · sous-refr. {float(instant['dT_sr']):.1f} K", -60, 48),
    ]
    for x, texte, ax, ay in etiquettes:
        fig.add_annotation(x=x, y=np.log10(pts["p"]), text=texte, showarrow=True, arrowhead=0, arrowwidth=1.2,
                           arrowcolor=BLEU_FONCE, ax=ax, ay=ay, align="center", font=dict(size=11, color=BLEU_FONCE),
                           bgcolor="rgba(255,255,255,0.95)", bordercolor="#D9E1EA", borderwidth=1, borderpad=4)
    fig.add_annotation(x=(xs[1] + xs[2]) / 2, y=np.log10(pts["p"]), yshift=14, showarrow=False,
                       text=f"Condensation à {pts['p']:.2f} bar · {t_cond:.1f} °C",
                       font=dict(size=12, color=couleur), bgcolor="rgba(255,255,255,0.9)")
    fig.update_layout(
        height=560, **{**GABARIT, "hovermode": "closest"},
        xaxis=dict(title="Enthalpie massique h (kJ/kg)", range=[0, 2000]),
        yaxis=dict(title="Pression absolue P (bar, échelle log)", type="log", range=[np.log10(2), np.log10(60)]),
    )
    return fig


def repartition_etats(df: pd.DataFrame) -> go.Figure:
    comptes = df["s_global"].value_counts().reindex([0, 1, 2], fill_value=0)
    fig = go.Figure(go.Bar(x=[LIBELLES_ETAT[k] for k in comptes.index], y=comptes.values,
                           marker_color=[COULEURS_ETAT[k] for k in comptes.index], text=comptes.values,
                           textposition="outside"))
    fig.update_layout(height=320, title="Heures par état de vigilance", **{**GABARIT, "hovermode": "closest"})
    return fig


def cumul_surcout(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["horodatage"], y=df["cout_elec"].cumsum(), name="Électricité (STEG)",
                             stackgroup="c", line=dict(color=BLEU)))
    fig.add_trace(go.Scatter(x=df["horodatage"], y=df["cout_eau"].cumsum(), name="Eau (SONEDE)",
                             stackgroup="c", line=dict(color="#4FA3E0")))
    fig.update_layout(height=320, title="Surcoût cumulé (TND)", **GABARIT)
    return fig
