"""Ce que le capitaine voit de l'intérieur : les caméras, ce qu'elles couvrent, et ce qu'il a vu en dernier.

Une caméra pend au plafond d'une case de pont, sans prendre de place au sol. Les murs, les portes et la fumée arrêtent
son regard ; une caméra thermique voit à travers la fumée, mais ne reconnaît personne. Le capitaine voit aussi par ses
propres yeux. Le reste du bord garde sa dernière image. Le plan et l'état des machines restent connus : ils viennent
de l'IA de bord, pas des caméras.

Les types viennent des objets dont details["camera"] est rempli ; TYPES sert tant qu'il n'y en a aucun.
"""

from functools import lru_cache
from math import atan2, degrees

from objets.catalogue import OBJETS, sues

from . import contenu as C
from . import objets_bord as OB
from . import quarts as Q
from . import vie as V
from .vaisseau import SEUIL_MARCHE, Interdit

# portee : cases. angle : degrés, 360 pour un dôme. voit : « visible » ou « thermique ». lit : reconnaît un visage.
TYPES = {
    "camera_fixe": {"nom": "Caméra fixe", "portee": 9, "angle": 90, "voit": ["visible"], "lit": True, "support": "mur", "prix": 40},
    "camera_dome": {"nom": "Caméra dôme", "portee": 6, "angle": 360, "voit": ["visible"], "lit": True, "support": "mur", "prix": 90},
    "camera_thermique": {"nom": "Caméra thermique", "portee": 7, "angle": 90, "voit": ["thermique"], "lit": False, "support": "mur", "prix": 120},
}
POSES = ("mur", "tuile")          # les autres supports suivent quelqu'un ou une machine
YEUX = 14                         # cases que le capitaine voit lui-même
INTIME = ("couchette", "dortoir", "cabine", "alcove", "sanitaires", "medical")
GENE, SOULAGE = -40, 15           # confiance de ceux que l'on filme là où ils vivent, puis quand on arrête
DIRECTIONS = (0, 45, 90, 135, 180, 225, 270, 315)
CENTRAL = ("pilotage", "transmissions")   # sans l'un d'eux, les images n'arrivent nulle part
COURANT = ("reacteur", "centrale", "coeur_antimatiere", "condensateurs")


def types():
    """{type: fiche} des caméras qui existent dans cette partie."""
    vrais = {o.id: {"nom": o.nom, "prix": o.prix, "lit": True, "voit": ["visible"], "angle": 90, "support": "mur", **o.details["camera"]} for o in OBJETS.values() if o.details.get("camera")}
    return {**(vrais if any(x["support"] in POSES for x in vrais.values()) else TYPES), **vrais}


def connus(c):
    """Celles que le bord sait poser."""
    su = sues(c.bord)
    return {k: x for k, x in types().items() if x["support"] in POSES and (k not in OBJETS or OBJETS[k].ouvert(su))}


# --- Le champ d'une caméra ------------------------------------------------------------------------
def _murs(v):
    """Les cases qu'aucun regard ne traverse : tout ce qui n'est ni pont ni châssis."""
    return frozenset(k for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] not in ("pont", "chassis"))


def _bord(v):
    return frozenset(k for k, d in v.cases.items() if d["structure"])


def _ligne(a, b):
    """Les cases entre deux cases, sans elles."""
    (x, y), (u, w) = a, b
    n = max(abs(u - x), abs(w - y))
    return [(round(x + (u - x) * i / n), round(y + (w - y) * i / n)) for i in range(1, n)]


@lru_cache(maxsize=512)
def champ(case, portee, angle, vers, murs, bord):
    """Les cases vues depuis celle-ci. Un mur se voit, mais rien derrière."""
    r, (x, y) = {case}, case
    for u in range(x - portee, x + portee + 1):
        for w in range(y - portee, y + portee + 1):
            if (u, w) in r or (u, w) not in bord or (u - x) ** 2 + (w - y) ** 2 > portee ** 2:
                continue
            if angle < 360 and max(abs(u - x), abs(w - y)) > 1 and abs((degrees(atan2(w - y, u - x)) - vers + 180) % 360 - 180) > angle / 2:
                continue
            if not murs.intersection(_ligne(case, (u, w))):
                r.add((u, w))
    return frozenset(r)


def orienter(v, case, type_):
    """La direction qui montre le plus de pont."""
    x, murs, bord = types()[type_], _murs(v), _bord(v)
    if x["angle"] >= 360:
        return 0
    return max(DIRECTIONS, key=lambda d: (len(champ(case, x["portee"], x["angle"], d, murs, bord) - murs), -d))


# --- Celles du bord -------------------------------------------------------------------------------
def _intime(v, case):
    """Y a-t-il ici, à portée de voix, de quoi dormir, se laver ou être soigné ?"""
    vu = champ(case, 3, 360, 0, _murs(v), _bord(v))
    return any((e := v.cases[k]["equipement"]) and e["type"] in INTIME for k in vu)


def _dotation(v):
    """Ce que le constructeur a posé : une caméra par local de travail, aucune où l'on vit."""
    type_ = min((k for k, x in types().items() if x["support"] in POSES), key=lambda k: types()[k]["prix"])
    r = []
    for cases, _ in v.compartiments():
        ponts = sorted(k for k in cases if v.cases[k]["structure"]["type"] == "pont")
        if not ponts or any((e := v.cases[k]["equipement"]) and e["type"] in INTIME for k in cases):
            continue
        x, murs, bord = types()[type_], _murs(v), _bord(v)
        vues = {(k, d): len(champ(k, x["portee"], x["angle"], d, murs, bord).intersection(cases)) for k in ponts for d in DIRECTIONS}
        (k, d) = max(vues, key=lambda q: (vues[q], q))
        r.append({"case": list(k), "type": type_, "vers": d, "coupee": False})
    return r


def de(v):
    """Les caméras posées sur ce vaisseau. Un vaisseau qui n'en a jamais eu reçoit celles du constructeur."""
    if v.cameras is None:
        v.cameras = _dotation(v)
    v.cameras = [k for k in v.cameras if k["type"] in types() and (d := v.cases.get(tuple(k["case"]))) and d["structure"] and d["structure"]["type"] in ("pont", "chassis")]
    return v.cameras


def _reseau(v):
    """Pourquoi aucune image n'arrive, ou None."""
    if not any(v.nombre(k) for k in COURANT):
        return "plus de courant"
    if not any(v.nombre(k) for k in CENTRAL):
        return "ni passerelle ni transmissions pour recevoir les images"
    return None


def panne(v, camera, feux=(), reseau=None):
    """Pourquoi celle-ci ne montre rien, ou None."""
    case = tuple(camera["case"])
    if camera["coupee"]:
        return "coupée sur votre ordre"
    if case in feux:
        return "prise dans le feu"
    if v.cases[case]["structure"]["etat"] < SEUIL_MARCHE:
        return "détruite avec le pont qui la portait"
    return reseau


def _portees(c):
    """Les caméras que des gens portent sur eux : (nom, fiche, case)."""
    r, tous = [], types()
    for nom, g in c.vie["quarts"]["gens"].items():
        k = (g.get("porte") or {}).get("objet")
        if k in tous and tous[k]["support"] == "casque":
            r.append((nom, tous[k], tuple(g["case"])))
    return r


def regard(c):
    """({cases vues}, {cases où l'on ne voit que des formes chaudes}, [état de chaque caméra])."""
    v, murs, bord = c.vaisseau, _murs(c.vaisseau), _bord(c.vaisseau)
    feux = {(x, y) for x, y, _ in OB.etat(c)["feux"]}
    fumee, reseau, tous = murs | feux, _reseau(v), types()
    vues, formes, etats = set(), set(), []

    def ajouter(x, case, vers=0):
        cases = champ(case, x["portee"], x["angle"], vers, murs if "thermique" in x["voit"] else fumee, bord)
        (vues if x["lit"] else formes).update(cases)
        return len(cases - murs)

    chef = tuple(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
    vues |= champ(chef, YEUX, 360, 0, fumee, bord)
    for i, k in enumerate(de(v)):
        mal = panne(v, k, feux, reseau)
        etats.append({"n": i, "case": k["case"], "type": k["type"], "nom": tous[k["type"]]["nom"], "vers": k["vers"], "angle": tous[k["type"]]["angle"], "coupee": k["coupee"], "panne": mal,
                      "intime": _intime(v, tuple(k["case"])), "voit": 0 if mal else ajouter(tous[k["type"]], tuple(k["case"]), k["vers"])})
    if not reseau:
        for _, x, case in _portees(c):
            ajouter(x, case)
    return vues, formes - vues, etats


# --- Ce que l'on en retient -----------------------------------------------------------------------------
def retenir(c, nom):
    """On sait à l'instant où est cette personne : on l'a vue, ou elle l'a dit."""
    q = c.vie["quarts"]
    c.vie.setdefault("vues", {})[nom] = {"case": list(q["gens"][nom]["case"]), "jour": c.jour, "minute": q["minute"]}


def suivre(c):
    """Met à jour ce que le capitaine a vu. Renvoie {"cases", "formes", "cameras", "chaleurs", "gens", "piles", "feux", "alarmes"}."""
    vues, formes, etats = regard(c)
    gens, chaleurs = {}, []
    dernieres = c.vie.setdefault("vues", {})
    for nom, g in c.vie["quarts"]["gens"].items():
        case = tuple(g["case"])
        if case in vues or nom == c.capitaine["nom"] or nom not in dernieres:   # à la prise de commandement, on a fait l'appel
            retenir(c, nom)
            gens[nom] = None
        else:
            gens[nom] = dernieres[nom]
            if case in formes:
                chaleurs.append(list(case))
    for nom in [n for n in dernieres if n not in gens]:
        del dernieres[nom]
    objets, connues = OB.etat(c), c.vie.setdefault("piles_vues", [])
    ids = {p["id"] for p in objets["piles"] if OB.range_(c, p) or p["id"] in connues or tuple(p["case"]) in vues}
    c.vie["piles_vues"] = sorted(p["id"] for p in objets["piles"] if p["id"] in ids and not OB.range_(c, p))
    feux = [list(f) for f in objets["feux"] if tuple(f[:2]) in vues | formes]
    piece = Q.Plan(c).piece
    alarmes = sorted({piece[x, y] for x, y, _ in objets["feux"] if (x, y) in piece})
    return {"cases": sorted(map(list, vues)), "formes": sorted(map(list, formes)), "cameras": etats, "chaleurs": chaleurs, "gens": gens, "piles": ids, "feux": feux, "alarmes": alarmes}


# --- Les ordres du capitaine ----------------------------------------------------------------------------
def poser(c, type_, case):
    """À quai. Renvoie ce qu'il faut dire."""
    c._a_quai()
    case, x = tuple(case), connus(c).get(type_)
    if not x:
        raise Interdit("Le bord ne sait pas poser cette caméra.")
    d = c.vaisseau.cases.get(case)
    if not d or not d["structure"] or d["structure"]["type"] != "pont":
        raise Interdit("Une caméra pend au plafond d'une case de pont.")
    if any(tuple(k["case"]) == case for k in de(c.vaisseau)):
        raise Interdit("Il y a déjà une caméra ici.")
    if c.credits < x["prix"]:
        raise Interdit(f"Il faut {x['prix']} crédits.")
    c.credits -= x["prix"]
    de(c.vaisseau).append({"case": list(case), "type": type_, "vers": orienter(c.vaisseau, case, type_), "coupee": False})
    return f"{x['nom']} posée." + _gener(c, case, True)


def _gener(c, case, filme):
    if not _intime(c.vaisseau, case):
        return ""
    V._confiance(c, c.equipage, GENE if filme else SOULAGE)
    return " Elle montre un endroit où l'on vit : l'équipage le prend mal." if filme else " L'équipage respire."


def _choisie(c, n):
    l = de(c.vaisseau)
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(l):
        raise Interdit("Cette caméra n'existe pas.")
    return l[n]


def retirer(c, n):
    c._a_quai()
    k = _choisie(c, n)
    c.vaisseau.cameras.remove(k)
    c.credits += types()[k["type"]]["prix"] // 2
    return "Caméra déposée." + ("" if k["coupee"] else _gener(c, tuple(k["case"]), False))


def tourner(c, n):
    """Vers la direction suivante. Cela se fait de partout."""
    k = _choisie(c, n)
    if types()[k["type"]]["angle"] >= 360:
        raise Interdit("Un dôme voit déjà tout autour.")
    k["vers"] = (k["vers"] + 45) % 360
    return "La caméra tourne."


def couper(c, n, coupee=True):
    k = _choisie(c, n)
    if k["coupee"] == bool(coupee):
        raise Interdit("C'est déjà le cas.")
    k["coupee"] = bool(coupee)
    return ("Caméra coupée." if coupee else "La caméra filme à nouveau.") + _gener(c, tuple(k["case"]), not coupee)
