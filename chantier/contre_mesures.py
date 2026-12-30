"""Écrans de leurres classiques, datés par le monde et débités au magasin.

Le modèle historique d'un écran agrégé (pas encore un nuage de particules)
reste inchangé dans son principe. Un écran largué n'est pas un Sosie : il
ne devient pas un faux vaisseau et ne reçoit pas de trajectoire inventée.
"""
from copy import deepcopy

from . import horloge as H, munitions as MU
from .vaisseau import Interdit

GENRES_LEURRES = {
    "complet": {"nom": "leurres complets", "canaux": None, "force": 1000, "duree": None, "texte": "un peu de tout, assez longtemps"},
    "feux": {"nom": "feux", "canaux": ("thermique", "optique"), "force": 1700, "duree": 40, "texte": "contre les têtes qui cherchent la chaleur, 40 secondes"},
    "paillettes": {"nom": "paillettes", "canaux": ("radar",), "force": 1700, "duree": 40, "texte": "contre les têtes radar, 40 secondes"},
}
DUREE = {None: 90, "simple": 90, "calibre": 300, "algorithme": 420, "mouvant": 420}


def duree(genre, lot):
    if genre not in GENRES_LEURRES or lot is not None and lot.get("niveau") not in DUREE:
        raise Interdit("Écran de leurres inconnu.")
    return GENRES_LEURRES[genre]["duree"] or DUREE[lot["niveau"] if lot else None]


def _note(c, coque):
    return c.vaisseau.ecran_leurres if coque is None else coque.get("ecran_leurres")


def lire(c, coque=None):
    """Écran encore actif, copie de lecture ; aucune consommation au rendu."""
    note = _note(c, coque)
    t = H.instant_du_pas(c)
    if note and note["debut"] <= t < note["fin"]:
        return deepcopy(note)
    return None


def _inscrire(c, genre, lot, debut, fin, coque):
    note = {"genre": genre, "lot": deepcopy(lot), "debut": debut, "fin": fin}
    if coque is None:
        c.vaisseau.ecran_leurres = note
    else:
        coque["ecran_leurres"] = note
    return deepcopy(note)


def reprendre(c, genre, lot, debut, fin, coque=None):
    """Migration d'un écran déjà payé ; ne pas relancer ni prolonger."""
    if _note(c, coque) is None and debut <= H.instant_du_pas(c) < fin:
        duree(genre, lot)
        return _inscrire(c, genre, lot, debut, fin, coque)
    return lire(c, coque)


def lanceur_bord(c):
    tuiles = list(c.vaisseau.tuiles())
    installes = [t for _, t in tuiles if t["type"] == "lance_leurres"]
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        machines = list(sim.machines.values())
        lanceurs = [m for m in machines if m.objet.type == "lance_leurres"]
        commande = MU.valeur({m.objet.type for m in machines if m.capable}, "poste_tir")
        if not commande:
            return False
        if lanceurs or installes:
            return any(m.capable for m in lanceurs) and (not installes or c.vaisseau.nombre("lance_leurres") > 0)
    else:
        if not MU.pointage(t for _, t in tuiles):
            return False
        if installes:
            return bool(c.vaisseau.nombre("lance_leurres"))
    # Compatibilité des anciens bords sans magasin ni lanceur dédié.
    return not any(t["type"] == "magasin_munitions" for _, t in tuiles)


def lancer_bord(c, genre, lot=None):
    """Ordre déjà attribué à un opérateur : le matériel décide du départ."""
    secondes = duree(genre, lot)
    if not lanceur_bord(c):
        raise Interdit("Aucun lance-leurres en service.")
    MU.debiter(c, "leurres", 1)
    t = H.instant_du_pas(c)
    return _inscrire(c, genre, lot, t, t + secondes, None)


def reserve_tiers(coque, v):
    """Même stock agrégé que les autres munitions de la coque tierce."""
    maximum = v.somme("leurres") if v.nombre("lance_leurres") else 0
    return max(0, min(maximum, coque.get("munitions", {}).get("leurres", maximum)))


def lancer_tiers(c, coque, lot):
    """Le choix d'emploi appartient à l'acteur, jamais à la vue du joueur."""
    from . import chantier_naval as CN
    secondes = duree("complet", lot)
    if coque.get("fin") or lire(c, coque):
        return None
    v = CN.dessiner(c.societe, c.bord.monde, coque)
    reste = reserve_tiers(coque, v)
    if not reste or not MU.pointage(t for _, t in v.tuiles()):
        return None
    coque.setdefault("munitions", {})["leurres"] = reste - 1
    t = H.instant_du_pas(c)
    return _inscrire(c, "complet", lot, t, t + secondes, coque)
