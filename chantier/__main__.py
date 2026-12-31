import argparse

from vaisseau.jeu import Jeu
from vaisseau.terminal import jouer


def main(argv=None):
    a = argparse.ArgumentParser(prog="python3 -m chantier", description="Jouer la carrière du Vaisseau au terminal.")
    a.add_argument("fichier", nargs="?", help="sauvegarde de carrière à reprendre")
    a.add_argument("--graine", default="parole", help="graine d'une nouvelle carrière")
    o = a.parse_args(argv)
    try:
        jeu = Jeu(o.fichier, o.graine)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as erreur:
        a.error(str(erreur))
    jouer(jeu)


if __name__ == "__main__":
    main()
