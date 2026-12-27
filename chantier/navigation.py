"""Établir la route : par où passer, en combien de temps, avec combien d'ergols, et si le vol est possible.

Le commandant décide et peut ordonner des étapes en tout point de l'espace. L'officier de navigation établit les routes ; sans lui,
le commandant le fait avec le pilote et l'IA de bord. L'ordinateur calcule de vraies orbites d'une étape à l'autre, pour chaque
moteur et chaque régime, le vaisseau s'allégeant en route. Il montre aussi ce qui manque aux routes impossibles.

On ne s'arrête pas dans l'espace : à une étape, on tourne autour du Soleil comme le ferait un astre placé là, ou l'on passe sans
freiner. Longueurs en m, temps en s, sauf les jours.
"""
from functools import lru_cache
from math import atan2, ceil, cos, exp, hypot, inf, pi, radians, sin

from societe import orbites as O
from societe import sillages as SI
from societe.systeme import generer

from . import commandement as COM
from . import evasion as EV
from . import longues as LG
from . import personnes as PE
from . import propulsions as PR
from . import transferts as TF
from .spatial3d import add, cross, mul, norme, sub, unit
from .vaisseau import Interdit

JOUR = 86400.0
ALLURES = {"etapes": "au plus sobre", "etapes_vite": "au plus vite"}
ETAPES_MAX = 4
SEJOUR_MAX = 200        # jours
PRES_DU_SOLEIL = 0.3    # ua : aucune route ne passe plus près
LOIN = 60.0             # ua
PETIT = 1e7             # m : à côté d'un astre qui n'attire presque rien
LARGE = 1.6             # fois la poussée : au-delà, même en poussant tout le long, un moteur faible n'y arrive pas
ESSAIS = 7              # routes dont on vérifie vraiment la poussée, par moteur et par régime
AIDE = """ROUTE     route                               les étapes ordonnées, et les routes que l'on peut établir
          route etape ASTRE [KM] [jours N]    passer près d'un astre, ou y rester N jours
          route etape UA DEGRÉS [HAUTEUR] [jours N]   le même ordre, pour un point quelconque : distance au Soleil, angle sur la carte, hauteur en ua
          route retirer N | route effacer     change d'avis
          route prendre N                     choisit une des routes proposées"""


# --- Qui l'établit -----------------------------------------------------------------------
def auteur(c):
    """(phrase, finesse) : qui établit la route, et combien de fois il reprend le calcul pour l'améliorer."""
    nom = c.postes.get("navigation")
    if nom in c.equipage and COM._valide(c, nom):
        return f"{nom}, officier de navigation", 2 + round(4 * PE.aptitude(c, "navigation_spatiale", nom))
    pilotes = [n for n, f in c.equipage.items() if f["specialite"] == "navigation" and COM._valide(c, n)]
    if pilotes:
        pilote = max(pilotes, key=lambda n: (PE.aptitude(c, "vol", n), n))
        return f"vous, avec {pilote} au pilotage et l'IA de bord", 1 + round(2 * PE.aptitude(c, "vol", pilote))
    return "vous, seul avec l'IA de bord", 1


# --- Les ordres --------------------------------------------------------------------------
def ordres(c):
    """[étape ordonnée] pour le voyage en cours ou le prochain."""
    x = c.vie.get("route")
    if not x or not x["etapes"]:   # la carte le demande sans cesse, et chercher la prochaine mission est long
        return []
    vers = c.mission["contenu"]["vers"] if c.mission else c.mission_suivante()["vers"]
    return x["etapes"] if x["vers"] == vers else []


def _ecrire(c, etapes):
    vers = c.mission["contenu"]["vers"] if c.mission else c.mission_suivante()["vers"]
    c.vie["route"] = {"vers": vers, "etapes": etapes, "choix": None}
    if not etapes and not c.mission:
        c.vie.pop("route")


def _astre(c, nom):
    """La fiche d'un astre d'après son nom, ou None."""
    simple = lambda x: x.lower().removeprefix("la ").removeprefix("le ").removeprefix("l'").replace("é", "e").replace("è", "e").replace("ê", "e").replace("î", "i").strip()
    corps = generer(c.societe["graine"])
    return next((x for x in corps.values() if simple(nom) in (simple(x.nom), x.id)), None)


def abord(c, astre):
    """Mètres en deçà desquels l'attraction de cet astre l'emporte sur celle du Soleil : une route n'en tient pas compte, on reste donc au large."""
    mu = astre.g * PR.G * (astre.rayon * 1000) ** 2
    ua = norme(O.position(c.societe, astre.id, O.mois_du_jour(c.societe, c.jour))) * TF.UA
    return max(PETIT, ua * (mu / TF.MU) ** 0.4)


def pres(c, nom, km=None, jours=0):
    """L'ordre de passer près d'un astre."""
    x = _astre(c, nom)
    if not x or x.genre == "étoile":
        raise Interdit(f"Aucun astre connu ne s'appelle « {nom} ». La liste : astres.")
    if O.parent(x.id):
        raise Interdit(f"{x.nom[:1].upper() + x.nom[1:]} tourne trop près de son astre. Ordonnez une étape près de lui : route etape {O.parent(x.id)}.")
    loin = abord(c, x)
    if km is not None and km * 1000 < loin:
        raise Interdit(f"Plus près que {_km(loin)}, l'attraction de {x.nom} l'emporte : ce n'est plus une étape, il faut s'y poser.")
    return {"astre": x.id, "loin": km * 1000 if km else float(f"{loin * 1.05:.2g}"), "jours": _sejour(jours), "nom": f"{_km(km * 1000 if km else float(f'{loin * 1.05:.2g}'))} de {x.nom}".replace("de le ", "du ")}


def point(ua, degres, hauteur=0.0, jours=0):
    """L'ordre de passer par un point : distance au Soleil dans le plan des planètes, angle, hauteur au-dessus de ce plan."""
    if not PRES_DU_SOLEIL <= hypot(ua, hauteur) <= LOIN or ua <= 0:
        raise Interdit(f"Un point doit être entre {_n(PRES_DU_SOLEIL)} et {LOIN:.0f} ua du Soleil.")
    t = radians(degres)
    place = [ua * TF.UA * cos(t), ua * TF.UA * sin(t), hauteur * TF.UA]
    haut = "" if abs(hauteur) < 5e-4 else f", {_n(abs(hauteur))} ua {'au-dessus' if hauteur > 0 else 'au-dessous'} du plan"
    return {"place": place, "jours": _sejour(jours), "nom": f"un point à {_n(ua)} ua du Soleil, à {_n(degres % 360)} degrés{haut}"}


def _sejour(jours):
    if not 0 <= jours <= SEJOUR_MAX:
        raise Interdit(f"On reste à une étape {SEJOUR_MAX} jours au plus.")
    return int(jours)


def _km(m):
    return f"{_n(m / 1e9)} million{'s' * (m >= 2e9)} de km" if m >= 1e9 else f"{m / 1000:,.0f} km".replace(",", " ")


def _n(x):
    return f"{x:.3g}".replace(".", ",") if abs(x) < 100 else f"{x:.0f}"


def ordonner(c, etape):
    etapes = ordres(c)
    if len(etapes) >= ETAPES_MAX:
        raise Interdit(f"Pas plus de {ETAPES_MAX} étapes par voyage.")
    if c.mission:
        _depuis(c)   # dit pourquoi, si l'on ne peut pas changer de route maintenant
    _ecrire(c, [*etapes, etape])


def retirer(c, n):
    etapes = ordres(c)
    if not 1 <= n <= len(etapes):
        raise Interdit("Cette étape n'existe pas. Tapez route.")
    _ecrire(c, etapes[:n - 1] + etapes[n:])


def effacer(c):
    """Plus aucune étape. En route, on établit une route droite vers le port."""
    if not ordres(c):
        raise Interdit("Aucune étape n'est ordonnée.")
    if c.mission:
        _suivre(c, droit(c, c.mission["contenu"]), [])
    _ecrire(c, [])


def droit(c, mission):
    """La route la plus sobre, sans étape, d'ici au port de cette mission, en plein vol. Interdit s'il n'y en a pas."""
    bons = [p for p in _etablir(c, mission, []) if not p["refus"]]
    if not bons:
        raise Interdit(f"D'ici, aucune route directe ne mène à {mission['vers']}.")
    return min(bons, key=lambda p: sum(p["tonnes"].values()))


def changer(c, plan):
    """Le voyage a changé de port : le pilote suit cette route-là, et les étapes d'avant sont oubliées."""
    c.vie.pop("route", None)
    _suivre(c, plan, [])


def etat(c, etape, jour):
    """(place, vitesse) d'une étape à ce jour : à côté de l'astre, ou au point voulu avec la vitesse qu'aurait un astre à cet endroit."""
    if "astre" in etape:
        from .bord3d import _port
        p, v = map(tuple, _port(c, etape["astre"], jour))
        return add(p, mul(unit(p), -etape["loin"])), v
    p = tuple(etape["place"])
    return p, mul(unit(cross((0.0, 0.0, 1.0), p)), (TF.MU / norme(p)) ** 0.5)


# --- Le calcul ---------------------------------------------------------------------------
def _dates(horizon):
    """Jours où l'on essaie de finir chaque tronçon : serrés au début, puis de vingt en vingt."""
    r, d = [0.0], 0.5
    while d < min(40, horizon):
        r.append(d)
        d *= 1.5
    pas = max(12.0, (horizon - 40) / 24)
    while d < horizon:
        r.append(d)
        d += pas
    return [*r, horizon]


class _Carte:
    """Les élans brefs qu'il faudrait d'une étape à l'autre, à toutes les dates. Aucun moteur là-dedans : on ne le calcule qu'une fois."""

    def __init__(self, c, de, vers, etapes, jour, ici=None, faible=False):
        from .bord3d import _port
        self.c, self.jour, self.faible, self.toutes = c, jour, faible, etapes
        # Un moteur faible choisit lui-même à quelle vitesse passer là où il ne s'arrête pas : ces étapes-là ne coupent pas sa route.
        self.etapes, self.chemin = etapes, [[] for _ in range(len(etapes) + 1)]
        if faible:
            self.etapes, k = [e for e in etapes if e["jours"]], 0
            for e in etapes:
                if e["jours"]:
                    k += 1
                else:
                    self.chemin[k].append(e)
        etapes = self.etapes
        self.n = len(etapes) + 1
        self.vers = EV.CENTRE.get(vers, vers) if de != EV.CENTRE.get(vers) and vers != EV.CENTRE.get(de) else vers
        self.port, self.depart = _port, ici or _port(c, de, jour)
        self.pauses = [sum(e["jours"] for e in etapes[:k]) for k in range(self.n)]   # jours passés aux étapes avant le tronçon k
        self.vus, self.lieux = {}, {}

    def noeud(self, k, t, apres=False):
        """(place, vitesse) au bout du tronçon k - 1, t jours de route après le départ, ou à la fin du séjour qui suit."""
        if not k:
            return tuple(map(tuple, self.depart))
        cle = k, round(t, 6), apres
        if cle not in self.lieux:
            jour = self.jour + t + self.pauses[k - 1]
            if k == self.n:
                r = tuple(map(tuple, self.port(self.c, self.vers, jour)))
            else:
                r = etat(self.c, self.etapes[k - 1], jour)
                if apres and self.etapes[k - 1]["jours"]:
                    r = TF.propager(*r, self.etapes[k - 1]["jours"] * JOUR)
            self.lieux[cle] = r
        return self.lieux[cle]

    def passe(self, k):
        """Vrai si l'on ne s'arrête pas au bout du tronçon k."""
        return k < self.n - 1 and not self.etapes[k]["jours"]

    def troncon(self, k, t0, t1):
        """(vitesse au départ, vitesse à l'arrivée, m/s donnés en chemin pour changer d'inclinaison) du tronçon, ou None."""
        cle = k, round(t0, 6), round(t1, 6)
        if cle not in self.vus:
            depart, (q, w) = self.noeud(k, t0, True), self.noeud(k + 1, t1)
            r = _arcs(*depart, q, w, (t1 - t0) * JOUR) if t1 - t0 > 0.05 else []
            if self.faible:   # il pousse des mois et n'est pas tenu à cet arc : un tronçon plus long ne lui coûte jamais plus cher
                for part in (0.9, 0.8, 0.7, 0.6):
                    d = part * (t1 - t0)
                    if d > 20:
                        q1, w1 = self.noeud(k + 1, t0 + d)
                        r += [(cout, x, _tourner(y, q1, q), z) for cout, x, y, z in _arcs(*depart, q1, w1, d * JOUR)]
            self.vus[cle] = min(r, default=(None,))[1:] or None
        return self.vus[cle]

    def elans(self, dates):
        """[(m/s au départ, m/s à l'arrivée)] de chaque tronçon, ou None. Là où l'on ne s'arrête pas, tout se donne en repartant."""
        r, avant = [], None
        for k in range(self.n):
            x = self.troncon(k, dates[k], dates[k + 1])
            if not x:
                return None
            un = norme(sub(x[0], avant if avant else self.noeud(k, dates[k], True)[1]))
            avant = x[1] if self.passe(k) else None
            r.append((un, x[2] + (0.0 if avant else norme(sub(self.noeud(k + 1, dates[k + 1])[1], x[1])))))
        return r


def _arcs(p, v, q, w, duree):
    """[(coût, vitesse au départ, vitesse à l'arrivée, m/s donnés en chemin pour changer d'inclinaison)] : les arcs qui joignent ces deux places."""
    r, (plat, penche) = [], TF._dans_le_plan(p, v, q, TF._loin(p, q))   # vers l'autre côté du Soleil, corriger l'inclinaison en route coûte bien moins cher
    for but, angle in ((q, 0.0), (plat, penche)) if penche else ((q, 0.0),):
        if x := TF.joindre(p, but, duree, cross(p, v)):
            plus = angle * norme(x[1])
            r.append((norme(sub(x[0], v)) + norme(sub(x[1], w)) + plus, x[0], x[1], plus))
    return r


def _tourner(v, p, q):
    """La même vitesse, vue du Soleil, une fois en q au lieu de p."""
    t = atan2(q[1], q[0]) - atan2(p[1], p[0])
    return v[0] * cos(t) - v[1] * sin(t), v[0] * sin(t) + v[1] * cos(t), v[2]


def _tenable(elans, dates, a, sorties):
    """Le moteur a-t-il le temps de tout donner ? sorties : m/s de plus pour quitter le premier port et gagner le dernier."""
    fin = len(elans) - 1
    return all((un + deux + (sorties[0] if k == 0 else 0) + (sorties[1] if k == fin else 0)) / a <= 1.02 * (dates[k + 1] - dates[k]) * JOUR for k, (un, deux) in enumerate(elans))


def _parcours(carte, dates, a, sorties):
    """[(élan total, dates de passage)] : pour chaque date d'arrivée, le parcours le moins cher que ce moteur ait le temps de voler."""
    # etat : (rang de la date, vitesse d'arrivée si l'on ne s'arrête pas) -> parcours
    n, r = len(dates), {0: [(0.0, (0.0,), None)]}
    for k in range(carte.n):
        neuf, passe, dernier = {}, carte.passe(k), k == carte.n - 1
        for i, venus in r.items():
            for j in range(i + 1, n):
                x = carte.troncon(k, dates[i], dates[j])
                if not x:
                    continue
                duree, repos = (dates[j] - dates[i]) * JOUR, carte.noeud(k, dates[i], True)[1]
                deux = x[2] + (0.0 if passe else norme(sub(carte.noeud(k + 1, dates[j])[1], x[1])))
                plus = (sorties[0] if k == 0 else 0.0) + (sorties[1] if dernier else 0.0)
                mieux = None
                for total, chemin, vite in venus:
                    un = norme(sub(x[0], vite or repos))
                    if (un + deux + plus) / a <= 1.02 * duree and (mieux is None or total + un < mieux[0]):
                        mieux = total + un, chemin
                if mieux:
                    neuf.setdefault(j, []).append((mieux[0] + deux, (*mieux[1], dates[j]), x[1] if passe else None))
        # Sans arrêt, la vitesse d'arrivée compte pour la suite : on garde quelques façons d'y être à la même date.
        r = {j: sorted(v, key=lambda z: z[0])[:4 if passe else 1] for j, v in neuf.items()}
    return [(v[0][0], v[0][1]) for _, v in sorted(r.items())]


def _polir(carte, parcours, a, sorties, tours, horizon, finir=True):
    """Le même parcours, à de meilleures dates. tours : la patience de qui calcule. finir : la date d'arrivée peut bouger aussi."""
    total, dates = parcours
    for tour in range(tours):
        for k in range(1, len(dates) - (0 if finir else 1)):
            large = 0.4 * (dates[k] - dates[k - 1]) / 2 ** tour
            for d in (-large, -large / 2, large / 2, large):
                essai = (*dates[:k], dates[k] + d, *dates[k + 1:])
                if essai[-1] > horizon or any(y - x < 0.05 for x, y in zip(essai, essai[1:])):
                    continue
                e = carte.elans(essai)
                if e and _tenable(e, essai, a, sorties) and sum(map(sum, e)) < total:
                    total, dates = sum(map(sum, e)), essai
    return total, dates


def _voler(carte, de, vers, dates, y, m, k, tolere, finesse=2):
    """Le vol réel sur ce parcours, poussées et masse comprises, ou None. de : None si l'on est déjà en route."""
    from .bord3d import PLEIN
    regimes = PR.gamme(y)
    a, ejection = y["poussee"] / m * k, y["ejection"] * 1000 * PR.jet(regimes, k)
    tenue, masse, r, w, tours, longue = min(a, tolere(24 * (dates[-1] - dates[0]))), m, [], None, [False, False], 0.0
    for i in range(carte.n):
        t0, t1, dernier = dates[i] + carte.pauses[i], dates[i + 1] + carte.pauses[i], i == carte.n - 1
        duree, depart = (t1 - t0) * JOUR, carte.noeud(i, dates[i], True)
        depart = (depart[0], w) if w else depart
        x = carte.troncon(i, dates[i], dates[i + 1])
        but = carte.noeud(i + 1, dates[i + 1])
        w = x[1] if carte.passe(i) and x else None
        but = (but[0], w) if w else but
        lieu = lambda nom, s: TF.propager(*but, s - duree) if nom == "étape" else carte.port(carte.c, nom, carte.jour + t0 + s / JOUR)
        d, v, brule, z = de if not i else None, vers if dernier else "étape", 0.0, None
        for _ in range(2):   # le vaisseau s'allège : on compte la poussée à la masse de mi-parcours
            force = min(PLEIN * y["poussee"] * k / max(0.2 * m, masse - brule / 2), tenue)
            ou = [lambda s, e=e: etat(carte.c, e, carte.jour + t0 + s / JOUR)[0] for e in carte.chemin[i]]
            z = _troncon(d, v, lieu, depart, duree, force, ou, finesse)
            if not z or z["dv"] / force > y["duree"] * 3600:
                return None
            brule = masse * (1 - exp(-z["dv"] / ejection))
        masse -= brule
        tours = [tours[0] or z["tours"][0], z["tours"][1]]
        longue = max(longue, z["dv"] / force / 3600)
        r.append({**z, "force": force, "jours": t1 - t0, "depuis": t0, "tonnes": brule, "ua": norme(sub(but[0], depart[0])) / TF.UA, "but": but})
    return {"troncons": r, "tonnes": m - masse, "tours": tours, "affilee": longue, "acceleration": tenue, "debit": k, "jet": PR.jet(regimes, k)}


def _troncon(de, vers, lieu, ici, duree, a, points=(), finesse=2):
    """{dv, un, deux (s de poussée), tours} d'un tronçon volé en deux poussées, ou en poussant tout le long. None s'il est impossible.
    points : par où passer sans s'arrêter. « passages » : alors [(seconde, place, vitesse, m/s à donner ensuite)]."""
    if points:
        x = LG.traverser(de, vers, lieu, ici, duree, a, tient=a, points=points, finesse=finesse)
        if not x:
            return None
        parts = [LG.total(e) for e in x[1]]
        sortie, entree = (z["elan"] if z else 0.0 for z in (x[0], x[2]))
        dv = sortie + sum(parts) + entree
        if dv / a > 0.97 * duree:
            return None
        return {"dv": dv, "un": (sortie + sum(parts) / 2) / a, "deux": (entree + sum(parts) / 2) / a, "tours": (bool(x[0]), bool(x[2])), "passages": [(*z, entree + sum(parts[i + 1:])) for i, z in enumerate(x[3])]}
    x = EV.traverser(de, vers, lieu, ici, duree, a)
    if x:
        sortie, un, deux, entree = x[:4]
        un, deux = un + (EV.secondes(sortie, a) if sortie else 0.0), deux + (EV.secondes(entree, a) if entree else 0.0)
        if un + deux <= 0.95 * duree:
            return {"dv": (un + deux) * a, "un": un, "deux": deux, "tours": (bool(sortie), bool(entree))}
    if a >= LG.FAIBLE or duree < 40 * JOUR:
        return None
    x = LG.traverser(de, vers, lieu, ici, duree, a, tient=a)
    if not x:
        return None
    sortie, entree = (z["elan"] if z else 0.0 for z in (x[0], x[2]))
    route = LG.total(x[1])
    if (sortie + route + entree) / a > 0.97 * duree:
        return None
    return {"dv": sortie + route + entree, "un": (sortie + route / 2) / a, "deux": (entree + route / 2) / a, "tours": (bool(x[0]), bool(x[2]))}


def _etablir(c, mission, etapes):
    """[plan] : pour chaque moteur, la route la plus sobre et la plus rapide qui passent par les étapes, avec ce qui les empêche."""
    ici = _depuis(c) if c.mission else None
    vivres = c.autonomie(mission) - (c.mission["jours"] if c.mission else 0)
    m = PR.masse(c) if not ici else c.vaisseau.masse() + c.charge() + sum(ici["ergols"].values())
    jour, de = ici["jour"] if ici else c.jour, None if ici else mission["de"]
    pleins = ici["ergols"] if ici else c.vaisseau.carburants()
    cartes = {faible: _Carte(c, de, mission["vers"], etapes, jour, ici and ici["ou"], faible) for faible in (False, True)}
    horizon, r = max(3.0, vivres - 2 - sum(e["jours"] for e in etapes)), []
    (_, finesse), tolere, dates = auteur(c), PR.limite(c, mission), _dates(horizon)
    part = _rendement(c, m) if ici else 1.0
    for moteur in PR.moteurs(c.vaisseau):
        for y in PR.usages(PR.caracteristiques(c, moteur)):
            if not y["poussee"]:
                r.append(_impossible(moteur, PR._panne(c, moteur)))
            elif not y["carburant"] or moteur in PR.SANS_PORT:
                r.append(_impossible(moteur, "cette propulsion ne sait pas suivre des étapes"))
            else:
                y = {**y, "tonnes": pleins.get(y["carburant"], 0.0), "poussee": y["poussee"] * (part if ici and moteur == c.mission["plan"]["moteur"] else 1.0)}
                r += _pour_ce_moteur(c, mission, cartes, moteur, y, m, tolere, dates, horizon, finesse, de)
    tous = PR._meilleurs(r)
    for p in tous:
        p["refus"] = " ; ".join(x for x in (p["refus"], PR._refus(c, mission, PR.PROPULSIONS[p["moteur"]], "continue") if p["jours"] else None) if x) or None
    # Parmi ce qui est impossible, d'abord le moteur qui a le plus d'élan à donner : c'est lui dont on veut savoir ce qui manque.
    return sorted(tous, key=lambda p: (p["refus"] is not None, p["jours"] or inf, sum(p["tonnes"].values()), -PR._elan_de_route(c, p["moteur"])))


def _rendement(c, m):
    """Ce que le moteur de route donne vraiment en ce moment, sur 1 : des réacteurs mal entretenus le font pousser moins que sa fiche."""
    from . import bord3d as B3
    debit = float(c.mission["plan"].get("debit", 1.0)) or 1.0
    fiche = PR.caracteristiques(c, c.mission["plan"]["moteur"])["poussee"] * debit
    vrai = B3.acceleration_disponible(c) * m
    return min(1.0, vrai / fiche) if fiche and vrai > 0 else 1.0


def _impossible(moteur, pourquoi, allure="etapes"):
    return {"moteur": moteur, "allure": allure, "jours": None, "tonnes": {}, "bridee": False, "refus": pourquoi}


def _pour_ce_moteur(c, mission, cartes, moteur, y, m, tolere, dates, horizon, finesse, de):
    """Les deux routes de ce moteur, réglage par réglage. Sans réponse, ce qui manque le moins."""
    from .bord3d import PLEIN
    regimes, vus, manque, reglages = PR.gamme(y), {}, None, [1.0]
    while reglages[-1] < regimes[-1][0]:
        reglages.append(min(regimes[-1][0], reglages[-1] * 1.35))
    carte = cartes[y["poussee"] / m < LG.FAIBLE]

    def premier(k, force, sorties, liste, finir, limite):
        """Le premier parcours de la liste que le vaisseau sait vraiment voler, une fois ses dates affinées : (dates, vol), ou None."""
        for p in liste[:ESSAIS]:
            dates = _polir(carte, p, force, sorties, finesse, limite, finir)[1]
            if (k, dates) not in vus:
                z = _voler(carte, de, mission["vers"], dates, y, m, k, tolere, finesse)
                vus[k, dates] = z if z and z["tonnes"] <= PR.MARGE * y["tonnes"] else None
            if vus[k, dates]:
                return dates, vus[k, dates]
        return None

    vite, chances = None, []
    for k in reglages:
        a, ejection = PLEIN * min(y["poussee"] / m * k, tolere(240)), y["ejection"] * 1000 * PR.jet(regimes, k)
        sorties = [_payer(x, a) for x in (de, mission["vers"])]
        # Un moteur faible qui pousse presque tout le long fait mieux que ces élans brefs ne le disent : on lui laisse sa chance.
        for large in (1.15, LARGE) if a < LG.FAIBLE else (1.15,):
            parcours = _parcours(carte, dates, large * a, sorties)
            if parcours:
                manque = min(manque or inf, m * (1 - exp(-(min(p[0] for p in parcours) + sum(sorties)) / ejection)))
            bons = [p for p in parcours if m * (1 - exp(-0.7 * p[0] / ejection)) <= PR.MARGE * y["tonnes"]]
            essais = bons
            if large > 1.15 and len(bons) > ESSAIS:   # rien n'est sûr : on regarde un peu partout, les moins durs d'abord
                essais = sorted(sorted(bons, key=lambda p: p[0] / p[1][-1])[:ESSAIS], key=lambda p: p[1][-1])
            x = premier(k, large * a, sorties, essais, False, horizon)   # rangés par date d'arrivée
            if x:
                vite = x if not vite or x[0][-1] < vite[0][-1] - 0.5 else vite
                chances.append((k, large * a, sorties, sorted(bons, key=lambda p: p[0])))
                break
    sobre = vite
    if vite:   # épargner les ergols vaut un trajet plus long, tant qu'il ne dure pas moitié plus
        fin = min(horizon, 1.5 * vite[0][-1])
        for k, force, sorties, bons in chances:
            premier(k, force, sorties, [p for p in bons if p[1][-1] <= fin], True, fin)
        sobre = min(((d, z) for (_, d), z in vus.items() if z and d[-1] <= fin), key=lambda x: x[1]["tonnes"])
    if not sobre:
        if manque is None:
            return [_impossible(moteur, f"en {round(horizon + carte.pauses[-1])} jours, le temps que durent les vivres, ce moteur n'a pas la force de passer par là")]
        if manque > PR.MARGE * y["tonnes"]:
            return [_impossible(moteur, f"ergols : {y['tonnes']:.0f} t {PR.nom_carburant(y['carburant'])}, la route la moins chère que l'on ait trouvée en demande environ {ceil(manque)}")]
        return [_impossible(moteur, "ce moteur n'a pas la force de passer par là avant la fin des vivres, avec ses réserves")]
    r = [_plan(c, carte, moteur, "etapes", y, m, *sobre)]
    if vite[0][-1] < sobre[0][-1] - 0.5:
        r.append(_plan(c, carte, moteur, "etapes_vite", y, m, *vite))
    return r


def _payer(lieu, a):
    """m/s que l'attraction du port ajoute à la route d'un moteur faible."""
    if not lieu or not EV.tourne(lieu, a):
        return 0.0
    x = EV.ouvrir(lieu, 1, (1.0, 0.0, 0.0), 5000.0, a)
    return max(0.0, x["elan"] - x["reste"])


def _plan(c, carte, moteur, allure, y, m, dates, vol):
    """Un plan de voyage, avec les mêmes champs que ceux de propulsions.plans."""
    troncons, bout, morceaux, etapes = vol["troncons"], PR.ACCOSTAGE / 24, [], []
    total = dates[-1] + carte.pauses[-1]
    apres = sum(z["dv"] for z in troncons)
    for i, z in enumerate(troncons):
        apres -= z["dv"]
        pousse, freine, a = z["un"] / JOUR, z["deux"] / JOUR, z["force"]
        vite = max(z["un"], z["deux"], 1.0) * a / 1000
        phases = [("départ d'orbite", bout if not i and carte.jour == c.jour else 0.0, a, 0, 0), ("accélération", pousse, a, 0, vite), ("dérive", z["jours"] - pousse - freine, 0.0, vite, vite), ("freinage", freine, a, vite, 0)]
        phases.append(("mise en orbite", bout, a, 0, 0) if i == len(troncons) - 1 else ("séjour", float(carte.etapes[i]["jours"]), 0.0, 0, 0))
        morceaux.append({"ua": max(PR.PROCHE, z["ua"]), "phases": [{"nom": n, "jours": j, "acceleration": x, "de": u, "a": v} for n, j, x, u, v in phases if j > 1e-9]})
        point = lambda e, t, p, v, reste: {"nom": e["nom"], "position": list(p), "vitesse": list(v), "secondes": t, "quand": t, "ensuite": total * JOUR, "sejour": e["jours"], "apres": reste, "etape": True}
        for e, (t, p, v, reste) in zip(carte.chemin[i], z.get("passages", ())):
            etapes.append(point(e, z["depuis"] * JOUR + t, p, v, apres + reste))
        if i < len(troncons) - 1:
            etapes.append(point(carte.etapes[i], (z["depuis"] + z["jours"]) * JOUR, *z["but"], apres))
    jours = max(1, round(total + 2 * bout))
    pousse = sum(z["un"] + z["deux"] for z in troncons) / JOUR
    p = {"moteur": moteur, "allure": allure, "ua": round(sum(z["ua"] for z in troncons), 3), "vol": PR._etirer(morceaux, jours), "orbite": True, "jours": jours, "jours_bord": jours, "tonnes": {y["carburant"]: round(vol["tonnes"], 1)},
         "derive": round(1 - pousse / total, 3), "acceleration": vol["acceleration"], "vitesse": max(max(z["un"], z["deux"]) * z["force"] for z in troncons) / PR.LUMIERE, "allumage": y["allumage"], "orbites": (round(bout, 2), round(bout, 2)),
         "premier": 1.0, "bridee": vol["acceleration"] < 0.98 * y["poussee"] / m * vol["debit"], "debit": round(vol["debit"], 3), "jet": round(vol["jet"], 4), "refus": None, "etapes": etapes, "par": auteur(c)[0]}
    if any(vol["tours"]):
        p["tours"] = {"depart": vol["tours"][0], "arrivee": vol["tours"][1]}
    return PR._au_reglage(p, y)


_DEJA = {}


def projets(c, mission=None):
    """Les routes que l'on peut établir par les étapes ordonnées. Gardées tant que rien n'a changé : la page les redemande sans cesse."""
    mission, solaire, x = mission or c.mission["contenu"], c.vie.get("solaire") or {}, c.vie.get("route") or {}
    etapes = x.get("etapes", []) if x.get("vers") == mission["vers"] else []
    ou = (round(float(solaire.get("secondes") or 0.0) / 21600), round(sum(c.bord3d.vol.ergols.values()) / 1000)) if c.mission and getattr(c, "bord3d", None) is not None else None
    carac = [(k, *(round(x[q], 3) for q in ("poussee", "ejection", "duree", "tonnes"))) for k in PR.moteurs(c.vaisseau) for x in [PR.caracteristiques(c, k)]]
    cle = str((c.graine, c.jour, ou, mission.get("de"), mission["vers"], etapes, round(PR.masse(c), 1), c.autonomie(mission), carac, auteur(c), [round(PR.limite(c, mission)(h), 3) for h in (1, 240)]))
    if cle not in _DEJA:
        if len(_DEJA) > 30:
            _DEJA.clear()
        _DEJA[cle] = _etablir(c, mission, etapes)
    return [dict(p) for p in _DEJA[cle]]


def ordonnees(c, mission):
    """Vrai si ce voyage, encore à quai, doit passer par des étapes."""
    x = c.vie.get("route") or {}
    return not c.mission and bool(x.get("etapes")) and x["vers"] == mission["vers"] and mission.get("de") == c.lieu and "troncons" not in mission and not mission.get("ua")


def choisi(c, mission):
    """Le plan par les étapes : celui que le commandant a pris, sinon le plus sobre."""
    tous, choix = projets(c, mission), c.vie["route"].get("choix")
    bons = [p for p in tous if not p["refus"]]
    voulu = [p for p in tous if choix and [p["moteur"], p["allure"]] == list(choix)]
    p = next(iter([*(p for p in voulu if not p["refus"]), *sorted(bons, key=lambda p: sum(p["tonnes"].values())), *voulu, *tous]), None)
    if p and p["refus"]:   # le reste du bord veut au moins une durée : celle de la route droite
        droite = PR.plan(c, mission, etapes=False)
        return {**droite, "refus": f"par les étapes ordonnées, {p['refus']}"} if droite else p
    return p


def prendre(c, n):
    """Choisit une route, par son rang ou par sa clé (« ionique etapes »). En vol, le pilote la suit tout de suite."""
    if not ordres(c):
        raise Interdit("Ordonnez d'abord une étape : route etape Vénus.")
    tous = projets(c, c.mission["contenu"] if c.mission else c.mission_suivante())
    p = next((p for i, p in enumerate(tous, 1) if n in (i, f"{p['moteur']} {p['allure']}")), None)
    if not p:
        raise Interdit("Cette route n'existe pas. Tapez route.")
    if p["refus"]:
        raise Interdit(f"Vol impossible, {p['refus']}.")
    if c.mission:
        PR._enfreindre(c, p)
        _suivre(c, p, ordres(c))
    c.vie["route"]["choix"] = [p["moteur"], p["allure"]]
    return p


# --- En vol ------------------------------------------------------------------------------
def _depuis(c):
    """D'où l'on repart, en plein vol : {ou: (place, vitesse), jour, t (secondes du voyage), ergols}. Interdit si l'on ne peut pas changer de route."""
    from . import bord3d as B3
    from . import detours as DT
    solaire = c.vie.get("solaire") or {}
    if not DT.en_vol(c, sans_route=True):
        raise Interdit("Le pilote ne mène pas encore le vaisseau : la route se change une fois parti.")
    if (solaire.get("evasion") or {}).get("sens") == -1 or solaire.get("plongee") or solaire.get("spirale") or solaire.get("etape") in ("depart", "arrivee") or solaire.get("entraine"):
        raise Interdit("Trop près d'une planète pour changer de route.")
    if solaire.get("passage") and not solaire["passage"].get("etape"):
        raise Interdit("Un détour est en cours : finissez-le d'abord.")
    ou = B3.sortie_en_tournant(c, solaire, max(1e-6, B3.PLEIN * B3.acceleration_disponible(c))) if solaire.get("evasion") else solaire
    t = max(float(ou["secondes"]), float(solaire.get("coupe") or 0.0))
    place = tuple(ou["position"]), tuple(ou["vitesse"])
    if t > float(ou["secondes"]):   # moteurs coupés : on repart de là où la dérive nous mène
        place = TF.propager(*place, t - float(ou["secondes"]))
    return {"ou": place, "t": t, "jour": float(solaire.get("jour0") or c.jour) + t / JOUR, "ergols": {k: n / 1000 for k, n in c.bord3d.vol.ergols.items()}}


def _suivre(c, p, etapes):
    """Change la route du voyage en cours."""
    ici, m, solaire, avant = _depuis(c), c.mission, c.vie["solaire"], PR.reste(c)
    attente = (ici["t"] - float(solaire["secondes"])) / JOUR
    plein, passe = {k: round(n - avant[k], 3) for k, n in c.vaisseau.carburants().items()}, PR._passe(m["plan"], PR.instant(c), m["jours"])
    p = {**p, "etapes": [{**e, **{q: e[q] + ici["t"] for q in ("secondes", "quand", "ensuite")}} for e in p["etapes"]]}
    fin = ici["t"] + sum(x["jours"] for t in p["vol"] for x in t["phases"]) * JOUR
    p["vol"] = passe + p["vol"]
    p["jours"] = p["jours_bord"] = m["jours"] + max(1, ceil(p["jours"] + attente))
    p["pousse"] = PR.caracteristiques(c, p["moteur"])["poussee"]
    m["brule"], m["plan"] = plein, p
    PR._decaler(c, p["jours"])
    m["effort"] = PR.situer(p, m["jours"])["effort"]
    if solaire.get("evasion"):   # la sortie en cours continue, le reste se refait
        p["tours"] = {**p.get("tours", {"arrivee": False}), "depart": True}
    for k in ("arrivee", "porte", "etape", "longue", "passage", "file", "finit", "pousse", "bas"):
        solaire.pop(k, None)
    _charger(solaire, p["etapes"], fin)
    c.noter(f"Nouvelle route, établie par {p['par']} : " + (", puis ".join(e["nom"] for e in p["etapes"]) + f", puis {m['contenu']['vers']}" if p["etapes"] else f"droit vers {m['contenu']['vers']}") + ".")


def _charger(solaire, etapes, fin):
    """Donne au pilote ses points de passage. Voir detours.py et bord3d._engager."""
    solaire["etapes"] = [dict(e) for e in etapes]
    solaire["engager"], solaire["arrivee"] = True, fin
    suivante(solaire)


def suivante(solaire):
    """Le prochain point de passage devient le but du pilote. Vrai s'il en reste un."""
    if not solaire.get("etapes"):
        return False
    solaire["passage"] = solaire["etapes"].pop(0)
    solaire["arrivee"] = max(solaire["passage"]["quand"], float(solaire.get("secondes") or 0.0) + 3600.0)
    return True


def atteinte(c):
    """Une étape de faite : l'ordre est rempli."""
    x = c.vie.get("route")
    if x and x.get("etapes"):
        x["etapes"] = x["etapes"][1:]


# --- L'écran -----------------------------------------------------------------------------
def dire(p):
    """« 312 jours, 402 t de gaz rares »."""
    if p["refus"]:
        return f"impossible : {p['refus']}"
    return f"{p['jours']} jours, " + ", ".join(f"{n:.0f} t {PR.nom_carburant(k)}" for k, n in p["tonnes"].items())


def nommer(p):
    regime = f" ({p['regime']})" if p.get("regime") else ""
    return f"{PR.PROPULSIONS[p['moteur']]['nom']}{regime}, {ALLURES.get(p['allure'], '')}"


def proscrit(c, mission, p):
    """« , PROSCRIT sur Terre » quand cette route passe aux explosions là où une loi le défend. On peut la prendre quand même."""
    zones = [] if p["refus"] else PR.infraction(c, mission, p["moteur"], None, PR.trajet(c, mission, p))
    return f", PROSCRIT {SI.dire(zones)}" if zones else ""


def passages(p, zero=0.0):
    """[(nom, jour du voyage, jours sur place)] des étapes d'un plan."""
    return [(e["nom"], (e["quand"] - zero) / JOUR, e["sejour"]) for e in p.get("etapes", ())]


def ecran(c):
    etapes, vers = ordres(c), c.mission["contenu"]["vers"] if c.mission else c.mission_suivante()["vers"]
    lignes = [f"Route vers {vers}, établie par {auteur(c)[0]}."]
    if not etapes:
        return "\n".join([*lignes, "Aucune étape : on va droit au port, par la route choisie dans vol.", AIDE])
    lignes += [f"  étape {i}. {e['nom']}" + (f", {e['jours']} jour{'s' * (e['jours'] > 1)} sur place" if e["jours"] else ", sans s'arrêter") for i, e in enumerate(etapes, 1)]
    m = c.mission["contenu"] if c.mission else c.mission_suivante()
    try:
        tous = projets(c, m)
    except Interdit as x:
        return "\n".join([*lignes, str(x)])
    pris = c.vie["route"].get("choix") if c.mission else (lambda p: p and [p["moteur"], p["allure"]])(choisi(c, c.mission_suivante()))
    for i, p in enumerate(tous, 1):
        lignes.append(f" {'>' if pris == [p['moteur'], p['allure']] else ' '} {i}. {nommer(p)} : {dire(p)}{proscrit(c, m, p)}")
        lignes += [f"        jour {j:.0f} : {nom}" + (f", jusqu'au jour {j + s:.0f}" if s else "") for nom, j, s in passages(p)] if not p["refus"] else []
    return "\n".join([*lignes, "Choisir : route prendre N. Changer : route etape, route retirer N, route effacer."])


_VUES = {}   # en vol, la page se redessine sans cesse : les routes à étapes n'y sont refaites qu'une fois par jour


def vue(c):
    """Pour la page : qui établit la route, les étapes ordonnées, et les routes que l'on peut prendre."""
    etapes, m = ordres(c), c.mission["contenu"] if c.mission else c.mission_suivante()
    r = {"par": auteur(c)[0], "vers": m["vers"], "etapes": [{"nom": e["nom"], "jours": e["jours"]} for e in etapes], "routes": [], "refus": None, "prise": bool(c.mission and etapes and c.vie["route"].get("choix"))}
    if not etapes or r["prise"]:
        return r
    cle = str((c.graine, c.jour, m["vers"], etapes)) if c.mission else None
    try:
        if cle and cle not in _VUES:
            _VUES.clear()
            _VUES[cle] = projets(c, m)
        tous = _VUES[cle] if cle else projets(c, m)
    except Interdit as x:
        return {**r, "refus": str(x)}
    pris = None if c.mission else choisi(c, m)
    r["routes"] = [{"cle": f"{p['moteur']} {p['allure']}", "texte": nommer(p) + ("" if p["refus"] else " : " + dire(p) + proscrit(c, m, p)), "refus": p["refus"], "choisie": bool(pris) and not p["refus"] and (p["moteur"], p["allure"]) == (pris["moteur"], pris["allure"]),
                    "passages": [f"jour {j:.0f} : {nom}" + (f", jusqu'au jour {j + s:.0f}" if s else "") for nom, j, s in passages(p)]} for p in tous]
    return r


def reperes(c):
    """Pour la carte : [{nom, x, y, z}] des étapes à venir, en ua, là où l'on y passera."""
    etapes, plan = ordres(c), None
    if not etapes:
        return []
    if c.mission:
        plan = c.mission["plan"] if c.vie["route"].get("choix") else None
    else:
        plan = choisi(c, c.mission_suivante())
    prevues = plan["etapes"][-len(etapes):] if plan and not plan["refus"] and plan.get("etapes") else []
    places = [e["position"] for e in prevues] if len(prevues) == len(etapes) else [etat(c, e, c.jour)[0] for e in etapes]
    return [{"nom": e["nom"], **{k: round(x / TF.UA, 5) for k, x in zip("xyz", p)}} for e, p in zip(etapes, places)]


def commande(c, args):
    """route […] : voir AIDE."""
    if not args:
        return ecran(c)
    quoi, reste = args[0].lower().replace("é", "e"), list(args[1:])
    if quoi == "etape" and reste:
        jours = 0
        mots = [x.lower() for x in reste]
        if "jours" in mots[:-1]:
            i = mots.index("jours")
            jours, reste = int(_nombre(reste[i + 1])), reste[:i] + reste[i + 2:]
        nombres = []
        while reste and _est_nombre(reste[-1]):
            nombres.insert(0, _nombre(reste.pop()))
        if reste and len(nombres) <= 1:
            etape = pres(c, " ".join(reste), nombres[0] if nombres else None, jours)
        elif not reste and len(nombres) in (2, 3):
            etape = point(*nombres, jours=jours)
        else:
            raise Interdit("Exemples : route etape Vénus jours 10, ou route etape 0,9 135 0,02.")
        ordonner(c, etape)
    elif quoi == "retirer":
        retirer(c, int(reste[0]) if reste and reste[0].isdigit() else 0)
    elif quoi == "effacer":
        effacer(c)
    elif quoi == "prendre":
        prendre(c, int(reste[0]) if reste and reste[0].isdigit() else " ".join(reste).lower())
    else:
        raise Interdit("Exemples : route etape Vénus, route prendre 1, route effacer.")
    return ecran(c)


def _est_nombre(x):
    try:
        _nombre(x)
        return True
    except (ValueError, Interdit):
        return False


def _nombre(x):
    try:
        n = float(x.replace(",", "."))
    except ValueError:
        raise Interdit(f"« {x} » n'est pas un nombre.") from None
    if n != n or abs(n) == inf:
        raise Interdit(f"« {x} » n'est pas un nombre.")
    return n
