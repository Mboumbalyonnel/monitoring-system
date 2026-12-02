# Suivi énergétique et maintenance prédictive – Condenseur évaporatif (TUNIFROID · PPP2)

Outil de supervision d'un condenseur évaporatif (référence BAC Série V) d'une centrale frigorifique à
l'ammoniac (NH₃ / R717). Il met en œuvre le chapitre 4 du rapport.

## Lancer

Double-cliquer sur `lancer.bat`, ou :

```powershell
.venv\Scripts\streamlit run app.py      # http://localhost:8501
```

Fichiers de simulation, un par panne, en deux formats : `data/excel/NN_panne.xlsx` et `data/gtc/NN_panne.csv`
(export GTC : étiquettes `CE1_…`, séparateur `;`, virgule décimale). Pour les régénérer : `.venv\Scripts\python generer_donnees.py`.

Dans la barre latérale, « Fichiers importés (Excel / GTC) » accepte plusieurs fichiers à la fois ; les en-têtes sont
reconnus avec souplesse (nom court, étiquette GTC ou libellé, préfixes CE1_/EXT_, pression relative convertie).

**Charte** : logo et couleurs TUNIFROID (marine #0A365C, rouge #DE0C15) ; `assets/logo_tunifroid.png`.

## Organisation du code

| Fichier | Rôle (section du rapport) |
|---|---|
| `condsys/proprietes.py` | Propriétés NH₃ (CoolProp) et bulbe humide (corrélation de Stull) – § 1.2 à 1.4 |
| `condsys/parametres.py` | Paramètres nominaux, seuils, tarifs STEG/SONEDE, facteur CO₂ – tous réglables – § 4.1.1, 4.1.3 |
| `condsys/equipements.py` | Classe de base `Equipement` et classe `CondenseurEvaporatif` : ΔT app, dérive, états, arbre de diagnostic, bilans, gain préventif – § 4.1.2, 4.2 |
| `condsys/import_donnees.py` | Import des classeurs Excel et des exports GTC, export aux deux formats |
| `condsys/interface.py` | Thème TUNIFROID et composants (bandeau d'état, cartes, icônes) |
| `condsys/donnees.py` | Séries temporelles multi-scénarios (.xlsx) : nominal, entartrage, défaut hydraulique, défaut aéraulique, purge excessive – § 4.3.1 |
| `condsys/synoptique.py` | Synoptique SVG animé, zones colorées selon le diagnostic – § 4.3.2 |
| `condsys/graphiques.py` | Courbes multi-horizons, diagramme de Mollier côté condenseur, bilans (Plotly) – § 4.3.2 |
| `condsys/charte.py` | Charte graphique TUNIFROID (bleu industriel ; vert/orange/rouge réservés aux états) |
| `app.py` | Interface Streamlit |

## Format des données (.xlsx)

Une feuille par scénario, une ligne par pas de temps, colonnes :

`horodatage, P_cond (bar abs), T_ref, T_liq, T_s (°C), HR (%), T_eau (°C), Q_appoint, Q_purge (m³/h), sigma (µS/cm), P_pulv (bar), f_vent (Hz), P_vent, P_pompe (kW)`

## Hypothèses de calcul

- T_cond = température de saturation de NH₃ à la pression mesurée (CoolProp).
- T_bh : corrélation de Stull (écart < 0,3 °C avec le calcul psychrométrique complet entre 5 et 99 % HR).
- ΔT app = T_cond − T_bh ; dérive = max(0, ΔT app − ΔT app,nom).
- ΔP comp (%) = dérive × sensibilité (2,5 %/°C par défaut) ; ΔP comp (kW) = P comp,nom × ΔP comp / 100.
- Ventilation : écart entre la puissance mesurée et la puissance attendue P vent,nom × (f / f nom)³ (courroie qui patine, débit d'air réduit).
- Eau : évaporation = appoint − purge ; purge attendue = évaporation / (cycles − 1), avec cycles = σ consigne / σ appoint ; l'excès de purge est compté comme eau perdue.
- Bilan carbone sur la seule composante électrique (facteur du mix tunisien, réglable).
- Gain préventif : surcoûts évités si l'équipement avait été remis en état dès le premier avertissement.
