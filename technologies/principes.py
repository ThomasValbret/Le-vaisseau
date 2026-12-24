"""Les principes que certaines technologies heurtent, et les conflits qui en naissent.

Une communauté se décrit par les principes auxquels elle tient. De là viennent les objections à une
découverte, et ce qu'un habitat religieux ou militant refuse d'employer.
"""

from .catalogue import DONNEES, TECHNOS

GENE, OPPOSE, CONFLIT = 1, 2, 3
# Chances sur cent qu'une découverte de cette force tourne au conflit là où quelqu'un tient au principe.
CHANCES = {GENE: 5, OPPOSE: 35, CONFLIT: 95}


def _lire():
    principes, heurts, courant = {}, {}, None
    for ligne in (DONNEES / "principes.cfg").read_text(encoding="utf-8").splitlines():
        if not ligne.strip() or ligne.startswith("#"):
            continue
        tete, *reste = (x.strip() for x in ligne.split("|"))
        if tete.isdigit():
            for t in reste[0].split():
                if t not in TECHNOS:
                    raise ValueError(f"technologie inconnue dans principes.cfg : {t}")
                if courant in heurts.setdefault(t, {}):
                    raise ValueError(f"{t} est cité deux fois pour {courant}")
                heurts[t][courant] = int(tete)
        else:
            courant, principes[tete] = tete, {"nom": reste[0], "texte": reste[1]}
    return principes, heurts


PRINCIPES, _HEURTS = _lire()


def heurts(id_):
    """{principe: force} pour une technologie ; vide si elle ne heurte personne."""
    return dict(_HEURTS.get(id_, {}))


def conflictuelles():
    """Les technologies qui font conflit presque à chaque fois."""
    return [t for t, h in _HEURTS.items() if max(h.values()) == CONFLIT]


def chance_conflit(id_, principes):
    """Chances sur cent qu'une communauté attachée à ces principes se dresse contre elle."""
    return CHANCES.get(max((f for p, f in heurts(id_).items() if p in principes), default=0), 0)


def accepte(principes, id_):
    """Cette communauté l'emploierait-elle ? Une simple gêne n'empêche pas."""
    return all(f < OPPOSE for p, f in heurts(id_).items() if p in principes)


def objets_refuses(principes):
    """Les objets qu'elle n'aura pas, faute d'accepter une technologie nécessaire."""
    from objets.catalogue import OBJETS
    return [k for k, o in OBJETS.items() if any(not any(accepte(principes, x) for x in g) for g in o.requis)]
