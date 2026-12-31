"""Reproduire OW-011 après reprise d'une mission acceptée et commencée."""

import argparse
import json
from pathlib import Path

from chantier.carriere import Carriere
from chantier.histoire import MOIS
from societe import evenements as E


EVENEMENT = "pirates|o51"


def preparer(fichier):
    c = Carriere("parole")
    numero = next(
        numero
        for numero, offre in enumerate(c.offres(), 1)
        if offre.get("evenement") == EVENEMENT and offre.get("besoin") == "livrer"
    )
    c.accepter(numero)
    c.partir()
    assert c.mission["contenu"]["evenement"] == EVENEMENT
    assert c.mission["contenu"]["type"] == "evenement"
    sauvegarde = c.exporter()
    with fichier.open("x", encoding="utf-8") as sortie:
        json.dump(sauvegarde, sortie, ensure_ascii=False)
    print("Sauvegarde", sauvegarde["version"], "mois", c.monde["mois"], "mission", EVENEMENT)


def reprendre(fichier):
    c = Carriere.importer(json.loads(fichier.read_text(encoding="utf-8")))
    monde, societe = c.monde, c.societe
    mission = c.mission["contenu"]
    assert mission["evenement"] == EVENEMENT
    ancienne = next(e for e in E.en_cours(societe, monde) if e["id"] == EVENEMENT)

    acteur = societe["orgs"]["o51"]
    influence = acteur["influence"]
    # Fixer les changements de contexte pour isoler le traitement de l'arrivée.
    acteur["influence"] = 0
    monde["mois"] += 1
    c.jour += MOIS
    assert all(e["id"] != EVENEMENT for e in E.en_cours(societe, monde))
    acteur["influence"] = influence
    monde["mois"] += 1
    c.jour += MOIS
    suivante = next(e for e in E.en_cours(societe, monde) if e["id"] == EVENEMENT)
    assert suivante["depuis"] > ancienne["depuis"]
    assert EVENEMENT not in societe["regles"]

    # Appeler le traitement d'arrivée réel, sans rejouer les étapes de route.
    c._terminer()
    assert c.mission is None
    assert societe["regles"][EVENEMENT] == suivante["depuis"]
    assert all(e["id"] != EVENEMENT for e in E.en_cours(societe, monde))
    print("OW-011", EVENEMENT, "contrat", ancienne["depuis"], "effet appliqué", suivante["depuis"])


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("commande", choices=("preparer", "reprendre"))
    analyseur.add_argument("fichier", type=Path)
    arguments = analyseur.parse_args()
    action = preparer if arguments.commande == "preparer" else reprendre
    action(arguments.fichier)
