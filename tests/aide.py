"""Raccourcis des essais : un chantier ouvert à tous les grades, et un bord qui a déjà ses officiers."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from chantier import contenu as C
from chantier import flotte as F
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


def moteur_vif(cas):
    """Le temps d'un essai, la fusion donne un trajet d'un jour ou deux.

    Pour les essais qui portent sur les règles du vol ou sur la vie à bord, pas sur les durées :
    les vrais chiffres du moteur ont leurs propres essais, dans test_trajets.
    """
    for quoi in (patch.dict(C.TUILES["moteur"], {"poussee": 20, "ejection": 10000}),
                 patch.dict(F._plans, clear=True)):   # les modèles composés avec ce moteur ne servent pas aux essais suivants
        quoi.start()
        cas.addCleanup(quoi.stop)


def quitter_la_planete(c):
    """Un moteur faible met un mois ou deux à s'éloigner en tournant : on saute à la fin de cette sortie."""
    from chantier import bord3d as B3
    from chantier import evasion as EV
    B3.avancer(c, 1)
    x = c.vie["solaire"]["evasion"]
    c.vie["solaire"]["secondes"] += EV.secondes(x, B3.PLEIN * B3.acceleration_disponible(c))
    x["donne"] = x["elan"]
    B3.avancer(c, 1)


def ancien_vaisseau(cas):
    """Le temps d'un essai, La Parole est celle d'avant : un étage couché, à fusion, tel qu'une ancienne partie le garde.

    Les essais qui frappent ou percent une case précise le font sur ce plan-là ; l'essai vaut pour tout vaisseau.
    """
    moteur_vif(cas)
    quoi = patch.object(Vaisseau, "depart", classmethod(lambda cls: cls.importer(json.loads(ANCIEN))))
    quoi.start()
    cas.addCleanup(quoi.stop)


ANCIEN = (Path(__file__).parent / "ancien_depart.json").read_text(encoding="utf-8")


def module_ancien_vaisseau():
    """La même chose pour tout un fichier : `setUpModule = module_ancien_vaisseau`."""
    ancien_vaisseau(SimpleNamespace(addCleanup=unittest.addModuleCleanup))


def module_parole_a_fission():
    """Le temps d'un fichier, La Parole a six réacteurs à fission et 32 moteurs ioniques : la poussée la plus faible qui aille quelque part.

    Pour les essais qui portent sur un moteur très faible, ou qui montent d'autres moteurs à ces places-là.
    """
    plan = (IONIQUES, C.PLAN_DEPART[1].replace("RRR", "xxx"), *C.PLAN_DEPART[2:])
    for quoi in (patch.object(C, "PLAN_DEPART", plan), patch.object(C, "ACIER_DEPART", ("moteur_ionique",)), patch.object(C, "VERSIONS_DEPART", {})):
        quoi.start()
        unittest.addModuleCleanup(quoi.stop)


IONIQUES = """\
.....................
.....................
.....................
....~.~.~..~.~.~.....
......~.~.~~.~.~.....
....~.~......~.~.....
....~.~...^..~.~.....
.....................
.....~.~.~~.~.~......
....~.~.~..~.~.~.....
.....................
.....................
"""


def tenir_pupitre(c, pupitre):
    """Prépare un scénario physique de test, sans téléporter un opérateur."""
    from chantier import branle_bas as BR, quarts as Q
    if not BR.etat(c):
        BR.sonner(c)
    for _ in range(20):
        if pupitre in BR.occupants(c):
            return BR.occupants(c)[pupitre]
        Q.avancer(c, 1)
    raise AssertionError(f"Personne n'a rejoint le pupitre {pupitre}.")
