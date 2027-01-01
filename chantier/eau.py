"""L'eau du bord : une réserve, un recycleur au débit limité, et des tuyaux dans les murs (conduites.py).

Une personne en demande 25 litres par jour : 3 pour boire et manger, le reste pour se laver, laver le linge et cuisiner.
Tout revient au recycleur, qui rend 92 % de ce qu'il traite, dans la limite de son débit. Ce qu'il n'a pas eu le temps
de traiter attend dans les cuves. Quand l'eau potable manque, on ne se lave plus ; puis on a soif, et l'on meurt en quatre jours.
Un vaisseau sans réserve d'eau garde les règles d'avant : son eau n'est pas comptée.
"""

from . import conduites as CD
from . import contenu as C
from .vaisseau import Interdit

BOIRE = 3.0                                    # litres par personne et par jour
CONSIGNES = {"normale": 25.0, "restreinte": 10.0}   # la restreinte garde un gant de toilette et la vaisselle
RENDEMENT = 0.92


def actif(c):
    return CD.actif(c.vaisseau)


def capacite(c):
    return float(c.vaisseau.somme("eau"))


def etat(c, garder=False):
    """L'état de l'eau. Le lire ne change rien à la partie : seuls un jour de bord, le port et un ordre l'enregistrent."""
    e = c.vie.get("eau")
    if e is None:
        e = {"propre": capacite(c), "usee": 0.0, "consigne": "normale", "bu": 1.0, "confort": 1.0}
        if garder:
            c.vie["eau"] = e
    return e


def debit(c):
    """Litres que le recycleur peut traiter aujourd'hui : son état, son courant, son entretien et ses tuyaux comptent."""
    v, ici = c.vaisseau, CD.desservies(c.vaisseau)
    n = {p for p, t in v.tuiles() if t["type"] == "recycleur_eau"}
    if not n or not n & ici:
        return 0.0
    total = v.somme("debit_eau") * len(n & ici) / len(n)
    sim = getattr(c, "bord3d", None)
    services = [m.service for m in sim.machines.values() if m.objet.type == "recycleur_eau"] if sim is not None and c.mission else []
    if services:   # sans courant, rien ne tourne ; un état abîmé est déjà compté dans la somme
        total *= sum(s > 0 for s in services) / len(services)
    return total * (1 - c.vie["retards"].get("eau", 0) / 200)


def _surplus_grossesse(c):
    from . import familles as FAM
    return BOIRE*sum(FAM.besoins_grossesse(c,n).get("eau",0.) for n in FAM.lire(c).get("grossesses",{}))


def demande(c):
    return CONSIGNES[etat(c)["consigne"]] * c.personnes()+_surplus_grossesse(c)


def perte(c):
    """Litres d'eau potable perdus par jour, au rythme actuel. Négatif si les cuves se remplissent."""
    d = demande(c)
    return d - RENDEMENT * min(debit(c), d) + CD.FUITE_EAU * len(CD.percees(c.vaisseau))


def autonomie(c):
    """Jours avant la soif, sans rien changer. None si le bord ne compte pas son eau."""
    if not actif(c):
        return None
    e, p, n = etat(c), perte(c), c.personnes()
    if p <= 0 or not n:
        return 999
    # L'eau usée en attente rentre au rythme du débit laissé libre.
    libre = max(0.0, debit(c) - demande(c))
    jours = e["propre"] / max(1e-9, p - RENDEMENT * libre) if p > RENDEMENT * libre else e["propre"] / p + RENDEMENT * e["usee"] / p
    return min(999, jours)


def journee(c):
    """Un jour de bord : on boit, on se lave, le recycleur travaille, les fuites coulent."""
    if not actif(c):
        return
    from . import sante as SA
    e, n = etat(c, True), c.personnes()
    place = capacite(c)
    sim=getattr(c,"bord3d",None)
    if sim is not None:
        # Le condensat est de l’eau usée, jamais de l’eau potable gratuite.
        recu=min(sim.condensat,max(0.,place-e["propre"]-e["usee"]))
        e["usee"]+=recu;sim.condensat-=recu
    fuite = min(e["propre"], CD.FUITE_EAU * len(CD.percees(c.vaisseau)))
    e["propre"] = min(e["propre"], place) - fuite
    potable_avant,usee_avant=e["propre"],e["usee"]
    voulu, soif = demande(c), BOIRE * n + _surplus_grossesse(c)
    pris = min(e["propre"], voulu)
    e["bu"] = min(1.0, pris / soif) if soif else 1.0
    e["confort"] = max(0.0, pris - soif) / max(1e-9, voulu - soif) if n else 1.0
    if CD.coupes(c.vaisseau) and any(k == "sanitaires" for _, k in CD.coupes(c.vaisseau)):
        e["confort"] = min(e["confort"], 0.3)
    e["propre"] -= pris
    latent=0.
    if sim is not None:
        from . import calibration_sante as CAL
        # Part latente de l’eau déjà consommée : transfert, pas double débit.
        plafond=(CAL.EAU_LATENTE_JOUR-CAL.EAU_METABOLIQUE_JOUR)*n
        latent=min(pris,max(0.,plafond-sim.eau_latente))
        sim.eau_latente+=latent
    e["usee"] += pris-latent
    traite = min(e["usee"], debit(c))
    e["usee"] -= traite
    e["propre"] = min(place, e["propre"] + RENDEMENT * traite)
    e["usee"] = min(e["usee"], max(0.0, place - e["propre"]))   # les mêmes cuves gardent les deux
    if SA.presente(c):
        from . import hygiene as HY
        HY.eau_journee(c,e,potable_avant,pris,traite,e["propre"],usee_avant)
    for nom, corps in list(((c.vie.get("sante") or {}).get("gens") or {}).items()):
        if not corps.get("hors_bord") and not corps.get("decede"):
            SA.abreuver(c, nom, e["bu"])


def a_quai(c):
    """Le port remplit les cuves et reprend l'eau usée."""
    if actif(c):
        etat(c, True).update(propre=capacite(c), usee=0.0, bu=1.0, confort=1.0)
        if "hygiene" in c.vie:
            c.vie["hygiene"].pop("eau",None)
        from . import allegeance as A, detours as DT, familles as FAM, sante as SA
        lieu = DT.port_amarrage(c)
        dependants = FAM.presents(c) if lieu in C.LIEUX and not A.refuse(c, lieu) else ()
        for nom in (c.capitaine["nom"], *c.equipage, *dependants):
            SA.abreuver(c, nom, 1.0)


def tonnes(c):
    """La masse d'eau à bord. Un vaisseau sans réserve ne la comptait pas."""
    if not actif(c):
        return 0.0
    e = c.vie.get("eau")
    return round((e["propre"] + e["usee"]) / 1000, 1) if e else capacite(c) / 1000


def manque_hygiene(c):
    """Ce que l'eau ajoute au manque d'hygiène, de 0 à 60."""
    if not actif(c):
        return 0.0
    e = etat(c)
    return (20 if e["consigne"] == "restreinte" else 0) + 40 * (1 - e["confort"])


def manque_soif(c):
    return 60 * (1 - etat(c)["bu"]) if actif(c) else 0.0


def ordonner(c, consigne):
    if not actif(c):
        raise Interdit("Ce vaisseau n'a pas de réserve d'eau à gérer.")
    if consigne not in CONSIGNES:
        raise Interdit("eau normale | eau restreinte")
    etat(c, True)["consigne"] = consigne
    return "Eau restreinte : dix litres par personne. On boit à sa soif, on se lave au gant." if consigne == "restreinte" else "Eau normale : vingt-cinq litres par personne, douche comprise."


def vue(c):
    """Pour la page et le terminal. None si l'eau n'est pas comptée."""
    if not actif(c):
        return None
    e, jours = etat(c), autonomie(c)
    return {"propre": round(e["propre"]), "usee": round(e["usee"]), "capacite": round(capacite(c)), "consigne": e["consigne"], "debit": round(debit(c)),
            "nominal": round(c.vaisseau.nombre("recycleur_eau") * C.TUILES["recycleur_eau"]["debit_eau"]), "demande": round(demande(c)), "perte": round(perte(c)), "jours": None if jours >= 999 else int(jours),
            "percees": len(CD.percees(c.vaisseau)), "coupes": CD.noms(k for _, k in CD.coupes(c.vaisseau))}


def commande(c, args):
    if args:
        return ordonner(c, args[0])
    v = vue(c)
    if v is None:
        return "Ce vaisseau ne compte pas son eau."
    return "\n".join([f"Eau potable {v['propre']} L, eau usée {v['usee']} L, cuves de {v['capacite']} L.",
                      f"L'équipage en demande {v['demande']} L par jour ; le recycleur peut en traiter {v['debit']} L.",
                      "La réserve ne baisse pas." if v["jours"] is None else f"À ce rythme, elle tient {v['jours']} jours.",
                      *([f"{v['percees']} paroi(s) percée(s) : la conduite fuit."] if v["percees"] else []),
                      *([f"Sans eau : {v['coupes']}."] if v["coupes"] else []), "eau normale | eau restreinte"])
