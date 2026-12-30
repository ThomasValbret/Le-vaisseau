"""Le chantier naval : dessine en entier un vaisseau dont le monde ne gardait que l'abrégé (societe/coques.py).

On ne l'appelle que si l'on doit le voir de près. Même coque, même histoire : même vaisseau, tuile pour tuile ; rien n'est donc à garder.
La logique d'une commande : le métier dit à quoi il sert, les critères du propriétaire dosent chaque équipement, l'époque et le port de
construction disent ce que l'on savait faire, et ce que le vaisseau a vécu depuis laisse des traces.
Aucun camp n'est nommé ici. Un corsaire et un patrouilleur sortent des mêmes lignes.
"""

from math import ceil
from random import Random

from societe import coques as Q
from technologies.catalogue import TECHNOS
from technologies.monde import DIFFUSION

from . import contenu as C
from . import flotte as F

EQUIPAGE = {"cargo": 16, "passagers": 24, "patrouille": 42, "rodeur": 30, "navette": 8, "taxi": 4, "yacht": 12}   # pour une taille de 1 et une automatisation moyenne
POUSSEE = {"cargo": .004, "passagers": .0045, "patrouille": .006, "rodeur": .0066, "navette": .005, "taxi": .006, "yacht": .006}   # m/s²
# Ce que l'on monte d'abord quand la place d'armes est comptée ; la liste recommence une fois épuisée.
RATELIER = {
    "cargo": ("lance_leurres", "antimissile", "arme"),
    "passagers": ("lance_leurres", "antimissile", "antimissile"),
    "patrouille": ("antimissile", "arme", "lance_missiles", "antimissile", "hangar", "lance_leurres"),
    "rodeur": ("arme", "lance_missiles", "arme", "antimissile", "lance_leurres", "hangar"),
    "navette": ("lance_leurres", "antimissile"),
    "taxi": ("lance_leurres",),
    "yacht": ("lance_leurres", "antimissile", "arme"),
}
CHOCS = {"repousse": 1, "pille": 3, "accrochage": 2, "attaque": 1, "capture": 3, "parole": 2}   # tuiles de coque marquées par chaque combat
MEMOIRE = 24                       # vaisseaux entiers gardés sous la main
_faits = {}


# --- Ce que l'on savait faire --------------------------------------------------------------
def sues(s, monde, coque):
    """Les technologies à bord : connues là où il est entretenu, à la date de son dernier passage au chantier.

    Une invention sert d'abord où elle est née, plus tard ailleurs. Un propriétaire peu porté sur la technique attend encore, et renonce au plus savant."""
    forme = coque.get("forme_physique")
    if forme and forme["refonte"] == coque["refonte"]:
        return set(forme["savoirs"])
    t, port, quand = Q.axe(coque, "technique"), coque["chantier"], coque["refonte"] - s["debut"]
    haut, retard = 1 + t // 18, 1.6 - t / 100
    return {k for k, (mois, lieu) in monde.connues.items()
            if TECHNOS[k].palier <= haut and mois + (0 if lieu == port else DIFFUSION[TECHNOS[k].palier] * retard) <= quand}


# --- La commande -----------------------------------------------------------------------------
def cahier(coque, savoirs):
    """Les critères deviennent une fiche, écrite comme celles de modeles.py. Rien n'y entre que l'époque ne sache faire."""
    a, metier, taille = {k: x / 100 for k, x in Q.axes(coque).items()}, coque["metier"], coque["taille"]
    sait = lambda tuile: C.TUILES[tuile].get("techno") in (None, *savoirs)
    seul = Q.axe(coque, "automatisation") >= Q.SEUL
    gens = 0 if seul else max(4, round(EQUIPAGE[metier] * taille * (1.4 - .9 * a["automatisation"])))
    cabines = 0 if seul else round({"passagers": 18, "navette": 10, "yacht": 12, "taxi": 4}[metier] * taille) if metier in Q.VOYAGEURS else round(3 * a["confort"] * taille)
    bord = gens + cabines
    n = {"cabine": cabines, "capteur": Q.capteurs(coque), "automate": ceil(4 * a["automatisation"] * taille) if a["automatisation"] > .3 else 0,
         "soute": {"cargo": round(14 * taille), "rodeur": round(5 * taille)}.get(metier, 0), "atelier": round((2 * a["endurance"] + a["automatisation"]) * taille), "archive": 1,
         "baie_intrusion": (a["interdits"] > .4) + (a["discretion"] > .55) + (a["automatisation"] > .7 and a["militarisation"] > .5)}
    if bord:
        n["medical"] = max(1, round(bord * a["medicalisation"] ** 2 / 4))
        n["salle_repos"], n["alcove"] = round(bord * a["confort"] / 15), round(bord * a["confort"] / 12)
        if a["endurance"] > .5 and sait("serre"):
            n["serre"] = round(bord * a["endurance"] / 8)
    if a["endurance"] > .5 or a["medicalisation"] > .6:
        n["navette"] = 1
    places, i = round(14 * a["militarisation"] * taille), 0
    ratelier = [k for k in RATELIER[metier] if sait(k) and (k != "hangar" or a["automatisation"] > .35)]
    while ratelier and places > 0:
        k = ratelier[i % len(ratelier)]
        if k == "lance_missiles" and n.get(k) and sait("affut_missiles") and not n.get("affut_missiles"):
            k = "affut_missiles"
        n[k] = n.get(k, 0) + 1
        places, i = places - 1, i + 1
    if lanceurs := n.get("lance_missiles", 0) + n.get("affut_missiles", 0):
        n["magasin_munitions"] = 1 + lanceurs // 3
    if a["militarisation"] > .5 and a["automatisation"] > .5:
        n["armurerie"] = 1
    if a["militarisation"] * taille > .7 and sait("bouclier"):
        n["bouclier"] = 1
    couchee = metier in ("cargo", "rodeur") and taille < 1
    return {"equipage": gens, "acceleration": POUSSEE[metier] * (.9 + .25 * a["technique"]), "jours": round(110 + 130 * a["endurance"]), "parois": _parois(coque, a, savoirs), "forme": "couchee" if couchee else "tour",
            "moteur": "moteur_plasma" if a["technique"] > .6 and sait("moteur_plasma") else "moteur", "bras": 30 if bord and a["confort"] > .6 and not couchee else 0,
            "debattement": {"cargo": 0 if sait("tuyeres_liquides") else 1, "rodeur": 2}.get(metier, 1), "plus": {k: x for k, x in n.items() if x or k in ("medical", "atelier")}}


def _parois(coque, a, savoirs):
    """Léger pour se cacher, dur pour se battre, blanc pour soigner, et sinon ce que le port a sous la main."""
    sait = lambda m: C.MATERIAUX[m]["techno"] in (None, *savoirs)
    if a["discretion"] > .5 and a["technique"] > .4 and sait("composite"):
        return "composite"
    if a["militarisation"] > .55 and sait("titane"):
        return "titane"
    if a["medicalisation"] > .6:
        return "aluminium"
    return "regolithe" if coque["chantier"] == "Lune" and a["militarisation"] < .5 else "acier"


# --- Le vaisseau entier ----------------------------------------------------------------------
def _plan(s, coque, savoirs):
    """Plan nominal, jamais une observation publique ni un second état usé."""
    forme = coque.get("forme_physique")
    if forme and forme["refonte"] == coque["refonte"]:
        return forme["plan"]
    cle = repr((s["graine"], coque["id"], coque["metier"], coque["taille"], coque["chantier"], coque["axes"], sorted(savoirs)))
    if cle not in _faits:
        _faits[cle] = F.batir(cahier(coque, savoirs), coque["nom"]).exporter()
        while len(_faits) > MEMOIRE:
            del _faits[next(iter(_faits))]
    return _faits[cle]


def materialiser(s, monde, coque):
    """Fixe la géométrie de cette refonte lors d’une interaction réelle.

    Usure et dommages restent dans les champs historiques de la même coque.
    Les lectures de carte et de catalogue ne matérialisent rien.
    """
    from copy import deepcopy
    forme = coque.get("forme_physique")
    if not forme or forme["refonte"] != coque["refonte"]:
        savoirs = sues(s, monde, coque)
        coque["forme_physique"] = {"refonte": coque["refonte"], "savoirs": sorted(savoirs),
                                  "plan": deepcopy(_plan(s, coque, savoirs))}
    return dessiner(s, monde, coque)


def dessiner(s, monde, coque):
    """Reconstitue la coque usée ; une forme matérialisée ne change plus."""
    from copy import deepcopy
    v = F.Vaisseau.importer(deepcopy(_plan(s, coque, sues(s, monde, coque))))
    _vieillir(s, coque, v)
    return v


def _vieillir(s, coque, v):
    """L'usure, les coups reçus depuis la dernière refonte, puis ce que nous lui avons fait nous-mêmes, à la tuile près."""
    r, use = Random(f"usure|{s['graine']}|{coque['id']}|{coque['refonte']}"), 1000 - coque["etat"]
    tuiles = sorted(v.tuiles(), key=lambda x: (x[0], x[1]["type"]))
    for _, t in tuiles:                                  # l'étanchéité passe avant le reste : on répare d'abord les parois
        t["etat"] = Q.borner(1000 - use * r.uniform(.2, 1.4) * (.5 if C.TUILES[t["type"]]["couche"] == "structure" else 1), 1000)
    peau = [t for _, t in tuiles if t["type"] == "coque"]
    for mois, quoi, _ in coque["vecu"]:
        if mois > coque["refonte"]:
            for t in r.sample(peau, min(len(peau), CHOCS.get(quoi, 0) * 3)):
                t["etat"] = min(t["etat"], r.randint(350, 700))
    if faites := coque.get("traces"):
        for c, t in tuiles:
            t["etat"] = faites.get(_adresse(c, t), t["etat"])


def _adresse(c, t):
    return f"{','.join(map(str, c))}|{C.TUILES[t['type']]['couche']}"


def traces(avant, apres):
    """{adresse: état} des tuiles que l'on a changées sur ce vaisseau : ce que rendre() range dans la coque."""
    la = {_adresse(c, t): t["etat"] for c, t in apres.tuiles()}
    return {k: la.get(k, 0) for c, t in avant.tuiles() if la.get(k := _adresse(c, t), 0) != t["etat"]}


def rendre(s, monde, coque, mois, quoi, apres=None, etat=None, fin=None, type_="parole", *, observe=True):
    """Le vaisseau s'éloigne : on n'en garde que ce qui a changé. quoi : ce qui s'est passé avec nous, en quelques mots.

    apres : le vaisseau dessiné, tel qu'on le laisse ; ou etat, ce qu'il en reste sur 1000 à la fin d'une bataille. fin : « detruit », « perdu »."""
    if apres is not None:
        avant = dessiner(s, monde, coque)
        coque["traces"] = {**coque.get("traces", {}), **traces(avant, apres)}
        detail = bool(coque.get("forme_physique"))
        machines = [t["etat"] for _, t in apres.tuiles() if detail or C.TUILES[t["type"]]["couche"] == "equipement"]
        fut = [t["etat"] for _, t in avant.tuiles() if detail or C.TUILES[t["type"]]["couche"] == "equipement"]
        etat = coque["etat"] * sum(machines) / max(1, sum(fut))
    if etat is not None:
        coque["etat"] = Q.borner(min(coque["etat"], etat), 1000)
    Q.noter(coque, mois, type_, quoi)
    if observe:
        coque["connue"] = int(mois)
    if fin:
        Q.finir(s, coque, fin)
    return coque


# --- Ce qu'il vaut en bataille ---------------------------------------------------------------
def capacites(v):
    """Ce que les tuiles en état de marche donnent, en clair. Vaut pour tout vaisseau, le nôtre compris."""
    n = lambda *types: sum(v.nombre(k) for k in types)
    return {"masse": round(v.bilan()["masse"]), "couchages": v.somme("couchages"), "lits": n("medical"), "tourelles": n("arme"), "lanceurs": n("lance_missiles", "affut_missiles"), "antimissiles": n("antimissile"), "leurres": n("lance_leurres"),
            "drones": 2 * n("hangar"), "capteurs": n("capteur"), "soutes": n("soute"), "intrusion": n("baie_intrusion"), "automates": n("automate"), "bouclier": n("bouclier")}


def missiles(coque, v):
    """Ceux qu'il lui reste : le plein de ses râteliers, moins ce qu'il a tiré de loin depuis son dernier passage au chantier."""
    quand, partis = coque.get("tires", (None, 0))
    return max(0, v.somme("missiles") - (partis if quand == coque["refonte"] else 0))


def tirer(coque, n):
    """La clé n'existe que chez ceux qui ont tiré : il y a des centaines de coques dans chaque sauvegarde."""
    quand, partis = coque.get("tires", (None, 0))
    coque["tires"] = [coque["refonte"], n + (partis if quand == coque["refonte"] else 0)]
