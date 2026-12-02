"""Modèle orienté objet des équipements de la centrale (§ 4.3.1 du rapport).

Equipement est la classe de base commune ; seule CondenseurEvaporatif est développée dans
cette première phase. Les futures classes Compresseur, Evaporateur et Pompe hériteront de la
même interface (analyser une série temporelle, produire un diagnostic et un bilan).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
import pandas as pd

from condsys import proprietes as prop
from condsys.parametres import Parametres

NOMINAL, AVERTISSEMENT, ALARME = 0, 1, 2
ETATS = {NOMINAL: "Nominal", AVERTISSEMENT: "Avertissement", ALARME: "Alarme"}

# Variables d'entrée dynamiques attendues dans les fichiers Excel (§ 4.1.1)
COLONNES_MESURES = {
    "horodatage": "Horodatage",
    "P_cond": "Pression de condensation HP (bar abs)",
    "T_ref": "Température de refoulement NH3 (°C)",
    "T_liq": "Température du liquide condensé (°C)",
    "T_s": "Température sèche de l'air (°C)",
    "HR": "Humidité relative de l'air (%)",
    "T_eau": "Température de l'eau du bassin (°C)",
    "Q_appoint": "Débit d'appoint (m³/h)",
    "Q_purge": "Débit de purge (m³/h)",
    "sigma": "Conductivité de l'eau (µS/cm)",
    "P_pulv": "Pression de pulvérisation (bar)",
    "f_vent": "Fréquence des ventilateurs (Hz)",
    "P_vent": "Puissance absorbée ventilateurs (kW)",
    "P_pompe": "Puissance absorbée pompe (kW)",
}


class Diagnostic:
    NOMINAL = "Régime nominal"
    ENTARTRAGE = "Entartrage / encrassement du faisceau"
    HYDRAULIQUE = "Défaut hydraulique"
    AERAULIQUE = "Défaut aéraulique"
    PURGE = "Purge excessive ou fuite d'appoint"
    QUALITE_EAU = "Dérive de la qualité de l'eau"


CAUSES = {
    Diagnostic.NOMINAL: "Fonctionnement normal ; aucune anomalie active, exploitation standard.",
    Diagnostic.ENTARTRAGE: "Dépôts calcaires ou encrassement du faisceau tubulaire : l'approche thermique augmente "
    "progressivement alors que l'arrosage et la ventilation sont normaux.",
    Diagnostic.HYDRAULIQUE: "Buses colmatées, crépine encrassée, niveau bas du bassin ou pompe défaillante : "
    "mouillage partiel des serpentins.",
    Diagnostic.AERAULIQUE: "Courroie détendue, défaut variateur ou moteur, grilles d'admission ou éliminateurs de "
    "gouttelettes colmatés : débit d'air insuffisant.",
    Diagnostic.PURGE: "Vanne à flotteur fuyarde, électrovanne de purge bloquée ouverte ou fuite hydraulique : "
    "surconsommation d'eau sans dérive thermique.",
    Diagnostic.QUALITE_EAU: "Conductivité au-dessus de la consigne : purge de déconcentration insuffisante, risque "
    "d'entartrage à venir.",
}

CHECKLISTS = {
    Diagnostic.NOMINAL: [
        "Poursuivre l'exploitation standard.",
        "Respecter le plan de maintenance préventive (inspection mensuelle des buses et du bassin).",
    ],
    Diagnostic.ENTARTRAGE: [
        "Vérifier le traitement d'eau (dosage, conductivité, réglage de la purge).",
        "Inspecter visuellement le faisceau par les trappes d'accès (dépôts blancs, croûtes).",
        "Planifier un détartrage ou un nettoyage du faisceau tubulaire.",
        "Après intervention, contrôler le retour de l'approche thermique dans la plage nominale.",
    ],
    Diagnostic.HYDRAULIQUE: [
        "Contrôler le niveau du bassin et la vanne à flotteur.",
        "Nettoyer la crépine d'aspiration de la pompe de pulvérisation.",
        "Inspecter et déboucher les buses des rampes de pulvérisation.",
        "Vérifier la pompe (intensité, sens de rotation, garniture) et la pression de refoulement.",
        "Contrôler l'homogénéité du mouillage du faisceau.",
    ],
    Diagnostic.AERAULIQUE: [
        "Contrôler la tension et l'usure des courroies des ventilateurs.",
        "Vérifier le variateur et le moteur (intensité, défauts thermiques).",
        "Nettoyer les grilles d'admission d'air et les éliminateurs de gouttelettes.",
        "Vérifier l'absence d'obstacle ou de recirculation d'air chaud autour de l'appareil.",
    ],
    Diagnostic.PURGE: [
        "Vérifier l'électrovanne de purge (blocage en position ouverte).",
        "Contrôler la vanne à flotteur d'appoint et le trop-plein.",
        "Rechercher les fuites sur le circuit hydraulique et le bassin.",
        "Recalibrer le conductivimètre qui pilote la purge.",
    ],
    Diagnostic.QUALITE_EAU: [
        "Vérifier le réglage et le fonctionnement de la purge de déconcentration.",
        "Contrôler l'étalonnage du conductivimètre.",
        "Vérifier le dosage du traitement anti-tartre.",
    ],
}


def niveau(valeur: np.ndarray, avert: float, alarme: float) -> np.ndarray:
    """0 = nominal, 1 = avertissement, 2 = alarme (seuils au sens « strictement supérieur »)."""
    v = np.asarray(valeur, dtype=float)
    return np.where(v > alarme, ALARME, np.where(v > avert, AVERTISSEMENT, NOMINAL))


@dataclass
class Bilan:
    """Bilan technico-économique et environnemental sur une période (§ 4.2.2)."""

    duree_h: float
    energie_kwh: float
    eau_m3: float
    cout_elec: float
    cout_eau: float
    co2_kg: float

    @property
    def cout_total(self) -> float:
        return self.cout_elec + self.cout_eau

    @property
    def credits_t(self) -> float:
        return self.co2_kg / 1000


class Equipement(ABC):
    """Interface commune à tous les organes de la centrale frigorifique."""

    nom: str = "Équipement"

    def __init__(self, parametres: Parametres | None = None):
        self.p = parametres or Parametres()

    @abstractmethod
    def analyser(self, mesures: pd.DataFrame) -> pd.DataFrame:
        """Calcule indicateurs, états et diagnostic pour chaque pas de temps."""

    @abstractmethod
    def bilan(self, analyse: pd.DataFrame) -> Bilan:
        """Bilan énergétique, financier et carbone sur la période analysée."""


class CondenseurEvaporatif(Equipement):
    """Condenseur évaporatif d'une centrale NH3 (référence : BAC Série V)."""

    nom = "Condenseur évaporatif BAC Série V"

    # ---------------------------------------------------------------- indicateurs
    def analyser(self, mesures: pd.DataFrame) -> pd.DataFrame:
        p = self.p
        df = mesures.copy()

        # Thermodynamique et psychrométrie
        df["T_cond"] = prop.t_saturation(df["P_cond"].to_numpy())
        df["T_bh"] = prop.t_bulbe_humide(df["T_s"].to_numpy(), df["HR"].to_numpy())
        df["dT_app"] = df["T_cond"] - df["T_bh"]
        df["derive"] = np.maximum(0.0, df["dT_app"] - p.dt_app_nom)
        df["dT_sr"] = df["T_cond"] - df["T_liq"]
        df["surchauffe"] = df["T_ref"] - df["T_cond"]

        # Variables auxiliaires rapportées à leur référence
        df["baisse_pulv"] = np.maximum(0.0, (p.p_pulv_nom - df["P_pulv"]) / p.p_pulv_nom * 100)
        p_vent_att = p.p_vent_nom * (df["f_vent"] / p.f_vent_nom) ** 3
        df["P_vent_att"] = p_vent_att
        df["ecart_vent"] = np.maximum(0.0, (p_vent_att - df["P_vent"]) / p_vent_att.clip(lower=0.1) * 100)
        df["exces_sigma"] = np.maximum(0.0, (df["sigma"] - p.sigma_cons) / p.sigma_cons * 100)

        # Bilan d'eau : évaporation = appoint - purge ; purge attendue au nombre de cycles de consigne
        cycles_cons = max(p.sigma_cons / p.sigma_appoint, 1.05)
        q_evap = np.maximum(df["Q_appoint"] - df["Q_purge"], 0.0)
        df["Q_evap"] = q_evap
        df["Q_purge_att"] = q_evap / (cycles_cons - 1)
        df["exces_purge"] = np.maximum(
            0.0, (df["Q_purge"] - df["Q_purge_att"]) / df["Q_purge_att"].clip(lower=1e-3) * 100
        )

        # États de vigilance
        df["s_app"] = niveau(df["dT_app"], p.app_avert, p.app_alarme)
        df["s_derive"] = niveau(df["derive"], p.derive_avert, p.derive_alarme)
        df["s_thermique"] = np.maximum(df["s_app"], df["s_derive"])
        df["s_pulv"] = niveau(df["baisse_pulv"], p.pulv_tolerance, p.pulv_alarme)
        df["s_vent"] = niveau(df["ecart_vent"], p.vent_avert, p.vent_alarme)
        df["s_sigma"] = niveau(df["exces_sigma"], p.sigma_avert, p.sigma_alarme)
        df["s_purge"] = niveau(df["exces_purge"], p.purge_avert, p.purge_alarme)
        df["s_global"] = df[["s_thermique", "s_pulv", "s_vent", "s_sigma", "s_purge"]].max(axis=1)

        df["diagnostic"] = self._arbre_de_decision(df)

        # Évaluation énergétique, financière et environnementale par pas de temps
        dt_h = self.pas_de_temps_h(df)
        df["dP_comp_pct"] = df["derive"] * p.sensibilite
        df["dP_comp_kw"] = p.p_comp_nom * df["dP_comp_pct"] / 100
        df["dE_kwh"] = df["dP_comp_kw"] * dt_h
        df["dV_m3"] = np.maximum(0.0, df["Q_purge"] - df["Q_purge_att"]) * dt_h
        df["cout_elec"] = df["dE_kwh"] * p.c_steg
        df["cout_eau"] = df["dV_m3"] * p.c_sonede
        df["surcout"] = df["cout_elec"] + df["cout_eau"]
        df["surcout_h"] = df["surcout"] / dt_h
        df["co2_kg"] = df["dE_kwh"] * p.f_co2
        return df

    @staticmethod
    def _arbre_de_decision(df: pd.DataFrame) -> np.ndarray:
        """Arbre de décision du § 4.2.1 : croise l'état thermique avec les variables auxiliaires."""
        therm = df["s_thermique"].to_numpy()
        pulv, vent = df["s_pulv"].to_numpy(), df["s_vent"].to_numpy()
        purge, sigma = df["s_purge"].to_numpy(), df["s_sigma"].to_numpy()
        conditions = [
            (pulv >= AVERTISSEMENT) & ((therm >= AVERTISSEMENT) | (pulv == ALARME)),
            (vent >= AVERTISSEMENT) & ((therm >= AVERTISSEMENT) | (vent == ALARME)),
            therm >= AVERTISSEMENT,
            purge >= AVERTISSEMENT,
            sigma >= AVERTISSEMENT,
        ]
        choix = [Diagnostic.HYDRAULIQUE, Diagnostic.AERAULIQUE, Diagnostic.ENTARTRAGE, Diagnostic.PURGE,
                 Diagnostic.QUALITE_EAU]
        return np.select(conditions, choix, default=Diagnostic.NOMINAL)

    # ---------------------------------------------------------------- bilans
    @staticmethod
    def pas_de_temps_h(df: pd.DataFrame) -> float:
        if len(df) < 2:
            return 1.0
        return float(df["horodatage"].diff().median().total_seconds() / 3600)

    def bilan(self, analyse: pd.DataFrame) -> Bilan:
        return Bilan(
            duree_h=len(analyse) * self.pas_de_temps_h(analyse),
            energie_kwh=float(analyse["dE_kwh"].sum()),
            eau_m3=float(analyse["dV_m3"].sum()),
            cout_elec=float(analyse["cout_elec"].sum()),
            cout_eau=float(analyse["cout_eau"].sum()),
            co2_kg=float(analyse["co2_kg"].sum()),
        )

    def gain_preventif(self, analyse: pd.DataFrame) -> dict | None:
        """Gain d'une intervention dès le premier avertissement, par rapport à la dérive prolongée.

        Hypothèse : l'intervention (nettoyage, détartrage, réglage) ramène l'équipement à son état
        de référence, donc supprime les surconsommations qui suivent le premier avertissement.
        """
        alertes = analyse.index[analyse["s_global"] >= AVERTISSEMENT]
        if len(alertes) == 0:
            return None
        debut = alertes[0]
        apres = analyse.loc[debut:]
        b = self.bilan(apres)
        return {
            "premier_avertissement": analyse.loc[debut, "horodatage"],
            "diagnostic": analyse.loc[debut, "diagnostic"],
            "cout_evitable": b.cout_total,
            "energie_evitable": b.energie_kwh,
            "eau_evitable": b.eau_m3,
            "co2_evitable": b.co2_kg,
        }

    # ---------------------------------------------------------------- cycle côté condenseur
    @staticmethod
    def points_mollier(ligne: pd.Series) -> dict:
        """Points du condenseur sur le diagramme de Mollier : entrée vapeur, vapeur saturée,
        liquide saturé et sortie liquide sous-refroidi, à la pression de condensation mesurée."""
        p_c = float(ligne["P_cond"])
        h_l, h_v = prop.enthalpies_saturation(p_c)
        try:
            h_entree = prop.enthalpie(p_c, float(ligne["T_ref"]))
        except ValueError:
            h_entree = h_v
        try:
            h_sortie = prop.enthalpie(p_c, float(ligne["T_liq"])) if ligne["dT_sr"] > 0.05 else h_l
        except ValueError:
            h_sortie = h_l
        return {"p": p_c, "h_entree": h_entree, "h_vap": h_v, "h_liq": h_l, "h_sortie": h_sortie}
