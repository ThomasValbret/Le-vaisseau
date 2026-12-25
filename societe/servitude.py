"""Ceux qui appartiennent à quelqu'un.

Personne ne dit « esclavage ». On dit contrat, dette, peine. Des États et des entreprises en font une politique
(voir politiques.py) ; leurs stations vivent alors de gens qui ne peuvent pas partir. On les recrute là où l'on
manque de tout, ils s'enfuient, ils se soulèvent, et il arrive que l'on abolisse.

Les autres lisent ici : qui pratique, où, et combien de gens cela concerne. Le capitaine s'en sert dans chantier/occasions.py.
"""

from random import Random

from . import ames as A
from . import habitats as B
from . import politiques as P
from .catalogue import FACTION, LIEUX, OU, a_ville, org

# Politique : (de 1 à 3, ce qu'elle a de pire ; part des habitants qui ne peuvent pas partir)
PRATIQUES = {"travail_force": (1, 0.02), "servitude": (2, 0.09), "dette_vendue": (2, 0.12), "marche_humain": (3, 0.18)}
ACHETE = 2          # à partir de ce degré, on y vend et l'on y achète des gens
GAIN = 0.2          # caisse gagnée par mois et par degré : c'est pour cela que cela dure
PUBLIC = 0.05       # milliers d'habitants au-dessous desquels personne n'en parle


def degre(s, o):
    """De 0 à 3 : ce que cet organisme fait des gens qui dépendent de lui."""
    return max((PRATIQUES[p][0] for p in s["orgs"].get(o, {}).get("politiques", ()) if p in PRATIQUES), default=0)


def d_un_habitat(s, h):
    """Même mesure, pour une station : elle suit son propriétaire, sauf si elle lui a échappé."""
    y = s["habitats"][h]
    return 0 if y["origine"].get("statut") == "rebelle" else degre(s, B.maison(s, y["proprio"]))


def lies(s, h):
    """Le nombre de personnes qui ne peuvent pas quitter cette station."""
    y = s["habitats"][h]
    parts = [PRATIQUES[p][1] for p in s["orgs"].get(B.maison(s, y["proprio"]), {}).get("politiques", ()) if p in PRATIQUES]
    return round(1000 * y["population"] * max(parts, default=0)) if d_un_habitat(s, h) else 0


def comptoirs(s, seuil=ACHETE, region=None):
    """Les stations connues où des gens se vendent, de la pire à la moins grande : [identifiant]."""
    r = [h for h, y in s["habitats"].items() if not y.get("secret") and y["population"] > 0 and region in (None, y["region"]) and d_un_habitat(s, h) >= seuil]
    return sorted(r, key=lambda h: (-d_un_habitat(s, h), -lies(s, h), h))


def acheteurs(s, seuil=ACHETE):
    """Les organismes qui achètent des gens, du plus riche au plus pauvre."""
    return sorted((o for o in s["orgs"] if degre(s, o) >= seuil), key=lambda o: (-s["orgs"][o]["caisse"], o))


def refuges(s):
    """Ceux dont la loi libère quiconque arrive."""
    return [o for o in s["orgs"] if "affranchis" in s["orgs"][o].get("politiques", ())]


def abolir(s, m, o, pourquoi, lieu=None):
    """Tout s'arrête chez lui. Rend le fait, ou None s'il n'y avait rien à abolir."""
    e = s["orgs"][o]
    siennes = [p for p in e.get("politiques", ()) if p in PRATIQUES]
    if not siennes:
        return None
    e["politiques"] = [p for p in e["politiques"] if p not in PRATIQUES]
    e["caisse"], e["opinion"] = max(0, e["caisse"] - 10), min(100, e["opinion"] + 8)
    for y in s["habitats"].values():
        if B.maison(s, y["proprio"]) == o and "peuple" in y:
            y["peuple"]["espoir"] = min(100, y["peuple"]["espoir"] + 12)
    l = lieu or org(s, o).lieu
    return B.fait(s, m, "affranchissement", l, f"{org(s, o).nom} {A.verbe(s, o, 'rend', 'rendent')} leurs papiers à ceux qui ne pouvaient pas partir, {pourquoi}", qui=o)


def _recruter(s, m, r, h):
    """On promet un salaire et une fenêtre, là où l'on n'a ni l'un ni l'autre."""
    y = s["habitats"][h]
    pauvre = min((l for l in LIEUX if l != "Confins"), key=lambda l: (s["peuples"][l]["aisance"] + r.uniform(0, 12), l))
    n, o = r.randint(30, 400), B.maison(s, y["proprio"])
    y["population"] = round(y["population"] + n / 1000, 3)
    B.bourse(s, o, 1)
    s["peuples"][pauvre]["espoir"] = max(0, s["peuples"][pauvre]["espoir"] - 1)
    B.fait(s, m, "traite_humaine", pauvre, f"{n} personnes recrutées {OU[pauvre]} pour {y['nom']} n'écrivent plus à leur famille", qui=o, chez=h)


def _soulever(s, m, r, h):
    y, o = s["habitats"][h], B.maison(s, s["habitats"][h]["proprio"])
    n, reussi = lies(s, h), r.random() < 0.25 + y["autonomie"] / 200
    y["etat"], y["autonomie"] = max(0, y["etat"] - 10), min(100, y["autonomie"] + (25 if reussi else 10))
    morts = r.randint(5, 40) if reussi else r.randint(20, 160)
    y["population"] = round(max(0.02, y["population"] - morts / 1000), 3)
    s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - 6)
    suite = "les registres brûlent, et l'on ne sait plus qui devait quoi" if reussi else "le travail reprend le lendemain, avec des chaînes"
    B.fait(s, m, "revolte_serfs", y["region"], f"{a_ville(y['nom'])}, ceux qui ne pouvaient pas partir prennent les couloirs ; {morts} morts, puis {suite}", qui=o, habitat=h, corps=y["corps"], morts=morts, reussi=reussi, lies=n)
    if reussi and r.random() < 0.5:
        abolir(s, m, o, f"après la nuit de {y['nom']}", y["region"])


def _presser(s, m, r):
    """Ceux dont la loi libère tout le monde coupent peu à peu les ponts avec les autres."""
    for o in refuges(s):
        for x in acheteurs(s, 1):
            cle = A.cle(o, x)
            if cle in s["ententes"]:
                s["ententes"][cle] = max(-100, s["ententes"][cle] - degre(s, x))


def avancer(s, m, r=None):
    """Un mois."""
    r = Random(f"servitude|{s['graine']}|{m['mois']}")  # son propre hasard : le reste du monde n'en dépend pas
    for o in acheteurs(s, 1):
        d, e = degre(s, o), s["orgs"][o]
        B.bourse(s, o, GAIN * d)
        e["opinion"] = max(0, round(e["opinion"] - 0.12 * d, 2))
        poids = len(refuges(s)) * 0.0006 + max(0, 25 - e["opinion"]) / 2500 + max(0, e["culture"]["vie"]) / 6000
        if r.random() < poids:
            abolir(s, m, o, "sous la pression de ceux qui ne veulent plus commercer avec eux" if e["opinion"] >= 25 else "parce que plus personne n'osait dire leur nom")
    for h in comptoirs(s):
        y = s["habitats"][h]
        if h not in s["habitats"] or y["population"] < PUBLIC or d_un_habitat(s, h) < ACHETE:
            continue
        colere = y.get("peuple", {}).get("colere", 40)
        if r.random() < 0.003 + max(0, colere - 45) / 1800:
            _soulever(s, m, r, h)
        elif r.random() < 0.012:
            _recruter(s, m, r, h)
    if m["mois"] % 6 == 0:
        _presser(s, m, r)


def ecran(s):
    """Qui pratique quoi, et où."""
    lignes = ["Personne ne dit « esclavage ». On dit contrat, dette ou peine."]
    for o in acheteurs(s, 1):
        noms = ", ".join(P.POLITIQUES[p].nom for p in s["orgs"][o]["politiques"] if p in PRATIQUES)
        lieux = [f"{s['habitats'][h]['nom']} ({lies(s, h):,} personnes)".replace(",", " ") for h in comptoirs(s, 1) if B.maison(s, s["habitats"][h]["proprio"]) == o]
        lignes.append(f"  {org(s, o).nom} : {noms}" + (f". Stations : {', '.join(lieux)}" if lieux else ""))
    libres = [org(s, o).nom for o in refuges(s)]
    return "\n".join(lignes + (["Nul n'y pratique cela en ce moment."] if len(lignes) == 1 else []) + [f"Chez eux, quiconque arrive est libre : {', '.join(libres) or 'personne'}."])


assert set(PRATIQUES) <= set(P.POLITIQUES) and set(FACTION) <= set(LIEUX)
