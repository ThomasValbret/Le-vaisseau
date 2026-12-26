"""Les trajets d'un moteur faible, autour du Soleil.

À un millième de g, l'attraction du Soleil pèse autant que la poussée : on ne file pas droit, on change d'orbite.
Longueurs en m, temps en s, origine au centre du Soleil. L'année du jeu compte 360 jours : la masse du Soleil suit.
"""

from functools import lru_cache
from math import cos, cosh, inf, pi, sin, sinh, sqrt

from .spatial3d import ChampCentral, add, cross, dot, mul, norme, sub

UA = 149597870700.0
MU = 4 * pi ** 2 * UA ** 3 / (360 * 86400.0) ** 2
RAYON = 6.96e8
FAIBLE = 0.03   # m/s² : sous cette accélération, le Soleil compte autant que le moteur


def soleil():
    return ChampCentral(MU, RAYON)


def _stumpff(z):
    if z > 1e-4:
        r = sqrt(z)
        return (1 - cos(r)) / z, (r - sin(r)) / r ** 3
    if z < -1e-4:
        r = sqrt(-z)
        return (1 - cosh(r)) / z, (sinh(r) - r) / r ** 3
    return 1 / 2 - z / 24 + z * z / 720, 1 / 6 - z / 120 + z * z / 5040


def propager(p, v, dt):
    """(place, vitesse) après dt secondes sans pousser."""
    if not dt:
        return tuple(p), tuple(v)
    r0, vr = norme(p), dot(p, v) / norme(p)
    alpha = 2 / r0 - dot(v, v) / MU
    rm = sqrt(MU)
    x = rm * abs(alpha) * dt if abs(alpha) * r0 > 1e-3 else rm * dt / r0
    for _ in range(60):   # Newton sur l'anomalie universelle
        z = alpha * x * x
        c, s = _stumpff(z)
        f = r0 * vr / rm * x * x * c + (1 - alpha * r0) * x ** 3 * s + r0 * x - rm * dt
        d = r0 * vr / rm * x * (1 - z * s) + (1 - alpha * r0) * x * x * c + r0
        pas = f / d
        x -= pas
        if abs(pas) < 1e-11 * abs(x):
            break
    z = alpha * x * x
    c, s = _stumpff(z)
    f, g = 1 - x * x / r0 * c, dt - x ** 3 / rm * s
    q = add(mul(p, f), mul(v, g))
    r = norme(q)
    fp, gp = rm / (r * r0) * (z * s - 1) * x, 1 - x * x / r * c
    return q, add(mul(p, fp), mul(v, gp))


def joindre(p, q, dt, sens):
    """(vitesse au départ, vitesse à l'arrivée) de l'orbite qui va de p à q en dt secondes, moins d'un tour, dans le sens
    de rotation `sens`. None si le calcul n'a pas de réponse : demi-tour exact autour du Soleil, ou temps trop court."""
    r1, r2 = norme(p), norme(q)
    croise = cross(p, q)
    c_ = dot(p, q) / (r1 * r2)
    s_ = norme(croise) / (r1 * r2)
    if dot(croise, sens) < 0:
        s_ = -s_
    if 1 + c_ < 1e-9:
        return None
    # A = sin θ √(r1 r2 / (1 − cos θ)) ; écrit ainsi, il reste juste pour les tout petits angles.
    a = sqrt(r1 * r2 * (1 + c_)) * (1 if s_ >= 0 else -1)

    def temps(z):
        c, s = _stumpff(z)
        y = r1 + r2 + a * (z * s - 1) / sqrt(c)
        return (y, inf if y < 0 else ((y / c) ** 1.5 * s + a * sqrt(y)) / sqrt(MU))

    bas, haut = -4 * pi ** 2 * 4, 4 * pi ** 2 * 0.9999
    if temps(haut)[1] < dt:
        return None
    y, t = temps(bas)
    while y >= 0 and t > dt and bas > -1e6:
        bas *= 4
        y, t = temps(bas)
    for _ in range(200):
        z = (bas + haut) / 2
        y, t = temps(z)
        if y < 0 or t < dt:
            bas = z
        else:
            haut = z
        if haut - bas < 1e-13 * max(1.0, abs(z)):
            break
    y = temps(z)[0]
    if y <= 0:
        return None
    f, g, gp = 1 - y / r1, a * sqrt(y / MU), 1 - y / r2
    if not g:
        return None
    return mul(sub(q, mul(p, f)), 1 / g), mul(sub(mul(q, gp), p), 1 / g)


@lru_cache(256)   # le pilote pose plusieurs fois la même question dans un même pas
def deux_poussees(p, v, port, vport, reste, a):
    """(poussée au départ, poussée à l'arrivée, sa direction au départ), les deux premières en secondes.

    Chaque poussée dure ; on la remplace par un élan donné en son milieu. inf si aucun trajet ne convient.
    """
    un = deux = 0.0
    dv = (0.0, 0.0, 0.0)
    sens = cross(p, v)
    pas = None   # dernier changement de (un, deux)
    for _ in range(40):
        vol = reste - (un + deux) / 2
        if vol < 0.02 * reste:
            return inf, inf, dv
        p1, v1 = propager(p, v, un / 2)
        p2, v2 = propager(port, vport, -deux / 2)
        x = joindre(p1, p2, vol, sens)
        if x is None:
            return inf, inf, dv
        dv = sub(x[0], v1)
        neuf = norme(dv) / a, norme(sub(v2, x[1])) / a
        ecart = neuf[0] - un, neuf[1] - deux
        un, deux = neuf
        if abs(ecart[0]) + abs(ecart[1]) < 1.0 + 1e-4 * (un + deux):
            return un, deux, dv
        if pas:
            # Près du freinage, chaque tour ne corrige qu'un dixième de l'erreur : on prolonge la suite.
            r = (ecart[0] * pas[0] + ecart[1] * pas[1]) / (pas[0] ** 2 + pas[1] ** 2)
            if abs(r) < 0.98:
                un = max(0.0, un + ecart[0] * r / (1 - r))
                deux = max(0.0, deux + ecart[1] * r / (1 - r))
            pas = None
        else:
            pas = ecart
    return inf, inf, dv
