"""Contre-épreuve déterministe de la détection d’une salve froide au pas du monde."""

from unittest.mock import patch

from chantier import horloge as H, registre_spatial as RS
from chantier.spatial3d import add, mul
from tests.test_impacts_monde import ImpactsMonde


cas = ImpactsMonde()
jeu, bataille, navire = cas.partie()
carriere = jeu.c
H.reprendre(carriere)
carriere.vie["horloge"]["seconde"] = 29
fiche = cas.salve(bataille, navire["id"], manque=True)
groupe = bataille.salves.vue(fiche)
cible, vitesse = RS.etat_cible(carriere, navire["id"], H.instant(carriere))
fiche["p"] = list(add(cible, mul(bataille.ancrage.repere.ey, 5000)))
fiche["v"] = list(vitesse)

with patch.object(bataille, "_reussit", return_value=True) as observation:
    H.avancer(carriere, 1, lambda dt: bataille._voler_salve(groupe), lambda n: [], lambda: 1)

assert H.instant(carriere) % 30 == 0
assert RS.projectiles(carriere)[fiche["id"]] is fiche
print(f"instant={H.instant(carriere)}, régime={groupe.regime}, repérée={groupe.reperee}")
print(f"observations={observation.call_args_list}")
assert groupe.reperee, "une observation favorable doit pouvoir révéler une salve froide au défenseur"
