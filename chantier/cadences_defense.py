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
PROCHE_TIERS = 5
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


def engager_proche_tiers(c, coque):
    """Batterie de cette coque prête : réserver sa cadence réelle une fois.

    L'acteur a déjà choisi une menace. L'absence de matériel ou de commande
    n'engendre aucune date. Les figurants d'exercice n'appellent pas ce service.
    """
    from . import chantier_naval as CN, munitions as MU
    if coque.get("fin") or not prete(c, "proche", coque):
        return 0
    v = CN.dessiner(c.societe, c.bord.monde, coque)
    n = v.nombre("antimissile") if MU.pointage(t for _, t in v.tuiles()) else 0
    if n:
        inscrire(c, "proche", H.instant_du_pas(c) + PROCHE_TIERS, coque)
    return n
