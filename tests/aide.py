"""Raccourcis des essais : un chantier ouvert à tous les grades, et un bord qui a déjà ses officiers."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from chantier import contenu as C
from chantier.vaisseau import Vaisseau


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


def ancien_vaisseau(cas):
    """Le temps d'un essai, La Parole est celle d'avant : un étage couché, à fusion, tel qu'une ancienne partie le garde.

    Les essais qui frappent ou percent une case précise le font sur ce plan-là ; l'essai vaut pour tout vaisseau.
    """
    quoi = patch.object(Vaisseau, "depart", classmethod(lambda cls: cls.importer(json.loads(ANCIEN))))
    quoi.start()
    cas.addCleanup(quoi.stop)


ANCIEN = (Path(__file__).parent / "ancien_depart.json").read_text(encoding="utf-8")


def module_ancien_vaisseau():
    """La même chose pour tout un fichier : `setUpModule = module_ancien_vaisseau`."""
    ancien_vaisseau(SimpleNamespace(addCleanup=unittest.addModuleCleanup))
