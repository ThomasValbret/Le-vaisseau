"""Comparer l'heure de reconnaissance du port à partir d'une copie de carrière.

Depuis la racine à tester, avec PYTHONPATH=$PWD. Voir les paramètres de
reproduction dans le README. N'applique aucun choix et ne modifie pas le fichier.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import bord3d as B3, detours as DT, horloge as H
from vaisseau.jeu import Jeu


def mesurer(jeu, e):
    c = jeu.c
    arrivee = (e.get("organisation") or {}).get("arrivee")
    return dict(instant=H.instant(c),
                estimation_s=(arrivee - 1) * H.JOUR if arrivee is not None else None,
                au_port=B3.au_port(c), travaux=DT.amarre(c), lieu=c.lieu,
                decision=bool(e.get("decision")), ergols_kg=dict(c.bord3d.vol.ergols))


def rejouer(source, demandes):
    with TemporaryDirectory() as dossier:
        copie = Path(dossier) / "copie.json"
        copie.write_bytes(source)
        jeu = Jeu(str(copie))
        depart = mesurer(jeu, jeu.etat())
        horizon = depart["estimation_s"]
        print(json.dumps(depart))
        for n in demandes:
            avant = H.instant(jeu.c)
            e = jeu.agir(dict(type="temps", secondes=n))
            t = mesurer(jeu, e)
            a = e["avance"]
            assert a["demandees"] == n == a["jouees"] + a["restantes"]
            assert t["instant"] == e["instant"] == avant + a["jouees"]
            if t["au_port"] and horizon is not None:
                t["ecart_depuis_estimation_initiale_s"] = t["instant"] - horizon
            print(json.dumps(dict(**t, **a)))
            if t["decision"] or a["restantes"] or e.get("refus"):
                break


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copie", type=Path)
    cli.add_argument("secondes", type=int, nargs="+")
    args = cli.parse_args()
    if min(args.secondes) <= 0:
        cli.error("Demandes positives attendues.")
    source = args.copie.read_bytes()
    print("Source SHA-256", hashlib.sha256(source).hexdigest())
    rejouer(source, args.secondes)
