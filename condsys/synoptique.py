"""Synoptique dynamique du condenseur évaporatif (§ 4.3.2) : SVG animé, trois flux couplés.

Toutes les animations sont pilotées par les mesures de l'instant choisi :
  - panaches de vapeur au-dessus des pare-gouttes : densité selon l'eau évaporée ;
  - pluie sous les buses : nombre de buses actives selon la pression de pulvérisation ;
  - circulation du NH3 dans le serpentin (dégradé vapeur chaude -> liquide), liseré à la couleur d'état ;
  - ventilateur et pompe en rotation (vitesse selon la fréquence et la pression) ; air ascendant ;
  - bassin ondulant, éclaboussures, appoint et purge en mouvement ;
  - halo pulsant autour de la zone en défaut.
"""

from __future__ import annotations

import pandas as pd

from condsys.charte import COULEURS_ETAT, LIBELLES_ETAT, MARINE, NUIT, ROUGE_MARQUE

EAU = "#3FA2E0"
AIR = "#9DB8D2"
CHAUD = "#E4572E"
FROID = "#2E9BD6"


def _fmt(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def _puce(x: float, y: float, titre: str, valeur: str, couleur: str = MARINE, largeur: int = 168) -> str:
    """Étiquette de valeur : petit cartouche blanc avec un filet coloré à gauche."""
    return (f'<g transform="translate({x},{y})"><rect width="{largeur}" height="38" rx="8" fill="#fff" '
            f'stroke="#D9E1EA" filter="url(#ombre)"/><rect width="4" height="38" rx="2" fill="{couleur}"/>'
            f'<text x="12" y="15" class="pt">{titre}</text><text x="12" y="31" class="pv">{valeur}</text></g>')


def _etat(x: float, y: float, etat: int) -> str:
    c = COULEURS_ETAT[etat]
    return (f'<g transform="translate({x},{y})"><rect width="92" height="20" rx="10" fill="{c}" opacity=".14"/>'
            f'<circle cx="11" cy="10" r="4" fill="{c}"/><text x="20" y="14" class="pe" fill="{c}">{LIBELLES_ETAT[etat]}</text></g>')


def svg(ligne: pd.Series) -> str:
    s_th, s_pulv, s_vent = int(ligne["s_thermique"]), int(ligne["s_pulv"]), int(ligne["s_vent"])
    s_eau = int(max(ligne["s_purge"], ligne["s_sigma"]))
    c_th, c_pulv, c_vent, c_eau = (COULEURS_ETAT[s] for s in (s_th, s_pulv, s_vent, s_eau))

    # --- intensités pilotées par les mesures ---------------------------------------------
    f_vent = float(ligne["f_vent"])
    duree_vent = max(0.35, 2.4 * 50 / max(f_vent, 5))                      # s par tour
    duree_pompe = max(0.4, 0.9 / max(float(ligne["P_pulv"]), 0.2))
    evap = float(ligne.get("Q_evap", 2.0))
    densite_vapeur = min(1.0, max(0.35, evap / 2.6))                       # opacité des panaches
    nb_buses = 9
    actives = max(0, round(nb_buses * (1 - float(ligne["baisse_pulv"]) / 100)))
    pas_air = max(0.6, 2.0 * 50 / max(f_vent, 5))

    # --- serpentin : 7 passes ------------------------------------------------------------
    pts = []
    for k in range(7):
        y = 205 + k * 19
        pts += [(232, y), (488, y)] if k % 2 == 0 else [(488, y), (232, y)]
    serpentin = "M " + " L ".join(f"{x} {y}" for x, y in pts)

    # --- vapeur : panaches au-dessus des pare-gouttes -------------------------------------
    vapeur = "".join(
        f'<ellipse class="vapeur" cx="{x}" cy="122" rx="{16 + (i % 3) * 5}" ry="{11 + (i % 2) * 4}" fill="url(#gVapeur)" '
        f'style="animation-delay:{(i * 0.37) % 3.2:.2f}s;animation-duration:{3.0 + (i % 4) * 0.45:.2f}s;opacity:{densite_vapeur:.2f}"/>'
        for i, x in enumerate(range(225, 500, 23))
    )

    # --- buses et pluie ---------------------------------------------------------------------
    buses, pluie = "", ""
    for i in range(nb_buses):
        x = 232 + i * 32
        active = i < actives
        buses += (f'<path d="M {x - 6} 170 L {x + 6} 170 L {x + 3} 178 L {x - 3} 178 Z" '
                  f'fill="{EAU if active else "#B8C2CC"}"/>')
        if active:
            for j in range(3):
                pluie += (f'<circle class="goutte" cx="{x + (j - 1) * 5}" cy="182" r="{1.8 + (j % 2) * 0.6}" fill="{EAU}" '
                          f'style="animation-delay:{(i * 0.13 + j * 0.31) % 1.1:.2f}s"/>')
        else:
            buses += f'<path d="M {x - 5} 181 l 10 10 m 0 -10 l -10 10" stroke="{c_pulv}" stroke-width="2"/>'

    # --- air ascendant dans le caisson ---------------------------------------------------------
    air = "".join(
        f'<path class="air" d="M {x} 430 C {x - 10} 360, {x + 10} 280, {x} 150" fill="none" stroke="{AIR if s_vent == 0 else c_vent}" '
        f'stroke-width="2.2" stroke-dasharray="7 13" opacity=".55" style="animation-duration:{pas_air:.2f}s"/>'
        for x in (252, 300, 348, 396, 444, 476)
    )

    # --- éclaboussures dans le bassin ------------------------------------------------------------
    eclats = "".join(
        f'<ellipse class="eclat" cx="{x}" cy="452" rx="10" ry="3" fill="none" stroke="#fff" stroke-width="1.5" '
        f'style="animation-delay:{(i * 0.29) % 1.4:.2f}s"/>'
        for i, x in enumerate(range(240, 490, 36)) if actives > 0
    )

    pales = "".join(f'<path d="M 0 0 Q 10 -6 22 -2 L 20 3 Q 9 0 0 0" fill="{c_vent if s_vent else MARINE}" '
                    f'transform="rotate({a})"/>' for a in range(0, 360, 45))
    roue = "".join(f'<line x1="0" y1="0" x2="10" y2="0" stroke="{c_pulv if s_pulv else MARINE}" stroke-width="3" '
                   f'transform="rotate({a})"/>' for a in range(0, 360, 60))

    def halo(etat: int) -> str:
        return "halo" if etat else ""

    return f"""
<svg viewBox="0 0 760 600" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;font-family:'Segoe UI',system-ui,sans-serif">
<defs>
  <linearGradient id="gCaisson" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E9F0F7"/></linearGradient>
  <linearGradient id="gNH3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CHAUD}"/><stop offset=".45" stop-color="#F2A541"/><stop offset="1" stop-color="{FROID}"/></linearGradient>
  <linearGradient id="gEau" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CC3EE"/><stop offset="1" stop-color="#1F6FB2"/></linearGradient>
  <radialGradient id="gVapeur"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".95"/><stop offset=".6" stop-color="#E8EEF4" stop-opacity=".55"/><stop offset="1" stop-color="#E8EEF4" stop-opacity="0"/></radialGradient>
  <radialGradient id="gCiel" cx=".5" cy="0" r="1"><stop offset="0" stop-color="#EAF3FB"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>
  <filter id="ombre" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#0A365C" flood-opacity=".15"/></filter>
  <filter id="lueur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>
</defs>
<style>
  .vapeur {{ animation: vapeur 3.2s ease-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes vapeur {{ 0% {{ transform: translateY(10px) scale(.45); opacity: 0 }} 18% {{ opacity: 1 }}
                      70% {{ opacity: .7 }} 100% {{ transform: translateY(-105px) scale(2.1); opacity: 0 }} }}
  .goutte {{ animation: chute 1.1s linear infinite; }}
  @keyframes chute {{ 0% {{ transform: translateY(0); opacity: 0 }} 10% {{ opacity: .95 }} 88% {{ opacity: .9 }}
                     100% {{ transform: translateY(262px); opacity: 0 }} }}
  .air {{ animation: monte 2s linear infinite; }}
  @keyframes monte {{ to {{ stroke-dashoffset: -40 }} }}
  .flux {{ animation: avance 1.2s linear infinite; }}
  @keyframes avance {{ to {{ stroke-dashoffset: -28 }} }}
  .nh3 {{ animation: nh3 2.4s linear infinite; }}
  @keyframes nh3 {{ to {{ stroke-dashoffset: -60 }} }}
  .rotor {{ animation: tourne {duree_vent:.2f}s linear infinite; }}
  .roue {{ animation: tourne {duree_pompe:.2f}s linear infinite; }}
  @keyframes tourne {{ to {{ transform: rotate(360deg) }} }}
  .vague {{ animation: vague 3s linear infinite; }} .vague2 {{ animation: vague 4.6s linear infinite reverse; }}
  @keyframes vague {{ from {{ transform: translateX(0) }} to {{ transform: translateX(-60px) }} }}
  .eclat {{ animation: eclat 1.4s ease-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes eclat {{ 0% {{ transform: scale(.2); opacity: .9 }} 100% {{ transform: scale(1.8); opacity: 0 }} }}
  .halo {{ animation: halo 1.6s ease-in-out infinite; }}
  @keyframes halo {{ 50% {{ opacity: .15 }} }}
  .flotteur {{ animation: flotte 2.6s ease-in-out infinite; }}
  @keyframes flotte {{ 50% {{ transform: translateY(3px) }} }}
  .pt {{ font-size: 10.5px; fill: #5A6B7E; font-weight: 600; }}
  .pv {{ font-size: 13px; fill: {NUIT}; font-weight: 700; }}
  .pe {{ font-size: 10.5px; font-weight: 700; }}
  .lbl {{ font-size: 11px; fill: #5A6B7E; font-weight: 600; }}
</style>

<!-- Ciel et panaches de vapeur -->
<rect x="150" y="0" width="420" height="140" fill="url(#gCiel)"/>
{vapeur}
<text x="360" y="22" text-anchor="middle" class="lbl">Air chaud et humide rejeté · {_fmt(evap, 2)} m³/h d'eau évaporée</text>

<!-- Caisson -->
<rect x="200" y="118" width="320" height="388" rx="12" fill="url(#gCaisson)" stroke="{MARINE}" stroke-width="3" filter="url(#ombre)"/>
<rect x="200" y="118" width="320" height="4" fill="{ROUGE_MARQUE}"/>

<!-- Air ascendant -->
{air}

<!-- Pare-gouttes -->
<path d="M 210 138 {' '.join('l 10 9 l 10 -9' for _ in range(15))}" fill="none" stroke="#8FA3B8" stroke-width="2.4"/>
<path d="M 210 146 {' '.join('l 10 9 l 10 -9' for _ in range(15))}" fill="none" stroke="#B5C4D3" stroke-width="1.6"/>

<!-- Rampe et buses -->
<rect x="214" y="160" width="292" height="9" rx="4.5" fill="{c_pulv if s_pulv else MARINE}"/>
<rect x="214" y="160" width="292" height="9" rx="4.5" fill="none" stroke="{c_pulv}" stroke-width="6" opacity=".35" class="{halo(s_pulv)}" filter="url(#lueur)"/>
{buses}
{pluie}

<!-- Faisceau NH3 : liseré d'état, dégradé chaud -> froid, flux animé -->
<path d="{serpentin}" fill="none" stroke="{c_th}" stroke-width="14" stroke-linejoin="round" stroke-linecap="round" opacity=".35" class="{halo(s_th)}" filter="url(#lueur)"/>
<path d="{serpentin}" fill="none" stroke="{c_th}" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
<path d="{serpentin}" fill="none" stroke="url(#gNH3)" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>
<path d="{serpentin}" fill="none" stroke="#fff" stroke-width="2.2" stroke-dasharray="4 26" stroke-linecap="round" opacity=".85" class="nh3"/>
<line x1="488" y1="205" x2="640" y2="205" stroke="{CHAUD}" stroke-width="7" stroke-linecap="round"/>
<line x1="640" y1="205" x2="488" y2="205" stroke="#fff" stroke-width="2" stroke-dasharray="4 10" class="flux" opacity=".9"/>
<line x1="488" y1="319" x2="640" y2="319" stroke="{FROID}" stroke-width="7" stroke-linecap="round"/>
<line x1="488" y1="319" x2="640" y2="319" stroke="#fff" stroke-width="2" stroke-dasharray="4 10" class="flux" opacity=".9"/>

<!-- Ventilateur centrifuge (soufflage en partie basse) -->
<rect x="44" y="358" width="140" height="96" rx="12" fill="#fff" stroke="{c_vent if s_vent else MARINE}" stroke-width="3" filter="url(#ombre)"/>
<rect x="44" y="358" width="140" height="96" rx="12" fill="none" stroke="{c_vent}" stroke-width="8" opacity=".3" class="{halo(s_vent)}" filter="url(#lueur)"/>
<g transform="translate(112,406)"><circle r="34" fill="#F2F5F9" stroke="#C9D5E1" stroke-width="2"/>
  <g class="rotor">{pales}</g><circle r="6" fill="{NUIT}"/></g>
<path d="M 184 392 L 200 388 L 200 448 L 184 444 Z" fill="#DCE6EF"/>
<path d="M 186 418 C 215 418, 225 400, 238 380" fill="none" stroke="{AIR if s_vent == 0 else c_vent}" stroke-width="3" stroke-dasharray="8 7" class="flux"/>

<!-- Bassin ondulant -->
<clipPath id="clipBassin"><rect x="203" y="440" width="314" height="63" rx="10"/></clipPath>
<g clip-path="url(#clipBassin)">
  <rect x="203" y="452" width="314" height="54" fill="url(#gEau)" opacity=".85"/>
  <path class="vague" d="M 180 452 {' '.join('q 15 -7 30 0 t 30 0' for _ in range(8))} V 510 H 180 Z" fill="#7CC3EE" opacity=".6"/>
  <path class="vague2" d="M 170 456 {' '.join('q 15 -5 30 0 t 30 0' for _ in range(9))} V 510 H 170 Z" fill="#5AB0E6" opacity=".55"/>
  {eclats}
</g>

<!-- Pompe et colonne montante -->
<path d="M 205 490 H 170 V 540" fill="none" stroke="{c_pulv if s_pulv else MARINE}" stroke-width="6" stroke-linejoin="round"/>
<g transform="translate(150,548)"><circle r="20" fill="#fff" stroke="{c_pulv if s_pulv else MARINE}" stroke-width="3" filter="url(#ombre)"/>
  <g class="roue">{roue}</g><circle r="4" fill="{NUIT}"/></g>
<path d="M 130 548 H 120 V 164 H 214" fill="none" stroke="{c_pulv if s_pulv else MARINE}" stroke-width="6" stroke-linejoin="round"/>
<path d="M 130 548 H 120 V 164 H 214" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="5 12" class="flux"/>

<!-- Appoint (vanne à flotteur) et purge -->
<path d="M 700 470 H 520" fill="none" stroke="{c_eau if s_eau else EAU}" stroke-width="5"/>
<path d="M 700 470 H 520" fill="none" stroke="#fff" stroke-width="1.8" stroke-dasharray="5 10" class="flux"/>
<g class="flotteur"><circle cx="540" cy="452" r="7" fill="#fff" stroke="{c_eau if s_eau else MARINE}" stroke-width="2.5"/></g>
<path d="M 360 506 V 572 H 700" fill="none" stroke="{c_eau if s_eau else EAU}" stroke-width="5" stroke-linejoin="round"/>
<path d="M 360 506 V 572 H 700" fill="none" stroke="#fff" stroke-width="1.8" stroke-dasharray="5 10" class="flux"/>
<rect x="352" y="532" width="16" height="12" rx="2" fill="#fff" stroke="{c_eau if s_eau else MARINE}" stroke-width="2"/>

<!-- Étiquettes de valeurs et états -->
{_puce(548, 150, "NH₃ vapeur (refoulement)", f"{_fmt(ligne['P_cond'], 2)} bar · {_fmt(ligne['T_ref'])} °C", CHAUD)}
{_puce(548, 224, "Condensation / approche", f"{_fmt(ligne['T_cond'])} °C · ΔT {_fmt(ligne['dT_app'], 2)} °C", c_th)}
{_etat(552, 266, s_th)}
{_puce(548, 330, "NH₃ liquide → réservoir HP", f"{_fmt(ligne['T_liq'])} °C · sous-refr. {_fmt(ligne['dT_sr'])} K", FROID)}
{_puce(4, 196, "Pulvérisation", f"{_fmt(ligne['P_pulv'], 2)} bar · {actives}/{nb_buses} buses", c_pulv, 108)}
{_etat(10, 240, s_pulv)}
{_puce(30, 300, "Ventilateurs", f"{_fmt(f_vent)} Hz · {_fmt(ligne['P_vent'])} kW", c_vent, 150)}
{_etat(60, 466, s_vent)}
{_puce(548, 400, "Bassin", f"{_fmt(ligne['T_eau'])} °C · σ {_fmt(ligne['sigma'], 0)} µS/cm", c_eau)}
{_puce(548, 480, "Appoint / purge (m³/h)", f"{_fmt(ligne['Q_appoint'], 2)} / {_fmt(ligne['Q_purge'], 2)}", c_eau)}
{_etat(552, 522, s_eau)}
<text x="360" y="595" text-anchor="middle" class="lbl">Condenseur évaporatif BAC Série V · circuit NH₃ / eau / air</text>
</svg>
"""
