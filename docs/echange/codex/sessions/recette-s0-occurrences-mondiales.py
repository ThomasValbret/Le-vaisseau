"""Reproduire OW-011 et OW-012 sur le main du 31 décembre 2026."""

import json

from chantier import demandes as DE
from chantier.carriere import Carriere
from societe import enjeux as J
from societe import evenements as E
from societe import habitats as B


def occurrence_reutilisee():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    cle = "pirates|echo"
    mission = next(offre for offre in DE.besoins_du_monde(c) if offre["evenement"] == cle)
    mission = json.loads(json.dumps(mission))
    ancienne = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)

    acteur = societe["orgs"]["echo"]
    influence = acteur["influence"]
    acteur["influence"] = 0
    monde["mois"] += 1
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    assert DE.issue_mission(c, mission, True) is None

    monde["mois"] += 1
    acteur["influence"] = influence
    nouvelle = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)
    assert nouvelle["depuis"] > ancienne["depuis"]
    assert cle not in societe["regles"]
    phrase = DE.issue_mission(c, mission, True)
    assert phrase is not None
    assert societe["regles"][cle] == nouvelle["depuis"]
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    print("OW-011", cle, ancienne["depuis"], nouvelle["depuis"], societe["regles"][cle], phrase)


def habitat_martien(societe):
    return next(
        ident for ident, habitat in societe["habitats"].items()
        if habitat["region"] == "Mars" and not habitat.get("secret")
    )


def fenetre_de_faits():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    mois = monde["mois"]
    habitat = habitat_martien(societe)
    fait = B.fait(societe, monde, "catastrophe", "Mars", "Sinistre diagnostiqué.", habitat=habitat)
    cle = f"f{fait['id']}"
    assert any(e["id"] == cle for e in E.en_cours(societe, monde))
    suivi = {"depuis": mois, "limite": mois + 2}
    societe["enjeux"]["attendues"][cle] = suivi

    for numero in range(160):
        B.fait(societe, monde, "discours", "Mars", f"Annonce sans rapport {numero}.")

    assert monde["mois"] == mois
    assert fait in monde["faits"]
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    J.avancer(societe, monde)
    assert cle not in societe["enjeux"]["attendues"]
    assert cle not in societe["regles"]
    print("OW-012 fenêtre", cle, mois, "fait gardé et échéance retirée avant", suivi["limite"])


def deduplication_de_faits():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    habitat = habitat_martien(societe)
    premier = B.fait(societe, monde, "catastrophe", "Mars", "Premier sinistre.", habitat=habitat)
    cle = f"f{premier['id']}"
    assert any(e["id"] == cle for e in E.en_cours(societe, monde))
    second = B.fait(societe, monde, "catastrophe", "Mars", "Second sinistre.", habitat=habitat, morts=500)
    cle_seconde = f"f{second['id']}"
    courants = {e["id"] for e in E.en_cours(societe, monde)}
    assert premier in monde["faits"] and second in monde["faits"]
    assert cle not in courants and cle_seconde in courants
    assert E.resoudre(societe, monde, cle, "soigner", True) is None
    print("OW-012 déduplication", cle, cle_seconde, habitat, "seconde occurrence seule résoluble")


if __name__ == "__main__":
    occurrence_reutilisee()
    fenetre_de_faits()
    deduplication_de_faits()
