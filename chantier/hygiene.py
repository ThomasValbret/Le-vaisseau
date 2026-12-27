"""Contamination agrégée, voies de transmission et risque par dose.
Pas de simulation de bactéries individuelles. Les infections vivent dans santé.
"""
from math import exp
from .histoire import tirage
from . import sante as SA

def etat(c):
    return c.vie.setdefault("hygiene", {"locaux": {}, "contacts": {}, "dernier_jour": -1})

def contact(c, nom, case, minutes, *, lavage=False, nettoyage=False, eau=1.0):
    e = etat(c)
    cle = ",".join(map(str, case))
    local = e["locaux"].setdefault(cle, {"charge": 0.0})
    p = SA.corps(c, nom)
    if not p or p.get("decede"):
        return
    main = p.setdefault("souillure", 0.0)
    infectieux = any(not i["resolue"] for i in p["infections"])
    local["charge"] = min(1000., local["charge"] + minutes * (.02 + .4 * infectieux))
    if nettoyage:
        local["charge"] *= exp(-minutes * .025 * eau)
    if lavage:
        main *= exp(-minutes * .08 * eau)
    else:
        main = min(1000., main + minutes * local["charge"] / 14400)
    p["souillure"] = main
    dose = e["contacts"].setdefault(nom, 0.0)
    e["contacts"][nom] = dose + minutes * (main + local["charge"]) / 1440

def journee(c, jour, eau=1.0):
    e = etat(c)
    if jour <= e["dernier_jour"]:
        return
    e["dernier_jour"] = jour
    for nom in sorted(e["contacts"]):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        dose = e["contacts"][nom]
        cap = SA.capacites(c, nom)
        risque = 1 - exp(-dose / 25000 * (1 + (1000-cap["immunite"])/1000))
        if not any(i["agent"] == "bacterie" and not i["resolue"] for i in p["infections"]):
            if tirage(c.graine, "hygiene", nom, jour) % 1000000 < risque * 1000000:
                SA.infecter(c, nom, "bacterie", 40, p["minute"], source="contact")
        if eau < .8 and not any(i["agent"] == "salmonella" and not i["resolue"] for i in p["infections"]):
            if tirage(c.graine, "eau_hygiene", nom, jour) % 1000000 < (1-eau)*2000:
                SA.infecter(c, nom, "salmonella", 30, p["minute"], source="eau_suspecte")
    e["contacts"].clear()
    for local in e["locaux"].values():
        local["charge"] *= .85
