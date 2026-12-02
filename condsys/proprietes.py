"""Propriétés thermodynamiques de l'ammoniac (NH3 / R717) et psychrométrie de l'air humide.

- Ammoniac : bibliothèque CoolProp (équation d'état de référence de l'ammoniac).
- Bulbe humide : corrélation de Stull (2011), valable de -20 à 50 °C et de 5 à 99 % HR,
  écart inférieur à 0,3 °C avec le calcul psychrométrique complet ; vectorisée pour traiter
  rapidement des séries temporelles d'un an au pas horaire.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from CoolProp.CoolProp import PropsSI

FLUIDE = "Ammonia"
KELVIN = 273.15
T_CRITIQUE_C = PropsSI("Tcrit", FLUIDE) - KELVIN  # environ 132,3 °C


def t_saturation(p_bar_abs: np.ndarray | float) -> np.ndarray:
    """Température de saturation de l'ammoniac (°C) à partir de la pression absolue (bar)."""
    p = np.asarray(p_bar_abs, dtype=float) * 1e5
    return PropsSI("T", "P", p, "Q", 0, FLUIDE) - KELVIN


def p_saturation(t_c: np.ndarray | float) -> np.ndarray:
    """Pression de saturation absolue de l'ammoniac (bar) à partir de la température (°C)."""
    t = np.asarray(t_c, dtype=float) + KELVIN
    return PropsSI("P", "T", t, "Q", 0, FLUIDE) / 1e5


def enthalpie(p_bar_abs: float, t_c: float) -> float:
    """Enthalpie massique (kJ/kg) de l'ammoniac monophasique à (P, T)."""
    return PropsSI("H", "P", p_bar_abs * 1e5, "T", t_c + KELVIN, FLUIDE) / 1e3


def enthalpies_saturation(p_bar_abs: float) -> tuple[float, float]:
    """Enthalpies (kJ/kg) du liquide saturé et de la vapeur saturée à la pression donnée."""
    p = p_bar_abs * 1e5
    return PropsSI("H", "P", p, "Q", 0, FLUIDE) / 1e3, PropsSI("H", "P", p, "Q", 1, FLUIDE) / 1e3


@lru_cache(maxsize=1)
def cloche_saturation() -> pd.DataFrame:
    """Courbe de saturation (cloche) pour le diagramme de Mollier : T, P, h liquide, h vapeur."""
    t = np.linspace(-50, T_CRITIQUE_C - 0.3, 200)
    tk = t + KELVIN
    return pd.DataFrame(
        {
            "t": t,
            "p": PropsSI("P", "T", tk, "Q", 0, FLUIDE) / 1e5,
            "h_liq": PropsSI("H", "T", tk, "Q", 0, FLUIDE) / 1e3,
            "h_vap": PropsSI("H", "T", tk, "Q", 1, FLUIDE) / 1e3,
        }
    )


def isothermes(temperatures: list[float], p_min: float = 0.5, p_max: float = 80.0) -> dict[float, pd.DataFrame]:
    """Isothermes dans les domaines liquide, diphasique et vapeur, pour l'habillage du diagramme."""
    sortie = {}
    for t in temperatures:
        p_sat = float(p_saturation(t)) if t < T_CRITIQUE_C else None
        pressions = np.geomspace(p_min, p_max, 120)
        h = []
        for p in pressions:
            if p_sat is not None and abs(p - p_sat) / p_sat < 1e-3:
                h.append(np.nan)
                continue
            try:
                h.append(enthalpie(p, t))
            except ValueError:
                h.append(np.nan)
        df = pd.DataFrame({"p": pressions, "h": h})
        if p_sat is not None:  # palier de changement d'état (horizontal à P_sat)
            h_l, h_v = enthalpies_saturation(p_sat)
            df = pd.concat([df, pd.DataFrame({"p": [p_sat, p_sat], "h": [h_l, h_v]})])
        sortie[t] = df.sort_values("h").dropna()
    return sortie


def t_bulbe_humide(t_seche: np.ndarray | float, hr_pct: np.ndarray | float) -> np.ndarray:
    """Température de bulbe humide (°C), corrélation de Stull (2011)."""
    t = np.asarray(t_seche, dtype=float)
    rh = np.clip(np.asarray(hr_pct, dtype=float), 5, 99)
    return (
        t * np.arctan(0.151977 * np.sqrt(rh + 8.313659))
        + np.arctan(t + rh)
        - np.arctan(rh - 1.676331)
        + 0.00391838 * rh**1.5 * np.arctan(0.023101 * rh)
        - 4.686035
    )
