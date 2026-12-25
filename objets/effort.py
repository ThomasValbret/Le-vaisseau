"""Ce qu'une accélération fait à une pièce : rien d'abord, puis une fissure, puis la casse.

tenues : pour chaque pièce, les g qu'elle supporte sans dommage, dans l'ordre du plan. Sa fixation, son matériau, sa qualité
et les technologies y sont déjà comptés. Un effort va de 0 à 1 pendant le délai, sans dommage ; au-delà de 1, la pièce est
fissurée et s'abîme à mesure. À accélération égale, dix petits pas donnent le même résultat qu'un grand.
"""

SECURITE = 0.9      # l'IA d'un drone s'arrête à cette part de la pièce la plus fragile
DELAI = 2.0         # secondes avant le premier dommage, au double de ce que la pièce supporte ; vingt à 1,1 fois
REPOS = 30.0        # secondes pour effacer un effort qui n'a encore rien fissuré
DOMMAGE = 400       # points d'état perdus chaque fois que passe encore un délai


def limite(tenues):
    """g que l'IA du drone s'autorise. Sans pièce connue, elle n'a rien à craindre."""
    return SECURITE * min(tenues, default=float("inf"))


def permise(tenues, moteur, force=False):
    """g réellement commandés. moteur : ce que la poussée donnerait ; force : le capitaine passe outre la limite."""
    return moteur if force else min(moteur, limite(tenues))


def delai(tenue, g):
    """Secondes avant le premier dommage d'une pièce au repos, ou None si elle tient."""
    return DELAI / (g / tenue - 1) if g > tenue else None


def subir_piece(effort, tenue, g, secondes):
    """(nouvel effort, points d'état perdus) d'une pièce."""
    if g <= tenue:
        return (effort if effort >= 1 else max(0.0, effort - secondes / REPOS)), 0
    apres = effort + (g / tenue - 1) * secondes / DELAI
    points = lambda e: int(DOMMAGE * max(0.0, e - 1) + 1e-6)
    return apres, points(apres) - points(effort)


def subir(tenues, efforts, g, secondes):
    """(nouveaux efforts, points d'état perdus), une valeur par pièce. efforts vaut None au départ."""
    r = [subir_piece(e, t, g, secondes) for e, t in zip(efforts or [0.0] * len(tenues), tenues)]
    return [e for e, _ in r], [p for _, p in r]


def menacees(tenues, g):
    """[(rang de la pièce, secondes avant le premier dommage)], de la première à céder à la dernière."""
    return sorted(((i, delai(t, g)) for i, t in enumerate(tenues) if g > t), key=lambda x: (x[1], x[0]))


# --- Sur un drone construit (objets/atelier.py) ----------------------------------------------
# tenues : une valeur pour chaque pièce de plan.actives, dans le même ordre. Le châssis est à part, il n'a pas d'état.
def fragile(plan, tenues):
    """(g que l'IA s'autorise, identifiant de la pièce qui l'arrête) pour ce drone."""
    if not tenues:
        return float("inf"), None
    i = min(range(len(tenues)), key=lambda i: (tenues[i], i))
    return SECURITE * tenues[i], plan.actives[i]["id"]


def secouer(plan, tenues, g, secondes, seuil):
    """Le drone subit cette accélération. Rend les pièces qui viennent de tomber sous le seuil de marche, de la moins fixée à la mieux fixée."""
    mortes = []
    for p, tenue in sorted(zip(plan.actives, tenues), key=lambda x: x[1]):
        p["effort"], perte = subir_piece(p.get("effort", 0.0) if p["etat"] < 1000 else min(1.0, p.get("effort", 0.0)), tenue, g, secondes)
        p["etat"] = max(0, p["etat"] - perte)
        if perte and p["etat"] < seuil:
            mortes.append(p["id"])
    return mortes
