"""Passage au quai du bord. Une autorisation radio ne relie pas deux coques."""

from . import detours as DT
from .vaisseau import SEUIL_MARCHE


def sas(c):
    """Un passage praticable depuis le quai. Ne jamais ouvrir une porte à la lecture."""
    from . import bord3d as B3

    sim = getattr(c, "bord3d", None)
    for case, t in c.vaisseau.tuiles():
        if t["type"] != "sas" or t["etat"] < SEUIL_MARCHE:
            continue
        if sim is not None:
            p = B3.case_volume(c, case)
            cellule = sim.plan.cases.get(p)
            if not (cellule and cellule.type == "sas" and cellule.accessible
                    and sim.portes.get(p) and sim.respirable(p)):
                continue
            voisins = B3.pas_volume(c, case)
        else:
            voisins = c.vaisseau.voisines(case)
        for voisin in voisins or ():
            pont = c.vaisseau.cases.get(voisin, {}).get("structure")
            if pont and pont["type"] == "pont" and pont["etat"] >= SEUIL_MARCHE:
                return case
    return None


def refus(c, lieu):
    """Relire les conditions de la remise, y compris au retour d'une réponse différée."""
    from . import commandement as CM

    if not CM.titulaire_peut_agir(c):
        return "le commandant ne peut pas donner cet ordre"
    if not lieu or DT.port_amarrage(c) != lieu:
        return "il faut être à quai auprès de cet interlocuteur"
    if sas(c) is None:
        return "aucun sas praticable pour la remise"
    return ""
