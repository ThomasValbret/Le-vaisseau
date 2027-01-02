"""Les armes : familles, montures, part laissée à l'IA, et armes politiques.

Les familles et leurs défauts s'inspirent d'Aurora 4X : un laser faiblit avec la distance, un faisceau de particules
non ; une micro-onde use les boucliers ; un muon ignore bouclier et blindage. Les chiffres sont à nous, calés sur un
combat qui commence à 60 000 km. Distances en km, temps en secondes, parts et chances sur 1000.
"""

from math import exp

from .catalogue import OBJETS, Objet, permis

# chute : part des dégâts perdue au bout de la portée. perce : part du blindage ignorée. bouclier : ce qu'un bouclier
# magnétique en subit, 1000 est ordinaire, 0 passe au travers. vise : où vont les dégâts qui entrent.
# poursuite : vitesse, en km/s, d'une cible que l'arme suit sans peine. etalement : part des tirs qui se disperse à bout de portée.
FAMILLES = {
    "canon": {"nom": "canon à cadence rapide", "chute": 0, "perce": 0, "bouclier": 300, "vise": "coque", "poursuite": 60, "etalement": 500},
    "rail": {"nom": "canon électromagnétique", "chute": 0, "perce": 350, "bouclier": 300, "vise": "coque", "poursuite": 15, "etalement": 300},
    "grenaille": {"nom": "grenaille", "chute": 600, "perce": 0, "bouclier": 300, "vise": "coque", "poursuite": 80, "etalement": 100},
    "guide": {"nom": "obus guidé", "chute": 0, "perce": 300, "bouclier": 300, "vise": "coque", "poursuite": 40, "etalement": 50},
    "laser": {"nom": "laser", "chute": 800, "perce": 500, "bouclier": 0, "vise": "coque", "poursuite": 40, "etalement": 200},
    "particules": {"nom": "faisceau de particules", "chute": 0, "perce": 400, "bouclier": 2000, "vise": "electronique", "poursuite": 20, "etalement": 300},
    "neutre": {"nom": "faisceau neutre", "chute": 0, "perce": 400, "bouclier": 0, "vise": "electronique", "poursuite": 20, "etalement": 300},
    "plasma": {"nom": "plasma", "chute": 0, "perce": 100, "bouclier": 1500, "vise": "coque", "poursuite": 10, "etalement": 400},
    "muons": {"nom": "faisceau de muons", "chute": 0, "perce": 900, "bouclier": 0, "vise": "modules", "poursuite": 20, "etalement": 300},
    "micro_ondes": {"nom": "micro-ondes", "chute": 300, "perce": 0, "bouclier": 3000, "vise": "electronique", "poursuite": 60, "etalement": 100},
    "ondes": {"nom": "brouillage", "chute": 500, "perce": 1000, "bouclier": 0, "vise": "electronique", "poursuite": 80, "etalement": 0},
    "missile": {"nom": "missile", "chute": 0, "perce": 100, "bouclier": 200, "vise": "coque"},
    "percant": {"nom": "charge perforante", "chute": 0, "perce": 600, "bouclier": 200, "vise": "modules"},
    "souffle": {"nom": "charge nucléaire", "chute": 0, "perce": 300, "bouclier": 1000, "vise": "coque"},
    "rayonnement": {"nom": "charge à rayonnement renforcé", "chute": 0, "perce": 800, "bouclier": 200, "vise": "equipage"},
    "tete_laser": {"nom": "tête laser", "chute": 0, "perce": 700, "bouclier": 0, "vise": "modules"},
    "impulsion": {"nom": "impulsion électromagnétique", "chute": 0, "perce": 1000, "bouclier": 800, "vise": "electronique"},
    "toxique": {"nom": "charge chimique", "chute": 0, "perce": 200, "bouclier": 0, "vise": "equipage"},
    "contagion": {"nom": "charge biologique", "chute": 0, "perce": 200, "bouclier": 0, "vise": "equipage"},
    "prise": {"nom": "prise au contact", "chute": 0, "perce": 1000, "bouclier": 0, "vise": "modules"},
}
TIRS = ("canon", "rail", "grenaille", "guide", "laser", "particules", "neutre", "plasma", "muons", "micro_ondes")   # ce qui se pointe, et se monte sur un affût

# La même arme, montée autrement. masse, kw, recharge, degats : multiplicateurs. seule : une par vaisseau, tire droit devant.
MONTURES = {
    "fixe": {"nom": "fixe", "technos": (), "pour": None},
    "tourelle": {"nom": "en tourelle", "technos": ("monture_tourelle",), "pour": TIRS, "masse": 1.15, "poursuite": 4},
    "jumelee": {"nom": "jumelée", "technos": ("monture_tourelle",), "pour": TIRS, "masse": 1.9, "kw": 2, "chaleur": 2, "recharge": 0.5, "poursuite": 3},
    "quadruple": {"nom": "quadruple", "technos": ("monture_tourelle", "recharge_rapide"), "pour": TIRS, "masse": 3.4, "kw": 4, "chaleur": 4, "recharge": 0.25, "poursuite": 2},
    "axiale": {"nom": "dans l'axe", "technos": ("monture_axiale",), "pour": ("rail", "laser", "particules", "neutre", "muons"), "masse": 1.25, "kw": 1.5, "chaleur": 1.5, "degats": 1.5, "poursuite": 0.5, "seule": True},
    "compacte": {"nom": "compacte", "technos": ("recharge_rapide",), "pour": TIRS, "masse": 0.5, "recharge": 4},
    "caisson": {"nom": "en caisson", "technos": ("lanceurs_caisson",), "pour": ("missile", "souffle", "rayonnement", "tete_laser", "impulsion"), "masse": 0.55, "recharge": 0.1, "volee": True},
}

# Qui décide du tir ? pointage : précision en plus, en %. reaction : secondes avant le premier tir. prise : ce que gagne
# un intrus qui entre dans la conduite de tir. erreur : chances de tirer sur ce qu'il ne fallait pas. ia : cerveau nécessaire.
MEDIATIONS = (
    {"nom": "à la main", "technos": (), "ia": 0, "pointage": 0, "reaction": 10, "prise": 0, "erreur": 15},
    {"nom": "assistée", "technos": ("conduite_tir_assistee",), "ia": 250, "pointage": 15, "reaction": 5, "prise": 100, "erreur": 10},
    {"nom": "sous veto", "technos": ("tir_surveille",), "ia": 450, "pointage": 25, "reaction": 3, "prise": 250, "erreur": 20},
    {"nom": "autonome", "technos": ("decision_machine",), "ia": 550, "pointage": 35, "reaction": 1, "prise": 400, "erreur": 50, "regime": "autonome"},
    {"nom": "en réseau", "technos": ("decision_machine", "reseau_tir"), "ia": 550, "pointage": 50, "reaction": 1, "prise": 600, "erreur": 40, "regime": "autonome"},
)
# Ni la technologie ni l'argent ne suffisent. Qui y a droit, à quel titre et avec quelles suites : voir societe/.
REGIMES = {
    "nucleaire": "charges à fission ou à fusion", "antimatiere": "charges à antimatière",
    "relativiste": "projectiles capables de raser une ville", "autonome": "arme qui tue sans qu'un humain décide",
    "chimique": "charges chimiques", "biologique": "charges biologiques",
}
COUPS_PAR_PAS = 120          # « cadence » du catalogue compte les tirs en deux minutes


def objet(x):
    """Un identifiant, une munition assemblée ou un objet : l'objet lui-même."""
    return OBJETS[x] if isinstance(x, str) else x if isinstance(x, Objet) else x.objet


def famille(x):
    return FAMILLES[objet(x).details["famille"]]


def regimes(x, mediation=0):
    """Les régimes politiques que cette arme met en jeu, réglage de tir compris."""
    return {r for r in (objet(x).details.get("politique"), MEDIATIONS[mediation].get("regime")) if r}


def manque(x, monture="fixe", mediation=0, sues=(), titres=(), support=None):
    """Ce qui empêche d'avoir ce modèle, en clair ; vide si tout est là."""
    o, m, qui, p = objet(x), MONTURES[monture], MEDIATIONS[mediation], []
    if not o.ouvert(sues):
        p.append(f"{o.nom} : technologie inconnue.")
    if m["pour"] and o.details["famille"] not in m["pour"]:
        p.append(f"{o.nom} ne se monte pas {m['nom']}.")
    if not set(m["technos"]) <= set(sues):
        p.append(f"Monture {m['nom']} : technologie inconnue.")
    if not set(qui["technos"]) <= set(sues):
        p.append(f"Conduite {qui['nom']} : technologie inconnue.")
    if support and not o.sur(support):
        p.append(f"{o.nom} : trop lourd pour ce support.")
    p += [f"Aucun titre pour : {REGIMES[r]}." for r in sorted(regimes(x, mediation) - set(titres))]
    return p


def fiche(x, monture="fixe", mediation=0, sues=(), *, valeurs=None):
    """Une arme prête à servir, telle que le combat la lit.

    portee km, recharge s, degats, chaleur kW, vitesse km/s (0 : celle de la lumière), etalement, poursuite km/s, pointage %.
    Pour une munition : chercheur, tetes, leurres, passes, furtif, tri, et vitesse de croisière."""
    o, f, m, qui = objet(x), famille(x), MONTURES[monture], MEDIATIONS[mediation]
    v = o.ameliorees(sues) if valeurs is None else valeurs
    munitions = v.get("munitions", 0)
    a = {"id": o.id, "nom": o.nom + ("" if monture == "fixe" else f" {m['nom']}"), "genre": o.details["genre"], "famille": o.details["famille"], "monture": monture, "mediation": mediation,
         "portee": v["portee"], "recharge": COUPS_PAR_PAS / v["cadence"] * m.get("recharge", 1), "degats": round(v["degats"] * m.get("degats", 1)), "munitions": munitions,
         "chaleur": round(v.get("chaleur", 0) * m.get("chaleur", 1)), "masse": round(v["masse"] * m.get("masse", 1)), "kw": round(v.get("kw", 0) * m.get("kw", 1)),
         "vitesse": v.get("vol", 0), "etalement": f.get("etalement", 0), "poursuite": round(f.get("poursuite", 0) * m.get("poursuite", 1)), "pointage": qui["pointage"] + v.get("pointage", 0),
         "reaction": qui["reaction"], "prise": qui["prise"], "erreur": qui["erreur"], "volee": m.get("volee", False), "seule": m.get("seule", False), "regimes": sorted(regimes(x, mediation))}
    a["recharge"] = round(a["recharge"], 1)
    if "chercheur" in o.details:
        a["vitesse"] = v.get("vol") or round(v["portee"] / 240)      # quatre minutes de vol, sauf munition assemblée
        a |= {"chercheur": o.details["chercheur"].split("+"), "vue": v["vue"], **{k: v.get(k, d) for k, d in (("tetes", 1), ("leurres", 0), ("passes", 1), ("furtif", 0), ("tri", 0))}}
    return a


def possibles(sues, support=None, titres=()):
    """[(arme, monture, conduite)] que ces technologies et ces titres permettent."""
    return [(k, m, n) for k, o in OBJETS.items() if o.type == "arme" and o.ouvert(sues) and permis(k, titres)
            for m in MONTURES for n in range(len(MEDIATIONS)) if not manque(k, m, n, sues, titres, support)]


def chance_toucher(a, distance, vitesse=0, esquive=0, gene=0):
    """Chance de toucher, sur 1000, avec une arme que l'on pointe. a : fiche. vitesse : de travers, en km/s. esquive, gene : 0 à 1000.

    Un obus laisse à la cible le temps de se pousser ; la lumière, non. Une munition chercheuse se lit dans detection.chance_impact."""
    if a["famille"] not in TIRS and a["famille"] != "ondes":
        raise ValueError(f"{a['nom']} ne se pointe pas : voir detection.chance_impact.")
    if distance > a["portee"]:
        return 0
    vol = distance / a["vitesse"] if a["vitesse"] else 0
    p = 0.8 * (1 + a["pointage"] / 100) * (1 - a["etalement"] / 1000 * distance / a["portee"])
    p *= min(1, a["poursuite"] / vitesse) if vitesse else 1
    p *= exp(-esquive / 1000 * vol / (40 if a["famille"] == "guide" else 10))
    return round(1000 * min(0.95, p) * (1 - 0.6 * gene / 1000))


def degats(a, distance=0, bouclier=0, blindage=0):
    """{« bouclier », « coque », « modules », « electronique », « equipage »} : ce qu'un coup au but inflige.

    bouclier : points qui restent à la cible. blindage : 0 à 1000."""
    f, r = FAMILLES[a["famille"]], dict.fromkeys(("bouclier", "coque", "modules", "electronique", "equipage"), 0)
    reste = a["degats"] * (1 - f["chute"] / 1000 * min(1, distance / a["portee"]))
    if bouclier and f["bouclier"]:
        r["bouclier"] = min(bouclier, round(reste * f["bouclier"] / 1000))
        reste -= r["bouclier"] * 1000 / f["bouclier"] if f["bouclier"] >= 1000 else r["bouclier"]
    arrete = min(1000, blindage) / 1000 * (1 - f["perce"] / 1000)
    entre = max(0, round(reste * (1 - arrete)))
    r["coque"] = max(0, round(reste * arrete / 4))         # ce que le blindage arrête l'use un peu
    r[f["vise"]] += entre
    return r
