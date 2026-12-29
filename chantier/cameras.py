"""Ce que le capitaine voit de l'intérieur : les caméras, ce qu'elles couvrent, et ce qu'il a vu en dernier.

Les types et leurs grandeurs viennent de objets/ (type « camera »). Une caméra pend au plafond d'une case de pont, sans
prendre de place au sol, ou se loge dans la machine qui la porte, ou suit quelqu'un : casque, robot, mouche. Les murs,
les portes et la fumée arrêtent son regard, sauf si elle est faite pour les traverser. Celle qui ne lit pas les visages
montre des formes. Le capitaine voit aussi par ses propres yeux. Le reste du bord garde sa dernière image.

Le plan connu n'est pas une mesure courante. Les comptes rendus humains ne
certifient que les observations enregistrées, pas le diagnostic du solveur.
"""

from functools import lru_cache
from copy import deepcopy
from math import atan2, degrees

from objets import cameras as F
from objets.catalogue import OBJETS, sues

from . import contenu as C
from . import histoire as H
from . import infirmerie as INF
from . import objets_bord as OB
from . import quarts as Q
from . import vie as V
from .vaisseau import Interdit, etage
from .vaisseau import case as en_case

SERIE = "cam_dome"                # celle que pose le constructeur
YEUX = 14                         # cases que le capitaine voit lui-même
INTIME = ("couchette", "dortoir", "cabine", "chambre_commandant", "alcove", "sanitaires", "medical")
COMMUN = ("carre", "cuisine", "serre")
MILITAIRES = ("onu", "service")   # sous ces pavillons, filmer un lieu collectif va de soi
MOINDRE = 0.5                     # la gêne d'un lieu collectif filmé, rapportée à celle d'un lieu privé, pour un équipage qui n'est pas militaire
GENE, SOULAGE = -20, 8            # confiance, par degré d'intimité de la caméra, de ceux que l'on filme là où ils vivent
DIRECTIONS = (0, 45, 90, 135, 180, 225, 270, 315)
CENTRAL = ("pilotage", "transmissions")   # sans l'un d'eux, les images n'arrivent nulle part
COURANT = ("reacteur", "reacteur_fission", "centrale", "coeur_antimatiere", "condensateurs")


def support(type_):
    """« mur », « tuile » (dans une machine), ou « casque », « robot », « drone » : ceux-là suivent quelqu'un."""
    return OBJETS[type_].details["camera"]["support"]


def suit(type_):
    return support(type_) not in ("mur", "tuile")


def _lit(f):
    return bool(f.get("lit"))


def connus(c):
    """[types] que le bord sait poser, les moins chers d'abord."""
    su = sues(c.bord)
    return sorted((k for k in F.CAMERAS if OBJETS[k].ouvert(su)), key=lambda k: (OBJETS[k].prix, OBJETS[k].nom))


# --- Le champ d'une caméra ------------------------------------------------------------------------
def _murs(v):
    """Les cases qu'un regard ordinaire ne traverse pas : tout ce qui n'est ni pont ni châssis."""
    return frozenset(k for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] not in ("pont", "chassis"))


def _bord(v):
    return frozenset(k for k, d in v.cases.items() if d["structure"])


def _ligne(a, b):
    """Les cases entre deux cases, sans elles."""
    (x, y), (u, w), z = a[:2], b[:2], etage(a)
    n = max(abs(u - x), abs(w - y))
    return {en_case(round(x + (u - x) * i / n), round(y + (w - y) * i / n), z) for i in range(1, n)}


@lru_cache(maxsize=512)
def champ(case, portee, angle, vers, murs, bord, traverse=0):
    """Les cases vues depuis celle-ci. Un mur se voit, mais rien derrière, sauf à travers `traverse` cases de mur."""
    r, (x, y), z = {case}, case[:2], etage(case)  # le plancher arrête le regard
    for u in range(x - portee, x + portee + 1):
        for w in range(y - portee, y + portee + 1):
            la = en_case(u, w, z)
            if la in r or la not in bord or (u - x) ** 2 + (w - y) ** 2 > portee ** 2:
                continue
            if angle < 360 and max(abs(u - x), abs(w - y)) > 1 and abs((degrees(atan2(w - y, u - x)) - vers + 180) % 360 - 180) > angle / 2:
                continue
            if len(murs & _ligne(case, la)) <= traverse:
                r.add(la)
    return frozenset(r)


def orienter(v, case, type_):
    """La direction qui montre le plus de pont."""
    f, murs, bord = F.fiche(type_), _murs(v), _bord(v)
    if f["champ"] >= 360:
        return 0
    return max(DIRECTIONS, key=lambda d: (len(champ(case, f["portee"], f["champ"], d, murs, bord) - murs), -d))


# --- Celles du bord -------------------------------------------------------------------------------
def _lieu(v, case):
    """« prive », « commun », ou None : ce que l'on fait ici, d'après la machine la plus proche, à trois cases et sans mur entre. À égalité, c'est privé."""
    r = []
    for k in champ(case, 3, 360, 0, _murs(v), _bord(v)):
        e = v.cases[k]["equipement"]
        if e and e["type"] in INTIME + COMMUN:
            r.append(((k[0] - case[0]) ** 2 + (k[1] - case[1]) ** 2, e["type"] in COMMUN))
    return None if not r else "commun" if min(r)[1] else "prive"


def _intime(v, case):
    """Est-ce ici que l'on dort, se lave ou se soigne ?"""
    return _lieu(v, case) == "prive"


def _malvenue(c, k, militaire=None):
    """À quel point l'équipage prend mal cette caméra : 1 dans un lieu privé, moins dans un lieu collectif si l'on n'est pas militaire, 0 ailleurs."""
    if k.get("porteur"):          # elle suit quelqu'un jusque chez lui
        return 1 if k["porteur"] in c.equipage else 0
    case = tuple(k["case"])
    if _intime(c.vaisseau, case):
        return 1
    if c.allegeance["statut"] in MILITAIRES if militaire is None else militaire:
        return 0
    return MOINDRE if _lieu(c.vaisseau, case) == "commun" else 0


def _dotation(v):
    """Ce que le constructeur a posé : une caméra par local de travail, aucune où l'on vit."""
    f, r, murs, bord = F.fiche(SERIE), [], _murs(v), _bord(v)
    for cases, _ in v.compartiments():
        ponts = sorted(k for k in cases if v.cases[k]["structure"]["type"] == "pont")
        if not ponts or any((e := v.cases[k]["equipement"]) and e["type"] in INTIME for k in cases):
            continue
        vues = {(k, d): len(champ(k, f["portee"], f["champ"], d, murs, bord) & cases) for k in ponts for d in DIRECTIONS}
        k, d = max(vues, key=lambda q: (vues[q], q))
        r.append({"type": SERIE, "case": list(k), "vers": d, "coupee": False})
    return r


def _tient(v, k):
    """La case ou la machine qui la porte est-elle toujours là ?"""
    if k["type"] not in OBJETS:
        return False
    if k.get("porteur"):
        return True
    d = v.cases.get(tuple(k["case"]))
    dans = OBJETS[k["type"]].details.get("dans")
    return bool(d and d["structure"]) and (any(t and t["type"] == dans for t in d.values()) if dans else d["structure"]["type"] in ("pont", "chassis"))


def de(v):
    """Les caméras de ce vaisseau. Un vaisseau dont personne n'a encore regardé les images reçoit celles du constructeur."""
    if v.cameras is None:
        v.cameras = _dotation(v)
    if not all(_tient(v, k) for k in v.cameras):
        v.cameras = [k for k in v.cameras if _tient(v, k)]
    return v.cameras


def _coupure(c):
    """Heures depuis que le courant manque, 0 s'il est là."""
    if any(c.vaisseau.nombre(k) for k in COURANT):
        c.vie.pop("sans_courant", None)
        return 0
    minute = c.jour * Q.JOUR + c.vie["quarts"]["minute"]
    return max(1, minute - c.vie.setdefault("sans_courant", minute)) / 60


def _panne(c, k, f, case, feux, coupure, central):
    """Pourquoi celle-ci ne montre rien, ou None."""
    if k["coupee"]:
        return "coupée sur votre ordre"
    if case is None:
        return "son porteur n'est plus à bord"
    if case in feux and f["robustesse"] < 8:
        return "prise dans le feu"
    if not k.get("porteur"):
        dans, d = OBJETS[k["type"]].details.get("dans"), c.vaisseau.cases[case]
        etat = min(t["etat"] for t in d.values() if t and (not dans or t["type"] == dans))
        if etat < F.SEUIL_MARCHE - 25 * (f["robustesse"] - 2):   # une blindée survit à ce qui la porte
            return "détruite avec ce qui la portait"
    if coupure > f["reserve"]:
        return "plus de courant"
    if coupure and not f["nuit"]:
        return "le noir est complet"
    return None if central else "ni passerelle ni transmissions pour recevoir les images"


def regard(c):
    """({cases vues}, {cases où l'on ne voit que des formes}, [état de chaque caméra])."""
    v, murs, bord, su = c.vaisseau, _murs(c.vaisseau), _bord(c.vaisseau), sues(c.bord)
    gens = c.vie["quarts"]["gens"]
    feux = {tuple(f[:-1]) for f in OB.etat(c)["feux"]}
    fumee, coupure = murs | feux, _coupure(c)
    central = any(v.nombre(k) for k in CENTRAL)
    # Quand tout le bord est mort, plus personne ne regarde ; les caméras, elles, tournent encore.
    moi = gens.get(c.capitaine["nom"])
    vues = set(champ(tuple(moi["case"]), YEUX, 360, 0, fumee, bord)) if moi else set()
    formes, etats = set(), []
    for i, k in enumerate(de(v)):
        f, qui = F.fiche(k["type"], su), k.get("porteur")
        case = tuple(k["case"]) if not qui else tuple(gens[qui]["case"]) if qui in gens else None
        mal, cases = _panne(c, k, f, case, feux, coupure, central), frozenset()
        if not mal:
            cases = champ(case, f["portee"], 360 if qui else f["champ"], k["vers"], murs if f["fumee"] else fumee, bord, f["mur"])
            if f["suppose"]:   # ce qu'elle déduit peut manquer : on n'en garde que ce qu'elle a vraiment vu cette heure-ci
                cases = {x for x in cases if H.tirage(c.graine, "suppose", *x, c.jour, c.vie["quarts"]["minute"] // 60) % 100 >= f["suppose"]}
            (vues if _lit(f) else formes).update(cases)
        etats.append({"n": i, "case": list(case) if case else None, "porteur": qui, "type": k["type"], "nom": f["nom"], "vers": k["vers"], "angle": 360 if qui else f["champ"], "coupee": k["coupee"], "panne": mal,
                      "intime": bool(case) and not qui and f["intime"] > 0 and _intime(v, case), "malvenue": bool(case) and not qui and f["intime"] > 0 and _malvenue(c, k) > 0, "voit": len(set(cases) - murs)})
    return vues, formes - vues, etats


# --- Ce que l'on en retient -----------------------------------------------------------------------------
def _memoire(c):
    """Une ancienne image n'est pas un savoir automatiquement transmis au successeur."""
    if c.vie.get("capitaine_vues") != c.capitaine["nom"]:
        c.vie["vues"] = {}
        c.vie["piles_vues"] = []
        c.vie["capitaine_vues"] = c.capitaine["nom"]
    return c.vie.setdefault("vues", {})


def retenir(c, nom):
    """Image datée, pas une référence vivante vers les ordres de la personne."""
    q = c.vie["quarts"]
    g = q["gens"][nom]
    _memoire(c)[nom] = {"case": list(g["case"]), "jour": c.jour, "minute": q["minute"],
                       "repos": INF.jours(c, nom), "fait": g["fait"],
                       "ordre": deepcopy(g["ordre"]), "file": deepcopy(g["file"]),
                       "moment": Q.moment(c, nom)}


def suivre(c):
    """Met à jour ce que le capitaine a vu. Renvoie {"cases", "formes", "cameras", "chaleurs", "gens", "piles", "feux", "alarmes"}."""
    vues, formes, etats = regard(c)
    gens, silhouettes = {}, []
    dernieres = _memoire(c)
    for nom, g in c.vie["quarts"]["gens"].items():
        case = tuple(g["case"])
        if case in vues or nom == c.capitaine["nom"]:
            retenir(c, nom)
            gens[nom] = None
        else:
            gens[nom] = deepcopy(dernieres.get(nom, {"case": None, "jour": None, "minute": None}))
            if case in formes:
                silhouettes.append(list(case))
    for nom in [n for n in dernieres if n not in gens]:
        del dernieres[nom]
    objets, connues = OB.etat(c), c.vie.setdefault("piles_vues", [])
    ids = {p["id"] for p in objets["piles"] if OB.range_(c, p) or p["id"] in connues or tuple(p["case"]) in vues}
    c.vie["piles_vues"] = sorted(p["id"] for p in objets["piles"] if p["id"] in ids and not OB.range_(c, p))
    feux = [list(f) for f in objets["feux"] if tuple(f[:-1]) in vues | formes]
    piece = Q.Plan(c).piece if objets["feux"] else {}
    alarmes = sorted({piece[k] for f in objets["feux"] if (k := tuple(f[:-1])) in piece})
    return {"cases": sorted(map(list, vues)), "formes": sorted(map(list, formes)), "cameras": etats, "chaleurs": silhouettes, "gens": gens, "piles": ids, "feux": feux, "alarmes": alarmes}


# --- Les ordres du capitaine ----------------------------------------------------------------------------
def poser(c, type_, case=None, porteur=None):
    """À quai. Sur une case, ou confiée à quelqu'un. Renvoie ce qu'il faut dire."""
    c._a_quai()
    if type_ not in connus(c):
        raise Interdit("Le bord ne sait pas poser cette caméra.")
    v, f, dans, prix = c.vaisseau, F.fiche(type_), OBJETS[type_].details.get("dans"), OBJETS[type_].prix
    if suit(type_):
        porteur = Q._personne(c, porteur or "")
        if any(k.get("porteur") == porteur for k in de(v)):
            raise Interdit(f"{porteur} porte déjà une caméra.")
        k = {"type": type_, "porteur": porteur, "vers": 0, "coupee": False}
    else:
        case = tuple(case)
        d = v.cases.get(case)
        if dans and not (d and any(t and t["type"] == dans for t in d.values())):
            raise Interdit(f"Celle-ci se loge ici : {C.TUILES[dans]['nom'].lower()}.")
        if not dans and not (d and d["structure"] and d["structure"]["type"] == "pont"):
            raise Interdit("Une caméra pend au plafond d'une case de pont.")
        if any(tuple(k.get("case", ())) == case for k in de(v)):
            raise Interdit("Il y a déjà une caméra ici.")
        k = {"type": type_, "case": list(case), "vers": orienter(v, case, type_), "coupee": False}
    if c.credits < prix:
        raise Interdit(f"Il faut {prix} crédits.")
    c.credits -= prix
    v.cameras.append(k)
    return (f"{porteur} : {f['nom'].lower()}." if porteur else f"{f['nom']} : posée.") + _gener(c, k, True)


def _gener(c, k, filme):
    """L'équipage sait où sont les caméras. Celle qui suit quelqu'un ne gêne que lui."""
    gene, qui = F.fiche(k["type"])["intime"] * _malvenue(c, k), k.get("porteur")
    if not gene:
        return ""
    V._confiance(c, [qui] if qui else c.equipage, round(gene * (GENE if filme else SOULAGE)))
    if qui:
        return f" {qui} se sent surveillé de près." if filme else f" {qui} respire."
    if not filme:
        return " L'équipage respire."
    return " Elle montre un lieu privé : l'équipage le prend mal." if _intime(c.vaisseau, tuple(k["case"])) else " Elle montre un lieu collectif. Cet équipage n'est pas militaire, et le prend mal."


def changer_d_equipage(c, avant):
    """Le vaisseau change de pavillon. Ce que des militaires trouvaient normal ne l'est plus pour d'autres, et l'inverse."""
    avant, apres = avant in MILITAIRES, c.allegeance["statut"] in MILITAIRES
    if avant == apres or c.vaisseau.cameras is None:
        return
    ecart = sum(F.fiche(k["type"])["intime"] * (_malvenue(c, k, apres) - _malvenue(c, k, avant)) for k in de(c.vaisseau) if not k["coupee"])
    if ecart:
        V._confiance(c, c.equipage, round(max(-60, ecart * GENE) if ecart > 0 else min(24, -ecart * SOULAGE)))
        c.noter("On n'est plus sur un vaisseau militaire, et les caméras des lieux collectifs passent mal." if ecart > 0 else "Le vaisseau est de nouveau militaire. Plus personne ne regarde les caméras des lieux collectifs.")


def _choisie(c, n):
    l = de(c.vaisseau)
    if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(l):
        raise Interdit("Cette caméra n'existe pas.")
    return l[n]


def retirer(c, n):
    c._a_quai()
    k = _choisie(c, n)
    c.vaisseau.cameras.remove(k)
    c.credits += OBJETS[k["type"]].prix // 2
    return "Caméra déposée." + ("" if k["coupee"] else _gener(c, k, False))


def tourner(c, n):
    """Vers la direction suivante. Cela se fait de partout."""
    k = _choisie(c, n)
    if k.get("porteur") or F.fiche(k["type"])["champ"] >= 360:
        raise Interdit("Celle-ci voit déjà tout autour.")
    k["vers"] = (k["vers"] + 45) % 360
    return "La caméra tourne."


def couper(c, n, coupee=True):
    k = _choisie(c, n)
    if k["coupee"] == bool(coupee):
        raise Interdit("C'est déjà le cas.")
    k["coupee"] = bool(coupee)
    return ("Caméra coupée." if coupee else "La caméra filme à nouveau.") + _gener(c, k, not coupee)


def vitrine(c):
    """Ce que l'on peut poser à quai, pour l'écran."""
    r = []
    for k in connus(c):
        f, o = F.fiche(k, sues(c.bord)), OBJETS[k]
        dans = o.details.get("dans")
        r.append({"cle": k, "nom": o.nom, "usage": o.usage, "prix": o.prix, "portee": f["portee"], "angle": f["champ"], "lit": _lit(f), "nuit": bool(f["nuit"]), "fumee": bool(f["fumee"]), "mur": bool(f["mur"]),
                  "reserve": f["reserve"], "suppose": f["suppose"], "intime": f["intime"], "dans": dans and C.TUILES[dans]["nom"].lower(), "suit": suit(k)})
    return r


# --- Comptes rendus humains, non médicaux ------------------------------------------------------
def observer_bord(c, nom):
    """Ce que cette personne a effectivement traversé du regard, sans capteur inventé.
    Appelé par le temps des quarts, jamais par un panneau qui voudrait un rapport.
    """
    from . import horloge as HOR
    q = c.vie.get("quarts") or {}
    g = q.get("gens", {}).get(nom)
    if not g:
        return
    feux = {tuple(f[:-1]) for f in OB.etat(c)["feux"]}
    vues = champ(tuple(g["case"]), YEUX, 360, 0, _murs(c.vaisseau) | feux, _bord(c.vaisseau))
    memoire = c.vie.setdefault("observations_bord", {}).setdefault(nom, {})
    for case in sorted(vues):
        # Pas de pourcentage de fonctionnement ni de pression déduits d'une image.
        tuiles = c.vaisseau.cases[case]
        memoire[",".join(map(str, case))] = {"case": list(case), "date": HOR.instant(c),
            "feu": case in feux, "degrade": any(t and t["etat"] < 300 for t in tuiles.values())}


def demander_rapport(c, service, nom=None):
    """Une demande de compte rendu est une convocation réelle, pas une lecture."""
    if service not in ("machines", "securite"):
        raise Interdit("Ce compte rendu concerne les avaries ou la sécurité.")
    nom = nom or c.postes.get(service)
    if not nom:
        nom = next((n for n, f in c.equipage.items() if f["specialite"] == service), None)
    if not nom:
        raise Interdit("Aucun interlocuteur dans ce service : désignez une personne à interroger.")
    return Q.ordonner(c, nom, {"quoi": "parler", "cible": c.capitaine["nom"], "rapport": service})


def transmettre_rapport(c, nom, service):
    """Le témoin a rejoint le capitaine : transmet ses observations, pas tout le bord."""
    from . import horloge as HOR
    if service not in ("machines", "securite"):
        raise Interdit("Ce compte rendu concerne les avaries ou la sécurité.")
    if Q.canal(c, nom)[0] != "de vive voix":
        raise Interdit("Le témoin doit vous avoir rejoint pour rendre ce compte rendu.")
    observer_bord(c, nom)
    donnees = deepcopy(list(c.vie.get("observations_bord", {}).get(nom, {}).values()))
    rapport = {"capitaine": c.capitaine["nom"], "auteur": nom, "date": HOR.instant(c),
               "canal": "de vive voix", "observations": donnees}
    c.vie.setdefault("rapports_bord", {})[service] = rapport
    return f"{nom} vous remet son compte rendu : {len(donnees)} emplacements observés, pas une inspection exhaustive du bord."


def rapport_bord(c, service):
    """Projection du rapport reçu : ne rafraîchit jamais les observations à la lecture."""
    from . import horloge as HOR
    r = c.vie.get("rapports_bord", {}).get(service)
    if not r or r.get("capitaine") != c.capitaine["nom"]:
        return {"rapport": "Aucun compte rendu reçu. Convoquez un membre du service.", "source": None, "date": None, "statut": "inconnu"}
    observations = r["observations"]
    feux = sum(o["feu"] for o in observations)
    abimes = sum(o["degrade"] for o in observations)
    return {"rapport": f"{len(observations)} emplacements observés : {feux} feu(x), {abimes} élément(s) visiblement dégradé(s). "
                       "Le reste du bord n'est pas certifié.", "source": r["auteur"], "date": r["date"],
            "statut": "rapporté" if HOR.instant(c) == r["date"] else "daté",
            "observations": deepcopy(observations)}
