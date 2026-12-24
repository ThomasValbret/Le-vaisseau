"""Les ondes : qui remplit les réseaux, ce qui passe d'un monde à l'autre, qui écoute et qui détourne.

Chacun produit de l'information, et les machines en produisent pour chacun. Sur une planète, le réseau tient à peu près.
Entre deux planètes, la physique décide : le débit fond avec le carré de la distance, et le Soleil coupe parfois la ligne.
On n'y envoie donc que ce qui est choisi. Ce qui est choisi se pirate, se détourne, ou se perd.

Un voyageur, lui, ne passe pas par les ondes : c'est ce qui fait la valeur d'un témoin, et celle d'un garant.
Tout tient dans s["ondes"], recalculé chaque mois ; charge veut dire : volume à transmettre pour une capacité de 1.
"""

from math import cos, pi, sqrt

from chantier import histoire as H

from . import ames as A
from . import habitats as B
from .catalogue import FACTION, LIEUX, OU, au, de, distance, minutes, org
from .systeme import generer

GENS, MEDIA, MACHINES = 38, 0.12, 0.75  # volume : la population, un point d'influence d'un média, un point de travail confié aux machines
ESSAIMS = 9        # essaims d'IA politisés au plus en même temps
OPPOSITION = -0.99  # cosinus de l'angle au-delà duquel le Soleil est sur la ligne, à huit degrés près
VOLUME = 8         # ce que deux mondes moyens voudraient se dire
SOURCES = {"gens": "les gens", "medias": "les médias", "machines": "les machines de chacun", "essaims": "les essaims politisés"}


# --- Lecture -----------------------------------------------------------------------------
def lien(s, a, b):
    return s["ondes"]["liens"][H.paire(a, b)]


def nettete(s, la, lb):
    """De 0 à 1 : ce que la saturation laisse de clarté à un message bien reçu."""
    if la == lb:
        return 1 - 0.12 * min(1.5, max(0, s["ondes"]["lieux"][la]["charge"] - 0.8))
    return 0.85 + 0.15 * lien(s, la, lb)["passe"]


def passe(s, a, b):
    """De 0 à 1 : chance qu'un message de l'organisme a parvienne à b. Qui possède le relais passe devant les autres."""
    la, lb = org(s, a).lieu, org(s, b).lieu
    if la == lb:
        return 1
    l = lien(s, la, lb)
    p = sqrt(l["passe"]) if {a, b} & {s["ondes"]["relais"].get(la), s["ondes"]["relais"].get(lb)} else l["passe"]
    return p * 0.3 if l["detour"] and a == l["detour"]["contre"] else p


def liaison(s, m, a, b):
    """Pour chantier/ : l'état d'une ligne entre deux lieux. pirate et detour sont secrets ; doute dit ce que tout le monde soupçonne."""
    if a == b:
        return {"charge": s["ondes"]["lieux"][a]["charge"], "passe": 1, "minutes": 0, "attente": 0, "coupure": None, "pirate": None, "detour": None, "doute": False}
    l = lien(s, a, b)
    return {"charge": l["charge"], "passe": l["passe"], "minutes": round(minutes(distance(a, b, m["mois"])), 2), "attente": round(min(30, 0.4 * max(0, l["charge"] - 1)), 1), "coupure": l["coupure"],
            "pirate": l["pirate"] and l["pirate"]["qui"], "detour": l["detour"] and l["detour"]["qui"], "doute": any(x and x["doute"] for x in (l["pirate"], l["detour"]))}


# --- Mesurer -----------------------------------------------------------------------------
def _soleil(a, b, mois):
    """Le Soleil est-il entre les deux mondes ?"""
    if {a, b} <= {"Terre", "Lune"}:
        return False
    (_, ta, pa, _), (_, tb, pb, _) = LIEUX[a], LIEUX[b]
    return cos(2 * pi * (pa - pb + mois / 12 * (1 / ta - 1 / tb))) < OPPOSITION


def _mesurer(s, m, r):
    o, corps = s["ondes"], generer(s["graine"])
    relais = {l: {} for l in LIEUX}
    for i in s["infras"].values():
        if i["type"] == "relais":
            qui, l = B.maison(s, i["proprio"]), corps[i["corps"]].region
            relais[l][qui] = relais[l].get(qui, 0) + i["taille"]
    o["relais"] = {l: max(x, key=x.get) for l, x in relais.items() if x}  # celui qui en tient le plus tient la porte
    for l in LIEUX:
        ici = au(s, l)
        v = {"gens": GENS, "medias": MEDIA * sum(s["orgs"][x]["influence"] for x in ici if org(s, x).genre == "media"),
             "machines": MACHINES * sum(A.part_des_machines(s, m, x) for x in ici) / len(ici), "essaims": sum(e["taille"] for e in o["essaims"] if e["lieu"] == l)}
        capacite = 88 + 8 * min(4, s["effets"].get(l, {}).get("relais", 0))
        o["lieux"][l] = {k: round(x, 1) for k, x in v.items()} | {"charge": round(sum(v.values()) / capacite, 2)}
    tempete = r.random() < 0.006
    for cle, l in o["liens"].items():
        a, b = cle.split("|")
        n = min(4, s["effets"].get(a, {}).get("relais", 0), s["effets"].get(b, {}).get("relais", 0))
        l["coupure"] = "soleil" if _soleil(a, b, m["mois"]) else "tempête" if tempete else None
        voulu = VOLUME * (o["lieux"][a]["charge"] + o["lieux"][b]["charge"]) / 2
        capacite = 1.6 * (1 + 0.5 * n) / (0.5 + distance(a, b, m["mois"]) ** 2) * (0.2 if l["coupure"] else 1)  # coupée, on passe par un troisième monde
        l["charge"] = round(voulu / capacite, 2)
        l["passe"] = round(max(0.15, 1 / (1 + 0.06 * max(0, l["charge"] - 1))), 2)


# --- Agir --------------------------------------------------------------------------------
def _ennemi(s, o, parmi=None, seuil=-45):
    v = [(s["ententes"][H.paire(o, x)], x) for x in parmi or s["orgs"] if x != o]
    entente, x = min(v, default=(0, None))
    return x if entente < seuil else None


def _lancer_un_essaim(s, m, r):
    """Des milliers de voix qui n'existent pas, payées contre quelqu'un."""
    o = r.choice([x for x in s["orgs"] if s["orgs"][x]["franchise"] < 55 and s["orgs"][x]["caisse"] > 20 and not A.refuse_les_machines(s, x)] or [None])
    cible = o and _ennemi(s, o)
    if not cible or any(e["maitre"] == o for e in s["ondes"]["essaims"]):
        return
    ia = m.get("ere", {}).get("ia", 0)
    B.bourse(s, o, -6)
    s["ondes"]["essaims"].append({"maitre": o, "cible": cible, "lieu": org(s, cible).lieu, "taille": round(r.uniform(5, 16) * (1 + 0.5 * ia / (abs(ia) + 100)), 1), "fin": m["mois"] + r.randint(8, 24)})


def _voix(taille):
    return f"{round(taille * 900):,}".replace(",", " ")


def _essaims(s, m, r):
    restent = []
    for e in s["ondes"]["essaims"]:
        if e["fin"] <= m["mois"] or e["maitre"] not in s["orgs"] or e["cible"] not in s["orgs"]:
            continue
        x, y = s["orgs"][e["cible"]], s["orgs"][e["maitre"]]
        x["opinion"], x["influence"] = max(0, x["opinion"] - 0.03 * e["taille"]), max(1, x["influence"] - 0.005 * e["taille"])
        francs = [o for o in au(s, e["lieu"]) if s["orgs"][o]["franchise"] >= 65 and org(s, o).genre in ("ong", "laboratoire", "media") and o != e["maitre"]]
        if francs and r.random() < 0.006 + 0.002 * min(5, len(francs)):  # il faut des gens patients pour compter les voix
            o = r.choice(francs)
            y["franchise"], y["opinion"], s["orgs"][o]["influence"] = max(5, y["franchise"] - 6), max(0, y["opinion"] - 8), s["orgs"][o]["influence"] + 1
            B.fait(s, m, "essaim", e["lieu"], f"{org(s, o).nom} {A.verbe(s, o, 'compte', 'comptent')} {_voix(e['taille'])} voix inventées {OU[e['lieu']]}, payées par {org(s, e['maitre']).nom} contre {org(s, e['cible']).nom}", qui=e["maitre"])
            continue
        restent.append(e)
    s["ondes"]["essaims"] = restent
    if len(restent) < ESSAIMS and r.random() < 0.45:
        _lancer_un_essaim(s, m, r)


def _pirater(s, m, r):
    """Écouter une ligne entre deux mondes, ou, quand on tient le relais, trier ce qui passe."""
    pirates = [o for o, e in s["orgs"].items() if org(s, o).genre == "reseau" or e["franchise"] < 38 and e["volonte"] == "dominer"]
    for cle, l in s["ondes"]["liens"].items():
        lieux = cle.split("|")
        for quoi in ("pirate", "detour"):
            x = l[quoi]
            if not x:
                continue
            if x["fin"] <= m["mois"] or x["qui"] not in s["orgs"] or x.get("contre", x["qui"]) not in s["orgs"]:
                l[quoi] = None
                continue
            x["doute"] = x["doute"] or r.random() < 0.12
            if x["doute"] and r.random() < 0.035:
                e, o, ou = s["orgs"][x["qui"]], x["qui"], lieux[0] if lieux[0] in FACTION else lieux[1]
                e["franchise"], e["opinion"] = max(5, e["franchise"] - 5), max(0, e["opinion"] - 6)
                autre = lieux[1] if ou == lieux[0] else lieux[0]
                geste = f"{A.verbe(s, o, 'écoutait', 'écoutaient')} tout ce qui passait" if quoi == "pirate" else f"{A.verbe(s, o, 'triait', 'triaient')} les messages {de(org(s, x['contre']))}"
                B.fait(s, m, "piratage" if quoi == "pirate" else "detournement", ou, f"on découvre {que(org(s, o).nom)} {geste} entre {_nom(ou)} et {_nom(autre)}", qui=o)
                l[quoi] = None
        if not l["pirate"] and pirates and r.random() < 0.025:
            l["pirate"] = {"qui": r.choice(pirates), "fin": m["mois"] + r.randint(4, 14), "doute": False}
        if not l["detour"] and r.random() < 0.05:
            o = s["ondes"]["relais"].get(r.choice(lieux))
            contre = o in s["orgs"] and s["orgs"][o]["franchise"] < 60 and _ennemi(s, o, [x for l_ in lieux for x in au(s, l_)], -30)
            if contre:
                l["detour"] = {"qui": o, "contre": contre, "fin": m["mois"] + r.randint(4, 14), "doute": False}


def que(nom):
    return f"qu'{nom}" if H.maj(nom)[0] in "AEIOUYÉÈÊÂÎÔ" else f"que {nom}"


def _nom(lieu):
    return {"Lune": "la Lune", "Terre": "la Terre", "Ceinture": "la Ceinture", "Confins": "les Confins"}.get(lieu, lieu)


def fuiter(s, d, r):
    """Points de secret qu'une dépêche perd ce mois-ci : on en parle sur les ondes, et ceux qui écoutent la ligne comprennent."""
    l = lien(s, d["de"], d["vers"])
    return round(2 + 4 * l["passe"] + (8 if l["pirate"] else 0) + r.random())


# --- Un mois -----------------------------------------------------------------------------
def nouveau(s, m, r):
    lieux = list(LIEUX)
    s["ondes"] = {"lieux": {}, "relais": {}, "essaims": [], "liens": {H.paire(a, b): {"charge": 1, "passe": 1, "coupure": None, "pirate": None, "detour": None} for i, a in enumerate(lieux) for b in lieux[i + 1:]}}
    for _ in range(12):  # le bruit n'a pas attendu la partie
        _lancer_un_essaim(s, m, r)
    del s["ondes"]["essaims"][5:]
    _mesurer(s, m, r)


def avancer(s, m, r):
    _essaims(s, m, r)
    _mesurer(s, m, r)
    _pirater(s, m, r)
