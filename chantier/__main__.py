import argparse

from .carriere import Carriere

if __name__ == "__main__":
    from vaisseau.campagne import jouer  # la carrière, avec ses rares combats

    a = argparse.ArgumentParser(prog="python3 -m chantier", description="Bâtir et commander La Parole, vaisseau garant de l'ONU.")
    a.add_argument("--graine", default="parole", help="change les courriers et les impacts ; sans elle : parole")
    jouer(Carriere(a.parse_args().graine))
