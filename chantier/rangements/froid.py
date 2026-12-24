"""Rangements froids et casiers secs intégrés à deux tuiles d'équipement."""

from dataclasses import replace
from math import floor

from objets.physique import CASE

from . import Emplacement, SUPPORTS, peut_ranger

LOCAUX = {
    "congelateur": ("garde_manger", "congele"),
    "armoire_froide_medicale": ("pharmacie_bord", "froid"),
}
SEC = ("ambiant", "sec")


def type_sur(vaisseau, case):
    """Identifiant de l'équipement froid sur la case, s'il y en a un."""
    tuile = vaisseau.cases.get(tuple(case), {}).get("equipement")
    return tuile["type"] if tuile and tuile["type"] in LOCAUX else None


def support(tuile, objet):
    """Identifiant du compartiment utilisé, indépendant de l'état du courant."""
    return "casier_sec" if objet.conservation in SEC else tuile


def exige_support(objet):
    return bool(objet.danger) or objet.conservation not in SEC


def motif(vaisseau, objet, case, tuile):
    """Refus de ranger une unité. Le casier sec ne dépend pas du courant."""
    piece, temperature = LOCAUX[tuile]
    identifiant = support(tuile, objet)
    emplacement = Emplacement(piece, identifiant)
    refus = peut_ranger(vaisseau, objet, tuple(case), emplacement=emplacement)
    if refus or identifiant != tuile:
        return refus
    bilan = vaisseau.bilan()
    if bilan["energie_produite"] < bilan["energie_utilisee"]:
        emplacement = replace(emplacement, conditions_perdues=frozenset({temperature}))
        return "Alimentation électrique insuffisante. " + peut_ranger(
            vaisseau, objet, tuple(case), emplacement=emplacement,
        )
    return None


def capacite(vaisseau, objet, case, tuile, stock):
    """Nombre d'unités restantes. Stock de cette case sous forme (nombre, fiche)."""
    if motif(vaisseau, objet, case, tuile):
        return 0
    stock = tuple(stock)
    identifiant = support(tuile, objet)
    limites_support = SUPPORTS[identifiant]
    volumes = sum(n * f.litres for n, f in stock)
    dans_le_support = [(n, f) for n, f in stock if support(tuile, f) == identifiant]
    masse = sum(n * f.masse for n, f in dans_le_support)
    litres = sum(n * f.litres for n, f in dans_le_support)
    volume_libre = min(limites_support.volume_l - litres, CASE - volumes)
    charge_libre = limites_support.charge_kg - masse
    limites = [libre / n for libre, n in ((volume_libre, objet.litres), (charge_libre, objet.masse)) if n]
    return max(0, floor(min(limites, default=0) + 1e-9))
