import argparse
import os
import secrets
import shutil
import subprocess
from functools import partial
from urllib.parse import urlsplit

from .abordage import BUTS, Abordage, jouer_abordage
from .assaut import mener
from .clients import CLIENTS
from .combat import ADVERSAIRES, CYBERS, IAS, TECHNOS, Combat, jouer_combat
from .materiel import ARMEMENTS, armement, groupe
from .moteur import Partie
from .sauvegarde import SauvegardeIllisible, armer, equiper, lire_plan, ouvrir


def arguments():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau", description="Le vaisseau : la carrière, et des exercices hors carrière.")
    a.add_argument("--clients", action="store_true", help="liste les clients de carrière")
    a.add_argument("--client", choices=tuple(CLIENTS), help="client de carrière (bureau utilise Chrome ou Chromium, qt utilise Qt WebEngine)")
    a.add_argument("--partie", metavar="FICHIER", help="sauvegarde de carrière pour --client")
    a.add_argument("--graine", help="graine proposée pour générer le monde. Par défaut, parole pour la carrière et tirage au sort pour les exercices")
    a.add_argument("--jouer", nargs="?", const="", metavar="FICHIER", help="joue la carrière dans la page, avec pause active ; FICHIER : la partie à reprendre, ou à créer")
    a.add_argument("--desktop", nargs="?", const="", metavar="FICHIER", help="ouvre la vue 3D de la même carrière ; Qt est requis")
    a.add_argument("--combat", action="store_true", help="exercice de combat hors carrière, dans le terminal")
    a.add_argument("--abordage", choices=BUTS, help="exercice d'abordage hors carrière : ce que veulent les assaillants")
    a.add_argument("--assaut", choices=("station", "otages"), help="exercice d'assaut hors carrière : c'est vous qui entrez")
    a.add_argument("--force", type=int, choices=range(4), default=0, help="force des automates pour --abordage et --assaut")
    a.add_argument("--techno", choices=TECHNOS, default="fusion", help="technologie de bord pour --combat")
    a.add_argument("--ia", choices=IAS, default="militaire", help="IA de bord pour --combat")
    a.add_argument("--adversaire", choices=ADVERSAIRES, default="chasseur", help="vaisseau rencontré pour --combat")
    a.add_argument("--cyber", choices=CYBERS, default="hacker", help="spécialistes du piratage à bord pour --combat")
    a.add_argument("--armes", choices=ARMEMENTS, default="missiles", help="ce que porte l'adversaire de --combat")
    a.add_argument("--vaisseau", metavar="FICHIER", help="fait l'exercice de combat avec un vaisseau sauvegardé au chantier")
    a.add_argument("--plan", nargs="?", const="", metavar="FICHIER",
                   help="banc hors carrière : montre un vaisseau sauvegardé ; sans fichier, La Parole")
    a.add_argument("--port", type=int, default=0, help="port de la page graphique")
    a.add_argument("--sans-navigateur", action="store_true", help="n'ouvre pas le navigateur")
    a.add_argument("--fenetre", metavar="ADRESSE", help="ouvre la page d'un serveur local déjà lancé dans une fenêtre Chromium")
    return a


def navigateur_bureau(a):
    prefere = os.environ.get("VAISSEAU_CHROMIUM")
    noms = (prefere,) if prefere else ("chromium", "chromium-browser", "google-chrome", "chrome.exe", "chrome")
    navigateur = next((chemin for nom in noms if (chemin := shutil.which(nom))), None)
    if navigateur is None:
        a.error("Chromium ou Chrome est requis pour la fenêtre bureau. Indiquez son exécutable avec VAISSEAU_CHROMIUM, ou utilisez le client Web.")
    return navigateur


def ouvrir_fenetre(navigateur, adresse):
    return subprocess.Popen([navigateur, f"--app={adresse}"])


def main():
    a = arguments()
    o = a.parse_args()
    if o.fenetre:
        adresse = urlsplit(o.fenetre)
        if (adresse.scheme != "http" or adresse.hostname not in ("127.0.0.1", "localhost")
                or adresse.username or adresse.password or adresse.path not in ("", "/")
                or adresse.query or adresse.fragment):
            a.error("--fenetre attend l'adresse locale affichée par le serveur de carrière.")
        return ouvrir_fenetre(navigateur_bureau(a), adresse.geturl()).wait()
    if o.clients:
        from .clients import catalogue
        print(catalogue())
        return
    if o.partie and not o.client:
        a.error("--partie s'utilise avec --client web, bureau, qt, qt2d ou qt3d.")
    if o.client:
        if o.combat or o.abordage or o.assaut or o.plan is not None or o.desktop is not None or o.jouer is not None or o.vaisseau:
            a.error("Choisissez un client de carrière OU un ancien raccourci/exercice, pas les deux.")
        args = ([o.partie] if o.partie else []) + ["--graine", o.graine or "parole"]
        if o.client == "qt2d":
            from .desktop import main as bureau
            return bureau(args)
        if o.client == "qt3d":
            from .desktop_3d import main as bureau
            return bureau(args)
        o.jouer = o.partie or ""
    if o.desktop is not None:
        from .desktop_3d import main as voir_3d
        args = ["--graine", o.graine or "parole"]
        if o.desktop:
            args = [o.desktop, *args]
        return voir_3d(args)
    if o.jouer is not None:
        from .jeu import Jeu
        from .serveur import lancer
        ouvrir_interface = not o.sans_navigateur
        if o.client == "bureau" and ouvrir_interface:
            ouvrir_interface = partial(ouvrir_fenetre, navigateur_bureau(a))
        try:
            jeu = Jeu(o.jouer or None, o.graine or "parole", accueil=not o.jouer, choisir_monde=True)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as erreur:
            a.error(f"{o.jouer} n'est pas une partie que l'on puisse reprendre. {erreur}")
        if o.client == "qt":
            try:
                from .bureau_qt import lancer as lancer_qt
            except ImportError as erreur:
                a.error(f"Qt WebEngine indisponible ({erreur}). Lancez Bureau-Qt ou installez "
                        "les dépendances avec python -m pip install -r requirements-qt.txt")
            try:
                return lancer_qt(jeu, o.port)
            except OSError as erreur:
                a.error(f"Impossible d’ouvrir le serveur local ({erreur}). Essayez --port 0.")
        return lancer(None, o.port, ouvrir_interface, jeu=jeu)
    bord = None
    if o.vaisseau:
        try:
            bord = armer(o.vaisseau)
        except SauvegardeIllisible as erreur:
            a.error(str(erreur))
    graine = o.graine or secrets.token_hex(3)
    if o.abordage or o.assaut:
        d, cyber = ouvrir(o.vaisseau), bord[1]["cyber"] if bord else o.cyber
        if o.assaut:
            options = {**equiper(d)[1], "cyber": cyber}

            def drones():
                combat = Combat(equiper(d)[0], o.techno, o.ia, "drones", **options, profil=groupe(d, options["drones"]), armes=armement(graine))
                print(f"Ils portent {ARMEMENTS[combat.armes]['texte']}.")
                jouer_combat(combat, quittable=False)
                return combat, d
            fin, civils, impacts, *_ = mener(d, options, o.force, graine, o.assaut == "otages", drones)
            print({"prise": "Place prise", "rendue": "La place s'est rendue", "repoussee": "Assaut repoussé", "abandonnee": "Repli"}[fin] + f". Civils morts : {civils}. Impacts reçus : {impacts}.")
        else:
            jouer_abordage(Abordage(d, o.abordage, o.force, graine, cyber))
    elif o.combat and bord:
        print(f"{bord[2]['nom']} : {bord[2]['resume']}.")
        jouer_combat(Combat(bord[0], o.techno, o.ia, o.adversaire, **bord[1], armes=o.armes))
    elif o.combat:
        jouer_combat(Combat(Partie(graine), o.techno, o.ia, o.adversaire, o.cyber, armes=o.armes))
    elif o.plan is not None:
        from .serveur import DEPART, lancer
        fichier = o.plan or DEPART
        try:
            lire_plan(o.plan or None)
        except SauvegardeIllisible as erreur:
            a.error(str(erreur))
        lancer(None, o.port, not o.sans_navigateur, fichier)
    else:
        from .jeu import Jeu
        from .serveur import lancer
        jeu = Jeu(None, o.graine or "parole", accueil=True, choisir_monde=True)
        return lancer(None, o.port, not o.sans_navigateur, jeu=jeu)


if __name__ == "__main__":
    raise SystemExit(main())
