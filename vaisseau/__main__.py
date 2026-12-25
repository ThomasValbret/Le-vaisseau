"""Point d'entrée exclusif du moteur 3D. Le moteur historique est archivé."""
import argparse
import json
from .partie3d import Partie3D


def main():
    a=argparse.ArgumentParser(prog="python -m vaisseau",description="Le Vaisseau — simulation 3D")
    a.add_argument("fichier",nargs="?",help="partie 3D ou sauvegarde 2D à quai à importer")
    a.add_argument("--graine",default="parole")
    a.add_argument("--desktop",nargs="?",const="",help="alias du client 3D")
    a.add_argument("--jouer",nargs="?",const="",help="alias du client 3D (sans navigateur)")
    a.add_argument("--texte","--sans-interface",dest="texte",action="store_true",help="simuler sans Qt")
    a.add_argument("--secondes",type=float,default=0,help="secondes propres à simuler en mode texte")
    a.add_argument("--sortie",help="sauvegarde JSON du résultat")
    o=a.parse_args()
    fichiers=[x for x in (o.fichier,o.desktop,o.jouer) if x]
    if len(fichiers)>1:a.error("Un seul fichier de partie")
    fichier=fichiers[0] if fichiers else None
    if o.texte:
        try:
            p=Partie3D.charger(fichier) if fichier else Partie3D.nouvelle(o.graine)
            if o.secondes:
                if not 0<o.secondes<=3600:a.error("Durée : 0 à 3600 secondes")
                p.avancer(o.secondes)
            if o.sortie:p.sauver(o.sortie)
            print(json.dumps(p.sim.tableau(),ensure_ascii=False,indent=2))
        except (ValueError,OSError,KeyError,TypeError) as e:a.error(str(e))
        return 0
    if o.secondes or o.sortie:a.error("--secondes et --sortie nécessitent --texte")
    try:
        from .desktop_3d import main as lancer
    except ModuleNotFoundError as e:
        if e.name=="PySide6":a.error("Installer Qt : python -m pip install -r requirements-desktop.txt")
        raise
    return lancer(([fichier] if fichier else [])+["--graine",o.graine])


if __name__=="__main__":
    raise SystemExit(main())
