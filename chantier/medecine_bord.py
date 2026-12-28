"""Infrastructure médicale : les machines et stocks existants restent propriétaires.
Les paramètres sont ceux d'un jeu, non des protocoles cliniques.
"""
from . import sante as SA, objets_bord as OB

MACHINES = {
    "analyse_medicale": ("Analyseur biologique", 0.08, 3, 12, 1, 0.5),
    "imagerie_medicale": ("Imagerie multimodale", 0.30, 8, 24, 5, 3),
    "bloc_medical": ("Bloc opératoire compact", 0.25, 8, 24, 4, 2),
    "ventilation_medicale": ("Ventilateur médical", 0.08, 3, 12, 1, .5),
    "reeducation_medicale": ("Station de rééducation instrumentée", 0.18, 5, 16, 2, 1),
}
def disponible(c, type_, nom=None):
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        personne = sim.plan.gens.get(nom) if nom else None
        return any(m.objet.type == type_ and m.objet.etat >= 500 and m.service >= .8
                   and sim.respirable(m.case)
                   and (personne is None or sim.zone_case.get(personne.case) == sim.zone_case.get(m.case))
                   for m in sim.machines.values())
    return any(t["type"] == type_ and t["etat"] >= 500 for _, t in c.vaisseau.tuiles())


def materiel(c, categorie, lit, nom=None):
    type_ = "analyse_medicale" if categorie in ("infection", "maladie", "exposition") else "imagerie_medicale"
    return 950 if lit and disponible(c, type_, nom) else 700 if lit else 300

def traiter(c, nom, qualite, lit, medicament):
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return []
    minute = p["minute"]
    actes = []
    for fiche in p["infections"]:
        if fiche["resolue"] or not p["diagnostics"].get(fiche["id"], {}).get("confirme"):
            continue
        action = SA.AGENTS[fiche["agent"]]["traitement"]
        if action and medicament and OB.nombre(c, "medicaments"):
            r = SA.traiter(c, nom, fiche["id"], action, minute, duree=1440, effet=qualite)
            if r["applique"]:
                OB.consommer(c, "medicaments", 1)
                actes.append(action)
    for fiche in p["lesions"]:
        if not p["diagnostics"].get(fiche["id"], {}).get("confirme"):
            continue
        if lit and disponible(c, "bloc_medical", nom) and not fiche["chirurgie"] and fiche["hemorragie_interne"] > 0 and qualite >= 500:
            if SA.traiter(c, nom, fiche["id"], "chirurgie", minute, effet=qualite)["applique"]:
                actes.append("chirurgie")
        if "os" in fiche["tissus"] and not fiche["immobilise"]:
            if SA.traiter(c, nom, fiche["id"], "immobilisation", minute, effet=qualite)["applique"]:
                actes.append("immobilisation")
    if lit and disponible(c, "ventilation_medicale", nom) and SA.capacites(c, nom)["respiration"] < 650:
        SA.assistance(c, nom, "respiratoire", minute, duree=60, effet=qualite)
        actes.append("respiratoire")
    return actes


def reeduquer(c, nom, domaine, minutes, qualite):
    """Séance au poste réel ; compensation, jamais suppression d'une nécrose."""
    from . import physiologie as PH
    if not disponible(c, "reeducation_medicale", nom):
        return False
    p = SA.corps(c, nom)
    if not p or p["decede"]:
        return False
    return PH.rehabiliter(p, domaine, minutes, qualite)
