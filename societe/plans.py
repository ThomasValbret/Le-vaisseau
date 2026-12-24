"""Concevoir un habitat : d'où viennent ceux qui le veulent, où il se pose, à quoi il sert, et ce que l'on y met.

concevoir() ne connaît ni partie ni organisme : on lui donne une origine, un astre, un objectif et un budget.
Elle partage le budget entre le logement, le travail, le long séjour et la défense, et rend un plan complet.
habitats.fonder() s'en sert pour tous les habitats du monde, ceux de 2155 comme les suivants.
"""

from dataclasses import dataclass
from math import exp

from .pieces import TRAVAIL, equipements_voulus, programme


@dataclass(frozen=True)
class Nature:
    nom: str
    cout: int
    loge: int         # milliers de personnes à l'ouverture
    confort: int      # de 0 à 100
    empreinte: int    # ce que l'astre y perd
    camps: tuple      # à qui cette façon de vivre convient
    idees: str


NATURES = {
    "tunnel": Nature("ville en tunnel de lave", 34, 60, 55, 3, ("Sécuritaires", "Compagnies", "Fédéralistes"), "la roche arrête les radiations, mais l'on vit sans ciel"),
    "domes": Nature("ville sous dômes", 38, 80, 65, 6, ("Autonomistes", "Gardiens", "Essaimeurs"), "la lumière du jour, au prix d'une surveillance constante des parois"),
    "cratere": Nature("ville de cratère polaire", 32, 40, 50, 5, ("Compagnies", "Fédéralistes", "Essaimeurs"), "du soleil sur la crête, de la glace dans l'ombre"),
    "nuages": Nature("cité des nuages", 36, 40, 60, 1, ("Transhumanistes", "Humanistes", "Gardiens"), "l'air y porte la ville, à cinquante kilomètres d'un sol brûlant"),
    "sous_glace": Nature("ville sous la glace", 44, 25, 45, 7, ("Essaimeurs", "Humanistes", "Fédéralistes"), "des kilomètres de glace pour bouclier, un océan pour voisin"),
    "brume": Nature("ville chauffée sous la brume", 46, 25, 50, 5, ("Compagnies", "Essaimeurs", "Transhumanistes"), "assez de pression pour sortir sans scaphandre, mais il fait -180 degrés"),
    "roche_creuse": Nature("roche creusée", 26, 8, 35, 6, ("Autonomistes", "Compagnies", "Transhumanistes"), "presque pas de pesanteur : les corps changent, ou s'usent"),
    "anneau": Nature("anneau tournant", 52, 30, 75, 1, ("Humanistes", "Essaimeurs", "Gardiens"), "la rotation rend leur poids aux gens ; l'astre reste intact"),
    "orbitale": Nature("station orbitale", 40, 15, 55, 0, ("Fédéralistes", "Sécuritaires", "Compagnies"), "on y passe plus qu'on n'y vit"),
    "marine": Nature("plateforme marine", 26, 300, 70, 6, ("Autonomistes", "Compagnies", "Gardiens"), "hors des frontières, sur la houle"),
    "arcologie": Nature("arcologie", 38, 900, 75, 2, ("Gardiens", "Transhumanistes", "Compagnies"), "un million de personnes dans un seul bâtiment"),
    "abri": Nature("ville souterraine", 30, 400, 45, 2, ("Sécuritaires", "Humanistes", "Fédéralistes"), "à l'abri des étés, et des regards"),
}


def natures_possibles(c):
    """Les façons d'habiter que la nature de l'astre permet."""
    if c.id == "terre":
        return ["marine", "arcologie", "abri"]
    n = []
    if c.radiation >= 80:
        return n  # Io et la surface d'Europe tuent en un jour
    if c.genre == "géante":
        return ["anneau", "orbitale"]  # aucun sol : on tourne autour, et l'on y puise
    if "nuages" in c.traits:
        return ["nuages", "orbitale"]
    if c.pression > 0.5:
        n.append("brume")
    elif "laves" in c.traits and c.g > 0.1:
        n.append("tunnel")
    if 0.003 < c.pression < 0.1:
        n.append("domes")
    if c.pression < 0.003 and c.glace >= 12 and c.g > 0.1 and c.ua < 2:
        n.append("cratere")
    if c.glace >= 60 and c.g > 0.01:
        n.append("sous_glace")
    if c.g < 0.05 and c.rayon >= 0.4:
        n.append("roche_creuse")
    if c.g < 0.2 and c.rayon >= 5:
        n.append("anneau")
    if c.genre in ("planète", "lune"):
        n.append("orbitale")
    return n


def soin_du_sejour(v):
    """De 0 à 1 : combien ceux qui décident tiennent à ce que l'on vive bien ici, et longtemps."""
    return max(0.35, min(0.97, 0.68 + (v["vie"] + v["temps"]) / 420))


def cout(c, nature):
    """Ce que coûte la façon de vivre la plus simple, à cet endroit."""
    return NATURES[nature].cout + round(3 * c.ua ** 0.6)


@dataclass(frozen=True)
class Objectif:
    nom: str
    parts: tuple          # du budget : logement, travail, long séjour, défense
    taille: float         # nombre de places, pour le même argent
    natures: tuple = ()   # les façons de vivre qui conviennent à ce but
    genres: tuple = ()    # qui en rêve le plus
    camps: tuple = ()
    idee: str = ""


OBJECTIFS = {
    "peupler": Objectif("colonie", (0.56, 0.14, 0.24, 0.06), 1.15, ("domes", "anneau", "arcologie", "nuages"), ("etat", "cite", "syndicat"), ("Fédéralistes", "Essaimeurs", "Autonomistes"), "élever des enfants loin de la Terre"),
    "extraire": Objectif("ville minière", (0.36, 0.42, 0.10, 0.12), 0.75, ("roche_creuse", "tunnel", "sous_glace", "brume", "cratere"), ("corporation",), ("Compagnies",), "tirer du sol de quoi vendre"),
    "produire": Objectif("cité d'usines", (0.44, 0.36, 0.11, 0.09), 1.0, ("tunnel", "domes", "abri", "marine"), ("corporation", "syndicat"), ("Compagnies",), "fabriquer ce que la Terre fait payer trop cher"),
    "etudier": Objectif("base d'étude", (0.34, 0.38, 0.20, 0.08), 0.35, ("sous_glace", "orbitale", "cratere"), ("laboratoire",), ("Transhumanistes", "Gardiens"), "comprendre l'astre avant de l'user"),
    "commercer": Objectif("comptoir franc", (0.42, 0.30, 0.13, 0.15), 0.8, ("orbitale", "cratere", "marine"), ("corporation", "banque"), ("Compagnies", "Autonomistes"), "se trouver là où tout le monde passe"),
    "garder": Objectif("place forte", (0.30, 0.14, 0.10, 0.46), 0.4, ("orbitale", "tunnel", "abri", "roche_creuse"), ("etat", "onu", "parti"), ("Sécuritaires",), "tenir une route, et le faire savoir"),
    "accueillir": Objectif("ville refuge", (0.62, 0.08, 0.25, 0.05), 1.4, ("tunnel", "abri", "anneau", "domes"), ("ong", "onu", "syndicat"), ("Humanistes",), "loger ceux dont personne ne veut"),
    "prier": Objectif("retraite", (0.46, 0.08, 0.40, 0.06), 0.4, ("anneau", "sous_glace", "abri", "nuages"), ("culte",), ("Humanistes", "Gardiens"), "vivre selon une règle, à l'écart du bruit"),
    "partir": Objectif("tremplin", (0.38, 0.36, 0.18, 0.08), 0.6, ("anneau", "roche_creuse", "brume", "sous_glace"), (), ("Essaimeurs",), "préparer le départ suivant"),
    "cacher": Objectif("cache", (0.32, 0.20, 0.08, 0.40), 0.08, ("roche_creuse", "orbitale", "tunnel"), ("reseau",), (), "exister sans que personne ne le sache"),
}


@dataclass(frozen=True)
class Defense:
    nom: str
    prix: float
    usage: str


DEFENSES = {  # mêmes genres que dans objets/ et vaisseau/
    "canon": Defense("canon à projectiles", 2, "déchire ce qui s'approche trop"), "laser": Defense("laser de zone", 3, "brûle capteurs et missiles"),
    "antimissile": Defense("batterie antimissile", 2, "arrête une salve"), "leurre": Defense("lanceur de leurres", 1, "fait viser à côté"),
    "bouclier": Defense("bouclier magnétique", 4, "dévie ce qui est chargé"), "blindage": Defense("coque de blindage", 2, "encaisse"),
    "durcissement": Defense("réseau durci", 1.5, "résiste au brouillage et au piratage"), "garde_ia": Defense("garde IA", 3, "décide du tir en une milliseconde"), "missiles": Defense("batterie de missiles", 3, "frappe avant d'être à portée"),
    "brouilleur": Defense("brouilleur", 2, "aveugle, et protège les autres défenses"), "mines": Defense("champ de mines", 1.5, "détruit ce qui bouge sans permission"),
}
DRONES, AUTOMATES, GARDES = 1.5, 1.2, 1  # prix de deux drones, de dix automates, et d'une escouade de vingt personnes


def part_de_defense(objectif, camp, genre, menace):
    """De 0 à 0,65 : ce que la peur prend au reste. menace va de 0 à 100."""
    p = OBJECTIFS[objectif].parts[3] * (0.6 + menace / 100)
    p += {"Sécuritaires": 0.12, "Compagnies": 0.02, "Humanistes": -0.03, "Gardiens": -0.02}.get(camp, 0) + {"reseau": 0.08, "ong": -0.03, "culte": -0.02}.get(genre, 0)
    return max(0.01, min(0.65, p))


PACIFIQUES = ("blindage", "bouclier")  # tout ce qu'accepte qui refuse de blesser


def armer(r, points, camp, genre, nature, machines=True, defenses=None, pacifique=False):
    """Dépense des points de défense : ({genre: nombre}, drones, automates, gens d'armes). Chacun se défend selon ce qu'il croit."""
    gouts = {"canon": 5, "laser": 4, "antimissile": 5, "leurre": 3, "bouclier": 2, "blindage": 3, "durcissement": 3, "garde_ia": 3, "missiles": 3, "brouilleur": 2, "mines": 2, "drones": 4, "automates": 3, "gardes": 4}
    for k, n in {"Sécuritaires": {"canon": 3, "gardes": 3, "missiles": 3}, "Transhumanistes": {"garde_ia": 5, "drones": 2}, "Compagnies": {"drones": 4, "antimissile": 2}, "Humanistes": {"gardes": 5, "blindage": 2},
                 "Gardiens": {"leurre": 4, "bouclier": 3, "canon": -3, "mines": -2, "missiles": -3}, "Autonomistes": {"canon": 2, "durcissement": 3}, "Essaimeurs": {"laser": 3, "bouclier": 2}}.get(camp, {}).items():
        gouts[k] += n
    if genre == "reseau":
        gouts["leurre"] += 8
        gouts["durcissement"] += 5
        gouts["brouilleur"] += 4
        gouts["mines"] += 3
    if nature in ("tunnel", "sous_glace", "roche_creuse", "abri"):
        gouts["blindage"] = 1  # des mètres de roche ou de glace le font déjà
    if pacifique:
        gouts = {"blindage": 3, "bouclier": 4}
        points = min(points, 14)
    elif not machines:
        gouts["garde_ia"] = gouts["drones"] = gouts["automates"] = 0
    a = dict(defenses or {})
    n = {"drones": 0, "automates": 0, "gardes": 0}
    prix = {k: d.prix for k, d in DEFENSES.items()} | {"drones": DRONES, "automates": AUTOMATES, "gardes": GARDES}
    while choix := [k for k in gouts if gouts[k] > 0 and prix[k] <= points]:
        k = r.choices(choix, [gouts[k] / (1 + (n if k in n else a).get(k, 0)) for k in choix])[0]
        points -= prix[k]
        ou = n if k in n else a
        ou[k] = ou.get(k, 0) + 1
    return a, n["drones"] * 2, n["automates"] * 10, n["gardes"] * 20


def force(defenses, drones, automates, gardes, etat=100):
    """De 0 à 1000, pour tout ce qui ne joue pas l'assaut en détail."""
    points = sum(DEFENSES[k].prix * n for k, n in defenses.items()) * etat / 100 + DRONES * drones / 2 + AUTOMATES * automates / 10 + GARDES * gardes / 20
    return round(1000 * (1 - exp(-points / 22)))


def choisir_la_nature(c, objectif, budget, camp):
    """La façon de vivre qui sert le mieux ce but, parmi celles que l'astre permet et que l'on peut payer."""
    payables = [n for n in natures_possibles(c) if cout(c, n) <= budget]
    return max(payables, key=lambda n: (0.4 * NATURES[n].confort + 22 * (camp in NATURES[n].camps) + 30 * (n in OBJECTIFS[objectif].natures), n), default=None)


def concevoir(r, c, objectif, budget, camp, genre, valeurs, nature=None, menace=30, auto=50, machines=True, activites=(), population=None, loge=None, pacifique=False):
    """Un plan d'habitat, ou None si rien de vivable n'est possible à ce prix. population et loge sont en milliers."""
    o, nature = OBJECTIFS[objectif], nature or choisir_la_nature(c, objectif, budget, camp)
    if nature is None:
        return None
    base, defense = cout(c, nature), part_de_defense(objectif, camp, genre, menace)
    logement, travail, sejour = (p * (1 - defense) / sum(o.parts[:3]) for p in o.parts[:3])
    parts = {"logement": logement, "travail": travail, "sejour": sejour, "defense": defense}
    aisance = budget / base  # 1 : le strict nécessaire
    if loge is None:
        loge = max(0.5, NATURES[nature].loge * o.taille * min(2.5, aisance * logement / 0.5))
    if population is None:
        population = min(0.2, 0.4 * loge)
    soin = max(0.15, min(0.97, soin_du_sejour(valeurs) + 0.9 * (aisance * sejour - 0.18)))
    outils = max(0.3, min(1, 0.45 + aisance * travail))
    pieces = programme(c, nature, valeurs, population, activites, auto, objectif)
    equipements = {k: round(55 + 40 * outils) if k in TRAVAIL else 70 for k in equipements_voulus(c, nature, pieces, activites) if r.random() < (0.4 + 0.6 * outils if k in TRAVAIL else soin - 0.2)}
    defenses, drones, automates, gardes = armer(r, budget * defense, camp, genre, nature, machines, None, pacifique)
    return {"nature": nature, "objectif": objectif, "budget": round(budget, 1), "parts": {k: round(budget * p, 1) for k, p in parts.items()}, "loge": round(loge, 1), "population": round(population, 2),
            "soin": round(soin - soin_du_sejour(valeurs), 2), "pieces": pieces, "equipements": equipements, "defenses": defenses, "garde": 100.0, "drones": drones, "automates": automates, "garnison": gardes}


assert all(abs(sum(o.parts) - 1) < 0.001 for o in OBJECTIFS.values())
