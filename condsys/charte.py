"""Charte graphique TUNIFROID : bleu marine et rouge du logo, surfaces blanches (§ 4.3.2).

Le marine structure l'interface (barre latérale, bandeau, courbes de référence) ; le vert,
l'orange et le rouge d'état sont réservés exclusivement aux niveaux de vigilance.
"""

MARINE = "#0A365C"
MARINE_2 = "#164B7A"
NUIT = "#061F36"
ROUGE_MARQUE = "#DE0C15"
CIEL = "#2E9BD6"

FOND = "#F2F5F9"
PANNEAU = "#FFFFFF"
PANNEAU_2 = "#F6F8FB"
BORDURE = "#D9E1EA"
GRILLE = "#E6ECF2"
TEXTE = "#0E2236"
TEXTE_2 = "#5A6B7E"
GRIS = "#8494A5"

VERT = "#1E9E6A"
ORANGE = "#D97E00"
ROUGE = "#C8141B"
COULEURS_ETAT = {0: VERT, 1: ORANGE, 2: ROUGE}
LIBELLES_ETAT = {0: "Nominal", 1: "Avertissement", 2: "Alarme"}

# Alias utilisés par les graphiques et le synoptique
BLEU, BLEU_FONCE, BLEU_CLAIR = MARINE, NUIT, PANNEAU_2
