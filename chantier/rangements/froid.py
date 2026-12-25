"""Interface des rangements froids utilisée par l'inventaire à bord."""

from . import specialises
from .specialises import SEC, capacite, exige_support, motif, reseau_disponible, support

__all__ = ("LOCAUX", "SEC", "capacite", "exige_support", "motif", "reseau_disponible", "support", "type_sur")

LOCAUX = {nom: specialises.LOCAUX[nom] for nom in sorted(specialises.AVEC_CASIER_SEC)}


def type_sur(vaisseau, case):
    tuile = specialises.type_sur(vaisseau, case)
    return tuile if tuile in LOCAUX else None
