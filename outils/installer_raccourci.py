"""Crée un seul raccourci vers le lanceur du dossier courant, sur demande."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

RACINE = Path(__file__).resolve().parents[1]
NOM = "Le Vaisseau"


def bureau():
    if sys.platform == "win32":
        # Respecter les redirections du dossier Bureau, y compris vers OneDrive.
        import ctypes
        chemin = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, chemin):
            raise OSError("Bureau Windows introuvable.")
        return Path(chemin.value)
    if sys.platform != "darwin" and shutil.which("xdg-user-dir"):
        resultat = subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip()
        if resultat and Path(resultat).is_absolute() and Path(resultat) != Path.home():
            return Path(resultat)
    for nom in ("Bureau", "Desktop"):
        if (Path.home() / nom).is_dir():
            return Path.home() / nom
    raise OSError("Bureau introuvable. Ouvrez Le Vaisseau dans le dossier du jeu.")


def installer(dossier):
    windows = sys.platform == "win32"
    lanceur = RACINE / (NOM + (".cmd" if windows else ".command"))
    if not lanceur.is_file():
        raise OSError(f"Lanceur introuvable dans {RACINE}.")
    suffixe = ".lnk" if windows else ".command" if sys.platform == "darwin" else ".desktop"
    cible = dossier / (NOM + suffixe)
    if os.path.lexists(cible):
        raise FileExistsError(f"Un raccourci existe déjà. Vérifiez {cible}.")
    if windows:
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "$ErrorActionPreference='Stop';"
                        "$l=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LV_ICONE);"
                        "$l.TargetPath=$env:LV_LANCEUR;$l.WorkingDirectory=$env:LV_BASE;$l.Save()"],
                       env=dict(os.environ, LV_ICONE=str(cible), LV_LANCEUR=str(lanceur),
                                LV_BASE=str(RACINE)), check=True)
    elif sys.platform == "darwin":
        # Un lien symbolique changerait le répertoire déduit de $0 par le lanceur.
        import shlex
        with cible.open("x", encoding="utf-8") as f:
            f.write(f'#!/bin/sh\nexec /bin/sh {shlex.quote(str(lanceur))} "$@"\n')
        cible.chmod(0o755)
    else:
        chemin = str(lanceur)
        if any(c in chemin for c in "\n\r"):
            raise ValueError("Le chemin du jeu contient un retour à la ligne.")
        # Échappement de Exec, puis de la valeur du champ Desktop Entry.
        chemin = "".join(("\\" if c in '\\"$\x60' else "") + c for c in chemin)
        chemin = chemin.replace("\\", "\\\\").replace("%", "%%")
        with cible.open("x", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=Le Vaisseau\nIcon=applications-games\n"
                    f'Exec=/bin/sh "{chemin}"\nTerminal=true\nCategories=Game;\n')
        cible.chmod(0o755)
    return cible


if __name__ == "__main__":
    try:
        print(installer(bureau()))
    except (OSError, ValueError, subprocess.CalledProcessError) as erreur:
        raise SystemExit(str(erreur))
