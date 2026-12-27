"""Quitter une planète, ou s'y arrêter, avec un moteur trop faible pour plonger.

Il pousse vers l'avant sans relâche : le vaisseau s'éloigne en tournant, de plus en plus au large, puis file droit. Ce que cela
coûte dépend du rapport entre la poussée et l'attraction de la planète au port. Très faible, le moteur perd presque toute la
vitesse de l'orbite du port. Aussi fort que l'attraction, il en garde au contraire une bonne part.
Rien n'est posé d'avance : la route est calculée pas à pas, attraction et poussée comprises. Une arrivée est un départ à l'envers.
Longueurs en m, temps en s. Dans courbe(), l'unité est celle du port : son rayon, sa vitesse d'orbite.
"""

from bisect import bisect_left
from functools import lru_cache
from math import atan2, cos, exp, hypot, log, pi, sin, sqrt

from . import transferts as TF
from .puits import ASTRES, BRUSQUE, FORT, HAUT, _ellipse
from .spatial3d import add, cross, dot, mul, norme, sub, unit

CENTRE = {"Lune": "Terre"}   # le port de la Lune tourne autour de la Terre : c'est elle que l'on quitte


def tourne(lieu, acceleration):
    """Vrai si un moteur de cette force doit quitter ce port en tournant. Au-delà, il peut plonger : voir puits.py."""
    if lieu not in ASTRES:
        return False
    if lieu in CENTRE:
        return acceleration < FORT
    _, _, tour, chute = _ellipse(ASTRES[lieu])
    return acceleration < chute / (BRUSQUE * tour)


def concerne(de, vers, acceleration):
    """Vrai si ce voyage commence ou finit en tournant. de : None si l'on est déjà en route."""
    return tourne(vers, acceleration) or de is not None and tourne(de, acceleration)


def _force(lieu, acceleration):
    """Poussée comparée à l'attraction au port, arrondie à 3 % près : les mêmes courbes resservent."""
    x = ASTRES[lieu]
    return round(exp(round(log(max(acceleration * x.port ** 2 / x.mu, 1e-4)) / 0.03) * 0.03), 8)


def _large(force):
    """Vitesse gardée loin de la planète quand on cesse de compter son attraction, en unités du port. Assez pour que la suite ne coûte
    plus rien de particulier, assez peu pour que la planète n'ait guère avancé autour du Soleil."""
    return min(2.0, max(0.5, 3 * sqrt(force)))


@lru_cache(512)
def courbe(force, vite, coup=0.0):
    """[(élan donné, x, y, vx, vy)] du port jusqu'à ce qu'il reste `vite` loin de la planète. coup : élan bref donné au port.
    La route finit dans le sens des x."""
    x, y, u, v, donne, r = 1.0, 0.0, 0.0, 1.0 + coup, coup, []

    def pente(x, y, u, v):
        r3, s = (x * x + y * y) ** 1.5, hypot(u, v)
        return u, v, -x / r3 + force * u / s, -y / r3 + force * v / s

    while True:
        r.append((donne, x, y, u, v))
        loin, s = hypot(x, y), hypot(u, v)
        manque = (vite ** 2 / 2 - s * s / 2 + 1 / loin) / (s * force)   # temps pour gagner l'énergie qui manque, à cette vitesse
        if manque <= 1e-6 or len(r) > 20000:
            break
        h = min(0.06 * loin ** 1.5, 0.1 * loin / s, 0.1 * s / force, manque)
        k1 = pente(x, y, u, v)
        k2 = pente(*(a + h / 2 * b for a, b in zip((x, y, u, v), k1)))
        k3 = pente(*(a + h / 2 * b for a, b in zip((x, y, u, v), k2)))
        k4 = pente(*(a + h * b for a, b in zip((x, y, u, v), k3)))
        x, y, u, v = (a + h / 6 * (p + 2 * q + 2 * m + n) for a, p, q, m, n in zip((x, y, u, v), k1, k2, k3, k4))
        donne += h * force
    c, s = u / hypot(u, v), v / hypot(u, v)
    return tuple((d, x * c + y * s, y * c - x * s, u * c + v * s, v * c - u * s) for d, x, y, u, v in r)


def ouvrir(lieu, sens, direction, voulu, acceleration, elan=0.0):
    """Le départ (sens 1) ou l'arrivée (-1) en tournant. direction : du mouvement, loin de la planète et par rapport à elle.
    voulu : m/s à donner en tout de ce côté du voyage, la planète mise à part. elan : m/s que l'appoint peut donner d'un coup."""
    vite0, force = sqrt(ASTRES[lieu].mu / ASTRES[lieu].port), _force(lieu, acceleration)
    but = voulu / vite0
    coup = min(elan / vite0, sqrt(but * but + 2) - 1)
    libre = sqrt(max(0.0, (1 + coup) ** 2 - 2))   # ce que l'appoint laisse à lui seul
    vite = round(max(libre, min(_large(force), but)), 4)
    if coup:
        coup = round(coup, 4)
    trajet = courbe(force, vite, coup)
    return {"lieu": lieu, "sens": sens, "direction": list(unit(direction)), "force": force, "vite": vite, "coup": coup, "elan": trajet[-1][0] * vite0, "bref": coup * vite0, "reste": vite * vite0, "donne": 0.0, "ecart": 0.0}


def secondes(x, acceleration):
    """Temps qu'il faut encore, à cette poussée, l'élan bref mis à part."""
    return max(0.0, x["elan"] - max(x["donne"], x["bref"])) / acceleration


def ici(x, donne=None):
    """(place, vitesse, direction de la poussée), par rapport à la planète, quand les moteurs ont donné `donne` m/s."""
    astre, trajet = ASTRES[x["lieu"]], courbe(x["force"], x["vite"], x["coup"])
    vite0 = sqrt(astre.mu / astre.port)
    fait = min(max(0.0, x["donne"] if donne is None else donne), x["elan"])
    ou = (fait if x["sens"] > 0 else x["elan"] - fait) / vite0
    i = min(max(1, bisect_left(trajet, (ou,))), len(trajet) - 1) if len(trajet) > 1 else 0
    a, b = trajet[i - 1] if i else trajet[0], trajet[i]
    part = min(1.0, max(0.0, (ou - a[0]) / (b[0] - a[0]))) if b[0] > a[0] else 0.0
    _, px, py, vx, vy = (p + (q - p) * part for p, q in zip(a, b))
    devant, cote = _repere(x)
    # Près du port, on tourne le dessin pour partir de là où la Lune est vraiment, et y arriver.
    angle = x["ecart"] * (1 - ou * vite0 / x["elan"]) if x["elan"] else 0.0
    c, s = cos(angle), sin(angle)
    px, py, vx, vy = px * c - py * s, px * s + py * c, vx * c - vy * s, vx * s + vy * c
    place, avant = add(mul(devant, px * astre.port), mul(cote, py * astre.port)), add(mul(devant, vx), mul(cote, vy))
    return place, mul(avant, vite0 * x["sens"]), unit(avant)


def _repere(x):
    """Deux axes dans le plan de l'orbite. On tourne toujours dans le sens des planètes ; à l'arrivée, le trajet se lit à l'envers."""
    devant = mul(tuple(x["direction"]), x["sens"])
    haut = unit(sub(HAUT, mul(devant, dot(HAUT, devant))))
    return devant, mul(cross(haut, devant), x["sens"])


def viser(x, place):
    """Fait commencer ou finir la route à cette place du port, par rapport à la planète."""
    x["ecart"] = 0.0
    port, (devant, cote) = ici(x, 0.0 if x["sens"] > 0 else x["elan"])[0], _repere(x)
    angle = lambda p: atan2(dot(p, cote), dot(p, devant))
    x["ecart"] = (angle(place) - angle(port) + pi) % (2 * pi) - pi


def passage(x):
    """(place, vitesse), par rapport à la planète, là où l'on cesse de compter son attraction, ou commence à la compter."""
    return ici(x, x["elan"] if x["sens"] > 0 else 0.0)[0], mul(tuple(x["direction"]), x["reste"])


def traverser(de, vers, lieu, ici_, duree, a, coup=0.0, avant=None, tours=3):
    """Un vol entier : quitter de, faire route, s'arrêter à vers. (sortie, poussée de route au départ, à l'arrivée, entrée), ou None.

    de : port que l'on quitte, ou None si l'on est déjà en route. lieu(nom, s) : (place, vitesse) d'un port dans s secondes.
    ici_ : (place, vitesse) de maintenant. avant : la réponse d'un calcul voisin, que l'on reprend."""
    fini = vers if tourne(vers, a) else None
    de = de if de and tourne(de, a) else None
    but = CENTRE.get(vers, vers) if fini else vers
    port, vport = lieu(but, duree)
    p, v = lieu(CENTRE.get(de, de), 0.0) if de else ici_
    if avant:
        sortie, _, _, entree, dv, fin = avant
    else:
        un, deux, dv, fin = TF._deux(tuple(p), tuple(v), tuple(port), tuple(vport), duree, TF.BREF)
        if un == TF.inf:
            return None
    for i in range(tours):
        sortie = ouvrir(de, 1, dv, norme(dv), a, coup) if de and norme(dv) > 1.0 else None
        entree = ouvrir(fini, -1, mul(fin, -1.0), norme(fin), a) if fini and norme(fin) > 1.0 else None
        t1, t2 = secondes(sortie, a) if sortie else 0.0, secondes(entree, a) if entree else 0.0
        if t1 + t2 > 0.97 * duree:
            return None
        p1, v1, p2, v2 = p, v, port, vport
        if sortie:
            (p1, v1), (q, w) = lieu(CENTRE.get(de, de), t1), passage(sortie)
            p1, v1 = add(tuple(p1), q), add(tuple(v1), w)
        if entree:
            (p2, v2), (q, w) = lieu(but, duree - t2), passage(entree)
            p2, v2 = add(tuple(p2), q), add(tuple(v2), w)
        un, deux, d1, f2 = TF._deux(tuple(p1), tuple(v1), tuple(p2), tuple(v2), duree - t1 - t2, a)
        dv = add(d1, mul(tuple(sortie["direction"]), sortie["reste"])) if sortie else d1
        fin = add(f2, mul(tuple(entree["direction"]), -entree["reste"])) if entree else f2
    return (sortie, un, deux, entree, dv, fin) if un < TF.inf else None
