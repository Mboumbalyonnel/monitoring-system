"""TUNIFROID – Suivi énergétique et maintenance prédictive du condenseur évaporatif (PPP2).

Lancement :  .venv\\Scripts\\streamlit run app.py      (ou double-clic sur lancer.bat)
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from condsys import charte as c
from condsys import graphiques as gr
from condsys.donnees import DESCRIPTIONS, FICHIERS, LIBELLES, SCENARIOS, charger_demo
from condsys.equipements import CAUSES, CHECKLISTS, CondenseurEvaporatif, Diagnostic
from condsys.import_donnees import VARIABLES, lire_fichier, vers_excel, vers_gtc
from condsys.interface import (appliquer_theme, classe_etat, entete, esc, facture, fmt, html, icone, kpi, note, section,
                               voyant)
from condsys.parametres import DEFINITIONS, GROUPES, Parametres
from condsys.synoptique import svg

RACINE = Path(__file__).parent
DOSSIER_DONNEES = RACINE / "data"
LOGO = RACINE / "assets" / "logo_tunifroid.png"
DEFAUTS = Parametres()

st.set_page_config(page_title="TUNIFROID · Suivi du condenseur évaporatif",
                   page_icon=str(LOGO) if LOGO.exists() else "❄", layout="wide")
appliquer_theme()
if LOGO.exists():
    st.logo(str(LOGO), size="large")

ICONE_DIAG = {Diagnostic.NOMINAL: "ok", Diagnostic.ENTARTRAGE: "thermo", Diagnostic.HYDRAULIQUE: "goutte",
              Diagnostic.AERAULIQUE: "ventilo", Diagnostic.PURGE: "goutte", Diagnostic.QUALITE_EAU: "loupe"}


# ------------------------------------------------------------------ données et calculs (mis en cache)
@st.cache_data(show_spinner="Chargement des scénarios de démonstration…")
def jeux_demo() -> dict[str, pd.DataFrame]:
    return {LIBELLES[k]: v for k, v in charger_demo(DOSSIER_DONNEES).items()}


@st.cache_data(show_spinner="Lecture des fichiers importés…")
def jeux_importes(fichiers: tuple[tuple[str, bytes], ...]):
    jeux, rapports = {}, []
    for nom, contenu in fichiers:
        try:
            for libelle, df, rapport in lire_fichier(nom, contenu):
                rapports.append(rapport)
                if df is not None:
                    jeux[libelle] = df
        except Exception as e:  # fichier corrompu, format inconnu…
            rapports.append(f"{nom} : lecture impossible ({e})")
    return jeux, rapports


@st.cache_data(show_spinner="Analyse en cours…")
def analyser(mesures: pd.DataFrame, valeurs: tuple) -> pd.DataFrame:
    return CondenseurEvaporatif(Parametres.depuis_dict(dict(valeurs))).analyser(mesures)


for cle, defaut in DEFAUTS.en_dict().items():
    st.session_state.setdefault(cle, defaut)


def reinitialiser() -> None:
    for cle, defaut in DEFAUTS.en_dict().items():
        st.session_state[cle] = defaut


# ------------------------------------------------------------------ barre latérale : pilotage
with st.sidebar:
    html('<div class="sous-lateral">Suivi énergétique et maintenance prédictive · condenseur évaporatif NH₃</div>')
    html(f'<div class="titre-lateral">{icone("fichier", 17)}Données</div>')
    source = st.radio("Source", ["Scénarios de démonstration", "Fichiers importés (Excel / GTC)"],
                      label_visibility="collapsed")
    rapports_import: list = []
    if source.startswith("Scénarios"):
        jeux = jeux_demo()
    else:
        envois = st.file_uploader("Classeurs .xlsx ou exports GTC .csv (un fichier par panne)",
                                  type=["xlsx", "xls", "csv", "txt"], accept_multiple_files=True)
        jeux, rapports_import = jeux_importes(tuple((f.name, f.getvalue()) for f in envois or []))
        if not jeux:
            html('<div class="sous-lateral">Déposez un ou plusieurs fichiers. Les modèles sont téléchargeables '
                 'dans l\'onglet « Données et import ».</div>')
    if not jeux:
        entete("Importer des données", "Aucun fichier exploitable pour l'instant.", "import")
        for r in rapports_import:
            st.error(r if isinstance(r, str) else f"{r.nom} : colonnes manquantes – {', '.join(r.manquantes)}")
        note("Format attendu : une ligne par pas de temps, avec l'horodatage et les 13 mesures du condenseur "
             "(voir le tableau des variables ci-dessous).")
        st.dataframe(pd.DataFrame([{"Variable": v[1], "Étiquette GTC": v[0], "Nom court": k}
                                   for k, v in VARIABLES.items()]), hide_index=True, width="stretch")
        st.stop()

    nom_jeu = st.selectbox("Jeu de données", list(jeux))
    cle_demo = next((k for k, v in LIBELLES.items() if v == nom_jeu), None)
    if cle_demo:
        html(f'<div class="sous-lateral">{esc(DESCRIPTIONS[cle_demo])}</div>')
    mesures = jeux[nom_jeu]
    debut, fin = mesures["horodatage"].iloc[0].to_pydatetime(), mesures["horodatage"].iloc[-1].to_pydatetime()
    pas = max(timedelta(minutes=1), (mesures["horodatage"].diff().median()).to_pytimedelta())
    html(f'<div class="titre-lateral">{icone("horloge", 17)}Instant d\'analyse</div>')
    instant_choisi = st.slider("Instant", min_value=debut, max_value=fin, value=fin, step=pas,
                               format="DD/MM/YYYY HH:mm", label_visibility="collapsed")
    zone_etat = st.empty()

    html(f'<div class="titre-lateral">{icone("cle", 17)}Paramètres réglables</div>')
    for groupe, cles in GROUPES.items():
        with st.expander(groupe):
            for cle in cles:
                libelle, unite, mini, maxi, pas_ = DEFINITIONS[cle]
                st.number_input(f"{libelle} ({unite})", min_value=mini, max_value=maxi, step=pas_, key=cle,
                                format="%.3f" if pas_ < 0.01 else "%.2f" if pas_ < 1 else "%.0f")
    st.button("Réinitialiser les valeurs par défaut", on_click=reinitialiser, width="stretch")

params = Parametres.depuis_dict({k: st.session_state[k] for k in DEFAUTS.en_dict()})
cle_params = tuple(sorted(params.en_dict().items()))
condenseur = CondenseurEvaporatif(params)
analyse = analyser(mesures, cle_params)
idx = int((analyse["horodatage"] - pd.Timestamp(instant_choisi)).abs().idxmin())
ligne = analyse.loc[idx]
etat = int(ligne["s_global"])
diag = ligne["diagnostic"]
instant_txt = f"{ligne['horodatage']:%d/%m/%Y %H:%M}"

zone_etat.markdown(f'<div class="etat-lateral {classe_etat(etat)}"><i></i><span><b>{c.LIBELLES_ETAT[etat]}</b> · '
                   f'{esc(diag)}</span></div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ en-tête et bandeau d'état
entete("Suivi du condenseur évaporatif", f"Centrale frigorifique NH₃ / R717 · {CondenseurEvaporatif.nom} · "
       f"<b>{esc(nom_jeu)}</b>", "flocon", f'{icone("horloge", 15)}Analyse au <b>{instant_txt}</b>')

incoherents = [DEFINITIONS[a][0].split(" :")[0] for a, b in
               (("app_avert", "app_alarme"), ("derive_avert", "derive_alarme"), ("pulv_tolerance", "pulv_alarme"),
                ("vent_avert", "vent_alarme"), ("sigma_avert", "sigma_alarme"), ("purge_avert", "purge_alarme"))
               if getattr(params, a) >= getattr(params, b)]
if incoherents:
    st.warning("Seuil d'avertissement supérieur ou égal au seuil d'alarme : " + ", ".join(incoherents))

maxi = max(params.derive_alarme * 1.8, float(ligne["derive"]) + 0.5)
pos = lambda v: min(100.0, max(0.0, v / maxi * 100))  # noqa: E731
a, b = pos(params.derive_avert), pos(params.derive_alarme)
projection_30j = float(ligne["surcout_h"]) * 24 * 30
html(f"""
<div class="hero {classe_etat(etat)}">
  <div>
    <div class="lib">{icone("jauge", 15)}État du condenseur</div>
    <div class="grand"><span class="voyant"></span>{esc(diag)}</div>
    <div class="sub">{esc(CAUSES[diag])}</div>
    <span class="badge">{c.LIBELLES_ETAT[etat]}</span>
  </div>
  <div class="separe">
    <div class="lib">{icone("thermo", 15)}Dérive thermique (indicateur maître)</div>
    <div class="chiffre">+{fmt(ligne['derive'], 2)}<small>°C</small></div>
    <div class="sub">ΔT app <b>{fmt(ligne['dT_app'], 2)} °C</b> pour une référence propre de <b>{fmt(params.dt_app_nom)} °C</b></div>
    <div class="echelle">
      <div class="piste"><span style="width:{a}%;background:{c.VERT}"></span><span style="width:{b - a}%;background:{c.ORANGE}"></span>
        <span style="width:{100 - b}%;background:{c.ROUGE}"></span></div>
      <span class="repere" style="left:{pos(float(ligne['derive']))}%"></span>
      <div class="grad"><b style="left:0%">0</b><b style="left:{a}%">{fmt(params.derive_avert)}</b>
        <b style="left:{b}%">{fmt(params.derive_alarme)} °C</b></div>
    </div>
  </div>
  <div class="separe">
    <div class="lib">{icone("portefeuille", 15)}Surcoût au rythme actuel</div>
    <div class="chiffre">{fmt(ligne['surcout_h'], 2)}<small>TND/h</small></div>
    <div class="sub">soit environ <b>{fmt(projection_30j, 0)} TND</b> sur 30 jours</div>
    <div class="sub">+{fmt(ligne['dP_comp_kw'])} kW aux compresseurs · {fmt(ligne['co2_kg'], 1)} kgCO₂éq/h</div>
  </div>
</div>""")

html(f"""
<div class="boucle">
  <div class="{classe_etat(int(ligne['s_thermique']))}"><span class="pict">{icone("loupe", 19)}</span>
    <div><b>1 · Détection</b><span class="d">ΔT app {fmt(ligne['dT_app'], 2)} °C · dérive +{fmt(ligne['derive'], 2)} °C</span></div></div>
  <div class="{classe_etat(etat)}"><span class="pict">{icone(ICONE_DIAG[diag], 19)}</span>
    <div><b>2 · Diagnostic</b><span class="d">{esc(diag)}</span></div></div>
  <div class="{classe_etat(etat if ligne['surcout_h'] > 0.01 else 0)}"><span class="pict">{icone("portefeuille", 19)}</span>
    <div><b>3 · Chiffrage</b><span class="d">{fmt(ligne['surcout_h'], 2)} TND/h · {fmt(ligne['dE_kwh'], 1)} kWh en excès</span></div></div>
</div>""")

onglets = st.tabs(["Vue d'ensemble", "Tendances", "Diagramme de Mollier", "Chiffrage", "Comparaison des pannes",
                   "Données et import"])

# ------------------------------------------------------------------ 1. vue d'ensemble
with onglets[0]:
    k = st.columns(4)
    k[0].markdown(kpi("thermo", "Condensation", fmt(ligne["T_cond"]), "°C",
                      f"HP {fmt(ligne['P_cond'], 2)} bar abs · T bh {fmt(ligne['T_bh'])} °C"), unsafe_allow_html=True)
    k[1].markdown(kpi("jauge", "Approche thermique", fmt(ligne["dT_app"], 2), "°C",
                      f"Seuils {fmt(params.app_avert)} / {fmt(params.app_alarme)} °C", int(ligne["s_app"])),
                  unsafe_allow_html=True)
    k[2].markdown(kpi("eclair", "Surconsommation compresseurs", fmt(ligne["dP_comp_kw"]), "kW",
                      f"+{fmt(ligne['dP_comp_pct'])} % de {fmt(params.p_comp_nom, 0)} kW"), unsafe_allow_html=True)
    k[3].markdown(kpi("feuille", "Émissions (électricité)", fmt(ligne["co2_kg"], 1), "kgCO₂éq/h",
                      f"Facteur {fmt(params.f_co2, 2)} kgCO₂éq/kWh"), unsafe_allow_html=True)

    gauche, droite = st.columns([1.45, 1])
    with gauche:
        section("schema", "Synoptique dynamique")
        components.html(f'<div style="background:#fff;border:1px solid {c.BORDURE};border-radius:14px;padding:8px">'
                        f'{svg(ligne)}</div>', height=650)
    with droite:
        section("cle", "Diagnostic et intervention")
        html(f"""<div class="diag {classe_etat(etat)}"><div class="pict">{icone(ICONE_DIAG[diag], 24)}</div>
            <div class="q">Cause probable au {instant_txt}</div><div class="t">{esc(diag)}</div>
            <p>{esc(CAUSES[diag])}</p></div>""")
        st.markdown("")
        for i, action in enumerate(CHECKLISTS[diag]):
            st.checkbox(action, key=f"check_{diag}_{i}")
        section("jauge", "État des sous-ensembles")
        rangs = [
            ("Faisceau NH₃ (thermique)", f"ΔT app {fmt(ligne['dT_app'], 2)} °C · dérive +{fmt(ligne['derive'], 2)} °C",
             ligne["s_thermique"]),
            ("Pulvérisation", f"{fmt(ligne['P_pulv'], 2)} bar · baisse {fmt(ligne['baisse_pulv'], 0)} %", ligne["s_pulv"]),
            ("Ventilation", f"{fmt(ligne['f_vent'])} Hz · écart de puissance {fmt(ligne['ecart_vent'], 0)} %", ligne["s_vent"]),
            ("Qualité de l'eau", f"σ {fmt(ligne['sigma'], 0)} µS/cm (+{fmt(ligne['exces_sigma'], 0)} %)", ligne["s_sigma"]),
            ("Appoint et purge", f"purge {fmt(ligne['Q_purge'], 2)} m³/h · excès {fmt(ligne['exces_purge'], 0)} %",
             ligne["s_purge"]),
        ]
        html('<div class="carte"><table class="sousens">' + "".join(
            f'<tr><td><b>{n}</b><span class="d">{d}</span></td><td>{voyant(int(s))}</td></tr>' for n, d, s in rangs)
            + f'<tr><td><b>Sous-refroidissement</b><span class="d">{fmt(ligne["dT_sr"])} K (incondensables, réserve de '
              'liquide)</span></td><td></td></tr></table></div>')

# ------------------------------------------------------------------ 2. tendances
with onglets[1]:
    a1, a2 = st.columns(2)
    nom_fenetre = a1.radio("Horizon", list(gr.FENETRES), index=2, horizontal=True)
    nom_pas = a2.radio("Agrégation", list(gr.AGREGATIONS), horizontal=True)
    vue = gr.agreger(gr.fenetre(analyse, pd.Timestamp(instant_choisi), nom_fenetre), gr.AGREGATIONS[nom_pas])
    if vue.empty:
        st.info("Aucune donnée sur cet horizon.")
    else:
        section("courbe", "Indicateur maître : approche et dérive thermiques")
        st.plotly_chart(gr.tendances(vue, params), width="stretch")
        section("goutte", "Variables auxiliaires (arrosage, ventilation, qualité et bilan d'eau)")
        st.plotly_chart(gr.auxiliaires(vue, params), width="stretch")
        note("Les seuils se déplacent automatiquement lorsqu'ils sont modifiés dans la barre latérale.")

# ------------------------------------------------------------------ 3. Mollier
with onglets[2]:
    section("courbe", "Diagramme enthalpique (ln P, h) de l'ammoniac, côté condenseur")
    st.plotly_chart(gr.mollier(analyse, ligne, params), width="stretch")
    note("Désurchauffe, condensation et sous-refroidissement à la pression mesurée. La ligne verte représente un "
         "échangeur propre aux mêmes conditions de bulbe humide : l'écart vertical traduit la dérive de la HP.")

# ------------------------------------------------------------------ 4. chiffrage
with onglets[3]:
    nom_periode = st.radio("Période", list(gr.FENETRES), index=5, horizontal=True, key="periode_bilan")
    periode = gr.fenetre(analyse, pd.Timestamp(instant_choisi), nom_periode)
    bilan = condenseur.bilan(periode)
    html('<div class="finance">'
         + facture("eclair", "Électricité (STEG)", fmt(bilan.cout_elec, 0), "TND", f"{fmt(bilan.energie_kwh, 0)} kWh en excès",
                   c.MARINE)
         + facture("goutte", "Eau (SONEDE)", fmt(bilan.cout_eau, 0), "TND", f"{fmt(bilan.eau_m3, 1)} m³ en excès", c.CIEL)
         + facture("feuille", "Carbone (électricité)", fmt(bilan.co2_kg, 0), "kgCO₂éq",
                   f"{fmt(bilan.credits_t, 2)} tCO₂éq de crédits indicatifs", c.VERT)
         + facture("portefeuille", "Surcoût total", fmt(bilan.cout_total, 0), "TND",
                   f"sur {fmt(bilan.duree_h, 0)} h d'exploitation", c.MARINE, total=True)
         + "</div>")
    gain = condenseur.gain_preventif(periode)
    if gain:
        html(f"""<div class="gain">{icone("ok", 26)}<div><b>Intérêt d'une intervention préventive.</b> Premier
            avertissement le {gain['premier_avertissement']:%d/%m/%Y à %H:%M} ({esc(gain['diagnostic'])}). Intervenir à ce
            moment aurait évité environ <b>{fmt(gain['cout_evitable'], 0)} TND</b>, {fmt(gain['energie_evitable'], 0)} kWh,
            {fmt(gain['eau_evitable'], 1)} m³ d'eau et {fmt(gain['co2_evitable'], 0)} kgCO₂éq.</div></div>""")
    g1, g2 = st.columns([1.6, 1])
    g1.plotly_chart(gr.cumul_surcout(periode), width="stretch")
    g2.plotly_chart(gr.repartition_etats(periode), width="stretch")
    note("ΔP comp = dérive × sensibilité × P comp,nom ; eau excédentaire = purge mesurée au-delà de la purge attendue "
         "au nombre de cycles de consigne ; bilan carbone sur la seule composante électrique.")

# ------------------------------------------------------------------ 5. comparaison
with onglets[4]:
    section("comparer", "Comparaison des jeux de données sur toute leur durée")
    lignes = []
    for nom, df in jeux.items():
        a_s = analyser(df, cle_params)
        b_s = condenseur.bilan(a_s)
        anomalies = a_s.loc[a_s["diagnostic"] != Diagnostic.NOMINAL, "diagnostic"]
        lignes.append({
            "Jeu de données": nom,
            "Diagnostic dominant": anomalies.mode().iat[0] if len(anomalies) else Diagnostic.NOMINAL,
            "Heures en avertissement": int((a_s["s_global"] == 1).sum()),
            "Heures en alarme": int((a_s["s_global"] == 2).sum()),
            "Dérive max (°C)": round(float(a_s["derive"].max()), 2),
            "Énergie en excès (kWh)": round(b_s.energie_kwh),
            "Eau en excès (m³)": round(b_s.eau_m3, 1),
            "Surcoût (TND)": round(b_s.cout_total),
            "kgCO₂éq": round(b_s.co2_kg),
        })
    tableau = pd.DataFrame(lignes)
    st.dataframe(tableau, hide_index=True, width="stretch")
    st.plotly_chart(gr.barres_comparaison(tableau), width="stretch")

# ------------------------------------------------------------------ 6. données et import
with onglets[5]:
    section("fichier", "Fichiers de simulation : un par panne, au format Excel et au format export GTC")
    note("Ces fichiers servent de démonstration et de modèles : on peut les modifier, puis les réimporter via « Fichiers "
         "importés » dans la barre latérale (plusieurs fichiers à la fois).")
    colonnes = st.columns(len(SCENARIOS))
    for col, s in zip(colonnes, SCENARIOS):
        with col:
            html(f'<div class="fichier"><b>{icone("fichier", 16)}{esc(LIBELLES[s])}</b>'
                 f'<span>{esc(DESCRIPTIONS[s])}</span></div>')
            xlsx, csv = DOSSIER_DONNEES / "excel" / f"{FICHIERS[s]}.xlsx", DOSSIER_DONNEES / "gtc" / f"{FICHIERS[s]}.csv"
            if xlsx.exists():
                st.download_button("Excel (.xlsx)", xlsx.read_bytes(), file_name=xlsx.name, key=f"x_{s}", width="stretch")
            if csv.exists():
                st.download_button("GTC (.csv)", csv.read_bytes(), file_name=csv.name, key=f"g_{s}", width="stretch")

    section("info", "Variables attendues")
    st.dataframe(pd.DataFrame([{"Nom court (Excel)": k, "Étiquette GTC": v[0], "Variable": v[1]}
                               for k, v in VARIABLES.items()]), hide_index=True, width="stretch")
    note("En-têtes reconnus avec souplesse (accents, casse, unités). Séparateur « ; », « , » ou tabulation ; virgule "
         "décimale acceptée ; dates « 15/10/2026 08:00 » ou ISO. Une pression relative (en-tête contenant « rel ») est "
         "convertie en absolu.")

    if rapports_import:
        section("import", "Rapport d'import")
        for r in rapports_import:
            if isinstance(r, str):
                st.error(r)
            elif not r.valide:
                st.error(f"{r.nom} : colonnes manquantes – {', '.join(r.manquantes)}")
            else:
                details = [f"{fmt(r.lignes, 0)} lignes ({r.format})"]
                if r.rejetees:
                    details.append(f"{r.rejetees} lignes rejetées (valeurs manquantes ou invalides)")
                if r.ignorees:
                    details.append("colonnes ignorées : " + ", ".join(r.ignorees))
                if r.pression_relative:
                    details.append("pression relative convertie en absolu")
                st.success(f"{r.nom} : " + " · ".join(details))

    section("export", f"Jeu courant : {nom_jeu}")
    e1, e2, e3 = st.columns(3)
    e1.download_button("Mesures au format Excel", vers_excel(mesures, nom_jeu), file_name=f"{nom_jeu}.xlsx", width="stretch")
    e2.download_button("Mesures au format GTC", vers_gtc(mesures), file_name=f"{nom_jeu}.csv", width="stretch")
    e3.download_button("Analyse complète (CSV)", analyse.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=f"analyse_{nom_jeu}.csv", width="stretch")
    st.dataframe(analyse.tail(300), width="stretch", height=360)

html(f'<div style="text-align:center;color:{c.GRIS};font-size:.78rem;margin-top:1.6rem">TUNIFROID · PPP2 · Outil de suivi '
     'énergétique et de maintenance prédictive · phase 1 : condenseur évaporatif</div>')
