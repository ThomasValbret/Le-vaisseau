"""Les missiles que le bord dessine lui-même : un corps, un moteur, une charge, un nez, et ce qui tient encore.

Les technologies disent quelles pièces existent et ce qu'elles valent ; le dessin dit ce que l'on en fait. Un dessin gardé
se charge dans la soute comme un missile de série, contre un supplément, et s'accroche aussi à un drone.
Tout tient dans la carrière : c.vie["quarts"]["armement"]["modeles"] = {nom: [pièces]}.
"""

from chantier.munitions import PRIX
from chantier.vaisseau import Interdit
from objets.catalogue import OBJETS
from objets.drones import Refus
from objets.munitions import MODELES, Munition, assemblables

from .arsenal import PROPRE, _missile, inscrire

PIECES_MAX = 20
MODELES_MAX = 12
RAYONS = {"places": "Corps", "etage": "Étages", "poussee": "Moteurs", "degats": "Charges", "canal": "Nez", "ergols": "Réservoirs"}     # le premier qui convient ; sinon, équipement


def cle(pieces):
    return PROPRE + "+".join(pieces)


def permise(id_, sues, titres=()):
    o = OBJETS.get(id_)
    return bool(o) and o.type == "munition" and o.ouvert(sues) and o.details.get("politique") in (None, *titres)


def dessins(d):
    """{nom: [pièces]} gardés dans cette carrière exportée."""
    a = ((d.get("vie") or {}).get("quarts") or {}).get("armement") or {}
    return a.get("modeles") or {}


def propres(d, sues, titres=()):
    """{clé: munition} de ces dessins, tels que le bord sait les bâtir aujourd'hui. Les inscrit dans l'arsenal."""
    r = {}
    for nom, pieces in dessins(d).items():
        try:
            if all(permise(x, sues, titres) for x in pieces):
                r[cle(pieces)] = Munition(pieces, sues, nom)
        except Refus:
            continue            # une pièce a changé : le dessin reste, mais on ne le charge plus
    for k, m in r.items():
        inscrire(k, m)
    return r


def supplement(m, moitie=False):
    """Ce qu'il coûte de plus que le missile de série qu'il remplace en soute."""
    n = max(0, m.prix - PRIX["missiles"])
    return n // 2 if moitie else n


def facture(avant, apres, siens, moitie=False):
    """Crédits à payer pour passer d'une soute à l'autre. Ce que l'on débarque est repris à moitié prix."""
    total = 0
    for k, m in siens.items():
        n = apres.get(k, 0) - avant.get(k, 0)
        total += n * supplement(m, moitie) if n > 0 else -(-n * supplement(m, moitie) // 2)
    return total


def apres_combat(armement, soute):
    """Les missiles dessinés qui sont partis ne reviennent pas : la demande du capitaine suit ce qui reste."""
    if armement.get("soute"):
        armement["soute"] = {k: n for k, v in armement["soute"].items() if (n := min(v, soute.get(k, 0)) if k.startswith(PROPRE) else v)}


def _unique(id_):
    """Un seul corps, un seul moteur, une seule charge : le nouveau remplace l'ancien. Les étages, eux, s'ajoutent."""
    v = OBJETS[id_].valeurs
    return None if "etage" in v else next((k for k in ("places", "poussee", "degats") if k in v), None)


# --- La table à dessin ----------------------------------------------------------------
def dessiner(plan, faire, d, sues, titres=()):
    """Une action de la table ; rend le nouveau dessin {nom, pieces}. Lève Interdit, avec une phrase à montrer."""
    if faire == "nouveau":
        return {"nom": "Missile", "pieces": []}
    if faire == "modele":
        if d["id"] not in assemblables(sues, titres):
            raise Interdit("Nous ne savons pas assembler ce modèle.")
        nom, pieces = MODELES[d["id"]]
        return {"nom": nom, "pieces": list(pieces)}
    if not plan:
        raise Interdit("Il n'y a pas de missile sur la table.")
    if faire == "nommer":
        nom = str(d["nom"]).strip()[:24]
        if not nom:
            raise Interdit("Il faut un nom.")
        return {**plan, "nom": nom}
    if faire == "poser":
        if not permise(d["id"], sues, titres):
            raise Interdit("Cette pièce nous est inconnue.")
        if len(plan["pieces"]) >= PIECES_MAX:
            raise Interdit("Ce missile a déjà trop de pièces.")
        unique = _unique(d["id"])
        return {**plan, "pieces": [x for x in plan["pieces"] if not unique or _unique(x) != unique] + [d["id"]]}
    if faire == "retirer":
        if d["id"] not in plan["pieces"]:
            raise Interdit("Cette pièce n'est pas dans le missile.")
        r = list(plan["pieces"])
        r.remove(d["id"])
        return {**plan, "pieces": r}
    raise Interdit("Demande inconnue.")


def _libre(modeles, nom, soute):
    """Lève Interdit tant que des missiles de ce dessin sont en soute."""
    if nom in modeles and soute.get(cle(modeles[nom])):
        raise Interdit(f"Il y a des missiles « {nom} » en soute : débarquez-les d'abord, ou changez le nom.")


def garder(plan, modeles, soute, sues, titres=()):
    """{nom: pièces} avec ce dessin en plus."""
    if not plan:
        raise Interdit("Il n'y a pas de missile sur la table.")
    if not all(permise(x, sues, titres) for x in plan["pieces"]):
        raise Interdit("Une de ces pièces nous est inconnue.")
    try:
        Munition(plan["pieces"], sues, plan["nom"])
    except Refus as e:
        raise Interdit(str(e)) from e
    pieces = sorted(plan["pieces"], key=lambda x: list(OBJETS).index(x))       # mêmes pièces, même missile
    autre = next((n for n, p in modeles.items() if p == pieces and n != plan["nom"]), None)
    if autre:
        raise Interdit(f"« {autre} » a exactement les mêmes pièces.")
    if modeles.get(plan["nom"]) != pieces:
        _libre(modeles, plan["nom"], soute)
    if plan["nom"] not in modeles and len(modeles) >= MODELES_MAX:
        raise Interdit(f"On garde {MODELES_MAX} dessins au plus : effacez-en un.")
    return {**modeles, plan["nom"]: pieces}


def effacer(nom, modeles, soute):
    if nom not in modeles:
        raise Interdit("Ce dessin n'existe pas.")
    _libre(modeles, nom, soute)
    return {k: v for k, v in modeles.items() if k != nom}


def _utile(o, sues):
    v = o.ameliorees(sues)
    noms = {"places": "{} places", "etages": "pousse {} étages au plus", "poussee": "poussée {} N", "ergols": "{} kg d'ergols", "degats": "dégâts {}", "vue": "voit à {} km", "tri": "trie les leurres", "pointage": "vise mieux", "passes": "revient une fois",
            "leurres": "{} échos", "tetes": "{} têtes de plus", "furtif": "échappe au radar", "gaz": "{} m/s à froid", "masse": "{} kg", "prises": "{} places prises"}
    return ", ".join(t.format(f"{v[k]:,}".replace(",", "\u202f")) for k, t in noms.items() if v.get(k))


def table(plan, d, sues, titres=(), moitie=False):
    """Tout ce que l'écran montre."""
    rayons = {}
    for k, o in OBJETS.items():
        if permise(k, sues, titres):
            rayon = next((n for c, n in RAYONS.items() if c in o.valeurs or c in o.details), "Équipement")
            rayons.setdefault(rayon, []).append({"id": k, "nom": o.nom, "prix": o.prix, "utile": _utile(o, sues), "usage": o.usage})
    r = {"rayons": {n: rayons[n] for n in (*RAYONS.values(), "Équipement") if n in rayons}, "modeles": [{"id": k, "nom": MODELES[k][0]} for k in assemblables(sues, titres)], "dessins": sorted(dessins(d)), "plan": None}
    if plan:
        r["plan"] = {"nom": plan["nom"], "pieces": [{"id": x, "nom": OBJETS[x].nom, "utile": _utile(OBJETS[x], sues)} for x in plan["pieces"]], "probleme": None, "bilan": None}
        try:
            m = Munition(plan["pieces"], sues, plan["nom"])
            f = _missile(m.objet.id, m.objet, m)
            r["plan"]["bilan"] = {"places": m.corps["places"], "prises": m.prises, "masse": m.masse, "acceleration": m.acceleration, "reserve": f["dv"], "etages": [{"reserve": round(dv, 2), "acceleration": round(a / 9.81, 1)} for dv, a, _ in m.vol], "degats": f["degats"], "tetes": f["tetes"], "cherche": f["chercheur"],
                                  "furtif": f["furtif"], "gaz": round(1000 * f["gaz"]), "tourner": f["tourner"], "supplement": supplement(m, moitie)}
        except Refus as e:
            r["plan"]["probleme"] = str(e)
    return r
