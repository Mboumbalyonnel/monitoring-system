"""Paramètres réglables de l'outil (§ 4.1.1 et 4.1.3 du rapport).

Tous ces paramètres sont modifiables dans l'interface web ; les valeurs ci-dessous sont les
valeurs par défaut de l'étude. Toute modification relance automatiquement l'analyse.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields


@dataclass
class Parametres:
    # --- Machine et état de référence --------------------------------------------------
    p_comp_nom: float = 450.0          # kW, puissance nominale des compresseurs
    dt_app_nom: float = 4.0            # °C, approche thermique de l'échangeur propre
    sensibilite: float = 2.5           # % de puissance compresseur par °C de dérive
    p_pulv_nom: float = 1.2            # bar, pression de pulvérisation nominale
    f_vent_nom: float = 50.0           # Hz, fréquence nominale des ventilateurs
    p_vent_nom: float = 22.0           # kW, puissance des ventilateurs à f_vent_nom
    sigma_cons: float = 2400.0         # µS/cm, consigne de conductivité (purge de déconcentration)
    sigma_appoint: float = 800.0       # µS/cm, conductivité de l'eau d'appoint

    # --- Seuils de vigilance (avertissement / alarme) ------------------------------------
    app_avert: float = 5.5             # °C
    app_alarme: float = 7.0            # °C
    derive_avert: float = 1.5          # °C
    derive_alarme: float = 3.0         # °C
    pulv_tolerance: float = 10.0       # % de baisse toléré (plage nominale ± 10 %)
    pulv_alarme: float = 25.0          # % de baisse déclenchant l'alarme
    vent_avert: float = 15.0           # % d'écart de puissance ventilateur (débit d'air)
    vent_alarme: float = 30.0          # %
    sigma_avert: float = 15.0          # % au-dessus de la consigne
    sigma_alarme: float = 35.0         # %
    purge_avert: float = 30.0          # % d'excès de purge / appoint par rapport à l'attendu
    purge_alarme: float = 80.0         # %

    # --- Contexte tarifaire et environnemental (Tunisie) ---------------------------------
    c_steg: float = 0.350              # TND/kWh, électricité industrielle STEG
    c_sonede: float = 1.250            # TND/m³, eau industrielle SONEDE
    f_co2: float = 0.48                # kgCO2éq/kWh, mix électrique tunisien

    def en_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def depuis_dict(cls, valeurs: dict) -> "Parametres":
        noms = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in valeurs.items() if k in noms})


# Libellés, unités et bornes des curseurs de l'interface : (libellé, unité, min, max, pas)
DEFINITIONS: dict[str, tuple[str, str, float, float, float]] = {
    "p_comp_nom": ("Puissance nominale compresseurs", "kW", 50.0, 3000.0, 10.0),
    "dt_app_nom": ("Approche thermique nominale (échangeur propre)", "°C", 2.0, 8.0, 0.1),
    "sensibilite": ("Sensibilité électrique", "% / °C", 1.0, 4.0, 0.1),
    "p_pulv_nom": ("Pression de pulvérisation nominale", "bar", 0.3, 3.0, 0.05),
    "f_vent_nom": ("Fréquence nominale ventilateurs", "Hz", 25.0, 60.0, 1.0),
    "p_vent_nom": ("Puissance ventilateurs à fréquence nominale", "kW", 2.0, 150.0, 0.5),
    "sigma_cons": ("Consigne de conductivité", "µS/cm", 800.0, 5000.0, 50.0),
    "sigma_appoint": ("Conductivité de l'eau d'appoint", "µS/cm", 100.0, 2000.0, 50.0),
    "app_avert": ("Approche : seuil d'avertissement", "°C", 3.0, 12.0, 0.1),
    "app_alarme": ("Approche : seuil d'alarme", "°C", 3.0, 15.0, 0.1),
    "derive_avert": ("Dérive : seuil d'avertissement", "°C", 0.2, 6.0, 0.1),
    "derive_alarme": ("Dérive : seuil d'alarme", "°C", 0.5, 10.0, 0.1),
    "pulv_tolerance": ("Pulvérisation : baisse tolérée", "%", 2.0, 40.0, 1.0),
    "pulv_alarme": ("Pulvérisation : baisse d'alarme", "%", 5.0, 80.0, 1.0),
    "vent_avert": ("Ventilation : écart d'avertissement", "%", 2.0, 50.0, 1.0),
    "vent_alarme": ("Ventilation : écart d'alarme", "%", 5.0, 80.0, 1.0),
    "sigma_avert": ("Conductivité : dépassement d'avertissement", "%", 2.0, 80.0, 1.0),
    "sigma_alarme": ("Conductivité : dépassement d'alarme", "%", 5.0, 150.0, 1.0),
    "purge_avert": ("Purge/appoint : excès d'avertissement", "%", 5.0, 200.0, 5.0),
    "purge_alarme": ("Purge/appoint : excès d'alarme", "%", 10.0, 400.0, 5.0),
    "c_steg": ("Tarif électricité STEG", "TND/kWh", 0.05, 1.5, 0.005),
    "c_sonede": ("Tarif eau SONEDE", "TND/m³", 0.1, 5.0, 0.05),
    "f_co2": ("Facteur d'émission du mix électrique", "kgCO₂éq/kWh", 0.1, 1.2, 0.01),
}

GROUPES = {
    "Machine et référence": ["p_comp_nom", "dt_app_nom", "sensibilite", "p_pulv_nom", "f_vent_nom", "p_vent_nom",
                             "sigma_cons", "sigma_appoint"],
    "Seuils et règles de décision": ["app_avert", "app_alarme", "derive_avert", "derive_alarme", "pulv_tolerance",
                                     "pulv_alarme", "vent_avert", "vent_alarme", "sigma_avert", "sigma_alarme",
                                     "purge_avert", "purge_alarme"],
    "Tarifs et environnement": ["c_steg", "c_sonede", "f_co2"],
}
