@echo off
REM Lance l'outil de suivi du condenseur évaporatif (http://localhost:8501)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Installation de l'environnement Python...
  py -3.13 -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\streamlit run app.py
