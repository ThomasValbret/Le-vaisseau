"""S2 · Mesurer sur un trajet généré les conséquences de la cadence des quarts.

Lancer dans le worktree à mesurer avec PYTHONPATH=$PWD. Aucun changement de
l'horloge ni de l'état du jeu en dehors des commandes de temps et de la reprise.
"""
from collections import Counter
from math import dist
from time import process_time
from unittest.mock import patch

from chantier import horloge as H, quarts as Q, detours as D
from tests.test_stabilisation_quai import reprendre
from tests.test_trajets import partir
from vaisseau.jeu import Jeu


def mesurer(source, pas, coupe, reprise):
    j = Jeu(carriere=reprendre(source))
    avant = H.instant(j.c)
    appels = Counter()
    minutes = Q._pas_bord

    def relever(c, plan, dt, *, a_quai):
        appels[dt] += 1
        return minutes(c, plan, dt, a_quai=a_quai)

    cout = process_time()
    with patch.object(Q, "_pas_bord", relever):
        for i, dt in enumerate((1, 1800) if coupe else (1801,)):
            if i and reprise:
                j = Jeu(carriere=reprendre(j.c))
            if pas is None:
                rep = j.agir({"type": "temps", "secondes": dt})
                assert rep["avance"]["jouees"] == dt
            else:
                Q.avancer_secondes(j.c, dt, pas=pas, attendre_decision=False)
    cout = process_time() - cout
    c = j.c
    assert H.instant(c) == avant + 1801 and D.port_amarrage(c) is None
    vol = c.bord3d.vol
    vues = {(v["coque"], v["observateur_id"], case): v["date"]
            for groupe in c.vie["observations_bord"].values() for case, v in groupe.items()}
    cases = {n: g["case"] for n, g in c.vie["quarts"]["gens"].items()}
    physique = {"centre_masse": vol.centre_masse, "position": vol.position, "vitesse": vol.vitesse,
                "omega": vol.omega, "attitude": vol.attitude}
    print("pas", pas or "Jeu", "coupe", coupe, "reprise", reprise, "coût CPU s", round(cout, 4),
          "appels quarts", dict(appels), "vues", len(vues), "date", H.instant(c))
    return vues, cases, physique, vol.ergols.copy()


def comparer(x, y):
    (a, cases, physique, ergols), (b, autres, cible, reserve) = x, y
    print("écarts au témoin à la minute",
          "cases", [k for k in cases if cases[k] != autres[k]],
          "dates", sum(a[k] != b[k] for k in a.keys() & b.keys()),
          "clés", len(a.keys() ^ b.keys()),
          {k: dist(physique[k], cible[k]) for k in physique},
          "ergols kg", {k: ergols[k] - reserve[k] for k in ergols})


if __name__ == "__main__":
    source = partir("garant")
    ref = mesurer(source, 1, False, False)
    for parametres in ((10, False, False), (10, True, False),
                       (None, True, True), (None, False, False)):
        comparer(mesurer(source, *parametres), ref)
