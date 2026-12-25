"""Ce qu'il faut pour découvrir certaines technologies : des ressources, et des lois assez permissives.

Seule la découverte est concernée. Ce qui est déjà inventé se passe de ces approbations.
La société peut remplacer les cadres ci-dessous par les siens (Monde.cadre), lieu par lieu.
"""

import operator
import re

from .catalogue import DONNEES, TECHNOS

LOIS = {"bio": "bioéthique", "techno": "technoéthique", "ia": "droit de l'IA"}
NIVEAUX = ("aucune loi", "une loi lâche", "une loi qui encadre", "une loi qui interdit")
RESSOURCES = {
    "he3": "hélium 3", "platinoides": "platinoïdes", "terres_rares": "terres rares", "actinides": "uranium et thorium",
    "glace": "glace", "deuterium": "deutérium", "biodiversite": "vivant sauvage", "regolithe": "régolithe",
}


def _cadre(bio, techno, ia, **res):
    return {"bio": bio, "techno": techno, "ia": ia, "res": res}


# Le plus permissif que l'on trouve en chaque lieu, loin des yeux compris.
CADRES = {
    "Terre": _cadre(1, 2, 1, biodiversite=2, terres_rares=1, deuterium=1, actinides=1),
    "Lune": _cadre(2, 1, 1, he3=2, regolithe=2, terres_rares=1, glace=1),
    "Mars": _cadre(1, 1, 2, deuterium=2, glace=1, regolithe=1),
    "Vénus": _cadre(2, 2, 1),
    "Ceinture": _cadre(0, 0, 0, platinoides=2, glace=2, actinides=1),
}


def _lire():
    conditions = {}
    for ligne in (DONNEES.parent / "conditions.cfg").read_text(encoding="utf-8").splitlines():
        if not ligne.strip() or ligne.startswith("#"):
            continue
        id_, texte = (x.strip() for x in ligne.split("|"))
        if id_ not in TECHNOS:
            raise ValueError(f"technologie inconnue dans conditions.cfg : {id_}")
        lues = []
        for mot in texte.split():
            cle, sens, n = re.fullmatch(r"(\w+)(<=|>=)(\d)", mot).groups()
            if (cle not in LOIS or sens != "<=") and (cle not in RESSOURCES or sens != ">="):
                raise ValueError(f"condition illisible : {mot}")
            lues.append((cle, int(n)))
        conditions[id_] = tuple(lues)
    return conditions


CONDITIONS = _lire()


def remplies(id_, cadre):
    """Ce lieu, avec ce cadre, permet-il de la découvrir ?"""
    return all(operator.le(cadre[c], n) if c in LOIS else cadre["res"].get(c, 0) >= n for c, n in CONDITIONS.get(id_, ()))


def libelle(id_):
    """En une phrase, ou rien."""
    return ", ".join(f"{LOIS[c]} : au plus {NIVEAUX[n]}" if c in LOIS else f"{RESSOURCES[c]}{' en abondance' if n > 1 else ''}" for c, n in CONDITIONS.get(id_, ()))
