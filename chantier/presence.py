"""Le capitaine descend travailler avec les hommes. Il ne dit jamais pourquoi : le bord juge sur ce qu'il voit.

Un service qui manque de bras voit arriver deux mains de plus. Un service qui tourne voit arriver des yeux. C'est le même
geste, et la différence ne tient qu'à ce qui est vrai ce jour-là. Pendant ce temps, la passerelle attend un peu.

Tout tient dans c.vie["presence"].
"""
from . import personnes as PE
from . import personnel as P
from . import vie as V
from .vaisseau import Interdit

PASSERELLE = ("navigation", "transmissions", "armement")
TRACE = 2                # jours pendant lesquels ces services sentent que le capitaine était ailleurs ; commandement.py dit combien ils y perdent
SEUIL = 2                # heures de vrai travail à partir desquelles on vous a vu
LASSITUDE = 30           # jours : une présence répétée étonne moins, puis redevient remarquable
# Confiance gagnée ou perdue, selon ce que le bord voit.
AIDE = {"travailleur": 6, "discipline": 3, "protecteur": 5, "loyal": 3, "genereux": 3, "paresseux": -2}
REGARD = {"travailleur": 4, "discipline": 3, "indiscipline": -10, "paresseux": -10, "felon": -8, "deprave": -5}
IDEES = {"libertaire": -6, "autonomiste": -5}


def _lu(c):
    return c.vie.get("presence") or {"heures": {}, "vu": {}, "ailleurs": -99}


def etat(c):
    return c.vie.setdefault("presence", {"heures": {}, "vu": {}, "ailleurs": -99})


def noter(c, tache, heures):
    """Minute par minute : le capitaine vient vraiment de travailler à cette tâche."""
    s = V.TACHES[tache]["service"]
    if s:
        e = etat(c)
        e["heures"][s] = e["heures"].get(s, 0) + heures


def _tache(c):
    from . import quarts as Q
    if Q.actif(c):
        return next(iter((c.vie["quarts"]["gens"].get(c.capitaine["nom"]) or {}).get("taches", ())), None)
    return c.vie["quart"]


def ou(c):
    """Le service où le capitaine a pris sa part de travail, ou None."""
    k = _tache(c)
    return V.TACHES[k]["service"] if k in V.TACHES else None


def gene(c, s):
    """Vrai quand la passerelle vient de se passer de son capitaine. Une seule règle, quoi qu'il soit allé faire."""
    return s in PASSERELLE and 0 <= c.jour - _lu(c)["ailleurs"] < TRACE


def descendre(c):
    """Le capitaine a quitté la passerelle aujourd'hui."""
    etat(c)["ailleurs"] = c.jour


def rejoindre(c, s):
    """Prendre sa part du travail le plus en retard de ce service."""
    from . import quarts as Q
    taches = sorted((k for k, x in V.besoins(c).items() if V.TACHES[k]["service"] == s), key=lambda k: (-c.vie["retards"].get(k, 0), -V.besoins(c)[k], k))
    if not taches:
        raise Interdit("Il n'y a pas de travail de ce nom à bord.")
    if Q.actif(c):
        Q.affecter(c, c.capitaine["nom"], taches)
    else:
        c.prendre_quart(taches[0])
    return f"Vous prenez votre part : {V.TACHES[taches[0]]['nom'].lower()}."


def revenir(c):
    from . import quarts as Q
    if ou(c) is None:
        raise Interdit("Vous êtes déjà à la passerelle.")
    if Q.actif(c):
        Q.affecter(c, c.capitaine["nom"], [])
    else:
        c.vie["quart"] = None
    return "Vous remontez à la passerelle."


def jour(c):
    """Le soir, le bord parle de ce qu'il a vu."""
    from . import quarts as Q
    if not c.mission:
        return
    faites = _lu(c)["heures"]
    if not Q.actif(c) and ou(c):
        faites = {ou(c): P.quart(c)}
    if "presence" in c.vie:
        c.vie["presence"]["heures"] = {}
    for s, h in faites.items():
        if h >= SEUIL:
            vu(c, s)


def vu(c, s):
    """Une journée du capitaine dans ce service, jugée par chacun sur ce qui est vrai aujourd'hui."""
    from . import relations as R
    from . import service as SE
    e = etat(c)
    if s not in PASSERELLE:
        descendre(c)
    besoin = SE.manque(c, s)
    jours = [j for j in e["vu"].get(s, []) if c.jour - j < LASSITUDE]
    e["vu"][s] = jours + [c.jour]
    force = 1 / (1 + len(jours))          # la première journée compte, la dixième n'étonne plus personne
    if force < 0.1:
        return besoin
    la = {*SE.presents(c, s)}
    for n in c.equipage:
        f = PE.de(c, n)
        if besoin:
            x = (18 if n in la else 6) + sum(v for t, v in AIDE.items() if t in f["traits"])
        else:
            x = sum(v for t, v in REGARD.items() if t in f["traits"]) + IDEES.get(f["idee"], 0) - 2
            x = x if n in la else x / 3
        R._bouger(c, n, round(x * force))
    if not jours:
        c.noter("On vous a vu les manches relevées, là où il manquait quelqu'un. Cela se raconte au repas." if besoin else "Vous avez passé la journée avec un service qui n'avait besoin de personne. On s'est tenu droit, et l'on a peu parlé.")
    return besoin
