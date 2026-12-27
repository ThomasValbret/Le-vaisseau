"""Les routes qui font plus d'un tour du Soleil, ou presque.

Un moteur faible n'a parfois pas le temps de donner son élan en deux poussées. Il pousse alors presque tout le long, un peu à
chaque jour, et sa route se resserre ou s'élargit en tournant. On coupe le voyage en tronçons. Dans chacun, le moteur garde une
poussée et un cap ; on cherche les plus petites poussées qui mènent à la bonne place, à la bonne vitesse, à la bonne heure.
Rien n'est posé d'avance : le Soleil courbe chaque tronçon (transferts.propager), et le calcul dit si la route existe.
Longueurs en m, temps en s, origine au centre du Soleil.
"""

from functools import lru_cache
from math import atan2, ceil, hypot, pi, sqrt

from . import evasion as EV
from . import transferts as TF
from .spatial3d import add, mul, norme, sub, unit

JOUR = 86400.0
TOUR = 2 * pi
VITE = sqrt(TF.MU / TF.UA)   # m/s : la Terre autour du Soleil
FAIBLE = 0.01                # m/s² : au-delà, deux poussées suffisent toujours
TRONCON = 25 * JOUR
ASSEZ = 1e-5                 # écart d'arrivée accepté, en part de la distance de la Terre au Soleil et de sa vitesse
LOIN = 25000.0               # m/s : une route qui en demande autant n'intéresse plus personne


def _angle(p):
    return atan2(p[1], p[0])


def _rond(p, v):
    """Place et vitesse en rayon, angle et hauteur : une spirale y est presque droite."""
    r = hypot(p[0], p[1])
    c, s = p[0] / r, p[1] / r
    return [r / TF.UA, _angle(p), p[2] / TF.UA, (c * v[0] + s * v[1]) / VITE, (c * v[1] - s * v[0]) / VITE, v[2] / VITE]


def _pentes(f, p, v, pas):
    """Ce que chaque petit changement de place ou de vitesse change au résultat : une matrice, ligne par résultat."""
    base, colonnes = f(p, v), []
    for i in range(6):
        q, w = list(p), list(v)
        if i < 3:
            q[i] += pas * TF.UA
        else:
            w[i - 3] += pas * VITE
        colonnes.append([(y - x) / pas for x, y in zip(base, f(tuple(q), tuple(w)))])
    return [list(x) for x in zip(*colonnes)]


def _produit(a, b):
    colonnes = list(zip(*b))
    return [[sum(x * y for x, y in zip(ligne, col)) for col in colonnes] for ligne in a]


def _systeme(a, b):
    """x tel que a x = b, ou None."""
    n, a = len(b), [[*ligne, y] for ligne, y in zip(a, b)]
    for i in range(n):
        k = max(range(i, n), key=lambda j: abs(a[j][i]))
        if abs(a[k][i]) < 1e-14:
            return None
        a[i], a[k] = a[k], a[i]
        for j in range(i + 1, n):
            f = a[j][i] / a[i][i]
            a[j] = [x - f * y for x, y in zip(a[j], a[i])]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (a[i][n] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def _suivre(p, v, pas, elans):
    """[(place, vitesse)] juste après l'élan de chaque tronçon, donné en son milieu, puis à la fin, et l'angle parcouru."""
    r, tour, avant = [], 0.0, _angle(p)
    q, w = TF.propager(p, v, pas / 2)
    for i, dv in enumerate((*elans, (0.0, 0.0, 0.0))):
        if i:
            q, w = TF.propager(q, w, pas if i < len(elans) else pas / 2)
        w, ici = add(w, dv), _angle(q)
        tour, avant = tour + (ici - avant + pi) % TOUR - pi, ici   # un tronçon ne fait jamais un demi-tour
        r.append((q, w))
    return r, tour


def _effets(etats, pas):
    """[matrice] : ce que l'élan de chaque tronçon change à l'arrivée."""
    n = len(etats) - 1
    tourne, effets = _pentes(_rond, *etats[-1], 1e-7), [None] * n
    for k in reversed(range(n)):
        dt = pas if k < n - 1 else pas / 2
        passe = _pentes(lambda a, b: (lambda x: [*(y / TF.UA for y in x[0]), *(y / VITE for y in x[1])])(TF.propager(a, b, dt)), *etats[k], 1e-5)
        tourne = _produit(tourne, passe)
        effets[k] = [ligne[3:] for ligne in tourne]
    return effets


def chercher(p, v, but, vbut, duree, angle, elans, poids=None, memoire=None):
    """[élan de chaque tronçon], en m/s, pour être à `but` avec la vitesse `vbut` dans `duree` secondes, ou None.

    angle : chemin à faire autour du Soleil, tours compris. elans : un premier essai. On corrige de proche en proche ; parmi tous
    les corrigés possibles, on prend chaque fois celui dont les poussées sont les plus petites. poids : part de l'effort laissée à chaque tronçon.
    memoire : ce que chaque poussée change à l'arrivée, gardé d'un calcul à l'autre tant que la route ne bouge guère."""
    n, pas = len(elans), duree / len(elans)
    poids, memoire = poids or [1.0] * n, {} if memoire is None else memoire
    cible = _rond(but, vbut)
    cible[1] = angle
    for tour in range(16):
        etats, fait = _suivre(p, v, pas, elans)
        q, w = etats[-1]
        ici = _rond(q, w)
        ici[1] = fait
        ecart = [x - y for x, y in zip(cible, ici)]
        pire = max(map(abs, ecart))
        if pire < ASSEZ and tour > 1:
            return elans
        if q == p or norme(q) < 0.1 * TF.UA:
            return None
        if "effets" not in memoire or pire > 0.03 or tour % 5 == 4:
            memoire["effets"] = _effets(etats, pas)
        effets = memoire["effets"]
        part = min(1.0, 0.35 / max(abs(ecart[1]), 1e-9), 0.25 / max(pire, 1e-9))   # de trop loin, la correction ne vaut plus rien
        manque = [part * e + sum(m * x / VITE for k in range(n) for m, x in zip(effets[k][i], elans[k])) for i, e in enumerate(ecart)]
        carre = [[sum(g * sum(x * y for x, y in zip(m[i], m[j])) for g, m in zip(poids, effets)) for j in range(6)] for i in range(6)]
        parts = _systeme(carre, manque)
        if parts is None:
            return None
        elans = [tuple(VITE * g * sum(m[i][j] * parts[i] for i in range(6)) for j in range(3)) for g, m in zip(poids, effets)]
        if sum(map(norme, elans)) > 2 * LOIN:
            return None
    return None


def _essai(p, v, vbut, duree, n):
    """Un premier essai : pousser tout le long dans le sens de la marche, ou contre lui."""
    elan, r = (norme(v) - norme(vbut)) / n, []   # plus près du Soleil on va plus vite, mais c'est en freinant que l'on y descend
    q, w = TF.propager(p, v, duree / n / 2)
    for _ in range(n):
        r.append(mul(unit(w), elan))
        q, w = TF.propager(q, add(w, r[-1]), duree / n)
    return r


@lru_cache(512)
def route(p, v, but, vbut, duree, tours=None):
    """[élans] de la route la moins chère, ou None. tours : nombre de tours complets, ou None pour les essayer tous."""
    n = min(30, max(8, ceil(duree / TRONCON)))
    reste, choix = (_angle(but) - _angle(p)) % TOUR, []
    premier = _essai(p, v, vbut, duree, n)
    libre = _suivre(p, v, duree / n, premier)[1]   # l'angle que l'on ferait sans se presser
    for k in range(4) if tours is None else (tours,):
        angle = reste + TOUR * k
        if angle < 0.3 or abs(angle - libre) > 0.35 * libre + 0.5:
            continue
        try:
            x = chercher(p, v, but, vbut, duree, angle, premier)
        except (OverflowError, ValueError, ZeroDivisionError):   # un essai tombé dans le Soleil
            x = None
        if x and sum(map(norme, x)) < LOIN:
            choix.append(x)
    return min(choix, key=lambda x: sum(map(norme, x)), default=None)


def _angle_voulu(p, v, but, duree, elans):
    """Le chemin à faire, tours compris, le plus proche de celui que font ces élans."""
    reste = _angle(but) - _angle(p)
    return reste + TOUR * round((_suivre(p, v, duree / len(elans), elans)[1] - reste) / TOUR)


def tenir(p, v, but, vbut, duree, elans, a):
    """La même route sans jamais pousser plus fort que `a` m/s², ou None. Les tronçons trop durs passent leur effort aux autres."""
    poids, angle = [1.0] * len(elans), _angle_voulu(p, v, but, duree, elans)
    plafond, memoire = a * duree / len(elans), {}
    for _ in range(12):
        if max(map(norme, elans)) <= plafond:
            return elans
        if total(elans) > 0.97 * plafond * len(elans):
            return None   # même en poussant sans relâche
        poids = [g * min(1.0, 0.97 * plafond / (norme(x) or 1.0)) for g, x in zip(poids, elans)]
        try:
            elans = chercher(p, v, but, vbut, duree, angle, elans, poids, memoire)
        except (OverflowError, ValueError, ZeroDivisionError):
            return None
        if not elans:
            return None
    return None


def suivre(p, v, but, vbut, duree, elans, n=None):
    """La même route, refaite de l'endroit où l'on est vraiment. elans : ce qui restait à donner. n : nombre de tronçons voulu."""
    n = n or len(elans)
    if n != len(elans):   # les mêmes poussées, découpées autrement
        elans = [mul(elans[min(len(elans) - 1, int((i + 0.5) * len(elans) / n))], len(elans) / n) for i in range(n)]
    try:
        return chercher(p, v, but, vbut, duree, _angle_voulu(p, v, but, duree, elans), elans)
    except (OverflowError, ValueError, ZeroDivisionError):
        return None


def total(elans):
    return sum(map(norme, elans))


def pointe(elans, duree):
    """m/s² : la plus forte poussée demandée."""
    return max(map(norme, elans)) * len(elans) / duree


def places(p, v, duree, elans):
    """[(seconde, place)] de la route."""
    pas = duree / len(elans)
    return [((i + 0.5) * pas if i < len(elans) else duree, x[0]) for i, x in enumerate(_suivre(p, v, pas, elans)[0])]


def cout(p, v, but, vbut, duree, a):
    """Secondes de poussée pour cette route : en deux fois si le moteur y suffit, sinon en poussant tout le long. inf si rien ne convient."""
    un, deux, _ = TF.deux_poussees(p, v, but, vbut, duree, a)
    if un + deux <= duree or a >= FAIBLE or duree < 4 * JOUR:
        return un + deux
    x = route(p, v, but, vbut, duree)
    x = x and tenir(p, v, but, vbut, duree, x, a)
    return total(x) / a if x else TF.inf


def traverser(de, vers, lieu, ici, duree, a, avant=None, tient=None):
    """Comme evasion.traverser, avec une route longue : (sortie, élans de la route, entrée), ou None. avant : la réponse d'un calcul voisin. tient : m/s² à ne pas dépasser
    en route ; sans lui, la route est rendue telle quelle, même trop dure."""
    fini, de = vers if EV.tourne(vers, a) else None, de if de and EV.tourne(de, a) else None
    but = EV.CENTRE.get(vers, vers) if fini else vers
    sortie = entree = elans = None
    if avant:
        sortie, elans, entree = avant
    for _ in range(3 if not avant else 1):
        t1, t2 = (EV.secondes(x, a) if x else 0.0 for x in (sortie, entree))
        if t1 + t2 > 0.7 * duree:
            return None
        p, v = lieu(EV.CENTRE.get(de, de), t1) if de else ici
        q, w = lieu(but, duree - t2)
        if sortie:
            p, v = (add(tuple(x), y) for x, y in zip((p, v), EV.passage(sortie)))
        if entree:
            q, w = (add(tuple(x), y) for x, y in zip((q, w), EV.passage(entree)))
        p, v, q, w, reste = tuple(p), tuple(v), tuple(q), tuple(w), duree - t1 - t2
        elans = suivre(p, v, q, w, reste, elans) if elans else route(p, v, q, w, reste)
        if not elans:
            return None
        fait = (sortie, elans, entree)
        bout = p, v, q, w, reste
        # Ce que la planète laisse emporter allège d'autant la route : on recommence avec le cap que la route demande vraiment.
        if de:
            sortie = EV.ouvrir(de, 1, elans[0], total(elans), a)
        if fini:
            entree = EV.ouvrir(fini, -1, mul(elans[-1], -1.0), total(elans), a)
        if not de and not fini:
            break
    if bool(fait[0]) != bool(de) or bool(fait[2]) != bool(fini):
        return None
    if tient is None:
        return fait
    elans = tenir(*bout, elans=fait[1], a=tient)
    return (sortie and fait[0], elans, entree and fait[2]) if elans else None
