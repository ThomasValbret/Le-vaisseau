"""Les accidents électriques : une source qui lâche d'un coup envoie une surtension dans les machines de sa pièce."""
from . import contenu as C
from . import pieces as PI
from .vaisseau import SEUIL_MARCHE, contact

FORCE = 5.0        # surtension, de 0 à 1000, par unité produite ou gardée


def sources(v):
    """{case: force} : ce qui produit ou garde de l'électricité, et marche."""
    r = {}
    for case, t in v.tuiles():
        if t["etat"] >= SEUIL_MARCHE and C.TUILES[t["type"]]["couche"] == "equipement":
            f = PI.exemplaire(t)
            if f.electricite > 0 or f.accumule:
                r[case] = min(1000.0, (max(0.0, f.electricite) * v.facteur(t["type"], "energie") + f.accumule) * FORCE)
    return r


def surveiller(c):
    """Compare aux sources du dernier passage ; abîme ce qui était branché près de celles qui viennent de lâcher."""
    v, ici = c.vaisseau, sources(c.vaisseau)
    avant = c.vie.get("sources")
    c.vie["sources"] = [[*case, force] for case, force in sorted(ici.items())]
    if avant is None:
        return []
    abimees = []
    for *case, force in avant:
        case = tuple(case)
        t = v.cases.get(case, {}).get("equipement")
        if case in ici or t is None:   # elle marche, ou on l'a démontée proprement
            continue
        piece = next((cases for cases, _ in v.compartiments() if case in cases), set(contact(case)))
        for k in sorted(piece - {case}):
            autre = v.cases.get(k, {}).get("equipement")
            if not autre or not C.TUILES[autre["type"]].get("energie", 0) < 0:
                continue
            perte = int(PI.exemplaire(autre).surtension(force))
            if perte:
                autre["etat"] = max(0, autre["etat"] - perte)
                abimees.append(autre["type"])
        if abimees:
            noms = ", ".join(sorted({C.TUILES[k]["nom"].lower() for k in abimees}))
            c.noter(f"{C.TUILES[t['type']]['nom']} hors d'usage : la surtension abîme {noms}.")
    return abimees
