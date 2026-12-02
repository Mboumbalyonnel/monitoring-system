r"""Génère un fichier par panne : data/excel/NN_nom.xlsx et data/gtc/NN_nom.csv (format export GTC).

Usage :  .venv\Scripts\python generer_donnees.py
"""

from pathlib import Path

from condsys.donnees import generer_fichiers

if __name__ == "__main__":
    dossier = Path(__file__).parent / "data"
    generer_fichiers(dossier)
    print(f"Fichiers écrits dans {dossier / 'excel'} et {dossier / 'gtc'}")
