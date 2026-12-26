"""Les trajets autour du Soleil.

On quitte un port qui tourne pour un autre qui tourne. L'élan reste tant qu'on ne pousse pas dans l'autre sens, et le Soleil
courbe la route : à un millième de g il pèse autant que la poussée.
Longueurs en m, temps en s, origine au centre du Soleil. L'année du jeu compte 360 jours : la masse du Soleil suit.
"""

from functools import lru_cache
from math import cos, cosh, inf, pi, sin, sinh, sqrt

from .spatial3d import ChampCentral, add, cross, dot, mul, norme, sub

UA = 149597870700.0
MU = 4 * pi ** 2 * UA ** 3 / (360 * 86400.0) ** 2
RAYON = 6.96e8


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
    while y >= 0 and t > dt:
        if bas < -1e5:   # si vite que le Soleil n'a pas le temps de courber la route
            droite = mul(sub(q, p), 1 / dt)
            return droite, droite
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
    sens = cross(p, v)
    r = _resoudre(p, v, port, vport, reste, a, None)
    # Le port est derrière nous, ou presque en face : faire le tour avec les planètes peut coûter bien moins que d'aller à contresens.
    if dot(cross(p, port), sens) < 0 or dot(p, port) < -0.8 * norme(p) * norme(port):
        r = min(r, _resoudre(p, v, port, vport, reste, a, sens), key=lambda x: x[0] + x[1])
    return r


def lancer(p, v, port, vport, reste, a, elan):
    """Comme deux_poussees, avec d'abord un élan bref, d'au plus `elan` m/s, donné par un moteur d'appoint.
    (poussée au départ, poussée à l'arrivée, élan total à donner au départ, élan demandé à l'appoint)."""
    un, deux, dv = deux_poussees(p, v, port, vport, reste, a)
    if elan <= 0 or norme(dv) < 1.0:
        return un, deux, dv, 0.0
    for _ in range(3):   # le même sens pour l'appoint et pour le moteur de route
        coup = min(elan, norme(dv))
        jet = mul(dv, coup / norme(dv))
        un, deux, suite = deux_poussees(p, add(v, jet), port, vport, reste, a)
        dv = add(jet, suite)
        if norme(dv) < 1.0:
            break
    return un, deux, dv, coup


def prevoir(p, v, port, vport, reste, a, n=12):
    """[(seconde, place)] de la route que deux_poussees a trouvée : pousser, filer, freiner. n points pour chaque partie."""
    un, deux, dv = deux_poussees(p, v, port, vport, reste, a)
    if un + deux > reste:   # le pilote repoussera son arrivée : en attendant, on montre l'élan
        return [(reste * i / n, propager(p, v, reste * i / n)[0]) for i in range(1, n + 1)]
    r, sens = [], mul(dv, 1 / (norme(dv) or 1.0))
    for i in range(1, n + 1):
        t = un * i / n
        r.append((t, add(propager(p, v, t)[0], mul(sens, a * t * t / 2))))
    p1, v1 = propager(p, v, un / 2)
    v1 = add(v1, dv)
    for i in range(1, n + 1):
        t = un + (reste - un - deux) * i / n
        r.append((t, propager(p1, v1, t - un / 2)[0]))
    p2, v2 = propager(p1, v1, reste - (un + deux) / 2)
    frein = sub(propager(port, vport, -deux / 2)[1], v2)
    frein = mul(frein, 1 / (norme(frein) or 1.0))
    for i in range(1, n + 1):
        t = deux * (1 - i / n)
        r.append((reste - t, add(propager(port, vport, -t)[0], mul(frein, a * t * t / 2))))
    return r


def _resoudre(p, v, port, vport, reste, a, sens):
    """sens : normale du plan de vol, ou None pour prendre toujours l'arc le plus court."""
    un = deux = 0.0
    dv = (0.0, 0.0, 0.0)
    trop = 0   # tours de suite où la poussée ne suffit pas
    for _ in range(40):
        vol = reste - (un + deux) / 2
        p1, v1 = propager(p, v, un / 2)
        p2, v2 = propager(port, vport, -deux / 2)
        x = joindre(p1, p2, vol, sens or cross(p1, p2))
        if x is None:
            return inf, inf, dv
        dv, fin = sub(x[0], v1), sub(v2, x[1])
        u, d = norme(dv) / a, norme(fin) / a
        if abs(u - un) + abs(d - deux) < 1.0 + 1e-4 * (u + d):
            return (u, d, dv) if u + d <= reste else (inf, inf, dv)
        # Pousser plus longtemps raccourcit l'erre, donc change la vitesse qu'il faut prendre. En ligne droite, on sait de
        # combien : méthode de Newton. Deux poussées opposées se gênent (c = -1), deux poussées de même sens s'épargnent.
        c = dot(dv, fin) / (norme(dv) * norme(fin) or 1.0)
        m, n = u / (2 * vol), d / (2 * vol)
        det = (1 - m) * (1 - n) - c * c * m * n
        if det <= 0.0:
            trop += 1
            if trop > 3:
                return inf, inf, dv
            un, deux = u, d
        else:
            trop = 0
            e, f = u - un, d - deux
            un, deux = un + ((1 - n) * e - c * n * f) / det, deux + ((1 - m) * f - c * m * e) / det
        un, deux = max(0.0, un), max(0.0, deux)
        if un + deux > reste:   # jamais plus que le temps qu'on a
            un, deux = un * reste / (un + deux), deux * reste / (un + deux)
    return inf, inf, dv
