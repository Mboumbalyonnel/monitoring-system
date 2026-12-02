"""Séries temporelles multi-scénarios simulant les capteurs GTC/automates (§ 4.3.1).

Un an au pas horaire, climat de Soliman (Tunisie), centrale NH3 d'eau glacée. Chaque scénario
part du régime nominal puis introduit une dégradation progressive :
  - Nominal : aucune dérive ;
  - Entartrage : résistance thermique croissante, purge insuffisante (conductivité en hausse) ;
  - Défaut hydraulique : colmatage des buses / crépine, baisse de la pression de pulvérisation ;
  - Défaut aéraulique : courroie qui patine, puissance ventilateur et débit d'air en baisse ;
  - Purge excessive : électrovanne de purge bloquée ouverte, surconsommation d'eau.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from condsys import proprietes as prop
from condsys.parametres import Parametres

SCENARIOS = ["Nominal", "Entartrage", "Defaut hydraulique", "Defaut aeraulique", "Purge excessive"]
LIBELLES = {
    "Nominal": "Régime nominal",
    "Entartrage": "Entartrage progressif",
    "Defaut hydraulique": "Défaut hydraulique",
    "Defaut aeraulique": "Défaut aéraulique",
    "Purge excessive": "Purge excessive",
}
# Fichier de démonstration (un par panne), au format Excel et au format export GTC
FICHIERS = {
    "Nominal": "01_regime_nominal",
    "Entartrage": "02_entartrage",
    "Defaut hydraulique": "03_defaut_hydraulique",
    "Defaut aeraulique": "04_defaut_aeraulique",
    "Purge excessive": "05_purge_excessive",
}
DESCRIPTIONS = {
    "Nominal": "Fonctionnement sain toute l'année : référence de comparaison.",
    "Entartrage": "Dépôts calcaires progressifs à partir de mars, purge insuffisante : la conductivité puis "
                  "l'approche thermique augmentent lentement.",
    "Defaut hydraulique": "Colmatage des buses et de la crépine à partir de juillet : la pression de pulvérisation "
                          "chute et le faisceau est mal mouillé.",
    "Defaut aeraulique": "Courroie de ventilateur qui patine à partir de juin : la puissance absorbée et le débit "
                         "d'air baissent.",
    "Purge excessive": "Électrovanne de purge bloquée ouverte fin avril : l'eau est gaspillée sans dérive "
                       "thermique.",
}

Q_REJET_NOM_KW = 2200.0  # puissance thermique rejetée à pleine charge (évaporateur + compression)
L_V = 2430.0              # kJ/kg, chaleur latente de vaporisation de l'eau vers 30 °C


def _rampe(jours: np.ndarray, debut: float, duree: float, exposant: float = 1.0) -> np.ndarray:
    """Progression de 0 (avant `debut`) à 1 (après `debut + duree`)."""
    return np.clip((jours - debut) / duree, 0, 1) ** exposant


def _bruit_correle(n: int, ecart_type: float, rng: np.random.Generator, rho: float = 0.9) -> np.ndarray:
    """Bruit AR(1) : variations lentes et réalistes plutôt que du bruit blanc."""
    e = rng.normal(0, ecart_type * np.sqrt(1 - rho**2), n)
    x = np.empty(n)
    x[0] = rng.normal(0, ecart_type)
    for i in range(1, n):
        x[i] = rho * x[i - 1] + e[i]
    return x


def simuler(scenario: str, debut: str = "2026-01-01", jours: int = 365, graine: int = 42) -> pd.DataFrame:
    p = Parametres()
    rng = np.random.default_rng(graine)
    t = pd.date_range(debut, periods=jours * 24, freq="h")
    n = len(t)
    j = np.arange(n) / 24                       # jours écoulés
    doy = t.dayofyear.to_numpy()
    h = t.hour.to_numpy()

    # --- Climat (Soliman) -------------------------------------------------------------
    saison = np.sin(2 * np.pi * (doy - 110) / 365)
    journee = np.sin(2 * np.pi * (h - 9) / 24)
    t_s = 19 + 8 * saison + 5 * journee + _bruit_correle(n, 1.5, rng)
    hr = np.clip(68 - 6 * saison - 15 * journee + _bruit_correle(n, 6, rng), 20, 98)
    t_bh = prop.t_bulbe_humide(t_s, hr)

    # --- Charge frigorifique de l'usine -----------------------------------------------
    week_end = t.dayofweek.to_numpy() >= 5
    charge = np.clip(0.78 + 0.12 * np.sin(2 * np.pi * (h - 8) / 24) - 0.15 * week_end + 0.05 * saison
                     + _bruit_correle(n, 0.03, rng), 0.4, 1.0)

    # --- Dégradations selon le scénario -----------------------------------------------
    sup_app = np.zeros(n)          # supplément d'approche thermique (°C)
    baisse_pulv = np.zeros(n)      # % de baisse de la pression de pulvérisation
    deficit_air = np.zeros(n)      # % de puissance ventilateur perdue (glissement de courroie)
    facteur_purge = np.ones(n)     # multiplicateur du débit de purge
    sigma_cible = np.full(n, p.sigma_cons)

    if scenario == "Entartrage":
        prog = _rampe(j, 60, 300, 1.4)
        sup_app = 4.8 * prog
        sigma_cible = p.sigma_cons * (1 + 0.55 * _rampe(j, 45, 200))
    elif scenario == "Defaut hydraulique":
        baisse_pulv = 42 * _rampe(j, 200, 70, 1.2)
        sup_app = 0.13 * np.maximum(baisse_pulv - 5, 0)
    elif scenario == "Defaut aeraulique":
        deficit_air = 42 * _rampe(j, 150, 100, 1.1)
        sup_app = 0.11 * deficit_air
    elif scenario == "Purge excessive":
        facteur_purge = 1 + 2.6 * _rampe(j, 120, 3)

    # --- Circuit NH3 ------------------------------------------------------------------
    approche = 3.1 + 1.2 * charge + sup_app + _bruit_correle(n, 0.25, rng, rho=0.7)
    t_cond = t_bh + approche
    p_cond = prop.p_saturation(t_cond) + rng.normal(0, 0.04, n)
    t_ref = t_cond + 45 + 25 * charge + rng.normal(0, 1.5, n)
    t_liq = t_cond - np.clip(1.6 + rng.normal(0, 0.4, n), 0.2, None)

    # --- Circuit d'eau ----------------------------------------------------------------
    q_rejet = Q_REJET_NOM_KW * charge * (1 + 0.025 * sup_app)          # kW
    q_evap = q_rejet * 3600 / L_V / 1000                                # m³/h
    sigma = sigma_cible / np.where(facteur_purge > 1, facteur_purge * 0.8, 1) + _bruit_correle(n, 60, rng)
    cycles = np.maximum(sigma_cible / p.sigma_appoint, 1.2)
    q_purge = q_evap / (cycles - 1) * facteur_purge * (1 + rng.normal(0, 0.03, n))
    q_appoint = q_evap + q_purge + 0.02 * charge
    t_eau = t_bh + 0.45 * approche + rng.normal(0, 0.3, n)
    p_pulv = p.p_pulv_nom * (1 - baisse_pulv / 100) + rng.normal(0, 0.015, n)
    p_pompe = 5.5 * (1 - 0.35 * baisse_pulv / 100) + rng.normal(0, 0.08, n)

    # --- Ventilation (régulation de la HP par variateur) ---------------------------------
    demande = 0.55 + 0.5 * (charge - 0.5) + 0.02 * (t_bh - 15) + 0.08 * sup_app
    f_vent = np.clip(p.f_vent_nom * np.clip(demande, 0.4, 1.0) + rng.normal(0, 0.4, n), 15, p.f_vent_nom)
    p_vent = p.p_vent_nom * (f_vent / p.f_vent_nom) ** 3 * (1 - deficit_air / 100) * (1 + rng.normal(0, 0.02, n))

    return pd.DataFrame(
        {
            "horodatage": t,
            "P_cond": p_cond.round(3),
            "T_ref": t_ref.round(2),
            "T_liq": t_liq.round(2),
            "T_s": t_s.round(2),
            "HR": hr.round(1),
            "T_eau": t_eau.round(2),
            "Q_appoint": q_appoint.round(3),
            "Q_purge": q_purge.round(3),
            "sigma": sigma.round(0),
            "P_pulv": p_pulv.round(3),
            "f_vent": f_vent.round(2),
            "P_vent": p_vent.round(2),
            "P_pompe": p_pompe.round(2),
        }
    )


def generer_fichiers(dossier: Path) -> None:
    """Écrit un fichier par panne : data/excel/NN_nom.xlsx et data/gtc/NN_nom.csv (export GTC)."""
    from condsys.import_donnees import vers_excel, vers_gtc

    (dossier / "excel").mkdir(parents=True, exist_ok=True)
    (dossier / "gtc").mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(SCENARIOS):
        df = simuler(s, graine=42 + i)
        (dossier / "excel" / f"{FICHIERS[s]}.xlsx").write_bytes(vers_excel(df, LIBELLES[s]))
        (dossier / "gtc" / f"{FICHIERS[s]}.csv").write_bytes(vers_gtc(df))


def charger_demo(dossier: Path) -> dict[str, pd.DataFrame]:
    """Jeux de démonstration, lus depuis les exports GTC (plus rapides à lire que les classeurs)."""
    from condsys.import_donnees import lire_fichier

    if not all((dossier / "gtc" / f"{f}.csv").exists() for f in FICHIERS.values()):
        generer_fichiers(dossier)
    jeux = {}
    for s in SCENARIOS:
        chemin = dossier / "gtc" / f"{FICHIERS[s]}.csv"
        _, df, rapport = lire_fichier(chemin.name, chemin.read_bytes())[0]
        if df is None:
            raise ValueError(f"Fichier de démonstration illisible : {chemin.name} ({rapport.manquantes})")
        jeux[s] = df
    return jeux
