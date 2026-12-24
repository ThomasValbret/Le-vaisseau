"""Où se trouve chaque chose, à chaque instant.

Vu du dessus, le Soleil en (0, 0), distances en unités astronomiques, dates en mois depuis janvier 2145, fractions comprises.
Les orbites ont leurs vraies formes et leurs vraies durées. Les positions de départ sont inventées, les mêmes dans toutes les parties.
Rien n'est retenu ici : tout se calcule à partir d'une date.
"""

from functools import lru_cache
from math import cos, hypot, pi, sin, sqrt

from chantier import histoire as H

from .catalogue import LIEUX, TERRE_LUNE
from .systeme import generer

UA_KM = 1.496e8
CENTRES = {"Terre": "terre", "Lune": "lune", "Vénus": "venus", "Mars": "mars", "Ceinture": "ceres", "Confins": "callisto"}
CALES = {"terre": "Terre", "venus": "Vénus", "mars": "Mars", "ceres": "Ceinture", "jupiter": "Confins"}  # l'orbite du lieu vaut pour l'astre
LUNES = {  # autour de qui, à combien de kilomètres, en combien de jours (négatif : à rebours)
    "lune": ("terre", TERRE_LUNE * UA_KM, 27.3), "phobos": ("mars", 9376, 0.319), "deimos": ("mars", 23463, 1.263),
    "amalthee": ("jupiter", 181400, 0.498), "io": ("jupiter", 421700, 1.769), "europe": ("jupiter", 671000, 3.551), "ganymede": ("jupiter", 1070400, 7.155), "callisto": ("jupiter", 1882700, 16.69), "himalia": ("jupiter", 11440000, 248),
    "mimas": ("saturne", 185500, 0.942), "encelade": ("saturne", 238000, 1.37), "tethys": ("saturne", 294700, 1.888), "dione": ("saturne", 377400, 2.737), "rhea": ("saturne", 527100, 4.518), "titan": ("saturne", 1221900, 15.95),
    "hyperion": ("saturne", 1481000, 21.28), "japet": ("saturne", 3561000, 79.3), "phebe": ("saturne", 12930000, -550),
    "miranda": ("uranus", 129900, 1.413), "ariel": ("uranus", 190900, 2.52), "umbriel": ("uranus", 266000, 4.144), "titania": ("uranus", 436300, 8.706), "oberon": ("uranus", 583500, 13.46),
    "protee": ("neptune", 117600, 1.122), "triton": ("neptune", 354800, -5.877), "nereide": ("neptune", 5513800, 360), "charon": ("pluton", 19600, 6.387),
}
ALLONGEES = {  # part dont l'orbite s'écarte du cercle ; les autres sont presque rondes
    "mercure": 0.206, "vesta": 0.09, "pallas": 0.23, "junon": 0.26, "hygie": 0.11, "psyche": 0.13, "interamnia": 0.15, "eros": 0.22, "halley": 0.967, "chariklo": 0.17, "chiron": 0.38, "saturne": 0.054, "uranus": 0.047,
    "pluton": 0.249, "orcus": 0.22, "haumea": 0.19, "quaoar": 0.04, "arrokoth": 0.04, "makemake": 0.16, "gonggong": 0.5, "eris": 0.44, "sedna": 0.85,
}
TROYENS = {"hector": 1, "patrocle": -1}  # soixante degrés devant Jupiter, ou derrière
SOLEIL = 0.3  # aucune route ne passe plus près
ELAN = 40 / H.MOIS  # mois : le temps de quitter la vitesse d'un astre, ou de prendre celle de l'autre


def mois_du_jour(jour):
    """La date du monde pour un jour de la partie, qui commence le premier janvier 2155."""
    return (H.PARTIE - H.DEBUT) * 12 + (jour - 1) / H.MOIS


def jour_du_mois(mois):
    return 1 + (mois - (H.PARTIE - H.DEBUT) * 12) * H.MOIS


def _hasard(*cles):
    return H.tirage("orbite", *cles) % 1000 / 1000


@lru_cache(maxsize=8192)
def _orbite(id_, ua, region, genre):
    if id_ in CALES:
        a, ans, phase, _ = LIEUX[CALES[id_]]
        return a, 0.0, 0.0, ans, phase
    if id_ in TROYENS or region == "Confins" and genre != "lune" and ua == 5.2:
        a, ans, phase, _ = LIEUX["Confins"]
        cote = TROYENS.get(id_) or (1 if _hasard(id_, "cote") < 0.5 else -1)
        return a, 0.0, 0.0, ans, phase + cote / 6 + (_hasard(id_) - 0.5) / 12
    return ua, ALLONGEES.get(id_, 0.0), 2 * pi * _hasard(id_, "axe"), ua ** 1.5, _hasard(id_)


def orbite(corps):
    """{a, e, angle, periode} : demi-grand axe (ua), excentricité, direction du point le plus proche (radians), années. Pour une lune, autour de son astre."""
    if corps.id in LUNES:
        _, km, jours = LUNES[corps.id]
        return {"a": km / UA_KM, "e": 0.0, "angle": 0.0, "periode": jours / 360}
    a, e, angle, ans, _ = _orbite(corps.id, corps.ua, corps.region, corps.genre)
    return {"a": a, "e": e, "angle": angle, "periode": ans}


def parent(id_):
    return LUNES[id_][0] if id_ in LUNES else None


def _kepler(m, e):
    """L'anomalie excentrique : où en est l'astre sur une orbite allongée, plus lent quand il est loin."""
    m = (m + pi) % (2 * pi) - pi
    x = m if e < 0.8 else pi if m >= 0 else -pi
    for _ in range(30):
        pas = (x - e * sin(x) - m) / (1 - e * cos(x))
        x -= pas
        if abs(pas) < 1e-10:
            break
    return x


def _astre(corps, id_, mois):
    c = corps[id_]
    if id_ in LUNES:
        autour, km, jours = LUNES[id_]
        x, y = _astre(corps, autour, mois)
        t = 2 * pi * (_hasard(id_) + mois * H.MOIS / jours)
        return x + km / UA_KM * cos(t), y + km / UA_KM * sin(t)
    a, e, angle, ans, phase = _orbite(id_, c.ua, c.region, c.genre)
    m = 2 * pi * (phase + mois / 12 / ans)
    if not e:
        return a * cos(m), a * sin(m)
    x = _kepler(m, e)
    u, v = a * (cos(x) - e), a * sqrt(1 - e * e) * sin(x)
    return u * cos(angle) - v * sin(angle), u * sin(angle) + v * cos(angle)


def astre_de(s, x):
    """L'astre qui porte un port ou un habitat."""
    return CENTRES.get(x) or (s["habitats"][x]["corps"] if x in s["habitats"] else x)


def position(s, x, mois):
    """(x, y) d'un port, d'un astre ou d'un habitat."""
    return _astre(generer(s["graine"]), astre_de(s, x), mois)


def distance(s, a, b, mois):
    """Unités astronomiques entre deux ports, astres ou habitats. D'un quai à l'autre du même astre, il reste une manœuvre."""
    if a == b:
        return 0
    (xa, ya), (xb, yb) = position(s, a, mois), position(s, b, mois)
    return max(0.0001, hypot(xa - xb, ya - yb))


# --- Les routes --------------------------------------------------------------------------
def tracer(p, q):
    """(longueur, [départ, point de courbure, arrivée]) : tout droit, sauf pour contourner le Soleil."""
    (xa, ya), (xb, yb) = p, q
    d, milieu = hypot(xb - xa, yb - ya), ((xa + xb) / 2, (ya + yb) / 2)
    if d < 1e-9:
        return d, [p, milieu, q]
    t = -(xa * (xb - xa) + ya * (yb - ya)) / d ** 2  # le point le plus proche du Soleil
    px, py = xa + t * (xb - xa), ya + t * (yb - ya)
    pres = hypot(px, py)
    if not 0 < t < 1 or pres >= SOLEIL or min(hypot(*p), hypot(*q)) <= SOLEIL:
        return d, [p, milieu, q]
    ux, uy = (px / pres, py / pres) if pres > 1e-6 else (-(yb - ya) / d, (xb - xa) / d)
    ecart = (SOLEIL - pres) / (2 * t * (1 - t))
    courbe = [p, (milieu[0] + ux * ecart, milieu[1] + uy * ecart), q]
    points = [sur(courbe, i / 24) for i in range(25)]
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:])), courbe


def sur(trace, t):
    """Le point de la courbe pour t de 0 à 1."""
    (xa, ya), (xc, yc), (xb, yb) = trace
    return (1 - t) ** 2 * xa + 2 * t * (1 - t) * xc + t * t * xb, (1 - t) ** 2 * ya + 2 * t * (1 - t) * yc + t * t * yb


def avancee(f, derive=0.0):
    """Part du chemin faite quand la part f du temps est passée : on accélère, on dérive peut-être, on freine. derive : part du temps moteurs coupés."""
    f, p = min(1, max(0, f)), (1 - derive) / 2
    if p <= 0:
        return f
    total = p * (1 - p)  # à accélération 1, deux fois p²/2 et la dérive à la vitesse p
    if f <= p:
        return f * f / 2 / total
    if f >= 1 - p:
        return 1 - (1 - f) ** 2 / 2 / total
    return (p * p / 2 + (f - p) * p) / total


def rendez_vous(s, a, b, mois, duree):
    """La route vers l'endroit où b sera à l'arrivée. duree : fonction des unités astronomiques vers des jours, ou None si l'on n'ira pas si loin.
    {ua, jours, trace, elans, depart, arrivee}, dates en mois ; suivre() dit où l'on en est. Sans durée possible, jours et arrivee valent None, et la route est celle du jour."""
    p = position(s, a, mois)
    ua, trace = tracer(p, position(s, b, mois))
    jours = duree(max(0.0001, ua))
    for i in range(12):
        if jours is None:
            break
        ua, trace = tracer(p, position(s, b, mois + jours / H.MOIS))
        suite = duree(max(0.0001, ua))
        if suite is None or abs(suite - jours) < 0.05:
            jours = suite
            break
        jours = suite if i < 3 else (jours + suite) / 2
    if jours is None:
        ua, trace = tracer(p, position(s, b, mois))
    return {"ua": max(0.0001, ua), "jours": jours, "trace": [list(x) for x in trace], "elans": [vitesse(s, a, mois), vitesse(s, b, mois + (jours or 0) / H.MOIS)], "depart": mois, "arrivee": None if jours is None else mois + jours / H.MOIS}


def vitesse(s, x, mois):
    """(vx, vy) d'un port, en ua par mois : ce qu'un vaisseau a déjà en le quittant, et doit avoir en l'atteignant."""
    (xa, ya), (xb, yb) = position(s, x, mois - 0.001), position(s, x, mois + 0.001)
    return [(xb - xa) * 500, (yb - ya) * 500]


def suivre(route, mois):
    """(x, y) sur une route {trace, elans, depart, arrivee, derive} à une date. On part et l'on arrive à la vitesse des astres que l'on quitte et rejoint."""
    duree = route["arrivee"] - route["depart"]
    t = min(duree, max(0, mois - route["depart"]))
    x, y = sur(route["trace"], avancee(t / duree, route.get("derive", 0)))
    elan = min(duree, ELAN)
    for (vx, vy), u, sens in zip(route["elans"], (t / elan, (duree - t) / elan), (1, -1)):
        if u < 1:
            k = sens * elan * u * (1 - u) ** 2
            x, y = x + vx * k, y + vy * k
    return x, y


def dessiner(route, points=24):
    """La route entière, en points à relier."""
    pas = (route["arrivee"] - route["depart"]) / points
    return [[round(z, 4) for z in suivre(route, route["depart"] + i * pas)] for i in range(points + 1)]
