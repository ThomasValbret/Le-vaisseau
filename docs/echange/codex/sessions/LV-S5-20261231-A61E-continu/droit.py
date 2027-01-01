"""Contrôle du titulaire et de la composition de l'air depuis les sauvegardes de décision."""

import sys
from pathlib import Path
from longs import diagnostic, Jeu
from departs import ecrire
from reseau import releve
from chantier import bord3d as B3


def situation(k):
    j = Jeu(Path("local") / k / "partie-choix.json")
    e = j.etat()
    c = j.c
    p = diagnostic(j, e)
    s = c.bord3d
    lieu = s.plan.gens.get(c.capitaine["nom"])
    if lieu:
        a = lieu.case
        p.update(
            local=releve(j)["temperature_local"],
            O2=s.o2(a),
            CO2=s.co2(a),
            souffle=B3._souffle(s, a),
        )
    p.update(
        voyage=c.modele,
        remplacants=len(c.anciens),
        successeur=bool(c.successeur()),
        poste=c.capitaine["nom"] in c.vie["quarts"]["gens"],
        production=s.reseau["production"],
        service=s.reseau["servie"],
    )
    Path("mesures").mkdir(exist_ok=True)
    ecrire(Path("mesures") / ("droit-" + k + ".json"), p)
    print(
        k,
        p["etat"],
        p["conscience"],
        p.get("O2"),
        p.get("CO2"),
        p.get("local"),
        p["effectifs"],
        p["remplacants"],
        p["successeur"],
        p["production"],
        flush=True,
    )


if __name__ == "__main__":
    for k in sys.argv[1:]:
        situation(k)
