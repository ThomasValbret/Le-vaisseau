"""Reconnaissance des tuiles spécialisées et capacité de leurs supports."""

from dataclasses import replace
from math import floor

from objets.physique import CASE

from . import COMPARTIMENTS, Emplacement, SUPPORTS, peut_ranger

LOCAUX = {
    "congelateur": ("garde_manger", "congele"),
    "armoire_froide_medicale": ("pharmacie_bord", "froid"),
    "vivarium": ("tuile:serre", "vivant"),
    "cuve_cryogenique": ("magasin_maintenance", "cryogenique"),
    "coffre_blinde": ("local_volatils", "blinde"),
    **{tuile: ("magasin_maintenance", None) for tuile in COMPARTIMENTS},
}
SEC = ("ambiant", "sec")
AVEC_CASIER_SEC = frozenset({"congelateur", "armoire_froide_medicale"})


def type_sur(vaisseau, case):
    """Identifiant de l'équipement spécialisé sur la case, s'il y en a un."""
    tuile = vaisseau.cases.get(tuple(case), {}).get("equipement")
    return tuile["type"] if tuile and tuile["type"] in LOCAUX else None


def support(tuile, objet):
    """Compartiment adapté, ou None si ce modèle ne reçoit pas ce bien."""
    if tuile in COMPARTIMENTS:
        return COMPARTIMENTS[tuile].get(objet.get("id"))
    return "casier_sec" if tuile in AVEC_CASIER_SEC and objet.conservation in SEC else tuile


def exige_support(objet):
    return bool(objet.danger) or objet.conservation not in SEC


def reseau_disponible(vaisseau):
    """État du réseau commun à réutiliser pour un ensemble de vérifications."""
    bilan = vaisseau.bilan()
    return bilan["energie_produite"] >= bilan["energie_utilisee"] - bilan["energie_reglable"]   # les moteurs électriques passent après le bord


def motif(vaisseau, objet, case, tuile, *, sous_tension=None):
    """Refus de ranger une unité. Les retenues mécaniques restent passives."""
    piece, temperature = LOCAUX[tuile]
    identifiant = support(tuile, objet)
    if identifiant is None:
        return "Aucun compartiment adapté à ce produit."
    emplacement = Emplacement(piece, identifiant)
    refus = peut_ranger(vaisseau, objet, tuple(case), emplacement=emplacement)
    if refus or temperature is None or identifiant == "casier_sec" or tuile == "coffre_blinde":
        return refus
    if sous_tension is None:
        sous_tension = reseau_disponible(vaisseau)
    if not sous_tension:
        emplacement = replace(emplacement, conditions_perdues=frozenset({temperature}))
        return "Alimentation électrique insuffisante. " + peut_ranger(
            vaisseau, objet, tuple(case), emplacement=emplacement,
        )
    return None


def litres_libres(occupations):
    """Volume commun de la case après toutes les piles, même hors support."""
    return max(0, CASE - sum(occupations))


def capacite(vaisseau, objet, case, tuile, stock, *, sous_tension=None):
    """Nombre d'unités restantes. Stock de cette case sous forme (nombre, fiche)."""
    if motif(vaisseau, objet, case, tuile, sous_tension=sous_tension):
        return 0
    stock = tuple(stock)
    identifiant = support(tuile, objet)
    limites_support = SUPPORTS[identifiant]
    libre = litres_libres(n * f.litres for n, f in stock)
    dans_le_support = [(n, f) for n, f in stock if support(tuile, f) == identifiant]
    masse = sum(n * f.masse for n, f in dans_le_support)
    litres = sum(n * f.litres for n, f in dans_le_support)
    volume_libre = min(limites_support.volume_l - litres, libre)
    charge_libre = limites_support.charge_kg - masse
    limites = [libre / n for libre, n in ((volume_libre, objet.litres), (charge_libre, objet.masse)) if n]
    return max(0, floor(min(limites, default=0) + 1e-9))
