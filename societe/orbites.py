"""Où se trouve chaque chose, à chaque instant.

Trois axes, le Soleil en (0, 0, 0) : x et y dans le plan de l'orbite terrestre (l'écliptique), z vers le nord. Distances en unités astronomiques,
dates en mois depuis janvier 2145, fractions comprises. Les orbites ont leurs vraies formes, leurs vraies inclinaisons et leurs vraies durées. Les positions de départ sont inventées, les mêmes dans toutes les parties.
Rien n'est retenu ici : tout se calcule à partir d'une date.
"""

from functools import lru_cache
from math import cos, dist, hypot, pi, radians, sin, sqrt

from chantier import histoire as H

from .catalogue import LIEUX, PLANS, TERRE_LUNE, incliner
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
INCLINEES = {  # degrés : inclinaison sur l'écliptique, longitude du nœud ascendant. Valeurs réelles ; pour les lunes proches, le plan de l'équateur de leur astre
    "mercure": (7.0, 48.3), "jupiter": (1.3, 100.5), "saturne": (2.49, 113.7), "uranus": (0.77, 74.0), "neptune": (1.77, 131.8), "vesta": (7.14, 103.8), "pallas": (34.8, 173.0), "junon": (12.98, 169.9), "hygie": (3.83, 283.2),
    "psyche": (3.1, 150.0), "interamnia": (17.3, 280.3), "eros": (10.83, 304.3), "halley": (162.3, 58.4), "hector": (18.2, 342.8), "patrocle": (22.0, 44.3), "chariklo": (23.4, 300.4), "chiron": (6.9, 209.2),
    "pluton": (17.16, 110.3), "orcus": (20.6, 268.8), "haumea": (28.2, 122.2), "quaoar": (8.0, 188.8), "arrokoth": (2.45, 158.9), "makemake": (29.0, 79.6), "gonggong": (30.7, 336.8), "eris": (44.0, 35.9), "sedna": (11.9, 144.2),
    "lune": (5.15, 125.1), "phobos": (26.7, 82.9), "deimos": (26.7, 82.9), "himalia": (27.5, 57.0), "japet": (17.3, 139.5), "phebe": (4.8, 61.0), "triton": (50.2, 35.0), "nereide": (5.0, 326.0), "charon": (112.9, 227.4),
}
EQUATEURS = {"jupiter": (2.2, 337.8), "saturne": (28.05, 169.5), "uranus": (97.7, 167.6), "neptune": (28.5, 47.0)}
PENCHES = {"Ceinture": 18, "Confins": 24}  # degrés, au plus, pour les petits astres sans nom ; 6 ailleurs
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


@lru_cache(maxsize=8192)
def _plan(id_, region):
    """(inclinaison, nœud) en radians."""
    if id_ in CALES:
        degres = PLANS.get(CALES[id_], (0, 0))
    elif id_ in INCLINEES:
        degres = INCLINEES[id_]
    elif id_ in LUNES:
        degres = EQUATEURS[LUNES[id_][0]]
    else:  # presque tous près du plan commun, quelques-uns loin
        degres = PENCHES.get(region, 6) * _hasard(id_, "plan") ** 2, 360 * _hasard(id_, "noeud")
    return radians(degres[0]), radians(degres[1])


def orbite(corps):
    """{a, e, angle, i, noeud, periode} : demi-grand axe (ua), excentricité, longitude du point le plus proche, inclinaison, longitude du nœud ascendant
    (radians), années. Pour une lune, autour de son astre. Un point (r, v) de l'orbite est à Rz(noeud) · Rx(i) · Rz(angle - noeud) · (r cos v, r sin v, 0)."""
    i, noeud = _plan(corps.id, corps.region)
    if corps.id in LUNES:
        _, km, jours = LUNES[corps.id]
        return {"a": km / UA_KM, "e": 0.0, "angle": 0.0, "i": i, "noeud": noeud, "periode": jours / 360}
    a, e, angle, ans, _ = _orbite(corps.id, corps.ua, corps.region, corps.genre)
    return {"a": a, "e": e, "angle": angle, "i": i, "noeud": noeud, "periode": ans}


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
        t = 2 * pi * (_hasard(id_) + mois * H.MOIS / jours)
        return tuple(x + y for x, y in zip(_astre(corps, autour, mois), incliner(km / UA_KM * cos(t), km / UA_KM * sin(t), *_plan(id_, c.region))))
    a, e, angle, ans, phase = _orbite(id_, c.ua, c.region, c.genre)
    m = 2 * pi * (phase + mois / 12 / ans)
    if not e:
        return incliner(a * cos(m), a * sin(m), *_plan(id_, c.region))
    x = _kepler(m, e)
    u, v = a * (cos(x) - e), a * sqrt(1 - e * e) * sin(x)
    return incliner(u * cos(angle) - v * sin(angle), u * sin(angle) + v * cos(angle), *_plan(id_, c.region))


def astre_de(s, x):
    """L'astre qui porte un port ou un habitat."""
    return CENTRES.get(x) or (s["habitats"][x]["corps"] if x in s["habitats"] else x)


def position(s, x, mois):
    """(x, y, z) d'un port, d'un astre ou d'un habitat."""
    return _astre(generer(s["graine"]), astre_de(s, x), mois)


def distance(s, a, b, mois):
    """Unités astronomiques entre deux ports, astres ou habitats. D'un quai à l'autre du même astre, il reste une manœuvre."""
    if a == b:
        return 0
    return max(0.0001, dist(position(s, a, mois), position(s, b, mois)))


# --- Les routes --------------------------------------------------------------------------
def tracer(p, q):
    """(longueur, [départ, point de courbure, arrivée]) : tout droit, sauf pour contourner le Soleil."""
    d, milieu, va = dist(p, q), tuple((a + b) / 2 for a, b in zip(p, q)), [b - a for a, b in zip(p, q)]
    if d < 1e-9:
        return d, [p, milieu, q]
    t = -sum(a * v for a, v in zip(p, va)) / d ** 2  # le point le plus proche du Soleil
    proche = [a + t * v for a, v in zip(p, va)]
    pres = hypot(*proche)
    if not 0 < t < 1 or pres >= SOLEIL or min(hypot(*p), hypot(*q)) <= SOLEIL:
        return d, [p, milieu, q]
    if pres > 1e-6:
        cote = [x / pres for x in proche]
    else:  # droit sur le Soleil : on passe à côté, sans quitter le plan
        plat = hypot(va[0], va[1])
        cote = (-va[1] / plat, va[0] / plat, 0) if plat > 1e-9 else (1, 0, 0)
    ecart = (SOLEIL - pres) / (2 * t * (1 - t))
    courbe = [p, tuple(m + u * ecart for m, u in zip(milieu, cote)), q]
    points = [sur(courbe, i / 24) for i in range(25)]
    return sum(dist(a, b) for a, b in zip(points, points[1:])), courbe


def sur(trace, t):
    """Le point de la courbe pour t de 0 à 1."""
    return tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for a, c, b in zip(*trace))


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
    """[vx, vy, vz] d'un port, en ua par mois : ce qu'un vaisseau a déjà en le quittant, et doit avoir en l'atteignant."""
    return [(b - a) * 500 for a, b in zip(position(s, x, mois - 0.001), position(s, x, mois + 0.001))]


def suivre(route, mois):
    """(x, y, z) sur une route {trace, elans, depart, arrivee, derive} à une date. On part et l'on arrive à la vitesse des astres que l'on quitte et rejoint."""
    duree = route["arrivee"] - route["depart"]
    t = min(duree, max(0, mois - route["depart"]))
    p = sur([(*x, 0)[:3] for x in route["trace"]], avancee(t / duree, route.get("derive", 0)))
    elan = min(duree, ELAN)
    for v, u, sens in zip(route["elans"], (t / elan, (duree - t) / elan), (1, -1)):
        if u < 1:
            v = (*v, 0)[:3]  # une partie d'avant n'avait que deux axes
            k = sens * elan * u * (1 - u) ** 2
            p = tuple(a + b * k for a, b in zip(p, v))
    return p


def dessiner(route, points=24):
    """La route entière, en points à relier."""
    pas = (route["arrivee"] - route["depart"]) / points
    return [[round(z, 4) for z in suivre(route, route["depart"] + i * pas)] for i in range(points + 1)]
