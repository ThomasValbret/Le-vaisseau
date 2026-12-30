"""Les coques : ce qui dure d'un navire quand personne ne le regarde.

navires.py met des voyages sur les routes ; ici, chaque voyage est fait par un vaisseau qui a un nom, un propriétaire, un âge, des critères de
construction et une histoire. Il n'a ni tuiles ni équipage : quelques nombres suffisent, et cent vaisseaux avancent d'un mois en un clin d'œil.
Le vaisseau entier se dessine quand on en a besoin, voir chantier/chantier_naval.py, et ce qu'il y subit revient ici (chantier_naval.rendre).

Tous les camps suivent les mêmes règles. Ce qui distingue deux vaisseaux : le métier, les lignes de leur propriétaire, l'époque, et ce qu'ils ont vécu.
"""

from random import Random

from chantier import histoire as H

from . import arsenal as W
from . import doctrines as DO
from .catalogue import FACTION, au, de, org

# De 0 à 100. C'est tout ce que le chantier naval sait d'une commande, avec le métier et l'année.
AXES = {"technique": "technique", "militarisation": "armement", "interdits": "goût des interdits", "automatisation": "automatisation", "medicalisation": "soins",
        "confort": "confort", "endurance": "endurance", "discretion": "discrétion"}
_RANG = {k: i for i, k in enumerate(AXES)}
# Une machine suffit à la plupart des cargos ; on met des gens à bord pour l'autorité, ou par méfiance envers les machines.
METIERS = {  # le point de départ de chaque axe, dans l'ordre d'AXES
    "cargo": (40, 8, 5, 80, 15, 30, 50, 5),
    "passagers": (50, 5, 2, 25, 50, 75, 40, 0),
    "patrouille": (60, 65, 8, 74, 35, 35, 50, 30),
    "rodeur": (45, 55, 45, 45, 15, 20, 60, 60),
    "navette": (45, 3, 2, 45, 25, 45, 8, 0),
    "taxi": (45, 2, 12, 40, 8, 50, 5, 5),
    "yacht": (68, 12, 14, 50, 45, 95, 30, 35),
}
NOM_METIER = {"cargo": "cargo", "passagers": "paquebot", "patrouille": "patrouilleur", "rodeur": "vaisseau de course", "navette": "navette", "taxi": "taxi", "yacht": "yacht"}
TAILLE = {"navette": .8, "taxi": .5, "yacht": .8}   # ce que ces métiers retirent à la taille ordinaire
VOYAGEURS = ("passagers", "navette", "taxi", "yacht")
ARMES = ("patrouille", "rodeur")        # ceux qui sont faits pour se battre
METIER = {"exil": "passagers"}   # un convoi de réfugiés, ce sont des paquebots que l'on remplit
AGE_MAX = 30 * 12                # mois : le plus vieux que l'on trouve encore en service au départ
OUBLI, MEMOIRE = 2, 8           # mois à quai avant de sortir du registre ; faits que garde un vaisseau
RADOUB, MORT = 700, 120          # état sous lequel le port le répare ; sous lequel il ne rentre plus
AFFRETER = .85                   # chance qu'un voyage prenne un vaisseau déjà au port plutôt qu'un inconnu
AVEC_NOUS = "nous"               # champ « avec » d'un voyage : il accompagne le vaisseau du joueur, voir chantier/escortes.py
SEUL = 85                        # automatisation à partir de laquelle plus personne n'est à bord

# Ce qui peut arriver. Leçon : l'axe que la refonte suivante renforce, et de combien. Gênant : le propriétaire préfère le taire.
FAITS = {
    "repousse": ("a repoussé {qui}", "militarisation", 8, False),
    "pille": ("a été pillé par {qui}", "militarisation", 18, False),
    "attaque": ("a attaqué {qui}", None, 0, True),
    "accrochage": ("s'est battu contre {qui}", "militarisation", 8, False),
    "capture": ("a été pris par {qui}", None, 0, True),
    "saisi": ("a été fouillé, et sa cargaison saisie, par {qui}", "discretion", 20, True),
    "avarie": ("est tombé en panne en route", "technique", 8, False),
    "epidemie": ("a connu une épidémie à bord", "medicalisation", 25, True),
    "mutinerie": ("a connu une mutinerie", "confort", 20, True),
    "secours": ("a recueilli les naufragés de {qui}", "medicalisation", 8, False),
    "exil": ("a transporté des réfugiés", "medicalisation", 6, False),
    "vendu": ("a changé de propriétaire", None, 0, False),
    "refonte": ("est passé au chantier : {qui}", None, 0, False),
    "frappe": ("a reçu {qui}", "discretion", 15, False),
    "parole": ("a croisé la Parole : {qui}", "militarisation", 10, False),
}
PASSE = {"cargo": ("avarie", "pille", "repousse", "mutinerie", "saisi"), "passagers": ("avarie", "epidemie", "exil", "repousse", "mutinerie"),
         "patrouille": ("accrochage", "avarie", "secours", "accrochage"), "rodeur": ("attaque", "attaque", "accrochage", "avarie", "mutinerie"),
         "navette": ("avarie", "avarie", "epidemie", "secours"), "taxi": ("avarie", "saisi", "avarie"), "yacht": ("avarie", "pille", "secours")}


def borner(x, haut=100):
    return int(max(0, min(haut, round(x))))


# --- Naître ------------------------------------------------------------------------------
def criteres(s, m, proprio, metier, r, trajet=None):
    """Ce que ce propriétaire commande, d'après ses lignes, ses valeurs et ses peurs. trajet : jours de la route à laquelle il le destine.

    Nourrir des gens pendant des mois coûte cher : plus la route est longue, plus on s'en passe, surtout pour le fret et pour la guerre."""
    a, e, g = dict(zip(AXES, METIERS[metier])), s["orgs"][proprio], org(s, proprio).genre
    valeur = lambda v: e["culture"][v] / 100

    def ligne(axe):
        n = DO.niveau(s, proprio, axe)
        return 0 if n is None else (n - 1.5) / 1.5
    f = FACTION.get(org(s, proprio).lieu)
    peur = max((n for k, n in m["hostilite"].items() if f in k.split("|")), default=30)
    a["technique"] += 14 * ligne("recherche") + (e["influence"] - 40) / 4 + 12 * (g == "laboratoire") - 12 * (g in ("reseau", "syndicat"))
    a["militarisation"] += 8 * ligne("armee") + 8 * ligne("flotte") + max(0, peur - 40) / 4 - 10 * valeur("vie")
    a["interdits"] += 25 * (g == "reseau") - 15 * valeur("vie") - 12 * ligne("technoethique") - 8 * ligne("bioethique")
    a["automatisation"] -= 22 * ligne("ia") - 6 * ligne("autonomes") + 10 * ligne("travail")
    if trajet is not None and metier in ("cargo", "patrouille"):
        a["automatisation"] += max(-40, min(12, (trajet - 12) * (4 if trajet < 12 else .8)))
    a["medicalisation"] += 16 * ligne("soins") + 12 * valeur("vie")
    a["confort"] += 12 * ligne("travail") + 12 * valeur("partage")
    a["endurance"] += 10 * valeur("essor") + 8 * ligne("expansion")
    a["discretion"] += 15 * (g == "reseau") - 12 * valeur("verite")
    axes = {k: borner(x + r.gauss(0, 8)) for k, x in a.items()}
    if metier == "rodeur" and r.random() < .2:
        axes["automatisation"] = max(SEUL, axes["automatisation"])       # à la marge : une coque volée ou bricolée, que l'on guide d'ailleurs
    if metier in VOYAGEURS:
        axes["automatisation"] = min(axes["automatisation"], SEUL - 1)   # personne ne confie des passagers à une machine
    return axes


def _armes_interdites(s, proprio, axes, r):
    """Les armes hors la loi qu'il embarque. Son propriétaire en détient, le plus souvent ; à la marge, quelqu'un s'en est procuré sans lui."""
    if axes["militarisation"] < 25:
        return []
    pris = [g for g in W.titres(s, proprio) if r.random() * 100 < axes["interdits"] * (1 if W.titre(s, proprio, g)["secret"] else 1.5)]
    if not pris and r.random() * 1000 < axes["interdits"]:
        pris = [r.choice(W.REPANDUS)]
    return sorted(pris)


def axes(coque):
    """{axe: 0 à 100}. La coque les garde en liste, dans l'ordre d'AXES : il y en a des centaines dans chaque sauvegarde."""
    return dict(zip(AXES, coque["axes"]))


def axe(coque, nom):
    return coque["axes"][_RANG[nom]]


def capteurs(coque):
    """Combien il en porte : sa commande le dit, sans qu'on le dessine. Voir guet.py et chantier_naval.cahier."""
    return 1 + round(2 * axe(coque, "technique") / 100 + 2 * axe(coque, "discretion") / 100 * coque["taille"] + 2 * (coque["metier"] == "patrouille"))


def renforcer(coque, nom, n):
    coque["axes"][_RANG[nom]] = borner(axe(coque, nom) + n)


def _apprendre(coque, depuis):
    """La refonte tire les leçons de ce qui est arrivé depuis la précédente. Rend les axes renforcés."""
    gagnes = {}
    for mois, quoi, _ in coque["vecu"]:
        nom, n = FAITS[quoi][1:3]
        if nom and mois > depuis:
            gagnes[nom] = min(30, gagnes.get(nom, 0) + n)
    for nom, n in gagnes.items():
        renforcer(coque, nom, n)
    return sorted(gagnes, key=lambda k: (-gagnes[k], k))


def _refondre(coque, mois):
    quoi = _apprendre(coque, coque["refonte"])
    coque.update(refonte=mois, etat=1000)
    coque.pop("traces", None)
    coque.pop("forme_physique", None)
    coque.pop("echeances_tourelles", None)
    coque.pop("echeances_defense", None)
    coque.pop("ecran_leurres", None)
    noter(coque, mois, "refonte", ", ".join("plus de " + {"technique": "technique", "militarisation": "défenses", "medicalisation": "lits", "confort": "place pour l'équipage", "discretion": "discrétion"}[k] for k in quoi) or "la même chose, en neuf")


def noter(coque, mois, quoi, qui=None):
    coque["vecu"] = [*coque["vecu"], [int(mois), quoi, qui]][-MEMOIRE:]


def nouvelle(s, m, nom, proprio, metier, lieu, mois, neuve=False, trajet=None):
    """Un vaisseau entre au registre. S'il a de l'âge, il a déjà vécu."""
    s["numero_coque"] = s.get("numero_coque", 0) + 1
    c = faconner(s, m, f"v{s['numero_coque']}", nom, proprio, metier, lieu, mois, neuve, trajet)
    s.setdefault("coques", {})[c["id"]] = c
    return c


def faconner(s, m, id_, nom, proprio, metier, lieu, mois, neuve=False, trajet=None):
    """Une coque et son passé, sans l'inscrire. Même identifiant, même vaisseau."""
    r = Random(f"coque|{s['graine']}|{id_}")
    ne = int(mois) - (0 if neuve else int(AGE_MAX * r.random() ** 1.5))
    veut = criteres(s, m, proprio, metier, r, trajet)
    c = {"id": id_, "nom": nom, "metier": metier, "proprio": proprio, "chantier": org(s, proprio).lieu if org(s, proprio).lieu in H.LIEU.values() else lieu, "ne": ne, "refonte": ne,
         "lieu": lieu, "depuis": int(mois), "taille": round(min(1.8, max(.6, r.lognormvariate(0, .3))) * TAILLE.get(metier, 1), 2), "etat": 1000, "axes": list(veut.values()), "vecu": []}
    if armes := _armes_interdites(s, proprio, veut, r):
        c["interdits"] = armes
    for quand in range(ne + r.randint(12, 60), int(mois), 60):   # un fait tous les cinq ans, un passage au chantier tous les dix
        if r.random() < .6 and quand + 30 < mois:
            quoi = r.choice(PASSE[metier])
            noter(c, quand + r.randint(0, 30), quoi)                 # sans « qui » : on a perdu le nom de l'autre
        if quand - c["refonte"] >= 100 and quand + 35 < mois:
            _refondre(c, quand + 35)
    c["vecu"].sort(key=lambda f: f[0])
    c["etat"] = borner(1000 - (mois - c["refonte"]) * r.uniform(.5, 3), 1000)
    return c


# --- Prendre la route --------------------------------------------------------------------
def coque(s, navire):
    """La coque qui fait ce voyage, ou None pour un voyage d'une vieille sauvegarde."""
    return s.get("coques", {}).get(navire.get("coque"))


def voyage(s, id_):
    """Le voyage en cours de cette coque, ou None."""
    return next((n for n in s.get("navires", ()) if n.get("coque") == id_), None)


def affecter(s, m, partants, mois):
    """Donne un vaisseau à chaque voyage : l'un de ceux qui attendent au port s'il convient, sinon un que l'on ne connaissait pas encore."""
    prises = {n["coque"] for n in s.get("navires", ()) if n.get("coque")}
    libres = [c for c in s.setdefault("coques", {}).values() if c["id"] not in prises and not c.get("fin") and c["etat"] >= RADOUB // 2]
    for n in partants:
        metier, r = METIER.get(n["genre"], n["genre"]), Random(f"equiper|{s['graine']}|{n['id']}")
        ici = [c for c in libres if c["metier"] == metier and c["lieu"] == n["de"]]
        c = next((c for c in ici if c["proprio"] == n["proprio"]), None)
        if not c:                                                  # on affrète celui d'un autre, s'il n'est pas un ennemi
            amis = [c for c in ici if metier in ("cargo", "passagers") and c["proprio"] in s["orgs"] and s["ententes"].get(H.paire(c["proprio"], n["proprio"]), 0) > -20]
            c = r.choice(amis) if amis and r.random() < AFFRETER else None
            if c and r.random() < .04:
                c["proprio"] = n["proprio"]
                noter(c, mois, "vendu")
        if c:
            libres.remove(c)
        else:
            c = nouvelle(s, m, n["nom"], n["proprio"], metier, n["de"], mois, r.random() < .1, (n["arrivee"] - n["depart"]) * H.MOIS)
        c["lieu"], c["depuis"] = None, int(mois)
        n["nom"], n["coque"], n["proprio"] = c["nom"], c["id"], c["proprio"]
        if n["genre"] == "exil":
            noter(c, mois, "exil")


def accoster(s, arrives):
    for n in arrives:
        if c := coque(s, n):
            c["lieu"], c["depuis"] = n["vers"], int(n["arrivee"])


# --- Un mois -----------------------------------------------------------------------------
def force(c):
    """Ce qu'il vaut au combat, de loin : pour comparer deux coques sans les dessiner."""
    return (axe(c, "militarisation") + axe(c, "technique") / 3) * c["taille"] ** .5 * (.4 + .6 * c["etat"] / 1000)


def _nom(c):
    return f"{NOM_METIER[c['metier']]} {c['nom']}"


def _user(c, n):
    c["etat"] = max(0, c["etat"] - n)


def finir(s, c, quoi):
    """Il ne rentrera pas. quoi : « detruit » ou « perdu »."""
    c["fin"] = quoi
    _priver(s, c)
    _trafic().remplacer(s, c["id"])
    s["navires"] = [n for n in s["navires"] if n.get("coque") != c["id"]]


def _trafic():
    from . import trafic                                           # il lit ce module
    return trafic


def _priver(s, c, part=1.0):
    """Ce qu'il portait à un lieu habité n'arrivera pas."""
    _trafic().priver(s, voyage(s, c["id"]), part)


def _perdre(s, c, quoi, perdus):
    finir(s, c, quoi)
    perdus.append(c)


def _forcer(mois, r, raider, garde):
    """L'escorte s'interpose d'abord. Vrai si le vaisseau de course passe."""
    passe = r.gauss(force(raider) - force(garde), 20) > 0
    for un, autre, coups in ((raider, garde, 120 if passe else 320), (garde, raider, 320 if passe else 120)):
        noter(un, mois, "accrochage", _nom(autre))
        _user(un, r.randint(coups // 3, coups))
    return passe


def _attaquer(s, mois, r, raider, proie, perdus):
    """Un vaisseau de course contre un autre. Chacun en garde la trace, vainqueur ou non."""
    gardes = _trafic().gardes(s, voyage(s, proie["id"]) or {"genre": "rodeur"})
    if gardes and not _forcer(mois, r, raider, max(gardes, key=lambda c: (force(c), c["id"]))):
        return
    x = r.gauss(force(proie) - force(raider), 20)
    noter(raider, mois, "attaque", _nom(proie))
    if x > 0:
        noter(proie, mois, "repousse", _nom(raider))
        _user(raider, r.randint(100, 450))
        _user(proie, r.randint(30, 200))
    elif x > -55 or r.random() < .7:
        noter(proie, mois, "pille", _nom(raider))
        _priver(s, proie, .6)
        _user(proie, r.randint(150, 400))
    elif r.random() < .5:
        noter(proie, mois, "capture", _nom(raider))
        _priver(s, proie)
        proie.update(metier="rodeur", proprio=raider["proprio"], lieu=proie["chantier"], depuis=int(mois))
        s["navires"] = [n for n in s["navires"] if n.get("coque") != proie["id"]]
        _user(proie, 200)
    else:
        _perdre(s, proie, "detruit", perdus)


def _en_route(s, m, mois, r, c, n, courses, patrouilles, perdus):
    a, recent = axes(c), {quoi for quand, quoi, _ in c["vecu"] if mois - quand <= 12}
    habite, f, g = a["automatisation"] < SEUL, FACTION.get(n["de"]), FACTION.get(n["vers"])
    _user(c, r.randint(2, 10))
    if c["metier"] in ("cargo", "passagers"):
        haine = m["hostilite"].get(H.paire(f, g), 30) if f and g and f != g else 30
        chasseurs = [x for x in courses if not x.get("fin") and x["proprio"] != c["proprio"] and s["ententes"].get(H.paire(x["proprio"], c["proprio"]), 0) < 30]
        if chasseurs and r.random() < .006 * len(chasseurs) * (.5 + haine / 60) * (.5 if _trafic().gardes(s, n) else 1):
            _attaquer(s, mois, r, r.choice(chasseurs), c, perdus)
        elif n["clandestin"] and patrouilles and r.random() < .15 * (1 - a["discretion"] / 130):
            noter(c, mois, "saisi", _nom(r.choice(patrouilles)))
    elif c["metier"] == "patrouille" and courses and r.random() < .06:
        x = r.choice(courses)
        if not x.get("fin"):
            for un, autre in ((c, x), (x, c)):
                noter(un, mois, "accrochage", _nom(autre))
                _user(un, borner(250 + 4 * (force(autre) - force(un)) + r.gauss(0, 80), 900))
    if c.get("fin") or c["lieu"]:
        return
    age = (mois - c["refonte"]) / 12
    if r.random() < .004 + .0006 * age + .03 * (1 - c["etat"] / 1000):
        noter(c, mois, "avarie")
        _user(c, r.randint(80, 300))
    if habite and r.random() < .003 * (1.6 - a["medicalisation"] / 100) * (4 if n["genre"] == "exil" else 1):
        noter(c, mois, "epidemie")
    if habite and r.random() < .002 * (1.5 - a["confort"] / 100) * (4 if recent & {"epidemie", "pille", "avarie"} else 1):
        noter(c, mois, "mutinerie")
    if c["etat"] < MORT:
        _perdre(s, c, "perdu", perdus)


def _au_port(s, mois, r, c):
    vieux = mois - c["refonte"] >= 120
    marque = any(quand > c["refonte"] and FAITS[quoi][1] and FAITS[quoi][2] >= 18 for quand, quoi, _ in c["vecu"])
    if vieux and r.random() < .15 or marque and r.random() < .3:
        _refondre(c, mois)
    elif c["etat"] < RADOUB and r.random() < .5:
        c["etat"] = 950
        c.pop("traces", None)


def avancer(s, m):
    """Le mois passe pour tous. Ce qui arrive à l'un dépend de sa route, de son état, de son passé et de ce que font les autres."""
    mois, r, coques = m["mois"], Random(f"coques|{s['graine']}|{m['mois']}"), s.setdefault("coques", {})
    routes = {n["coque"]: n for n in s["navires"] if n.get("coque") in coques and n.get("avec") != AVEC_NOUS}      # ce qui arrive à nos compagnons, nous le vivons avec eux
    dehors = [coques[k] for k in routes]
    courses, patrouilles, perdus = [c for c in dehors if c["metier"] == "rodeur"], [c for c in dehors if c["metier"] == "patrouille"], []
    for c in list(coques.values()):
        if c["proprio"] not in s["orgs"]:                          # le propriétaire a disparu : quelqu'un rachète
            c["proprio"] = r.choice(au(s, c["lieu"] or c["chantier"]) or sorted(s["orgs"]))
            noter(c, mois, "vendu")
        if c.get("fin"):
            continue
        if c["id"] in routes and not c["lieu"]:
            _en_route(s, m, mois, r, c, routes[c["id"]], courses, patrouilles, perdus)
        elif c["lieu"]:
            _au_port(s, mois, r, c)
    for x in perdus:                                               # un autre, sur la route, recueille les survivants
        temoins = [c for c in dehors if not c.get("fin") and not c["lieu"] and axe(c, "automatisation") < SEUL and c["metier"] != "rodeur"]
        if temoins and axe(x, "automatisation") < SEUL and r.random() < .5:
            noter(r.choice(temoins), mois, "secours", _nom(x))
    for k in [k for k, c in coques.items() if not c.get("connue") and (c.get("fin") or c["lieu"] and mois - c["depuis"] > OUBLI)]:
        del coques[k]


# --- Dire --------------------------------------------------------------------------------
def raconter(s, coque, tout=False):
    """[(mois, phrase)] du plus récent au plus ancien. Sans « tout », un propriétaire peu franc tait ce qui le gêne."""
    franc = coque["proprio"] in s["orgs"] and s["orgs"][coque["proprio"]]["franchise"] >= 60
    metiers = tuple(NOM_METIER.values())
    return [(mois, FAITS[quoi][0].format(qui="un vaisseau dont on a perdu le nom" if not qui else f"le {qui}" if qui.startswith(metiers) else qui)) for mois, quoi, qui in reversed(coque["vecu"]) if tout or franc or not FAITS[quoi][3]]


def proprietaire(s, coque):
    return de(org(s, coque["proprio"])) if coque["proprio"] in s["orgs"] else "d'on ne sait qui"
