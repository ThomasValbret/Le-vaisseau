"""Un même moteur qui pousse fort et brièvement aux deux bouts du voyage, et presque sans ergols en route.

Un cœur chauffé donne en une heure un grand élan, puis doit refroidir. Au ralenti, il peut encore faire du courant et jeter le même
hydrogène plus vite, avec une poussée minuscule. Ce que la route sobre gagne en vitesse, les deux coups n'ont plus à le donner. Mais
près d'une planète un coup fort rapporte plus qu'il ne coûte (puits.py), et l'autre régime n'en profite pas : le calcul tranche,
date par date. Longueurs en m, temps en s.
"""

from math import inf

from . import puits as PU
from . import transferts as TF
from .spatial3d import mul, norme

BREVE = 0.02   # part du voyage : un coup plus long ne se compte plus comme un coup


def sobre(y):
    """(fois la poussée de la fiche, fois son éjection, nom) du régime qui jette le même ergol plus vite et pousse moins, ou None.
    y : ce que rend propulsions.caracteristiques."""
    if y.get("usage"):
        return None   # déjà réglé pour un autre ergol que celui de sa fiche
    r = [(x["poussee"] / y["poussee"], x["ejection"] / y["ejection"], x["nom"]) for x in y.get("regimes") or ()
         if y["poussee"] and y["ejection"] and x["carburant"] == y["carburant"] and x["duree"] >= y["duree"] and x["poussee"] < y["poussee"] and x["ejection"] > 1.001 * y["ejection"]]
    return max(r, default=None)


def etapes(de, vers, lieu, ou, duree, fort, faible, coups, apres=0.0):
    """Le voyage en trois temps, ou None s'il est impossible.

    lieu(nom, s) : (place, vitesse) d'un port dans s secondes. ou : (place, vitesse) du départ. fort, faible : m/s² des deux régimes.
    coups : m/s que le régime fort donne au plus au départ et à l'arrivée, comptés loin des planètes.
    Rend les deux coups (« depart » et « frein », des vecteurs), les secondes de poussée sobre qui les séparent (« un », « deux »),
    ce que chaque coup demande vraiment (« elans », en m/s) et le temps qu'il prend, chute vers la planète comprise (« durees »). apres : ce temps-là pour l'arrivée, si on le connaît à peu près."""
    avant = 0.0
    for _ in range(3):
        reste = duree - avant - apres
        if reste < 86400.0:
            return None
        p, v = lieu(de, avant) if avant else ou
        port, vport = lieu(vers, duree - apres)
        un, deux, depart, frein = TF.lancer_vers(tuple(p), tuple(v), tuple(port), tuple(vport), reste, faible, *coups)
        if un == inf or un + deux > 0.95 * reste:
            return None
        bas = [PU.plonger(nom, norme(x), fort) if nom else None for nom, x in ((de, depart), (vers, frein))]
        elans = [z.elan if z else norme(x) for z, x in zip(bas, (depart, frein))]
        durees = [z.secondes if z else e / fort for z, e in zip(bas, elans)]
        if any(t > BREVE * duree for t, z in zip(durees, bas) if not z):
            return None
        # Sans plongée, le coup du départ se donne en route : la place de départ ne change pas.
        avant, apres = durees[0] if bas[0] else 0.0, durees[1] if bas[1] else 0.0
    longues = [PU.plus_longue(nom, z, fort) if z else e / fort for nom, z, e in zip((de, vers), bas, elans)]
    return {"depart": depart, "frein": frein, "un": un, "deux": deux, "elans": elans, "durees": durees, "bas": [bool(z) for z in bas], "longue": max(longues)}


def partager(essayer, pleins):
    """Les coups les moins coûteux. essayer(coups) rend (ce que l'on brûle, le vol), ou None. pleins : les deux coups d'un vol sans poussée en route."""
    mieux, parts = None, (1.0, 1.0)
    for pas in (0.2, 0.2, 0.2, 0.08, 0.04):
        ici = parts
        for a, b in ((-pas, 0.0), (0.0, -pas), (-pas, -pas), (pas, 0.0), (0.0, pas)):
            neuf = tuple(min(1.0, max(0.0, x + d)) for x, d in zip(ici, (a, b)))
            x = essayer(tuple(k * e for k, e in zip(neuf, pleins)))
            if x and (mieux is None or x[0] < mieux[0]):
                mieux, parts = (*x, neuf), neuf
        if mieux and parts == ici and pas <= 0.04:
            break
    return mieux and mieux[1]
