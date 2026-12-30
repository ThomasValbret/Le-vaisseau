"""Les munitions du bord : ce qu'il peut porter, ce qui reste, et ce que coûte un plein.

Les tubes, les lance-leurres et la soute à munitions disent combien le bord en porte. Un tir vide la réserve pour de bon :
elle ne se refait qu'à quai, à prix d'argent. Un vaisseau bâti sans soute à munitions garde les quelques caisses de BASE.
À la première lecture, les lanceurs sont pleins, mais les râteliers de missiles et de leurres de la soute sont vides : à vous de les remplir.
"""

from . import contenu as C
from .vaisseau import SEUIL_MARCHE, Interdit

GENRES = {"missiles": "missile", "antimissiles": "antimissile", "leurres": "leurre"}
BASE = {"missiles": 12, "antimissiles": 12, "leurres": 4}
PRIX = {"missiles": 60, "antimissiles": 15, "leurres": 10}      # crédits pièce
PASSERELLE = 650         # ce que vaut un tir, ou un drone, mené depuis la passerelle, sur 1000


def places(tuiles, bonus=0, soute=True):
    """{genre: nombre} que ces tuiles portent. bonus : % des technologies, pour les missiles. soute=False : sans les râteliers vides au départ."""
    tuiles = list(tuiles)
    r = {k: 0 if any(t["type"] == "magasin_munitions" for t in tuiles) else n for k, n in BASE.items()}
    for t in tuiles:
        if t["etat"] >= SEUIL_MARCHE:
            for k in GENRES:
                if soute or t["type"] != "magasin_munitions" or k == "antimissiles":
                    r[k] += C.TUILES.get(t["type"], {}).get(k, 0)
    r["missiles"] = round(r["missiles"] * (1 + max(-60, bonus) / 100))
    return r


def reserve(tuiles, vie, bonus=0):
    """{genre: nombre} à bord. Ce que portait un lanceur détruit est perdu."""
    tuiles = list(tuiles)
    total, note = places(tuiles, bonus), (vie or {}).get("munitions")
    if note is None:
        return places(tuiles, bonus, False)
    return {k: min(n, int(note.get(k, 0))) for k, n in total.items()}


def charge(vie, total):
    """Composition connue, réduite par les pertes de capacité ; {} si non typée."""
    note = (vie or {}).get("munitions") or {}
    r = dict(note.get("soute") or {})
    if sum(r.values()) != note.get("missiles", total) or any(type(n) is not int or n < 0 for n in r.values()):
        return {}  # ancien stock non typé
    manque = max(0, sum(r.values()) - total)
    for k in sorted(r):  # perte faute de place : même convention que l'ancien calcul détaillé
        n = min(manque, r[k]); r[k] -= n; manque -= n
    return {k: n for k, n in r.items() if n}


def etat(c):
    """Lecture matérielle commune, sans mutation ni réapprovisionnement."""
    r = reserve(_tuiles(c), c.vie, _bonus(c))
    return {**r, "soute": charge(c.vie, r["missiles"])}


def constater(c, composition=None):
    """Consigne les pertes de capacité ; matérialise une ancienne réserve non typée une fois.

    Une composition existante ne se remplace pas par les choix d'un calculateur.
    Les données non typées historiques restent telles quelles en l'absence de composition.
    """
    r = etat(c)
    if composition is not None and not r["soute"] and r["missiles"]:
        if sum(composition.values()) != r["missiles"] or any(type(n) is not int or n < 0 for n in composition.values()):
            raise ValueError("La composition doit correspondre à la réserve réelle.")
        r["soute"] = {k: n for k, n in composition.items() if n}
    c.vie["munitions"] = r
    return r


def debiter(c, genre, nombre, lots=None):
    """Dépense une seule fois dans la carrière, avant la création du tir.

    Les stocks typés imposent la disponibilité de chaque modèle ; les anciennes
    réserves non typées sont utilisables par les lecteurs historiques qui ont
    déjà vérifié leur modèle. Aucun changement sur un refus.
    """
    r = etat(c)
    if genre not in GENRES or type(nombre) is not int or nombre < 1 or nombre > r[genre]:
        raise Interdit("Réserve de munitions insuffisante ou débit invalide.")
    if lots is not None:
        if genre != "missiles" or not isinstance(lots, dict) or any(type(n) is not int or n < 1 for n in lots.values()) or sum(lots.values()) != nombre:
            raise Interdit("Charge de missiles invalide.")
    if genre == "missiles" and r["soute"]:
        if not lots or any(n > r["soute"].get(k, 0) for k, n in lots.items()):
            raise Interdit("Ce modèle n'est plus disponible en soute.")
        for k, n in lots.items():
            r["soute"][k] -= n
        r["soute"] = {k: n for k, n in r["soute"].items() if n}
    r[genre] -= nombre
    c.vie["munitions"] = r
    voulu = ((c.vie.get("quarts") or {}).get("armement") or {}).get("soute")
    if voulu and lots:
        for k, n in lots.items():
            if k.startswith("bord:") and k in voulu:
                reste = max(0, voulu[k] - n)
                if reste: voulu[k] = reste
                else: del voulu[k]
    return r


def _commande(tuiles, poste):
    """Ce que valent les ordres donnés à ces armes, sur 1000 : tout depuis leur poste, moins depuis la passerelle, rien sans personne aux commandes."""
    marche = {t["type"] for t in tuiles if t["etat"] >= SEUIL_MARCHE}
    return valeur(marche, poste)


def valeur(marche, poste):
    """marche : les types de postes qui fonctionnent."""
    return 1000 if poste in marche else PASSERELLE if marche & {"pilotage", "commandement"} else 0


def pointage(tuiles):
    return _commande(tuiles, "poste_tir")


def guidage(tuiles):
    return _commande(tuiles, "poste_drones")


# --- À quai ---------------------------------------------------------------------------
def _tuiles(c):
    return [t for _, t in c.vaisseau.tuiles()]


def _bonus(c):
    return c.vaisseau.effets.get("missiles", 0)


def prix(c, quoi):
    """Un vaisseau que son camp ravitaille ne paie que la moitié."""
    return PRIX[quoi] // 2 if c.statut()["ravitaille"] else PRIX[quoi]


def vue(c):
    reste, total = reserve(_tuiles(c), c.vie, _bonus(c)), places(_tuiles(c), _bonus(c))
    genres = [{"cle": k, "nom": nom, "reste": reste[k], "places": total[k], "prix": prix(c, k)} for k, nom in GENRES.items()]
    return {"genres": genres, "plein": sum((g["places"] - g["reste"]) * g["prix"] for g in genres)}


def acheter(c, quoi=None, nombre=None):
    """Embarque des munitions. quoi : un genre, ou None pour faire le plein de tout. nombre : None pour remplir."""
    if c.mission:
        raise Interdit("On ne charge de munitions qu'à quai.")
    if quoi is not None and quoi not in GENRES:
        raise Interdit("Munitions possibles : " + ", ".join(GENRES) + ".")
    if nombre is not None and nombre < 1:
        raise Interdit("Il en faut au moins une.")
    v = {g["cle"]: g for g in vue(c)["genres"]}
    lot = {k: g["places"] - g["reste"] if nombre is None else nombre for k, g in v.items() if quoi in (None, k)}
    lot = {k: n for k, n in lot.items() if n}
    if not lot:
        raise Interdit("Les râteliers sont pleins.")
    for k, n in lot.items():
        if v[k]["reste"] + n > v[k]["places"]:
            raise Interdit(f"Il reste {v[k]['places'] - v[k]['reste']} places pour les {k}.")
    cout = sum(n * v[k]["prix"] for k, n in lot.items())
    if cout > c.credits:
        raise Interdit(f"Il faut {cout} crédits, il y en a {c.credits}.")
    c.credits -= cout
    c.vie["munitions"] = {**{k: g["reste"] + lot.get(k, 0) for k, g in v.items()}, "soute": {}}
    texte = "Embarqué : " + ", ".join(f"{n} {GENRES[k]}{'s' if n > 1 else ''}" for k, n in lot.items()) + f", pour {cout} crédits."
    c.noter(texte)
    return texte


def commande(c, args):
    """munitions ; munitions plein ; munitions missiles 6."""
    if not args:
        v = vue(c)
        return "\n".join([*(f"{g['nom'].capitalize()}s : {g['reste']} sur {g['places']}, {g['prix']} crédits pièce." for g in v["genres"]),
                          f"Le plein coûte {v['plein']} crédits. Tapez : munitions plein, ou munitions missiles 6." if v["plein"] else "Les râteliers sont pleins."])
    if args[0] == "plein":
        return acheter(c)
    if len(args) > 1 and not args[1].isdigit():
        raise Interdit("Tapez : munitions missiles 6.")
    return acheter(c, args[0], int(args[1]) if len(args) > 1 else None)
