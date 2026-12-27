"""Les trajets autour du Soleil.

On quitte un port qui tourne pour un autre qui tourne. L'élan reste tant qu'on ne pousse pas dans l'autre sens, et le Soleil
courbe la route : à un millième de g il pèse autant que la poussée.
Longueurs en m, temps en s, origine au centre du Soleil. La masse du Soleil est la vraie : les astres suivent donc leurs vraies années (societe/ephemerides.py).
"""

from functools import lru_cache
from math import copysign, cos, cosh, inf, isfinite, log, pi, sin, sinh, sqrt

from .spatial3d import ChampCentral, add, cross, dot, mul, norme, sub

UA = 149597870700.0
MU = 1.32712440018e20   # m³/s², constante de gravitation fois masse du Soleil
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
    if alpha < 0:   # trop vite pour rester en orbite : l'anomalie ne croît plus qu'en logarithme du temps
        q = sqrt(-1 / alpha)
        x = copysign(q * log(1 + abs(dt) * rm / q ** 3), dt)
    bas, haut = -inf, inf   # le temps croît toujours avec x : on sait de quel côté est la réponse
    for _ in range(200):   # Newton sur l'anomalie universelle, ramené entre ces bornes quand il s'emballe
        z = alpha * x * x
        c, s = _stumpff(z)
        f = r0 * vr / rm * x * x * c + (1 - alpha * r0) * x ** 3 * s + r0 * x - rm * dt
        d = r0 * vr / rm * x * (1 - z * s) + (1 - alpha * r0) * x * x * c + r0
        bas, haut = (x, haut) if f < 0 else (bas, x)
        suivant = x - f / d
        if not bas < suivant < haut and f:
            suivant = (bas + haut) / 2 if isfinite(bas + haut) else suivant
        pas = x - suivant
        x = suivant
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


def deux_poussees(p, v, port, vport, reste, a):
    """(poussée au départ, poussée à l'arrivée, sa direction au départ), les deux premières en secondes.

    Chaque poussée dure ; on la remplace par un élan donné en son milieu. inf si aucun trajet ne convient.
    """
    return _deux(p, v, port, vport, reste, a)[:3]


@lru_cache(256)   # le pilote pose plusieurs fois la même question dans un même pas
def _deux(p, v, port, vport, reste, a):
    """deux_poussees, avec en plus l'écart de vitesse à annuler à l'arrivée."""
    sens = cross(p, v)
    r = _resoudre(p, v, port, vport, reste, a, None)
    # Le port est derrière nous, ou presque en face : faire le tour avec les planètes peut coûter bien moins que d'aller à contresens.
    if dot(cross(p, port), sens) < 0 or dot(p, port) < -0.8 * norme(p) * norme(port):
        r = min(r, _resoudre(p, v, port, vport, reste, a, sens), key=lambda x: x[0] + x[1])
    return r


BREF = 10.0   # m/s² : une poussée si forte que sa durée ne compte plus à l'échelle du voyage


def lancer(p, v, port, vport, reste, a, elan, frein=0.0):
    """Comme deux_poussees, avec un régime fort et bref aux deux bouts : au plus `elan` m/s au départ, `frein` m/s à l'arrivée.
    (poussée au départ, poussée à l'arrivée, élan total à donner au départ, élan bref du départ, élan bref de l'arrivée)."""
    un, deux, dv, jet, choc = _lancer(p, v, port, vport, reste, a, elan, frein)
    return un, deux, dv, norme(jet), norme(choc)


def lancer_vers(p, v, port, vport, reste, a, elan, frein):
    """Le même calcul : (poussée au départ, poussée à l'arrivée, les deux élans brefs avec leur direction)."""
    un, deux, _, jet, choc = _lancer(p, v, port, vport, reste, a, elan, frein)
    return un, deux, jet, choc


def _lancer(p, v, port, vport, reste, a, elan, frein):
    rien = (0.0, 0.0, 0.0)
    if elan <= 0 and frein <= 0:
        return *_deux(p, v, port, vport, reste, a)[:3], rien, rien
    # D'abord comme si tout était bref : le régime de la route, seul, n'aurait peut-être pas de réponse.
    un, deux, dv, fin = _deux(p, v, port, vport, reste, BREF)
    if un < inf and (elan > 0 and norme(dv) >= 1.0 or frein > 0 and norme(fin) >= 1.0):
        for _ in range(3):   # le même sens pour le régime bref et pour celui de la route
            coup, retenue = min(max(elan, 0.0), norme(dv)), min(max(frein, 0.0), norme(fin))
            jet, choc = mul(dv, coup / (norme(dv) or 1.0)), mul(fin, retenue / (norme(fin) or 1.0))
            # Le frein bref finit le voyage : le régime de la route n'a qu'à amener le vaisseau à cette vitesse-là.
            un, deux, suite, reliquat = _deux(p, add(v, jet), port, sub(vport, choc), reste, a)
            dv, fin = add(jet, suite), add(choc, reliquat)
        return un, deux, dv, jet, choc
    return *_deux(p, v, port, vport, reste, a)[:3], rien, rien


@lru_cache(256)
def bref(p, v, port, vport, reste):
    """(élan au départ, élan à l'arrivée, m/s à donner en route pour l'inclinaison), si toutes les poussées sont brèves, ou None.

    Corriger l'inclinaison en route n'est pas toujours le mieux : on essaie aussi de viser la vraie place dès le départ."""
    un, deux, dv, fin = _deux(p, v, port, vport, reste, BREF)
    r = [(dv, fin, max(0.0, deux * BREF - norme(fin)))] if un < inf else []
    if x := joindre(p, port, reste, cross(p, v)):
        r.append((sub(x[0], v), sub(vport, x[1]), 0.0))
    return min(r, key=lambda z: norme(z[0]) + norme(z[1]) + z[2], default=None)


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


DEMI_TOUR = -0.5   # cosinus : au-delà de 120 degrés à parcourir, on ne corrige pas encore l'inclinaison


def _loin(p, but):
    return dot(p, but) <= DEMI_TOUR * norme(p) * norme(but)


def _dans_le_plan(p, v, but, loin):
    """(place à viser, inclinaison remise à plus tard, en radians).

    Vers l'autre côté du Soleil, un écart de deux degrés entre les orbites obligerait à partir presque à la verticale. On vise
    donc d'abord sans quitter son plan. Une fois moins loin, viser la vraie place corrige l'inclinaison pour bien moins cher.
    """
    n = cross(p, v)
    if not loin or not norme(n):
        return but, 0.0
    n = mul(n, 1 / norme(n))
    haut = dot(but, n)
    plat = sub(but, mul(n, haut))
    return mul(plat, norme(but) / norme(plat)), abs(haut) / norme(but)


def _resoudre(p, v, port, vport, reste, a, sens):
    """sens : normale du plan de vol, ou None pour prendre toujours l'arc le plus court."""
    un = deux = 0.0
    dv = fin = (0.0, 0.0, 0.0)
    trop = 0   # tours de suite où la poussée ne suffit pas
    for tour in range(40):
        vol = reste - (un + deux) / 2
        p1, v1 = propager(p, v, un / 2)
        p2, v2 = propager(port, vport, -deux / 2)
        if tour < 4:   # ensuite on s'y tient : juste à la limite, le calcul hésiterait sans fin et le pilote repousserait son arrivée
            loin = _loin(p1, p2)
        but, penche = _dans_le_plan(p1, v1, p2, loin)
        x = joindre(p1, but, vol, sens or cross(p1, but))
        if x is None:
            return inf, inf, dv, fin
        dv, fin = sub(x[0], v1), sub(v2, x[1])
        u, d = norme(dv) / a, (norme(fin) + penche * norme(x[1])) / a
        if abs(u - un) + abs(d - deux) < 1.0 + 1e-4 * (u + d):
            return (u, d, dv, fin) if u + d <= reste else (inf, inf, dv, fin)
        # Pousser plus longtemps raccourcit l'erre, donc change la vitesse qu'il faut prendre. En ligne droite, on sait de
        # combien : méthode de Newton. Deux poussées opposées se gênent (c = -1), deux poussées de même sens s'épargnent.
        c = dot(dv, fin) / (norme(dv) * norme(fin) or 1.0)
        m, n = u / (2 * vol), d / (2 * vol)
        det = (1 - m) * (1 - n) - c * c * m * n
        if det <= 0.0:
            trop += 1
            if trop > 3:
                return inf, inf, dv, fin
            un, deux = u, d
        else:
            trop = 0
            e, f = u - un, d - deux
            un, deux = un + ((1 - n) * e - c * n * f) / det, deux + ((1 - m) * f - c * m * e) / det
        un, deux = max(0.0, un), max(0.0, deux)
        if un + deux > reste:   # jamais plus que le temps qu'on a
            un, deux = un * reste / (un + deux), deux * reste / (un + deux)
    return inf, inf, dv, fin
