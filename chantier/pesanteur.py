"""Où est le bas, et combien l'on pèse, en chaque point du vaisseau.

La pesanteur ressentie est l'opposé de l'accélération propre : rien ne tire vers le sol, c'est le sol qui pousse.
- Sous poussée, le bas est à l'opposé de v.axe. Dans une tour, c'est le plancher ; dans une coque couchée, c'est la paroi de poupe.
- Dans un tambour, des étages tournent autour de l'axe : g = ω² r / 9,80665. Leur plancher est la paroi du dehors.
  Ils font une couronne, bout à bout, ou deux nacelles au bout de bras si la couronne serait trop petite. On replie les bras
  avant une forte poussée : ces étages redeviennent alors des étages comme les autres.
- Moteurs coupés, il ne reste rien.
Les vecteurs sont dans le repère du plan : x, y, puis z vers la proue d'une tour. La Parole garde les règles de gravite.py.
"""
from collections import Counter
from math import hypot, pi, sqrt

from objets import configurations as CF

from . import contenu as C
from . import gravite as GR
from . import objets_bord as OB
from .vaisseau import COTE, SEUIL_MARCHE, Interdit, etage

G = 9.80665
TOURS_CONFORT = 4.0     # tours par minute : au-delà, on a le mal de tambour sans s'y habituer
G_TAMBOUR = 1.0         # inutile de tourner plus vite
FAIBLE, FORTE = 0.1, 1.5  # g : sous le premier on flotte presque, au-delà du second on reste couché
RIEN = 0.002            # g : une poussée de quelques millièmes ne tient personne au sol
REGIMES = {"poussee": "sol vers les moteurs", "faible": "poussée faible, on flotte presque", "forte": "forte poussée : sièges et caissons",
           "apesanteur": "apesanteur", "tambour": "pesanteur de rotation"}
VIVRE = ("couchette", "dortoir", "cabine", "chambre_commandant", "alcove", "carre", "salle_repos", "cuisine", "sanitaires", "medical")  # ce qui gagne à peser
FIXES = ("sas", "reacteur", "reacteur_fission", "reservoir", "pilotage")  # l'accostage, les machines et la passerelle ne tournent pas


# --- Le tambour ------------------------------------------------------------------------------
def rayon(v, etages):
    """Le rayon de la couronne que font ces étages, bout à bout."""
    xs = [c[0] for c, d in v.cases.items() if d["structure"] and etage(c) in etages]
    return len(etages) * (max(xs) - min(xs) + 1) * COTE / (2 * pi) if xs else 0.0


def g_rotation(r, tours):
    return (tours * 2 * pi / 60) ** 2 * r / G


def tours_pour(r, g):
    return sqrt(g * G / r) * 60 / (2 * pi) if r else 0.0


def tourner(v, bras=0):
    """Met en rotation les étages où l'on vit, d'un seul tenant. bras : leur longueur, en mètres. Rend le tambour, ou None s'il n'y a rien à faire tourner."""
    occupes = {etage(c) for c, t in v.tuiles() if t["type"] in VIVRE}
    fixes = {etage(c) for c, t in v.tuiles() if t["type"] in FIXES}
    suites = [[]]
    for z in sorted(occupes - fixes):
        suites = [*suites, [z]] if suites[-1] and suites[-1][-1] != z - 1 else [*suites[:-1], [*suites[-1], z]]
    zs = max(suites, key=len)
    if not zs or not v.axe[2]:
        return None
    v.tambours = [{"etages": [zs[0], zs[-1]], "axe": list(v.axe), "rayon": round(max(rayon(v, zs), bras), 1), "tours_minute": 0.0, "g": 0.0}]
    return regler(v, TOURS_CONFORT)


def regler(v, tours):
    """Change la rotation de tous les tambours. 0 les arrête et replie les bras. On ne dépasse jamais 1 g."""
    for t in v.tambours:
        t["tours_minute"] = round(min(tours, tours_pour(t["rayon"], G_TAMBOUR)), 2)
        t["g"] = round(g_rotation(t["rayon"], t["tours_minute"]), 3)
    return v.tambours[0] if v.tambours else None


def tambour(v, z):
    """Le tambour qui emporte cet étage, s'il tourne."""
    return next((t for t in v.tambours if t["etages"][0] <= z <= t["etages"][1] and t["tours_minute"]), None)


# --- En un point -----------------------------------------------------------------------------
def poussee(c):
    """La poussée du moment, en g. À quai et en vol coupé, rien."""
    if not c.mission or not c.mission.get("plan"):
        return 0.0
    from . import propulsions as PR  # il a besoin d'une partie de ce fichier
    ou = PR.situer(c.mission["plan"], PR.instant(c))
    return abs(ou.get("acceleration", 0.0)) / G


def bas(v, case, g):
    """Vers où l'on tombe, en g, sous cette poussée. None quand on flotte. Dans un tambour, le plancher (-z) est la paroi du dehors."""
    t = tambour(v, etage(case)) if g <= FAIBLE else None  # l'IA replie les bras avant une vraie poussée
    if t:  # la poussée, le long de l'axe, pèse alors sur une cloison
        return [round(-g, 4), 0.0, -t["g"]]
    return [round(-n * g, 4) + 0.0 for n in v.axe] if g > RIEN else None


def regime(v, case, g):
    """« poussee », « faible », « forte », « apesanteur » ou « tambour ». Les mêmes mots que objets/configurations.py."""
    b = bas(v, case, g)
    total = hypot(*b) if b else 0.0
    if total > FORTE:
        return "forte"
    if g <= FAIBLE and tambour(v, etage(case)):
        return "tambour" if total >= FAIBLE else "faible"
    return "apesanteur" if not b else "faible" if total < FAIBLE else "poussee"


def regimes(v, z, maximum):
    """Tout ce que cet étage connaîtra pendant un voyage dont voici la plus forte poussée, en g : le quai et la dérive, puis la poussée."""
    c = (0, 0, z) if z else (0, 0)
    return tuple(dict.fromkeys((regime(v, c, 0), regime(v, c, maximum))))


def prise(tuile):
    """La prise qu'offre cette tuile à des bottes magnétiques : entière sur un sol fait pour, moindre sur l'acier et les portes."""
    if tuile["materiau"] == "magnetique":
        return 1.0
    return PRISE_ORDINAIRE if tuile["materiau"] == "acier" or tuile["type"] in ("porte", "sas") else 0.0


def adherence(v):
    """La prise moyenne des ponts et des portes."""
    sols = [d["structure"] for d in v.cases.values() if d["structure"] and d["structure"]["type"] in ("pont", "porte", "sas") and d["structure"]["etat"] >= SEUIL_MARCHE]
    return sum(map(prise, sols)) / len(sols) if sols else 0.0


def bottes(c):
    """Des bottes utilisables : technique, paires possédées, et accord du bord. Le drapeau seul ne suffit pas."""
    return GR.bottes(c)


def paires(c):
    return GR.paires_bottes(c)


def surface_compatible(c, nom=None):
    """Les bottes ne tiennent que sur un sol qui les prend. Sans case, on regarde le pont moyen."""
    if nom and "quarts" in getattr(c, "vie", {}):
        g = c.vie["quarts"]["gens"].get(nom)
        if g:
            sol = c.vaisseau.cases.get(tuple(g["case"]), {}).get("structure")
            if sol:
                return prise(sol) > 0
    return adherence(c.vaisseau) > 0


def bottes_de(c, nom):
    """Une personne ne marche en bottes que si le bord les a, qu'elle les porte, et que le sol les prend."""
    if not bottes(c) or not surface_compatible(c, nom):
        return False
    portees = c.vie.get("bottes_portees") or {}
    return bool(portees.get(nom))


def porter_bottes(c, nom, oui=True):
    """Chausse ou retire les bottes d'une personne. Il faut une paire libre."""
    if not bottes(c):
        raise ValueError("Il faut la technique, des bottes à bord, et l'accord de les porter.")
    portees = c.vie.setdefault("bottes_portees", {})
    if oui:
        deja = sum(1 for v in portees.values() if v)
        if not portees.get(nom) and deja >= paires(c):
            raise ValueError("Il n'y a pas assez de paires pour tout le monde.")
        if not surface_compatible(c, nom):
            raise ValueError("Ces bottes ne tiennent pas sur ce sol.")
    portees[nom] = bool(oui)
    return bool(oui)


def fabriquer_bottes(c, n=1):
    """Fabrique des paires contre des composants. Rien n'est donné à la découverte."""
    if not c.technos["bottes_magnetiques"]:
        raise Interdit("Personne ne sait encore faire des bottes magnétiques.")
    n = max(1, int(n))
    cout = 2 * n
    if "quarts" in c.vie:
        if OB.nombre(c, "composants") < cout:
            raise Interdit("Il faut des composants pour fabriquer des bottes.")
        OB.consommer(c, "composants", cout)
    elif c.credits < 20 * n:
        raise Interdit("Il faut des crédits pour fabriquer des bottes.")
    else:
        c.credits -= 20 * n
    stock = c.vie.setdefault("bottes", {"paires": 0})
    stock["paires"] = paires(c) + n
    return stock["paires"]


def equiper(c):
    """La découverte n'accorde pas les bottes. On les retire tant qu'elles ne sont pas sues, possédées et autorisées."""
    if not GR.actif(c):
        g = c.vie.get("gravite")
        if g and set(g) <= {"bottes", "sans_bottes"}:
            del c.vie["gravite"]
        return
    g = c.vie.setdefault("gravite", {})
    if not c.technos["bottes_magnetiques"] or paires(c) <= 0:
        g.update(bottes=False, sans_bottes=True)
    else:
        g.pop("sans_bottes", None)


def couches(v):
    """Part des lits où l'on pèse quelque chose moteurs coupés."""
    lits = [(etage(c), C.TUILES[t["type"]]["couchages"]) for c, t in v.tuiles() if C.TUILES[t["type"]].get("couchages")]
    return sum(n for z, n in lits if tambour(v, z)) / max(1, sum(n for _, n in lits))


# --- La vie à bord ---------------------------------------------------------------------------
SANS_PRISE = 0.15       # travail perdu quand on flotte sans rien où tenir
PRISE_ORDINAIRE = 0.75  # l'acier et les portes tiennent moins bien qu'un sol magnétique
MAL_MONTE = 0.08        # travail perdu quand ce qui sert n'est pas monté pour flotter
ATROPHIE = 240          # jours sans peser qui coûtent un g de tolérance, malgré l'exercice
RETOUR = 3              # jours d'apesanteur effacés par jour où l'on pèse


def actif(c):
    """La Parole suit gravite.py, plus fin ; les autres vaisseaux suivent ce fichier."""
    return not GR.actif(c)


def tenir(c):
    """Part du travail gardée : quand on flotte, il faut des bottes et de l'acier, ou un tambour."""
    if not actif(c) or not c.mission or poussee(c) >= FAIBLE:
        return 1.0
    v = c.vaisseau
    ponts = Counter(etage(k) for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] == "pont")
    pese = sum(n for z, n in ponts.items() if tambour(v, z)) / max(1, sum(ponts.values()))
    poses = [(etage(k), t.get("config", "fixe")) for k, t in v.tuiles() if C.TUILES[t["type"]]["couche"] == "equipement" and C.TUILES[t["type"]]["lieu"] == "interieur"]
    libres = sum(not tambour(v, z) and not CF.fonctionne(x, "apesanteur") for z, x in poses) / max(1, len(poses))
    return 1 - SANS_PRISE * (1 - pese) * (1 - adherence(v) * bottes(c)) - MAL_MONTE * libres


def journee(c):
    """Un jour de voyage : les corps qui ne pèsent rien s'affaiblissent. Dormir dans un tambour les garde en état."""
    if not actif(c):
        return
    g = poussee(c)
    porte = max(couches(c.vaisseau) * min(1, sum(t["g"] for t in c.vaisseau.tambours) / 0.4), min(1, g / 0.4))
    for f in (c.capitaine, *c.equipage.values()):
        avant = f.get("flotte", 0.0)
        f["flotte"] = max(0.0, min(ATROPHIE, avant + 1 - (1 + RETOUR) * porte if porte > 0.25 else avant + 1 - porte))
        if avant < ATROPHIE / 2 <= f["flotte"] and f is not c.capitaine:
            c.vie["mous"] = c.vie.get("mous", 0) + 1
    if c.vie.pop("mous", 0):
        c.noter("Quatre mois sans peser. Les jambes fondent, malgré les exercices : tout le monde supportera moins bien les fortes poussées.")


def escale(c):
    """À quai, on pèse à nouveau. Peu dans la Ceinture, davantage ailleurs."""
    for f in (c.capitaine, *c.equipage.values()):
        if f.get("flotte"):
            f["flotte"] = max(0.0, f["flotte"] - RETOUR)


def fonte(fiche):
    """g de tolérance perdus par un corps qui n'a rien pesé depuis longtemps."""
    return fiche.get("flotte", 0.0) / ATROPHIE


def ecran(c):
    v, g = c.vaisseau, poussee(c)
    plein = v.bilan(c.charge())["acceleration"] / G
    lignes = [f"PESANTEUR : {REGIMES[regime(v, (0, 0), g)]}." + (f" Poussée de {g:.3f} g." if g > RIEN else " Moteurs coupés."),
              f"Moteurs à fond : {plein:.3f} g, {REGIMES[regime(v, (0, 0), plein)]}.",
              "Le bas est vers les moteurs : c'est le plancher de chaque étage." if v.axe[2] else "Coque couchée : sous poussée, le bas est la paroi de poupe, pas le plancher."]
    for t in v.tambours:
        a, b = t["etages"]
        lignes.append(f"Tambour, étage{f's {a} à {b}' if b > a else f' {a}'} : bras de {t['rayon']:.0f} m, " + (f"{t['tours_minute']:.1f} tours par minute, {t['g']:.2f} g." if t["tours_minute"] else "arrêté, bras repliés."))
        if t["tours_minute"]:
            tete = t["g"] * 1.8 / t["rayon"]
            lignes.append(f"  On y pèse {tete:.2f} g de moins à la tête qu'aux pieds. Au-delà de {TOURS_CONFORT:.0f} tours, tout le monde a la nausée.")
    lignes.append(f"Bottes magnétiques : {paires(c)} paire(s), prise sur {adherence(v):.0%} des ponts." + ("" if GR.bottes(c) else " Elles ne sont pas en service."))
    usure = max((fonte(f) for f in (c.capitaine, *c.equipage.values())), default=0)
    if usure > 0.05:
        lignes.append(f"À force de flotter, le plus atteint a perdu {usure:.1f} g de tolérance.")
    lignes.append("pesanteur TOURS règle le tambour, 0 le replie." if v.tambours else "Aucun tambour à bord.")
    return "\n".join(lignes)


def commande(c, args):
    if args:
        if not c.vaisseau.tambours:
            raise Interdit("Ce vaisseau n'a pas de tambour.")
        try:
            tours = float(args[0].replace(",", "."))
        except ValueError:
            raise Interdit("Exemple : pesanteur 3, en tours par minute.") from None
        if not 0 <= tours <= TOURS_CONFORT:
            raise Interdit(f"De 0 à {TOURS_CONFORT:.0f} tours par minute : au-delà, personne ne tient debout.")
        regler(c.vaisseau, tours)
    return ecran(c)
