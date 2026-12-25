import argparse
import secrets

from .abordage import BUTS, Abordage, jouer_abordage
from .assaut import mener
from .combat import ADVERSAIRES, CYBERS, IAS, TECHNOS, Combat, jouer_combat
from .interface import jouer
from .materiel import ARMEMENTS, armement, groupe
from .moteur import Partie
from .sauvegarde import SauvegardeIllisible, armer, equiper, lire_plan, ouvrir


def main():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau", description="Le vaisseau, prototype jouable.")
    a.add_argument("--graine", help="rejoue une situation précise ; sinon elle est tirée au sort")
    a.add_argument("--jouer", nargs="?", const="", metavar="FICHIER", help="joue la carrière dans la page, avec pause active ; FICHIER : la partie à reprendre, ou à créer")
    a.add_argument("--desktop", nargs="?", const="", metavar="FICHIER", help="joue la carrière dans le client Qt natif ; FICHIER : partie JSON à reprendre")
    a.add_argument("--texte", action="store_true", help="joue dans le terminal, sans page graphique")
    a.add_argument("--combat", action="store_true", help="exercice de combat dans le terminal")
    a.add_argument("--abordage", choices=BUTS, help="exercice d'abordage dans le terminal : ce que veulent les assaillants")
    a.add_argument("--assaut", choices=("station", "otages"), help="exercice d'assaut dans le terminal : c'est vous qui entrez")
    a.add_argument("--force", type=int, choices=range(4), default=0, help="force des automates pour --abordage et --assaut")
    a.add_argument("--techno", choices=TECHNOS, default="fusion", help="technologie de bord pour --combat")
    a.add_argument("--ia", choices=IAS, default="militaire", help="IA de bord pour --combat")
    a.add_argument("--adversaire", choices=ADVERSAIRES, default="chasseur", help="vaisseau rencontré pour --combat")
    a.add_argument("--cyber", choices=CYBERS, default="hacker", help="spécialistes du piratage à bord pour --combat")
    a.add_argument("--armes", choices=ARMEMENTS, default="missiles", help="ce que porte l'adversaire de --combat")
    a.add_argument("--vaisseau", metavar="FICHIER", help="fait l'exercice de combat avec un vaisseau sauvegardé au chantier")
    a.add_argument("--plan", nargs="?", const="", metavar="FICHIER",
                   help="montre un vaisseau sauvegardé par « python3 -m chantier » ; sans fichier, La Parole")
    a.add_argument("--port", type=int, default=0, help="port de la page graphique")
    a.add_argument("--sans-navigateur", action="store_true", help="n'ouvre pas le navigateur")
    o = a.parse_args()
    if o.desktop is not None:
        if o.jouer is not None:
            a.error("--desktop et --jouer sont incompatibles.")
        try:
            from .desktop import main as lancer_desktop
        except ModuleNotFoundError as erreur:
            if erreur.name == "PySide6":
                a.error("Installer Qt : python -m pip install -r requirements-desktop.txt")
            raise
        return lancer_desktop(([o.desktop] if o.desktop else []) + (["--graine", o.graine] if o.graine else []))
    if o.jouer is not None:
        from .jeu import Jeu
        from .serveur import lancer
        try:
            jeu = Jeu(o.jouer or None, o.graine or "parole", accueil=not o.jouer)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as erreur:
            a.error(f"{o.jouer} n'est pas une partie que l'on puisse reprendre. {erreur}")
        return lancer(None, o.port, not o.sans_navigateur, jeu=jeu)
    bord = None
    if o.vaisseau:
        try:
            bord = armer(o.vaisseau)
        except SauvegardeIllisible as erreur:
            a.error(str(erreur))
    graine = o.graine or secrets.token_hex(3)
    if o.abordage or o.assaut:
        from .serveur import EXEMPLE
        d, cyber = ouvrir(o.vaisseau or EXEMPLE), bord[1]["cyber"] if bord else o.cyber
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
    elif o.texte:
        jouer(Partie(graine))
    elif o.plan is not None:
        from .serveur import EXEMPLE, lancer
        fichier = o.plan or EXEMPLE
        try:
            lire_plan(fichier)
        except SauvegardeIllisible as erreur:
            a.error(str(erreur))
        lancer(None, o.port, not o.sans_navigateur, fichier)
    else:
        from .serveur import lancer
        lancer(graine, o.port, not o.sans_navigateur, bord=o.vaisseau)


if __name__ == "__main__":
    main()
