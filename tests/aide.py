"""Raccourcis des essais : un chantier ouvert à tous les grades, et un bord qui a déjà ses officiers."""
from unittest.mock import patch

from chantier import contenu as C


def chantier_libre(cas):
    """Le temps d'un essai, chacun peut bâtir sans être colonel ni payer d'influence."""
    for quoi in (patch.object(C, "CHANTIER", 0), patch.dict(C.INFLUENCE_PIECE, {"structure": 0, "equipement": 0})):
        quoi.start()
        cas.addCleanup(quoi.stop)


def officiers(c, **postes):
    """Nomme sans passer par les règles : chef mécanicien, navigatrice et médecin, ou ce que l'on demande."""
    for poste, nom in (postes or {"machines": "Maud", "navigation": "Solène", "medecin": "Awa"}).items():
        c.postes[poste] = nom
        c.equipage[nom]["grade"] = C.OFFICIER
    return c
