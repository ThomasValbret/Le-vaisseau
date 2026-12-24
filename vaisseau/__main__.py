import argparse
import secrets

from .interface import jouer
from .moteur import Partie


def main():
    a = argparse.ArgumentParser(prog="python3 -m vaisseau", description="Le vaisseau, prototype jouable.")
    a.add_argument("--graine", help="rejoue une situation précise ; sinon elle est tirée au sort")
    options = a.parse_args()
    jouer(Partie(options.graine or secrets.token_hex(3)))


if __name__ == "__main__":
    main()
