"""Manifeste de composition léger, versionné et sauvegardable.

Il nomme les fournisseurs applicatifs provisoires. Il ne prétend pas
qu'un noyau universel est déjà adopté.
"""

from .contrats import FOURNISSEURS

VERSION = 1
MODES = ("desactive", "inerte", "simple", "detaille", "erreur")


def manifeste_defaut():
    return {
        "version": VERSION,
        "noyau_universel": "non livre",
        "fournisseurs": {
            nom: {
                "id": fiche["id"],
                "version": fiche["version"],
                "mode": "simple" if nom in ("reseaux",) else "detaille",
                "autorite": fiche["autorite"],
            }
            for nom, fiche in FOURNISSEURS.items()
        },
        "horloges": {
            "monde": "jour",
            "bord": "minute",
            "physique": "seconde propre",
            "rendu": "aucune autorite",
        },
        "faits": {
            "ergols": "vie.reserves.ergols",
            "masse": "parois",
            "sante": "chantier.sante",
            "reseaux": "Simulation3D.reseaux",
        },
        "profil": {"pas_construction_m": 0.5, "region_m": 2.0},
        "couplages": ["bord-vol", "bord-sante", "bord-quarts"],
    }


def lire(carriere):
    """Lit le manifeste. Une lecture n'écrit pas la carrière."""
    deja = (getattr(carriere, "vie", None) or {}).get("composition")
    if isinstance(deja, dict) and deja.get("version") == VERSION:
        return deja
    return manifeste_defaut()


def assurer(carriere):
    """Écrit le manifeste à l'ouverture, pas à la consultation."""
    vie = carriere.vie
    actuel = vie.get("composition")
    if isinstance(actuel, dict) and actuel.get("version") == VERSION:
        return actuel
    fiche = manifeste_defaut()
    vie["composition"] = fiche
    return fiche


def mode(carriere, nom):
    fiche = lire(carriere)
    fournisseur = (fiche.get("fournisseurs") or {}).get(nom) or {}
    etat = fournisseur.get("mode", "simple")
    return etat if etat in MODES else "erreur"


def declarer(carriere, nom, mode_):
    if mode_ not in MODES:
        raise ValueError("Mode de fournisseur inconnu")
    fiche = assurer(carriere)
    if nom not in fiche["fournisseurs"]:
        raise ValueError("Fournisseur inconnu")
    fiche["fournisseurs"][nom]["mode"] = mode_
    return fiche
