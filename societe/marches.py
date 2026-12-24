"""L'argent et les matières : ce qui manque, ce qui déborde, qui accapare, et quand la confiance s'effondre.

Les stocks et les cargaisons restent à reseau.py. Ici on en tire des prix, et l'on fait vivre ce que les prix provoquent :
gisements épuisés, accaparements, rachats, krachs. Chacun devient un fait, qui voyage et que l'on peut exploiter.
"""

from . import ames as A
from . import habitats as B
from .catalogue import BESOINS, OU, de, org
from .systeme import generer

CALME = 60  # stock pour lequel un prix vaut 100


def nouveau(s, r):
    s["marche"] = {"bulle": round(r.uniform(5, 45), 1), "krach": None, "prix": {}, "demande": {l: {q: round(r.uniform(0.75, 1.25), 3) for q in x} for l, x in s["stocks"].items()}}
    _coter(s)


def _coter(s):
    s["marche"]["prix"] = {l: {q: round(100 * (1 + (CALME - v) / 60 if v < CALME else 1 - (v - CALME) / 90)) for q, v in x.items()} for l, x in s["stocks"].items()}


def appetit(stock):
    """Ce qu'un lieu accepte de commander, en parts de son besoin : on n'achète plus ce dont on ne sait que faire."""
    return 1.3 if stock < 45 else 1.12 if stock < 65 else 0.98 if stock < 82 else 0.8


def _desirer(s, r):
    """La demande de chacun monte et retombe sans prévenir : une mode, une peur, une usine qui ouvre."""
    for x in s["marche"]["demande"].values():
        for q, d in x.items():
            x[q] = round(min(1.6, max(0.5, d + r.gauss(0, 0.075) - 0.035 * (d - 1))), 3)


def _epuiser(s, m, r):
    """Un petit gisement a une fin. Plus on creuse grand, plus elle vient vite."""
    corps = generer(s["graine"])
    for id_, i in list(s["infras"].items()):
        if i["type"] != "mine" or i["taille"] < 1:
            continue
        c = corps[i["corps"]]
        if r.random() < 0.0008 * i["taille"] * (0.4 if c.rayon > 300 else 1):
            i["taille"] -= 1
            quoi, a = f"{B.nommer(i)} {B.de_qui(s, i['proprio'])} {B.lieu(c)}", i["proprio"]
            if i["taille"] < 1:
                del s["infras"][id_]
            else:
                i["etat"] = max(10, i["etat"] - 10)
            B.fait(s, m, "epuisement", c.region, f"{quoi} : {'il ne reste rien à tirer' if i['taille'] < 1 else 'le meilleur filon est fini'}", qui=B.maison(s, a), ressource=i["ressource"], corps=c.id)


def _accaparer(s, m, r):
    """Quelqu'un de riche achète tout, et attend."""
    riches = [o for o, e in s["orgs"].items() if org(s, o).genre in ("corporation", "banque", "reseau") and e["caisse"] > 45 and e["volonte"] in ("dominer", "grandir")]
    if not riches or r.random() > 0.03:
        return
    o = r.choice(riches)
    l, q = r.choice([(l, q) for q, b in BESOINS.items() for l in b])
    s["stocks"][l][q] = max(0, s["stocks"][l][q] - r.randint(28, 45))
    B.bourse(s, o, 10)
    s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - 5)
    B.fait(s, m, "accaparement", l, f"{org(s, o).nom} {A.verbe(s, o, 'accapare', 'accaparent')} ce qu'il y avait à vendre {OU[l]} ({q}), et le prix s'envole", qui=o, ressource=q)


def _speculer(s, m, r):
    """La confiance gonfle pendant des années, et se perd en un mois."""
    x = s["marche"]
    pertes = sum(n["type"] in ("catastrophe", "accaparement", "embargo", "mirage") and n["mois"] == m["mois"] for n in m["faits"][-12:])
    x["bulle"] = round(x["bulle"] + r.uniform(0.2, 1.3), 1)
    if x["bulle"] < 60 or r.random() > (x["bulle"] - 55) / 900 * (1 + 2 * pertes):
        return
    touches = [o for o in s["orgs"] if org(s, o).genre in ("corporation", "banque", "media")]
    for o in touches:
        B.bourse(s, o, -s["orgs"][o]["caisse"] * min(0.75, x["bulle"] / 150) * r.uniform(0.6, 1.2))
    for p in s["ames"].values():
        if p["metier"] == "industriel":
            p["fortune"] = round(p["fortune"] * 0.65, 1)
    l = org(s, max(touches, key=lambda o: s["orgs"][o]["influence"])).lieu
    pire = min(touches, key=lambda o: s["orgs"][o]["caisse"])
    B.fait(s, m, "krach", l, f"les cours s'effondrent en une nuit ; les ordres de vente partaient de machines, et personne ne sait qui a commencé. Les créanciers {de(org(s, pire))} frappent à la porte", qui=pire)
    x["bulle"], x["krach"] = 0.0, m["mois"]


def avancer(s, m, r):
    _desirer(s, r)
    _epuiser(s, m, r)
    _accaparer(s, m, r)
    _speculer(s, m, r)
    _coter(s)
