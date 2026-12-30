"""Dates des batteries de défense, dans le temps du monde.

La cadence historique est celle d'une batterie agrégée, pas celle de chaque
lanceur. Cette extraction conserve cette granularité : la coque porte la date,
les équipements et le stock déterminent toujours la capacité. Aucun compteur
ni armement supplémentaire n'est créé par une sélection tactique.
"""
from . import horloge as H

CONTRE_BORD = 8
CONTRE_TIERS = 16
PROCHE_BORD = 4
GENRES = ("contre", "proche")


def lire(c, genre, coque=None):
    if genre not in GENRES:
        raise ValueError("Batterie de défense inconnue.")
    if coque is None:
        return c.vaisseau.echeances_armes.get("defense:" + genre, 0)
    note = coque.get("echeances_defense") or {}
    return note.get(genre, 0) if note.get("refonte") == coque["refonte"] else 0


def inscrire(c, genre, fin, coque=None):
    """Une ancienne projection ne peut rendre disponible une batterie plus tôt."""
    fin = max(lire(c, genre, coque), fin)
    if fin <= H.instant_du_pas(c):
        return
    if coque is None:
        c.vaisseau.echeances_armes["defense:" + genre] = fin
    else:
        note = coque.get("echeances_defense") or {}
        if note.get("refonte") != coque["refonte"]:
            note = {"refonte": coque["refonte"]}
        coque["echeances_defense"] = {**note, genre: fin}


def prete(c, genre, coque=None):
    return lire(c, genre, coque) <= H.instant_du_pas(c)
