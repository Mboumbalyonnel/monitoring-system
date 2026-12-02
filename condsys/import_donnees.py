"""Import des séries temporelles : classeurs Excel (.xlsx) et exports de GTC (.csv).

Les en-têtes sont reconnus avec souplesse : noms de l'outil (P_cond…), étiquettes GTC
(CE1_HP_BAR_ABS…) ou libellés en français, sans tenir compte des accents, de la casse ni des
unités. Séparateur « ; », « , » ou tabulation, virgule décimale acceptée, dates françaises.
Une pression relative (en-tête contenant « rel ») est convertie en pression absolue.
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

P_ATM = 1.01325  # bar

# Nom canonique -> (étiquette GTC exportée, libellé, alias reconnus)
VARIABLES: dict[str, tuple[str, str, list[str]]] = {
    "horodatage": ("Date/Heure", "Horodatage", ["date_heure", "date", "datetime", "timestamp", "temps", "heure"]),
    "P_cond": ("CE1_HP_BAR_ABS", "Pression de condensation HP (bar abs)",
               ["hp", "hp_bar", "hp_bar_abs", "p_cond", "pression_condensation", "haute_pression", "hp_bar_rel", "hp_rel"]),
    "T_ref": ("CE1_T_REFOUL_C", "Température de refoulement NH3 (°C)",
              ["t_ref", "t_refoulement", "temperature_refoulement", "t_entree_vapeur"]),
    "T_liq": ("CE1_T_LIQ_C", "Température du liquide condensé (°C)",
              ["t_liq", "t_liquide", "temperature_liquide", "t_sortie_liquide"]),
    "T_s": ("EXT_T_SECHE_C", "Température sèche de l'air (°C)",
            ["t_s", "t_sec", "t_sec_c", "t_seche", "temperature_seche", "t_ext", "t_ext_sec_c"]),
    "HR": ("EXT_HR_PCT", "Humidité relative de l'air (%)", ["hr", "hr_pct", "humidite", "humidite_relative", "hr_ext_pct"]),
    "T_eau": ("CE1_T_BASSIN_C", "Température de l'eau du bassin (°C)", ["t_eau", "t_bassin", "temperature_bassin"]),
    "Q_appoint": ("CE1_Q_APPOINT_M3H", "Débit d'appoint (m³/h)", ["q_appoint", "debit_appoint", "debit_appoint_m3h", "appoint"]),
    "Q_purge": ("CE1_Q_PURGE_M3H", "Débit de purge (m³/h)", ["q_purge", "debit_purge", "debit_purge_m3h", "purge"]),
    "sigma": ("CE1_CONDUCTIVITE_USCM", "Conductivité de l'eau (µS/cm)",
              ["sigma", "conductivite", "conductivite_uscm", "cond"]),
    "P_pulv": ("CE1_P_PULV_BAR", "Pression de pulvérisation (bar)", ["p_pulv", "p_buses", "p_buses_bar", "pression_pulverisation"]),
    "f_vent": ("CE1_F_VENT_HZ", "Fréquence des ventilateurs (Hz)", ["f_vent", "frequence_ventilateurs", "f_ventilateur", "vitesse_vent"]),
    "P_vent": ("CE1_P_VENT_KW", "Puissance absorbée ventilateurs (kW)", ["p_vent", "puissance_ventilateurs", "p_ventilateurs"]),
    "P_pompe": ("CE1_P_POMPE_KW", "Puissance absorbée pompe (kW)", ["p_pompe", "puissance_pompe"]),
}
OBLIGATOIRES = list(VARIABLES)


def normaliser(s) -> str:
    s = unicodedata.normalize("NFD", str(s).replace("µ", "u")).encode("ascii", "ignore").decode()
    s = re.sub(r"\(.*?\)", "", s)  # unités entre parenthèses
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def cle(s) -> str:
    """Clé de comparaison : sans préfixe d'équipement (CE1_, CE2_, EXT_) ni mention abs/rel."""
    mots = normaliser(s).split("_")
    if mots and re.fullmatch(r"ce\d*|ext", mots[0]) and len(mots) > 1:
        mots = mots[1:]
    return "_".join(m for m in mots if m not in ("abs", "rel", "absolue", "relative"))


_ALIAS = {}
for _nom, (_gtc, _lib, _alias) in VARIABLES.items():
    for a in [_nom, _gtc, _lib, *_alias]:
        _ALIAS[cle(a)] = _nom


@dataclass
class RapportImport:
    nom: str
    lignes: int = 0
    rejetees: int = 0
    manquantes: list[str] = field(default_factory=list)
    ignorees: list[str] = field(default_factory=list)
    pression_relative: bool = False
    format: str = ""

    @property
    def valide(self) -> bool:
        return not self.manquantes and self.lignes > 0


def _vers_nombres(serie: pd.Series) -> pd.Series:
    if serie.dtype.kind in "if":
        return serie.astype(float)
    texte = serie.astype(str).str.replace(" ", "", regex=False).str.replace(" ", "", regex=False)
    return pd.to_numeric(texte.str.replace(",", ".", regex=False), errors="coerce")


def preparer(brut: pd.DataFrame, nom: str, format_: str) -> tuple[pd.DataFrame | None, RapportImport]:
    """Renomme les colonnes reconnues, convertit les types et contrôle la complétude."""
    rapport = RapportImport(nom=nom, format=format_)
    renommage, vues = {}, set()
    for col in brut.columns:
        cible = _ALIAS.get(cle(col))
        if cible and cible not in vues:
            renommage[col] = cible
            vues.add(cible)
            if cible == "P_cond" and "rel" in normaliser(col).split("_"):
                rapport.pression_relative = True
        else:
            rapport.ignorees.append(str(col))
    df = brut.rename(columns=renommage)[list(renommage.values())]
    rapport.manquantes = [VARIABLES[v][1] for v in OBLIGATOIRES if v not in df.columns]
    if rapport.manquantes:
        return None, rapport

    df["horodatage"] = pd.to_datetime(df["horodatage"], dayfirst=True, errors="coerce")
    for col in OBLIGATOIRES[1:]:
        df[col] = _vers_nombres(df[col])
    if rapport.pression_relative:
        df["P_cond"] = df["P_cond"] + P_ATM
    avant = len(df)
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=OBLIGATOIRES)
    df = df[(df["P_cond"] > 1) & (df["HR"].between(0, 100))]
    df = df.sort_values("horodatage").drop_duplicates("horodatage").reset_index(drop=True)
    rapport.rejetees, rapport.lignes = avant - len(df), len(df)
    return (df if rapport.lignes else None), rapport


def _lire_csv(contenu: bytes) -> pd.DataFrame:
    for codage in ("utf-8-sig", "cp1252"):
        try:
            texte = contenu.decode(codage)
            break
        except UnicodeDecodeError:
            continue
    entete = texte.splitlines()[0] if texte else ""
    sep = max([";", "\t", ","], key=entete.count)
    return pd.read_csv(io.StringIO(texte), sep=sep, dtype=str)


def lire_fichier(nom: str, contenu: bytes) -> list[tuple[str, pd.DataFrame | None, RapportImport]]:
    """Un fichier peut contenir plusieurs jeux (une feuille Excel par jeu)."""
    base = re.sub(r"\.(xlsx|xlsm|xls|csv|txt)$", "", nom, flags=re.I)
    if nom.lower().endswith((".xlsx", ".xlsm", ".xls")):
        feuilles = pd.read_excel(io.BytesIO(contenu), sheet_name=None)
        sortie = []
        for feuille, brut in feuilles.items():
            libelle = base if len(feuilles) == 1 else f"{base} · {feuille}"
            sortie.append((libelle, *preparer(brut, libelle, "Excel")))
        return sortie
    libelle = base
    return [(libelle, *preparer(_lire_csv(contenu), libelle, "GTC (.csv)"))]


def vers_gtc(df: pd.DataFrame) -> bytes:
    """Export au format GTC : étiquettes CE1_…, séparateur « ; », virgule décimale, date française."""
    sortie = df[OBLIGATOIRES].copy()
    sortie["horodatage"] = sortie["horodatage"].dt.strftime("%d/%m/%Y %H:%M")
    sortie = sortie.rename(columns={k: v[0] for k, v in VARIABLES.items()})
    return sortie.to_csv(sep=";", decimal=",", index=False).encode("utf-8-sig")


def vers_excel(df: pd.DataFrame, feuille: str = "Mesures") -> bytes:
    tampon = io.BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as xl:
        df[OBLIGATOIRES].to_excel(xl, sheet_name=feuille[:31], index=False)
    return tampon.getvalue()
