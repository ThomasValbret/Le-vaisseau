import argparse

from .carriere import Carriere
from .interface import jouer

if __name__ == "__main__":
    a = argparse.ArgumentParser(prog="python3 -m chantier", description="Bâtir et commander La Parole, vaisseau garant de l'ONU.")
    a.add_argument("--graine", default="parole", help="change les courriers et les impacts")
    jouer(Carriere(a.parse_args().graine))
