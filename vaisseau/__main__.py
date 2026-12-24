import argparse
import secrets

from .combat import ADVERSAIRES, CYBERS, IAS, TECHNOS, Combat, executer_combat, texte_combat
from .interface import jouer, simplifier
from .moteur import OrdreInvalide, Partie
from .sauvegarde import SauvegardeIllisible, armer, lire_plan


def jouer_combat(combat, lire=input, ecrire=print):
    ecrire("EXERCICE DE COMBAT. Tapez « aide » pour les commandes.")
    ecrire(texte_combat(combat))
    while not combat.fin:
        try:
            mots = simplifier(lire("\n> ")).split()
        except (EOFError, KeyboardInterrupt):
            ecrire("\nCombat interrompu.")
            return
        if mots and mots[0] in ("quitter", "q"):
            return
        try:
            ecrire(executer_combat(combat, mots))
        except OrdreInvalide as erreur:
            ecrire(f"Impossible : {erreur} Rien n'a changé.")
            continue
        if mots and mots[0] in ("fin", "f", "ia") and not combat.fin:
            ecrire(texte_combat(combat))
    ecrire("\nAU RETOUR\n  " + "\n  ".join(combat.retour()))


def main():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau", description="Le vaisseau, prototype jouable.")
    a.add_argument("--graine", help="rejoue une situation précise ; sinon elle est tirée au sort")
    a.add_argument("--texte", action="store_true", help="joue dans le terminal, sans page graphique")
    a.add_argument("--combat", action="store_true", help="exercice de combat dans le terminal")
    a.add_argument("--techno", choices=TECHNOS, default="fusion", help="technologie de bord pour --combat")
    a.add_argument("--ia", choices=IAS, default="militaire", help="IA de bord pour --combat")
    a.add_argument("--adversaire", choices=ADVERSAIRES, default="chasseur", help="vaisseau rencontré pour --combat")
    a.add_argument("--cyber", choices=CYBERS, default="hacker", help="spécialistes du piratage à bord pour --combat")
    a.add_argument("--vaisseau", metavar="FICHIER", help="fait l'exercice de combat avec un vaisseau sauvegardé au chantier")
    a.add_argument("--plan", nargs="?", const="", metavar="FICHIER",
                   help="montre un vaisseau sauvegardé par « python3 -m chantier » ; sans fichier, La Parole")
    a.add_argument("--port", type=int, default=0, help="port de la page graphique")
    a.add_argument("--sans-navigateur", action="store_true", help="n'ouvre pas le navigateur")
    o = a.parse_args()
    bord = None
    if o.vaisseau:
        try:
            bord = armer(o.vaisseau)
        except SauvegardeIllisible as erreur:
            a.error(str(erreur))
    graine = o.graine or secrets.token_hex(3)
    if o.combat and bord:
        print(f"{bord[2]['nom']} : {bord[2]['resume']}.")
        jouer_combat(Combat(bord[0], o.techno, o.ia, o.adversaire, **bord[1]))
    elif o.combat:
        jouer_combat(Combat(Partie(graine), o.techno, o.ia, o.adversaire, o.cyber))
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
