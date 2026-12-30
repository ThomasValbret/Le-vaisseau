"""Transition du calcul terminal historique vers la défense du monde.

La route reste agrégée : une tentative payée n'est pas encore un objet en vol.
Aucun tir gratuit, aucune cadence propre au calcul lointain. Les écrans sont
ceux réellement largués, et non le nombre de lanceurs installés.
"""
from . import cadences_defense as CD, contre_mesures as CM, horloge as H
from . import interceptions as IN, munitions as MU, registre_spatial as RS


def _moyens(c, origine, prevenu):
    if origine == 'bord':
        q = None
        v = c.vaisseau
        sim = getattr(c, 'bord3d', None)
    else:
        from . import chantier_naval as CN
        n = RS.navire_cible(c, origine)
        q = c.societe.get('coques', {}).get(n.get('coque')) if n else None
        if not q or q.get('fin'):
            return None, 0, False
        v = CN.dessiner(c.societe, c.bord.monde, q)
        sim = None
    n = v.nombre('antimissile') if MU.pointage(t for _, t in v.tuiles()) else 0
    if sim is not None:
        marche = [m for m in sim.machines.values() if m.capable]
        n = min(n, sum(m.objet.type == 'antimissile' for m in marche)) if MU.valeur({m.objet.type for m in marche}, 'poste_tir') else 0
    if not prevenu or not CD.prete(c, 'contre', q):
        n = 0
    return q, n, bool(CM.lire(c, q))


def moyens(c, origine, nombre, prevenu):
    """Lecture sans mutation ; une tentative au plus par missile et lanceur."""
    q, n, ecran = _moyens(c, origine, prevenu)
    n = min(nombre, n, IN.disponible(c, origine)) if n else 0
    return n, ecran


def estimation(c, origine, nombre, prevenu):
    """Risque indicatif du lecteur macro, pas une prédiction d'intersection."""
    n, ecran = moyens(c, origine, nombre, prevenu)
    return 0 if nombre <= 0 else 1 - (1 - .25 * n / nombre) * (.9 if ecran else 1.)


def filtrer(c, origine, nombre, prevenu, hasard):
    """Résolution terminale provisoire : payer les tentatives effectivement jouées.

    La batterie agrégée commune est réservée avant le tir. Chaque contre ne
    peut arrêter qu'une munition. L'écran déjà payé ne débite rien de plus.
    Les probabilités historiques (25 %, 10 %) sont des paramètres du jeu.
    """
    n, ecran = moyens(c, origine, nombre, prevenu)
    if n:
        IN.reserver(c, origine, n)
    reste = nombre - sum(hasard() < .25 for _ in range(n))
    return reste - sum(hasard() < .1 for _ in range(reste)) if ecran else reste
