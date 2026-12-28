"""Contamination agrégée, voies de transmission et risque par dose.
Pas de simulation de bactéries individuelles. Les infections vivent dans santé.
"""
from math import exp
from .histoire import tirage
from . import sante as SA

def etat(c):
    return c.vie.setdefault("hygiene", {"locaux": {}, "contacts": {}, "dernier_jour": -1})

def contact(c, nom, case, minutes, *, lavage=False, nettoyage=False, eau=1.0):
    """Compatibilité : un seul occupant. Pour un bord entier utiliser pas()."""
    pas(c, {nom: {"case": case, "lavage": lavage, "nettoyage": nettoyage}}, minutes, eau=eau)


def pas(c, activites, minutes, *, eau=1.0):
    """Échanges simultanés par case. Une minute canonique, quelle que soit la vitesse UI.

    Le dépôt de tous les occupants précède l'exposition de tous les occupants.
    Aucun micro-organisme individuel ; charge agrégée par agent et surface.
    """
    if minutes < 0 or int(minutes) != minutes:
        raise ValueError("Durée entière non négative requise")
    eau = min(1., max(0., eau))
    e = etat(c)
    groupes = {}
    for nom, a in sorted(activites.items()):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        cle = ",".join(map(str, a["case"]))
        groupes.setdefault(cle, []).append((nom, a, p))
    expositions = e.setdefault("agents_contacts", {})
    for cle, occupants in sorted(groupes.items()):
        local = e["locaux"].setdefault(cle, {"charge": 0.0})
        agents = local.setdefault("agents", {})
        # Conditions constantes sur ce pas ; somme dans un ordre stable.
        depot = .02 * len(occupants)
        emissions = {}
        for _, _, p in occupants:
            for i in p["infections"]:
                if not i["resolue"]:
                    depot += .4
                    agent = i["agent"]
                    emissions[agent] = emissions.get(agent, 0.) + .4*min(1., i["charge"]/200)
        nettoyeurs = sum(bool(a.get("nettoyage")) for _, a, _ in occupants)
        facteur = exp(-.025*eau*nettoyeurs)
        for _ in range(int(minutes)):
            local["charge"] = min(1000., local["charge"] + depot) * facteur
            for agent in sorted(set(agents) | set(emissions)):
                agents[agent] = min(1000., agents.get(agent, 0.) + emissions.get(agent, 0.)) * facteur
            for nom, a, p in occupants:
                main = p.get("souillure", 0.)
                if a.get("lavage"):
                    main *= exp(-.08*eau)
                else:
                    main = min(1000., main + local["charge"]/14400)
                p["souillure"] = main
                e["contacts"][nom] = e["contacts"].get(nom, 0.) + (main+local["charge"])/1440
                dose = expositions.setdefault(nom, {})
                for agent in sorted(agents):
                    dose[agent] = dose.get(agent, 0.) + agents[agent]/1440*(.25 if a.get("lavage") else 1.)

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
        for agent, dose_agent in sorted(e.get("agents_contacts", {}).get(nom, {}).items()):
            if any(i["agent"] == agent and not i["resolue"] for i in p["infections"]):
                continue
            risque_agent = 1-exp(-dose_agent/18000*(2-eau)*(2-cap["immunite"]/1000))
            if tirage(c.graine, "transmission", nom, agent, jour) % 1000000 < risque_agent*1000000:
                SA.infecter(c, nom, agent, 30, p["minute"], source="transmission_surfaces")
    # Ne rapporter que les signes publics de maladie, jamais l'agent caché.
    signalements = e.setdefault("signalements", {})
    for nom in sorted(e["contacts"]):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        malade = SA.signes(c, nom)["fievre"]
        if malade and not signalements.get(nom) and hasattr(c, "noter"):
            c.noter(f"{nom} est malade : de la fièvre est constatée.")
        signalements[nom] = malade
    e["contacts"].clear()
    e.pop("agents_contacts", None)
    for local in e["locaux"].values():
        local["charge"] *= .85
        for agent in list(local.get("agents", {})):
            local["agents"][agent] *= .65
            if local["agents"][agent] < .01:
                del local["agents"][agent]


def exposition(c, nom, dose, agent=None):
    """Une mauvaise hygiène augmente la dose, sans décider une infection."""
    contacts = etat(c)["contacts"]
    contacts[nom] = contacts.get(nom, 0.) + max(0., dose)
    if agent is not None:
        doses = etat(c).setdefault("agents_contacts", {}).setdefault(nom, {})
        doses[agent] = doses.get(agent, 0.) + max(0., dose)
