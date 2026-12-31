"""Exercice de clavier hors carrière.

Le lancement du jeu ouvre la carrière hybride. Ce module garde l'ancienne
partie au clavier pour les essais. Il ne s'ouvre pas par `python3 -m vaisseau`.
"""

import argparse
import secrets

from .interface import jouer
from .moteur import Partie


def main():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau.texte", description="Exercice hors carrière : l'ancienne partie au clavier.")
    a.add_argument("--graine", help="rejoue une situation précise ; sinon elle est tirée au sort")
    o = a.parse_args()
    print("Exercice historique · hors carrière")
    jouer(Partie(o.graine or secrets.token_hex(3)))


if __name__ == "__main__":
    main()
