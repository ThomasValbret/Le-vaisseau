"""Comparer les coupures plus tardives sur une même reprise en vol."""
from tests.test_marche_vol import partir, reprendre, etat, Jeu
from chantier import horloge as H
from math import dist
j = Jeu(carriere=reprendre(partir("garant")))
assert j.avancer_secondes(900)["avance"]["jouees"] == 900
def suite(durees):
    y=Jeu(carriere=reprendre(j.c))
    for dt in durees:
        assert y.avancer_secondes(dt)["avance"]["jouees"] == dt
    return etat(y.c)
ref=suite([901])
for d in ([60,841],[1,900],[30,871]):
    v=suite(d)
    print(H.instant(j.c), d, [k for k in ref if ref[k]!=v[k]],
          "écart m",dist(ref["position"],v["position"]), "écart gaz g",1000*(ref["ergols"]["gaz"]-v["ergols"]["gaz"]))
