import argparse
import secrets
import subprocess
import sys

from . import lancement

from .abordage import BUTS, Abordage, jouer_abordage
from .assaut import mener
from .combat import ADVERSAIRES, CYBERS, IAS, TECHNOS, Combat, jouer_combat
from .materiel import ARMEMENTS, armement, groupe
from .moteur import Partie
from .sauvegarde import SauvegardeIllisible, armer, equiper, lire_plan, ouvrir


def arguments():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau", description="Le vaisseau : la carrière, et des exercices hors carrière.")
    groupe = a.add_mutually_exclusive_group()
    groupe.add_argument("--choisir", action="store_true", help="redemander où jouer, même avec une préférence")
    groupe.add_argument("--client", choices=lancement.HOTES, help="afficher la même passerelle dans le navigateur ou dans une fenêtre Qt")
    a.add_argument("--partie", metavar="FICHIER", help="sauvegarde de carrière à reprendre")
    a.add_argument("--graine", help="graine proposée pour générer le monde. Par défaut, parole pour la carrière et tirage au sort pour les exercices")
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
    return a


def main():
    a = arguments()
    o = a.parse_args()
    exercice = o.combat or o.abordage or o.assaut or o.plan is not None
    if exercice and (o.partie or o.client or o.choisir):
        a.error("Les exercices hors carrière se lancent séparément.")
    if not exercice:
        if o.vaisseau:
            a.error("--vaisseau est réservé aux exercices hors carrière.")
        if o.client == "bureau" and o.sans_navigateur:
            a.error("--sans-navigateur est réservé à l'affichage Web.")
        if o.choisir and o.sans_navigateur:
            a.error("--choisir ne s'utilise pas avec --sans-navigateur.")
        if not o.client:
            o.client = "web" if o.sans_navigateur else lancement.choisir(o.choisir)
            if not o.client:
                return 0
            if o.client == "bureau":
                from outils import lancer_qt
                try:
                    python = lancer_qt.choisir_python()
                    if not python:
                        lancement.memoriser(None)
                        return 0
                    if python != sys.executable:
                        # Seul l'interpréteur qui ouvre la fenêtre crée le jeu.
                        args = ["--client", "bureau", "--port", str(o.port)]
                        if o.partie:
                            args.extend(["--partie", o.partie])
                        if o.graine:
                            args.extend(["--graine", o.graine])
                        return subprocess.call([python, "-m", "vaisseau", *args])
                except (OSError, subprocess.CalledProcessError) as erreur:
                    if lancement.preference() == "bureau":
                        try:
                            lancement.memoriser(None)
                        except OSError:
                            pass
                    a.error(f"Préparation de Qt impossible ({erreur}). Relancez avec --choisir.")
        try:
            with lancement.session():
                return ouvrir_carriere(o, a)
        except OSError as erreur:
            a.error(f"Impossible d’ouvrir Le Vaisseau. {erreur}")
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
        lancer(port=o.port, ouvrir=not o.sans_navigateur, fichier=fichier)


def ouvrir_carriere(o, a):
    from .jeu import Jeu
    try:
        jeu = Jeu(o.partie, o.graine or "parole", accueil=not o.partie, choisir_monde=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as erreur:
        a.error(f"Reprise impossible pour {o.partie}. {erreur}")
    if o.client == "bureau":
        try:
            from .bureau_qt import lancer
        except ImportError as erreur:
            a.error(f"Qt WebEngine indisponible ({erreur}). Lancez Le Vaisseau ou installez "
                    "les dépendances avec python -m pip install -r requirements-qt.txt")
        return lancer(jeu, o.port)
    from .serveur import lancer
    return lancer(port=o.port, ouvrir=not o.sans_navigateur, jeu=jeu)


if __name__ == "__main__":
    raise SystemExit(main())
