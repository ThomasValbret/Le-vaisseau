"""Contrats logiciels locaux des fournisseurs applicatifs provisoires.

Ces noms décrivent des rôles. Ils ne sont pas une API du noyau universel,
qui n'est pas livré. Un port logiciel n'est pas un port matériel.
"""

from math import isfinite

FOURNISSEURS = {
    "espace": {
        "id": "espace.plan3d",
        "version": 1,
        "role": "regions, interfaces, positions metriques",
        "unites": {"longueur": "m", "adresse": "pas"},
        "autorite": "Plan3D",
    },
    "matiere": {
        "id": "matiere.parois",
        "version": 2,
        "role": "masses, parois, contenus declares",
        "unites": {"masse": "t", "volume": "m3"},
        "autorite": "parois / vie.reserves",
    },
    "vol": {
        "id": "vol.vol3d",
        "version": 1,
        "role": "forces, couples, attitude, ergols consommes",
        "unites": {"temps": "s", "force": "N"},
        "autorite": "Vol3D",
    },
    "bord": {
        "id": "bord.bord3d",
        "version": 1,
        "role": "adaptateur de carriere",
        "unites": {"temps": "min"},
        "autorite": "Carriere + Simulation3D",
    },
    "reseaux": {
        "id": "reseaux.locaux",
        "version": 1,
        "role": "conduites, cables, connexions, bilans reduits",
        "unites": {"debit": "kg/s", "puissance": "kW"},
        "autorite": "Simulation3D.reseaux",
    },
    "sante": {
        "id": "sante.chantier",
        "version": 1,
        "role": "fournisseur medical existant",
        "unites": {"temps": "min"},
        "autorite": "chantier.sante",
    },
}


class Refus(ValueError):
    """Refus de commande, sans effet partiel."""

    def __init__(self, motif, code="refuse"):
        super().__init__(motif)
        self.motif = motif
        self.code = code

    def exporter(self):
        return {"ok": False, "code": self.code, "motif": self.motif}


def lecture_sans_mutation(avant, apres):
    """Une lecture, une estimation ou une sauvegarde ne change pas l'état métier."""
    return avant == apres


def nombre_fini(valeur, nom):
    valeur = float(valeur)
    if not isfinite(valeur):
        raise Refus(f"{nom} non fini", "invalide")
    return valeur
