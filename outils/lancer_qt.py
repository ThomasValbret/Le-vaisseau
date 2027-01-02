"""Lancement bureau, avec installation facultative dans le dossier du jeu."""
from pathlib import Path
import os
import subprocess
import sys


RACINE = Path(__file__).resolve().parents[1]
ENV = RACINE / ".venv-qt"
LOCAL = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def disponible(python):
    if not Path(python).is_file():
        return False
    return subprocess.run([python, "-c", "from PySide6.QtWebEngineWidgets import QWebEngineView"],
                          stderr=subprocess.DEVNULL).returncode == 0


def choisir_python():
    for python in (LOCAL, sys.executable):
        if disponible(python):
            return python
    print("La passerelle requiert Qt WebEngine. Le premier téléchargement fait environ 260 Mo.\n"
          "Le jeu installera les bibliothèques dans .venv-qt, sans changer le Python du système.\n"
          "Pour jouer sans installation, choisissez Lancer (Web).")
    try:
        accord = input("Installer Qt dans ce dossier maintenant ? [o/N] ")
    except (EOFError, KeyboardInterrupt):
        return None
    if accord.strip().lower() not in ("o", "oui", "y", "yes"):
        return None
    subprocess.run([sys.executable, "-m", "venv", ENV], check=True)
    subprocess.run([LOCAL, "-m", "pip", "install", "-r", "requirements-qt.txt"], check=True)
    return LOCAL


def main():
    os.chdir(RACINE)
    try:
        python = choisir_python()
        if python is not None:
            return subprocess.call([python, "-m", "vaisseau", "--client", "bureau", *sys.argv[1:]])
    except (OSError, subprocess.CalledProcessError) as erreur:
        print(f"Impossible de préparer Qt. {erreur}\nConsultez DEMARRER.txt.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
