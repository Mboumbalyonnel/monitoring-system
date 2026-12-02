"""Thème TUNIFROID et composants HTML de l'interface (bandeau d'état, cartes, sections, icônes)."""

from __future__ import annotations

import html as _html
import re

import streamlit as st

from condsys import charte as c

# Icônes au trait (24 × 24), rendues en SVG en ligne
_ICONES = {
    "thermo": '<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>',
    "alerte": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
              '<path d="M12 9v4M12 17h.01"/>',
    "eclair": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "portefeuille": '<path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/>'
                    '<path d="M18 12a2 2 0 0 0 0 4h4v-4z"/>',
    "feuille": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/>'
               '<path d="M2 21c0-3 1.85-5.36 5.08-6"/>',
    "goutte": '<path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/>',
    "ventilo": '<circle cx="12" cy="12" r="2"/><path d="M12 10c0-4 1-7 4-7 2 0 3 2 2 4l-4 3M14 12c4 0 7 1 7 4 0 2-2 3-4 2'
               'l-3-4M12 14c0 4-1 7-4 7-2 0-3-2-2-4l4-3M10 12c-4 0-7-1-7-4 0-2 2-3 4-2l3 4"/>',
    "cle": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 '
           '2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "horloge": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "import": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
    "export": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    "courbe": '<path d="M3 3v18h18"/><path d="m7 14 4-4 4 4 6-6"/>',
    "loupe": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "jauge": '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "ok": '<path d="M20 6 9 17l-5-5"/>',
    "schema": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/>',
    "comparer": '<path d="M18 20V10M12 20V4M6 20v-6"/>',
    "fichier": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><path d="M14 2v6h6"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    "flocon": '<path d="M12 2v20M4.93 4.93l14.14 14.14M2 12h20M4.93 19.07 19.07 4.93"/>',
}


def icone(nom: str, taille: int = 18) -> str:
    return (f'<svg class="ic" width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_ICONES[nom]}</svg>')


def esc(s) -> str:
    return _html.escape(str(s))


def fmt(v, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def html(contenu: str) -> None:
    """Rend du HTML d'un seul tenant (sans interprétation Markdown des indentations)."""
    st.markdown(re.sub(r"\s*\n\s*", " ", contenu.strip()), unsafe_allow_html=True)


def classe_etat(etat: int) -> str:
    return {0: "etat-ok", 1: "etat-avert", 2: "etat-alarme"}[int(etat)]


_CSS = f"""
:root{{--marine:{c.MARINE};--marine2:{c.MARINE_2};--nuit:{c.NUIT};--rouge:{c.ROUGE_MARQUE};--ciel:{c.CIEL};
  --fond:{c.FOND};--panneau:{c.PANNEAU};--panneau2:{c.PANNEAU_2};--bordure:{c.BORDURE};--grille:{c.GRILLE};
  --texte:{c.TEXTE};--texte2:{c.TEXTE_2};--muet:{c.GRIS};--ok:{c.VERT};--avert:{c.ORANGE};--alarme:{c.ROUGE};
  --ombre:0 1px 2px rgba(10,54,92,.06),0 6px 18px rgba(10,54,92,.07);}}
html,body,.stApp,[class*="css"]{{font-family:"Segoe UI",system-ui,-apple-system,Roboto,sans-serif;}}
.stApp{{background:var(--fond);color:var(--texte);}}
[data-testid="stHeader"]{{background:transparent;}}
.block-container{{padding-top:1.3rem;max-width:1500px;}}
.ic{{vertical-align:-.2em;flex:none;}}
.etat-ok{{--etat:var(--ok);}} .etat-avert{{--etat:var(--avert);}} .etat-alarme{{--etat:var(--alarme);}}

/* Barre latérale marine, liseré blanc et rouge, logo sur plaque blanche */
[data-testid="stSidebar"]{{background:linear-gradient(180deg,var(--marine) 0%,#072845 100%);}}
[data-testid="stSidebar"]::before{{content:"";position:absolute;top:0;left:0;right:0;height:4px;z-index:2;
  background:linear-gradient(90deg,#fff 0 70%,var(--rouge) 70% 100%);}}
[data-testid="stSidebar"] *{{color:#E6EEF6;}}
[data-testid="stSidebar"] [data-baseweb="select"]>div,[data-testid="stSidebar"] input{{background:#fff!important;}}
[data-testid="stSidebar"] [data-baseweb="select"] *,[data-testid="stSidebar"] input{{color:var(--texte)!important;
  -webkit-text-fill-color:var(--texte);}}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *{{color:#B9CBDD;font-size:.8rem;}}
[data-testid="stSidebar"] hr{{border-color:rgba(255,255,255,.15);}}
[data-testid="stSidebar"] .stButton>button{{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.25);}}
[data-testid="stSidebar"] [data-testid="stExpander"] details{{background:rgba(255,255,255,.05);border-color:rgba(255,255,255,.14);}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{{background:rgba(255,255,255,.07);border:1px dashed rgba(255,255,255,.35);}}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{{color:var(--texte)!important;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{{color:#E6EEF6!important;}}
[data-testid="stSidebarHeader"]{{height:auto;padding-top:1.3rem;}}
[data-testid="stSidebarHeader"] img{{height:auto!important;max-height:none;width:180px;background:#fff;border-radius:12px;
  padding:.45rem .8rem;box-shadow:0 6px 18px rgba(0,0,0,.3);}}
.titre-lateral{{display:flex;align-items:center;gap:.5rem;font-weight:700;font-size:.95rem;margin:.6rem 0 .2rem;color:#fff!important;}}
.titre-lateral .ic{{color:var(--rouge);}}
.sous-lateral{{font-size:.8rem;color:#B9CBDD!important;margin-bottom:.4rem;}}
.etat-lateral{{display:flex;gap:.55rem;align-items:center;padding:.6rem .75rem;border-radius:10px;background:rgba(255,255,255,.07);
  border-left:3px solid var(--etat);font-size:.85rem;margin-top:.4rem;}}
.etat-lateral i{{width:.65rem;height:.65rem;border-radius:50%;background:var(--etat);flex:none;}}

/* En-tête de page */
.entete{{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin:0 0 1rem;padding-bottom:.8rem;
  border-bottom:1px solid var(--bordure);position:relative;flex-wrap:wrap;}}
.entete::after{{content:"";position:absolute;left:0;bottom:-1px;width:80px;height:3px;background:var(--rouge);border-radius:2px;}}
.entete h1{{display:flex;align-items:center;gap:.65rem;font-size:1.6rem;font-weight:700;color:var(--marine);margin:0;padding:0;}}
.entete h1 .ic{{color:var(--rouge);}}
.entete .st{{color:var(--texte2);font-size:.93rem;margin-top:.15rem;}}
.pastille-entete{{display:inline-flex;align-items:center;gap:.45rem;background:var(--panneau);border:1px solid var(--bordure);
  border-radius:999px;padding:.35rem .85rem;font-size:.84rem;color:var(--texte2);white-space:nowrap;box-shadow:var(--ombre);}}
.pastille-entete b{{color:var(--marine);}}

/* Bandeau d'état */
.hero{{display:grid;grid-template-columns:1.4fr 1.3fr 1fr;gap:1.6rem;color:#fff;margin-bottom:1rem;
  background:radial-gradient(120% 160% at 0% 0%,var(--marine2) 0%,var(--marine) 45%,var(--nuit) 100%);
  border-radius:18px;padding:1.35rem 1.6rem;position:relative;overflow:hidden;box-shadow:0 14px 32px rgba(10,54,92,.25);}}
.hero::after{{content:"";position:absolute;right:-70px;top:-70px;width:240px;height:240px;border-radius:50%;
  border:30px solid rgba(255,255,255,.04);}}
.hero>div{{position:relative;z-index:1;min-width:0;}}
.hero .lib{{font-size:.8rem;color:#B9CBDD;display:flex;gap:.4rem;align-items:center;}}
.hero .grand{{font-size:1.5rem;font-weight:700;line-height:1.2;display:flex;align-items:center;gap:.6rem;margin-top:.3rem;}}
.hero .voyant{{width:.9rem;height:.9rem;border-radius:50%;background:var(--etat);flex:none;animation:halo 1.8s ease-out infinite;}}
.hero .sub{{color:#C9D7E5;font-size:.86rem;margin-top:.45rem;}}
.hero .sub b{{color:#fff;}}
.hero .chiffre{{font-size:2.3rem;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.1;margin-top:.25rem;}}
.hero .chiffre small{{font-size:.95rem;color:#B9CBDD;font-weight:500;margin-left:.3rem;}}
.hero .separe{{border-left:1px solid rgba(255,255,255,.12);padding-left:1.6rem;}}
.badge{{display:inline-flex;align-items:center;gap:.35rem;margin-top:.65rem;padding:.22rem .75rem;border-radius:999px;
  font-size:.78rem;font-weight:700;background:var(--etat);color:#fff;}}
@keyframes halo{{0%{{box-shadow:0 0 0 0 color-mix(in srgb,var(--etat) 80%,transparent);}}100%{{box-shadow:0 0 0 14px transparent;}}}}
.echelle{{position:relative;margin-top:1rem;}}
.echelle .piste{{display:flex;height:10px;border-radius:5px;overflow:hidden;}}
.echelle .repere{{position:absolute;top:-6px;width:4px;height:22px;background:#fff;border-radius:2px;transform:translateX(-2px);
  box-shadow:0 0 0 2px var(--marine),0 0 10px rgba(255,255,255,.7);}}
.echelle .grad{{position:relative;height:1.1rem;margin-top:.3rem;font-size:.72rem;color:#B9CBDD;}}
.echelle .grad b{{position:absolute;transform:translateX(-50%);font-weight:500;}}

/* Boucle détection -> diagnostic -> chiffrage */
.boucle{{display:grid;grid-template-columns:repeat(3,1fr);gap:.9rem;margin:0 0 1rem;}}
.boucle>div{{display:flex;align-items:center;gap:.75rem;background:var(--panneau);border:1px solid var(--bordure);border-radius:12px;
  padding:.65rem .95rem;box-shadow:var(--ombre);position:relative;min-width:0;}}
.boucle>div:not(:last-child)::after{{content:"";position:absolute;right:-.9rem;top:50%;width:.9rem;height:2px;background:var(--bordure);}}
.boucle .pict{{width:36px;height:36px;border-radius:10px;display:grid;place-items:center;flex:none;
  background:color-mix(in srgb,var(--etat) 12%,#fff);color:var(--etat);}}
.boucle b{{display:block;font-size:.9rem;color:var(--marine);}}
.boucle span.d{{display:block;font-size:.8rem;color:var(--texte2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}}
.boucle>div>div{{min-width:0;}}

/* Indicateurs */
.kpi{{background:var(--panneau);border:1px solid var(--bordure);border-radius:14px;padding:.85rem 1rem;box-shadow:var(--ombre);
  position:relative;overflow:hidden;height:100%;}}
.kpi::before{{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--etat,var(--marine));}}
.kpi .lib{{display:flex;align-items:center;gap:.45rem;color:var(--texte2);font-size:.82rem;font-weight:600;}}
.kpi .lib .ic{{color:var(--etat,var(--marine));}}
.kpi .val{{font-size:1.7rem;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.3;color:var(--texte);}}
.kpi .val small{{font-size:.88rem;font-weight:500;color:var(--texte2);margin-left:.25rem;}}
.kpi .sub{{color:var(--texte2);font-size:.8rem;}}

/* Cartes, sections, voyants */
.section{{display:flex;align-items:center;gap:.5rem;font-weight:700;font-size:1.03rem;margin:1.2rem 0 .55rem;color:var(--marine);}}
.section .ic{{color:var(--ciel);}}
.carte{{background:var(--panneau);border:1px solid var(--bordure);border-radius:14px;padding:1rem 1.15rem;box-shadow:var(--ombre);margin-bottom:1rem;}}
.carte h4{{margin:0 0 .5rem;font-size:1rem;color:var(--marine);padding:0;}}
.voyant-txt{{display:inline-flex;align-items:center;gap:.4rem;padding:.16rem .65rem;border-radius:999px;white-space:nowrap;
  background:color-mix(in srgb,var(--etat) 12%,#fff);color:color-mix(in srgb,var(--etat) 85%,#000);font-size:.78rem;font-weight:700;}}
.voyant-txt i{{width:.5rem;height:.5rem;border-radius:50%;background:var(--etat);}}
.diag{{display:grid;grid-template-columns:auto 1fr;gap:.25rem 1rem;padding:1rem 1.1rem;border:1px solid var(--bordure);
  border-left:5px solid var(--etat);border-radius:14px;background:color-mix(in srgb,var(--etat) 5%,#fff);box-shadow:var(--ombre);}}
.diag .pict{{grid-row:span 3;width:46px;height:46px;border-radius:12px;display:grid;place-items:center;
  background:color-mix(in srgb,var(--etat) 14%,#fff);color:var(--etat);}}
.diag .t{{font-weight:700;font-size:1.15rem;color:var(--texte);}}
.diag .q{{font-size:.8rem;color:var(--texte2);}}
.diag p{{margin:.2rem 0 0;color:var(--texte);font-size:.9rem;}}
table.sousens{{width:100%;border-collapse:collapse;font-size:.86rem;}}
.sousens td{{padding:.5rem .4rem;border-bottom:1px solid var(--grille);}}
.sousens td:last-child{{text-align:right;}}
.sousens .d{{display:block;font-size:.78rem;color:var(--texte2);}}
.note{{color:var(--texte2);font-size:.83rem;display:flex;gap:.45rem;align-items:flex-start;margin:.3rem 0;}}
.note .ic{{color:var(--ciel);margin-top:.1rem;}}

/* Chiffrage */
.finance{{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem;margin-bottom:1rem;}}
.facture{{background:var(--panneau);border:1px solid var(--bordure);border-radius:16px;padding:1rem 1.15rem;box-shadow:var(--ombre);
  display:grid;grid-template-columns:auto 1fr;gap:.15rem .9rem;align-items:center;}}
.facture .pict{{grid-row:span 3;width:50px;height:50px;border-radius:14px;display:grid;place-items:center;
  background:color-mix(in srgb,var(--teinte) 12%,#fff);color:var(--teinte);}}
.facture .t{{font-weight:700;color:var(--marine);font-size:.9rem;}}
.facture .montant{{font-size:1.7rem;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.15;color:var(--texte);}}
.facture .montant small{{font-size:.85rem;color:var(--texte2);font-weight:500;margin-left:.3rem;}}
.facture .d{{color:var(--texte2);font-size:.8rem;}}
.facture.total{{background:linear-gradient(135deg,var(--marine) 0%,var(--nuit) 100%);border:none;}}
.facture.total .t,.facture.total .montant{{color:#fff;}} .facture.total .d,.facture.total .montant small{{color:#B9CBDD;}}
.facture.total .pict{{background:rgba(255,255,255,.1);color:#fff;}}
.gain{{display:flex;gap:.9rem;align-items:center;padding:1rem 1.1rem;border-radius:14px;margin-bottom:1rem;
  background:color-mix(in srgb,var(--ok) 8%,#fff);border:1px solid color-mix(in srgb,var(--ok) 30%,#fff);}}
.gain .ic{{color:var(--ok);}}

/* Fichiers de démonstration */
.fichiers{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:.8rem;}}
.fichier{{background:var(--panneau);border:1px solid var(--bordure);border-radius:12px;padding:.8rem .95rem;box-shadow:var(--ombre);}}
.fichier b{{color:var(--marine);display:flex;gap:.45rem;align-items:center;}}
.fichier b .ic{{color:var(--rouge);}}
.fichier span{{display:block;font-size:.8rem;color:var(--texte2);margin-top:.25rem;}}

/* Onglets */
.stTabs [data-baseweb="tab-list"]{{gap:.3rem;border-bottom:1px solid var(--bordure);}}
.stTabs [data-baseweb="tab"]{{background:transparent;border-radius:10px 10px 0 0;padding:.55rem 1rem;color:var(--texte2);font-weight:600;}}
.stTabs [aria-selected="true"]{{color:var(--marine)!important;background:var(--panneau)!important;}}
.stTabs [data-baseweb="tab-highlight"]{{background:var(--rouge)!important;}}
.stApp .stButton>button,.stApp [data-testid="stDownloadButton"]>button{{border-radius:9px;}}
@media (max-width:1100px){{.hero,.finance,.boucle{{grid-template-columns:1fr;}}
  .hero .separe{{border-left:none;padding-left:0;border-top:1px solid rgba(255,255,255,.12);padding-top:1rem;}}
  .boucle>div::after{{display:none;}}}}
"""


def appliquer_theme() -> None:
    st.markdown("<style>" + _CSS.replace("\n", "") + "</style>", unsafe_allow_html=True)


def entete(titre: str, sous_titre: str, nom_icone: str, pastille: str = "") -> None:
    droite = f'<div class="pastille-entete">{pastille}</div>' if pastille else ""
    html(f'<div class="entete"><div><h1>{icone(nom_icone, 28)}<span>{titre}</span></h1>'
         f'<div class="st">{sous_titre}</div></div>{droite}</div>')


def section(nom_icone: str, titre: str) -> None:
    html(f'<div class="section">{icone(nom_icone, 19)}<span>{titre}</span></div>')


def note(texte: str) -> None:
    html(f'<div class="note">{icone("info", 15)}<span>{texte}</span></div>')


def voyant(etat: int, texte: str | None = None) -> str:
    return (f'<span class="voyant-txt {classe_etat(etat)}"><i></i>{texte or c.LIBELLES_ETAT[int(etat)]}</span>')


def kpi(nom_icone: str, libelle: str, valeur: str, unite: str = "", sous: str = "", etat: int | None = None) -> str:
    cls = classe_etat(etat) if etat is not None else ""
    return (f'<div class="kpi {cls}"><div class="lib">{icone(nom_icone, 16)}{libelle}</div>'
            f'<div class="val">{valeur}<small>{unite}</small></div><div class="sub">{sous}</div></div>')


def facture(nom_icone: str, titre: str, montant: str, unite: str, detail: str, teinte: str, total: bool = False) -> str:
    return (f'<div class="facture{" total" if total else ""}" style="--teinte:{teinte}"><div class="pict">{icone(nom_icone, 26)}</div>'
            f'<div class="t">{titre}</div><div class="montant">{montant}<small>{unite}</small></div><div class="d">{detail}</div></div>')
