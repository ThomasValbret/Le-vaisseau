"""Écrans de leurres classiques, objets agrégés du registre mondial.

Un largage situé hérite du mouvement de son porteur, puis dérive séparément.
La coque conserve une référence, non une seconde copie du nuage. L'ancien
écran sans position connue reste un effet de compatibilité jusqu'à expiration.
"""
from copy import deepcopy

from . import horloge as H, munitions as MU, registre_spatial as RS
from .spatial3d import norme, sub
from .vaisseau import Interdit

GENRES_LEURRES = {
    "complet": {"nom": "leurres complets", "canaux": None, "force": 1000, "duree": None, "texte": "un peu de tout, assez longtemps"},
    "feux": {"nom": "feux", "canaux": ("thermique", "optique"), "force": 1700, "duree": 40, "texte": "contre les têtes qui cherchent la chaleur, 40 secondes"},
    "paillettes": {"nom": "paillettes", "canaux": ("radar",), "force": 1700, "duree": 40, "texte": "contre les têtes radar, 40 secondes"},
}
DUREE = {None: 90, "simple": 90, "calibre": 300, "algorithme": 420, "mouvant": 420}
MODE = "ecran_leurres"
RAYON_ECRAN = 5000.  # enveloppe agrégée de jeu à calibrer, pas une fiche d'appareil réel
CHAMPS = ("genre", "lot", "debut", "fin")


def duree(genre, lot):
    if genre not in GENRES_LEURRES or lot is not None and lot.get("niveau") not in DUREE:
        raise Interdit("Écran de leurres inconnu.")
    return GENRES_LEURRES[genre]["duree"] or DUREE[lot["niveau"] if lot else None]


def _note(c, coque):
    return c.vaisseau.ecran_leurres if coque is None else coque.get("ecran_leurres")


def _fixer(c, coque, note):
    if coque is None:
        c.vaisseau.ecran_leurres = note
    else:
        coque["ecran_leurres"] = note


def _proprietaire(coque):
    return "bord" if coque is None else coque["id"]


def _etat_bord(c, coque, instant):
    if coque is None:
        return RS.etat_cible(c, "bord", instant)
    n = next((n for n in c.societe.get("navires", ()) if n.get("coque") == coque["id"]), None)
    return RS.etat_cible(c, n["id"], instant) if n else None


def _objets(c, coque):
    note = _note(c, coque)
    if not note or "id" not in note:
        return []
    registre = RS.projectiles(c)
    return [f for k in note.get("ids", [note["id"]])
            if (f := registre.get(k)) and f.get("mode") == MODE
            and f["proprietaire"] == _proprietaire(coque)]


def position(c, f, instant=None):
    """Projection de la trajectoire du nuage, jamais celle du porteur."""
    return RS.etat_a(c, f, H.instant_du_pas(c) if instant is None else instant)


def lire(c, coque=None):
    """Effet encore applicable, sans consommation ni connaissance de la carte."""
    note = _note(c, coque)
    t = H.instant_du_pas(c)
    if not note:
        return None
    if "id" not in note:  # sauvegarde historique sans coordonnées
        return deepcopy(note) if note["debut"] <= t < note["fin"] else None
    etat = _etat_bord(c, coque, t)
    if etat is None:
        return None
    for f in reversed(_objets(c, coque)):
        if f["debut"] <= t < f["fin"] and norme(sub(position(c, f, t)[0], etat[0])) <= f["rayon"]:
            return deepcopy({k: f[k] for k in CHAMPS})
    return None


def _inscrire(c, genre, lot, debut, fin, coque, etat=None):
    note = {"genre": genre, "lot": deepcopy(lot), "debut": debut, "fin": fin}
    if etat is None:
        # Acteur historique sans voyage : aucune position fictive.
        _fixer(c, coque, note)
    else:
        p, v = etat
        ids = [f["id"] for f in _objets(c, coque) if f["fin"] > debut]
        f = {**note, "id": RS.identifiant(c, "ecran-"), "mode": MODE,
             "proprietaire": _proprietaire(coque), "p": list(p), "v": list(v),
             "instant": debut, "naissance": debut, "rayon": RAYON_ECRAN}
        RS.enregistrer(c, f)
        _fixer(c, coque, {"id": f["id"], "ids": [*ids, f["id"]]})
    return deepcopy(note)


def reprendre(c, genre, lot, debut, fin, coque=None):
    """Récupérer l'effet déjà payé, jamais inventer son lieu de largage."""
    if _note(c, coque) is None and debut <= H.instant_du_pas(c) < fin:
        duree(genre, lot)
        # Reprise d'un ancien cache d'activité dont la référence est perdue,
        # mais dont l'objet existe déjà dans le registre.
        objets = [f for f in RS.projectiles(c).values() if f.get("mode") == MODE
                  and f["proprietaire"] == _proprietaire(coque) and f["fin"] > H.instant_du_pas(c)]
        meme = next((f for f in reversed(objets) if (f["genre"], f["lot"], f["debut"], f["fin"]) ==
                     (genre, lot, debut, fin)), None)
        if meme:
            _fixer(c, coque, {"id": meme["id"], "ids": [f["id"] for f in objets]})
            return lire(c, coque)
        return _inscrire(c, genre, lot, debut, fin, coque)
    return lire(c, coque)


def expirer(c, f, instant):
    """Le nuage diffus n'a plus de fonction ni de volume individualisé."""
    if f["fin"] <= instant:
        RS.retirer(c, f)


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
    t = H.instant_du_pas(c)
    etat = _etat_bord(c, None, t)
    MU.debiter(c, "leurres", 1)
    return _inscrire(c, genre, lot, t, t + secondes, None, etat)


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
    t = H.instant_du_pas(c)
    etat = _etat_bord(c, coque, t)
    coque.setdefault("munitions", {})["leurres"] = reste - 1
    return _inscrire(c, "complet", lot, t, t + secondes, coque, etat)
