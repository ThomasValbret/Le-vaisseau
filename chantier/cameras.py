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
from . import identifiants as IDS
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
def _facultes(c, nom):
    """Facultés du témoin présent et conscient, sans lui créer de corps."""
    from . import sante as SA
    if (nom not in (c.vie.get("quarts") or {}).get("gens", {})
            or nom in c.perso["absents"] or IDS.personne(c, nom) is None):
        return {}
    # Interroger les capacités d'un corps absent pourrait l'initialiser.
    corps = SA.corps(c, nom)
    if not corps or corps.get("hors_bord") or SA.signes(c, nom)["etat"] in ("deces", "inconscient"):
        return {}
    cap = SA.capacites(c, nom)
    return cap if cap["conscience"] > 0 and cap["cognition"] > 0 else {}


def peut_observer(c, nom):
    """Capacité à voir au bord, indépendante du droit de donner un ordre."""
    return _facultes(c, nom).get("vision", 0) > 0


def _derniere_image(c, nom, dernieres):
    image = dernieres.get(nom, {})
    if image.get("personne_id") is None or image["personne_id"] != IDS.personne(c, nom):
        return {"case": None, "jour": None, "minute": None}
    return {k: deepcopy(v) for k, v in image.items() if k != "personne_id"}


def _memoire(c):
    """Une ancienne image n'est pas un savoir automatiquement transmis au successeur."""
    if c.vie.get("capitaine_vues") != IDS.personne(c):
        c.vie["vues"] = {}
        c.vie["piles_vues"] = []
        c.vie["capitaine_vues"] = IDS.personne(c)
    return c.vie.setdefault("vues", {})


def retenir(c, nom):
    """Image datée, pas une référence vivante vers les ordres de la personne."""
    q = c.vie["quarts"]
    g = q["gens"][nom]
    _memoire(c)[nom] = {"personne_id": IDS.personne(c, nom), "case": list(g["case"]),
                       "jour": c.jour, "minute": q["minute"], "fait": g["fait"],
                       "ordre": deepcopy(g["ordre"]), "file": deepcopy(g["file"]),
                       "moment": Q.moment(c, nom), "taches": list(g["taches"]), "quart": g["quart"]}


def suivre(c):
    """Met à jour ce que le capitaine a vu. Renvoie {"cases", "formes", "cameras", "chaleurs", "gens", "piles", "feux", "alarmes"}."""
    if not peut_observer(c, c.capitaine["nom"]):
        # À la reprise, ne pas purger les images des disparus ni dater le flux
        # des caméras comme une observation du titulaire.
        titulaire = IDS.personne(c)
        dernieres = c.vie.get("vues", {}) if titulaire and c.vie.get("capitaine_vues") == titulaire else {}
        gens = {n: _derniere_image(c, n, dernieres) for n in (c.vie.get("quarts") or {}).get("gens", {})}
        return {"cases": [], "formes": [], "cameras": [], "chaleurs": [], "gens": gens,
                "piles": {p["id"] for p in piles_connues(c)}, "feux": [], "alarmes": []}
    vues, formes, etats = regard(c)
    gens, silhouettes = {}, []
    dernieres = _memoire(c)
    for nom, g in c.vie["quarts"]["gens"].items():
        case = tuple(g["case"])
        if case in vues or nom == c.capitaine["nom"]:
            retenir(c, nom)
            gens[nom] = None
        else:
            gens[nom] = _derniere_image(c, nom, dernieres)
            if case in formes:
                silhouettes.append(list(case))
    for nom in [n for n in dernieres if n not in gens]:
        del dernieres[nom]
    objets, connues = OB.etat(c), c.vie.setdefault("piles_vues", [])
    ids = {p["id"] for p in objets["piles"] if OB.range_(c, p) or p["id"] in connues or tuple(p["case"]) in vues}
    c.vie["piles_vues"] = sorted(p["id"] for p in objets["piles"] if p["id"] in ids and not OB.range_(c, p))
    feux = [list(f) for f in objets["feux"] if tuple(f[:-1]) in vues | formes]
    piece = Q.Plan(c).piece if objets["feux"] else {}
    # Aucun détecteur incendie universel n’est installé implicitement.
    alarmes = sorted({piece[k] for f in feux if (k := tuple(f[:-1])) in piece})
    _memoriser_piles(c, Q.Plan(c), {"cases": vues})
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


SERVICES_RAPPORTS = ("machines", "securite", "navigation", "intendance")

# --- Comptes rendus humains, non médicaux ------------------------------------------------------
def observer_bord(c, nom):
    """Ce que cette personne a effectivement traversé du regard, sans capteur inventé.
    Appelé par le temps des quarts, jamais par un panneau qui voudrait un rapport.
    """
    from . import horloge as HOR
    if not peut_observer(c, nom):
        return
    g = c.vie["quarts"]["gens"][nom]
    from . import flotte as F
    coque = F.assurer_coque(c)
    observateur = IDS.personne(c, nom)
    feux = {tuple(f[:-1]) for f in OB.etat(c)["feux"]}
    vues = champ(tuple(g["case"]), YEUX, 360, 0, _murs(c.vaisseau) | feux, _bord(c.vaisseau))
    memoire = c.vie.setdefault("observations_bord", {}).setdefault(nom, {})
    for case in sorted(vues):
        # Pas de pourcentage de fonctionnement ni de pression déduits d'une image.
        tuiles = c.vaisseau.cases[case]
        memoire[",".join(map(str, case))] = {"coque": coque, "observateur_id": observateur,
            "case": list(case), "date": HOR.instant_du_pas(c),
            "feu": case in feux, "degrade": any(t and t["etat"] < 300 for t in tuiles.values())}
    # Un instrument est lu à son poste, par la personne réelle ; un inventaire
    # suppose une activité de comptage, pas le seul accès à la simulation.
    mesures = c.vie.setdefault("mesures_bord", {}).setdefault(nom, {})
    sim = getattr(c, "bord3d", None)
    plan = Q.Plan(c)
    if sim is not None:
        for machine in sim.machines.values():
            case = getattr(c, "cases_chantier", {}).get(tuple(machine.case))
            if machine.objet.type == "pilotage" and machine.capable and machine.service > 0 and case is not None and tuple(g["case"]) in plan.pres(case):
                from .spatial3d import norme
                mesures["navigation"] = {"coque": coque, "observateur_id": observateur,
                                          "vitesse_kms": norme(sim.vol.vitesse) / 1000,
                                          "date": HOR.instant_du_pas(c), "instrument": machine.uid}
                break
    if "inventaire" in g.get("fait", "").casefold() and not g.get("fait", "").startswith("va "):
        mesures["intendance"] = {"coque": coque, "observateur_id": observateur, "date": HOR.instant_du_pas(c),
                                  "piles": deepcopy([p for p in OB.vue(c, plan)["piles"] if tuple(p["case"]) in vues])}


def demander_rapport(c, service, nom=None):
    """Une demande de compte rendu est une convocation réelle, pas une lecture."""
    if service not in SERVICES_RAPPORTS:
        raise Interdit("Ce service ne propose pas encore de compte rendu.")
    nom = nom or c.postes.get(service)
    if not nom:
        nom = next((n for n, f in c.equipage.items() if f["specialite"] == service), None)
    if not nom:
        raise Interdit("Aucun interlocuteur dans ce service : désignez une personne à interroger.")
    return Q.ordonner(c, nom, {"quoi": "parler", "cible": c.capitaine["nom"], "rapport": service})


def transmettre_rapport(c, nom, service):
    """Le témoin a rejoint le capitaine : transmet ses observations, pas tout le bord."""
    from . import horloge as HOR
    if service not in SERVICES_RAPPORTS:
        raise Interdit("Ce service ne propose pas encore de compte rendu.")
    if Q.canal(c, nom)[0] != "de vive voix":
        raise Interdit("Le témoin doit vous avoir rejoint pour rendre ce compte rendu.")
    from . import sante as SA
    cap = SA.capacites(c, nom)
    if min(cap["conscience"], cap["cognition"]) <= 0:
        raise Interdit("Cette personne n'est pas en état de rendre un compte rendu.")
    observer_bord(c, nom)
    from . import temoignages as TEM
    observateur = IDS.personne(c, nom)
    donnees = deepcopy([o for o in c.vie.get("observations_bord", {}).get(nom, {}).values()
                        if TEM.du_bord(c, o) and o.get("observateur_id") == observateur])
    rapport = {"capitaine": c.capitaine["nom"], "auteur": nom, "date": HOR.instant_du_pas(c),
               "canal": "de vive voix", "observations": donnees}
    mesure = c.vie.get("mesures_bord", {}).get(nom, {}).get(service, {})
    rapport["mesures"] = deepcopy(mesure) if TEM.du_bord(c, mesure) and mesure.get("observateur_id") == observateur else {}
    if service in ("machines", "securite"):
        inspections = TEM.inspections_du_bord(c, nom)
        if inspections:
            rapport["inspections"] = inspections
    rapport = TEM.recevoir_rapport(c, service, rapport)
    c.vie.setdefault("rapports_bord", {})[service] = rapport
    for document in rapport.get("inspections", ()):
        if observation := document["donnees"].get("observation"):
            transmission = TEM.decider_transmission(c, observation, observateur, IDS.personne(c),
                                                    source=nom, canal="de vive voix")
            TEM.emettre(c, transmission, 0)
            TEM.clore_transmission(c, transmission, recue=True)
    texte = (f"{nom} vous remet son compte rendu ({TEM.CATEGORIES[service]}) : "
             + projeter_rapport(c, service, rapport)["rapport"])
    recevoir_notice(c, texte, nom, "de vive voix")
    return texte


def rapport_bord(c, service):
    """Projection du rapport reçu : ne rafraîchit jamais les observations à la lecture."""
    r = c.vie.get("rapports_bord", {}).get(service)
    from . import temoignages as TEM
    if not r or not TEM.destine_au_capitaine(c, r):
        return {"rapport": "Aucun compte rendu reçu. Convoquez un membre du service.", "source": None, "date": None, "statut": "inconnu"}
    if not TEM.du_bord(c, r):
        return {"rapport": "Un ancien compte rendu reste aux archives, mais sa coque n'est pas attestée comme celle-ci.",
                "source": None, "date": None, "statut": "inconnu"}
    return projeter_rapport(c, service, r)


def projeter_rapport(c, service, r):
    """Résumé d'une pièce déjà reçue, jamais d'un relevé à effectuer."""
    from . import horloge as HOR
    from . import temoignages as TEM
    if not TEM.destine_au_capitaine(c, r):
        raise ValueError("Ce rapport n'est pas destiné au capitaine actuel.")
    if service in ("navigation", "intendance"):
        m = r.get("mesures") or {}
        texte = "Aucune mesure instrumentale relevée au poste." if service == "navigation" else "Aucun inventaire local effectué."
        if m and service == "navigation":
            texte = f"Vitesse relevée : {m['vitesse_kms']:.2f} km/s. Ce relevé n'est pas une télémétrie permanente."
        elif m:
            texte = f"Inventaire local : {len(m['piles'])} pile(s) comptée(s). Le reste du stock n'est pas certifié."
        return {"rapport": texte, "source": r["auteur"], "date": r["date"],
                "statut": "rapporté" if HOR.instant(c) == r["date"] else "daté", "mesures": deepcopy(m)}
    observations = r["observations"]
    feux = sum(o["feu"] for o in observations)
    abimes = sum(o["degrade"] for o in observations)
    inspections = deepcopy(r.get("inspections", ()))
    texte = (f"{len(observations)} emplacements observés : {feux} feu(x), {abimes} élément(s) visiblement dégradé(s). "
             "Le reste du bord n'est pas certifié.")
    if inspections:
        texte += f" {len(inspections)} constat(s) d'inspection daté(s) dans les archives."
    return {"rapport": texte, "source": r["auteur"], "date": r["date"],
            "statut": "rapporté" if HOR.instant(c) == r["date"] else "daté",
            "observations": deepcopy(observations),
            **({"inspections": inspections} if inspections else {})}


# --- Documents reçus et projections publiques -------------------------------------------------
def _destinataire(c):
    """Un décès laisse les notices antérieures intactes, sans nouveau reçu personnel."""
    from . import sante as SA
    corps = SA.corps(c, c.capitaine["nom"])
    return None if corps and corps.get("decede") else IDS.personne(c)


def recevoir_notice(c, texte, source, canal, type_="rapport"):
    """Écriture explicite d’une information reçue ; jamais un miroir du journal réel."""
    from . import horloge as HOR
    titulaire = _destinataire(c)
    if titulaire is None:
        return
    # Une réponse du client (dont la confirmation de sauvegarde) ne prouve
    # pas qu'un dialogue a eu lieu avec une personne inconsciente.
    if canal == "dialogue" and Q.actif(c) and not _facultes(c, c.capitaine["nom"]):
        return
    r = {"capitaine": c.capitaine["nom"], "capitaine_id": titulaire,
         "date": HOR.instant_du_pas(c), "texte": str(texte),
         "source": source, "canal": canal, "type": type_}
    c.vie.setdefault("journal_recu", []).append(r)


def journal_recu(c):
    """Fenêtre récente du journal reçu ; les archives ne sont pas effacées."""
    from . import temoignages as TEM
    return TEM.notices_recues(c, limite=400)


def evenements_connus(c, evenements):
    """Un événement local n'est pas reçu parce que le moteur l'a calculé.
    Les autres notifications doivent être explicitement destinées au capitaine.
    """
    if not evenements or _destinataire(c) is None:
        return []
    facultes = _facultes(c, c.capitaine["nom"])
    vues, formes, _ = regard(c) if facultes.get("vision", 0) > 0 else (set(), set(), [])
    publics = {"radio", "arrivee", "depart", "decision", "mission"}
    recus = []
    for ev in evenements:
        case, qui = ev.get("case"), ev.get("qui")
        source, canal = None, None
        if case is not None and tuple(case) in vues | formes:
            source, canal = "Observation du bord", "vue"
        elif qui in (c.vie.get("quarts") or {}).get("gens", {}):
            if not facultes:
                continue
            moyen, delai = Q.canal(c, qui, lecture=True)
            if delai == 0:
                source, canal = qui, moyen
        elif ev.get("type") == "postes" and facultes:
            from . import branle_bas as BR
            affectes = tuple(BR.affectations(c))
            if affectes and all(Q.canal(c, n, lecture=True)[1] == 0 for n in affectes):
                source, canal = "Accusés de réception des postes", "liaisons du bord"
        elif ev.get("type") in publics:
            source, canal = "Notification reçue", "interface"
        if source is not None:
            connus = dict(ev, source=source, canal=canal)
            recus.append(connus)
            recevoir_notice(c, ev["texte"], source, canal, ev.get("type", "rapport"))
    return recus


def _memoriser_piles(c, plan, vu):
    """Dernier état vu ou compté, jamais une référence à une pile hors de vue."""
    from . import horloge as HOR
    e = c.vie.setdefault("inventaire_vu", {})
    if e.get("capitaine_id") != IDS.personne(c) or "piles" not in e:
        e.clear()
        e.update(capitaine_id=IDS.personne(c), piles={})
    memo = e["piles"]
    vues = {tuple(x) for x in vu["cases"]}
    from . import vivres as VI
    # Voir des caisses n'est pas compter leur contenu : garder le registre
    # comptable pour les rations. Un inventaire réellement effectué peut,
    # lui, rapporter un autre décompte daté.
    piles = VI.selon_le_compte(c, OB.vue(c, plan)["piles"])
    presents = {str(p["id"]) for p in piles if tuple(p["case"]) in vues}
    for uid in list(memo):
        if tuple(memo[uid]["case"]) in vues and uid not in presents:
            del memo[uid]
    for p in piles:
        if tuple(p["case"]) in vues:
            memo[str(p["id"])] = dict(deepcopy(p), date=HOR.instant(c), source="vue")
    rapport = c.vie.get("rapports_bord", {}).get("intendance", {})
    from . import temoignages as TEM
    if (TEM.destine_au_capitaine(c, rapport) and TEM.du_bord(c, rapport)
            and rapport.get("date", -1) > e.get("rapport_integre", -1)):
        e["rapport_integre"] = rapport["date"]
        mesures = rapport.get("mesures") or {}
        for p in mesures.get("piles", ()):
            ancien = memo.get(str(p["id"]))
            if ancien is None or ancien["date"] < mesures["date"]:
                memo[str(p["id"])] = dict(deepcopy(p), date=mesures["date"], source=rapport["auteur"])
    return deepcopy(list(memo.values()))


def piles_connues(c, plan=None, vu=None):
    """Lecture pure des dernières piles observées ou comptées."""
    e = c.vie.get("inventaire_vu", {})
    titulaire = IDS.personne(c)
    return deepcopy(list(e.get("piles", {}).values())) if titulaire and e.get("capitaine_id") == titulaire else []


def plan_connu(c, plan):
    """Le plan d'installation est connu ; l'état courant non observé ne l'est pas.
    None veut dire non mesuré, jamais détruit. Les clients dessinent alors la
    silhouette nominale et indiquent explicitement l'absence de mesure.
    """
    r = deepcopy(plan)
    vues = regard(c)[0] if peut_observer(c, c.capitaine["nom"]) else set()
    for t in r.get("tuiles", ()):
        case = (t["x"], t["y"], t["z"]) if t.get("z") else (t["x"], t["y"])
        t["etat_connu"] = case in vues
        if not t["etat_connu"]:
            t["etat"] = None
            for k in ("contrainte", "temperature", "service"):
                t.pop(k, None)
    for p in r.get("compartiments", ()):
        p["etanche"] = None  # le plan de construction n'est pas un manomètre
    return r
