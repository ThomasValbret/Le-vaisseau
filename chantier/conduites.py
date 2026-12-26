"""L'eau et l'oxygène circulent dans les murs : dans la coque, les cloisons, les cadres de porte et les gaines d'échelle.

Les tuyaux passent du côté intérieur. Une plaque de blindage se pose en plus, dehors : elle ne protège pas une conduite
quand la paroi elle-même cède. Une paroi hors service coupe la conduite et la laisse fuir.
Une pièce est desservie quand un mur en état la relie à la source. Rien n'est enregistré : tout se relit sur le plan.
"""

from collections import deque

from . import contenu as C
from .vaisseau import SEUIL_MARCHE, autour, contact

FUITE_EAU = 150.0      # litres par jour et par paroi percée
FUITE_OXYGENE = 5.0    # kg par jour et par paroi percée
SOURCES = {"eau": ("reserve_eau",), "oxygene": ("reserve_oxygene",)}


def actif(v, fluide="eau"):
    """Un vaisseau dessiné sans réserve garde les règles d'avant : ses conduites ne sont pas suivies."""
    return any(t["type"] in SOURCES[fluide] for _, t in v.tuiles())


def _mur(d):
    s = d.get("structure")
    return s if s and s["type"] not in ("pont", "chassis") else None


def _empreinte(v):
    r = []
    for p, d in v.cases.items():
        s, e = d.get("structure"), d.get("equipement")
        r.append((p, s and s["type"], bool(s and s["etat"] >= SEUIL_MARCHE), e and e["type"]))
    return hash(tuple(r))


def _lire(v):
    cle = _empreinte(v)
    garde = getattr(v, "_conduites", None)
    if garde and garde[0] == cle:
        return garde[1]
    troncon, n = {}, 0
    for p, d in v.cases.items():
        s = _mur(d)
        if p in troncon or not s or s["etat"] < SEUIL_MARCHE:
            continue
        n += 1
        file = deque([p])
        troncon[p] = n
        while file:
            for q in contact(file.popleft()):
                s = _mur(v.cases.get(q, {}))
                if q not in troncon and s and s["etat"] >= SEUIL_MARCHE:
                    troncon[q] = n
                    file.append(q)
    pieces = []
    for cases, _ in v.compartiments():
        cases = set(cases)
        types = {v.cases[p]["equipement"]["type"] for p in cases if v.cases[p].get("equipement")}
        murs = {troncon[q] for p in cases for q in (*autour(p), p) if q in troncon}
        pieces.append((cases, types, murs))
    percees = [p for p, d in v.cases.items() if (s := _mur(d)) and s["type"] in ("coque", "cloison") and s["etat"] < SEUIL_MARCHE]
    r = {"pieces": pieces, "percees": percees}
    v._conduites = (cle, r)
    return r


def percees(v):
    """Les parois rompues, dont la conduite fuit."""
    return list(_lire(v)["percees"])


def desservies(v, fluide="eau"):
    """Les cases que ce fluide atteint."""
    if not actif(v, fluide):
        return set(v.cases)
    pieces = _lire(v)["pieces"]
    alimentes = set().union(*(murs for _, types, murs in pieces if types & set(SOURCES[fluide])), set())
    return set().union(*(cases for cases, _, murs in pieces if murs & alimentes), set())


def coupes(v, fluide="eau"):
    """Les machines qui ont besoin de ce fluide et ne le reçoivent plus : [(case, type)]."""
    besoin = ("cuisine", "sanitaires", "medical", "recycleur_eau") if fluide == "eau" else ("recycleur",)
    ici = desservies(v, fluide)
    return [(p, t["type"]) for p, t in v.tuiles() if t["type"] in besoin and p not in ici]


def noms(cles):
    return ", ".join(sorted({C.TUILES[k]["nom"].lower() for k in cles}))
