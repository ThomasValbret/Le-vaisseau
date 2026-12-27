"""Notre vaisseau, vu comme n'importe quel autre : une place, un élan, une signature, une proie possible.

Les autres sont abrégés en quelques chiffres. Le nôtre est simulé pièce par pièce, avec ses gens et ses machines : c'est la
Bataille qui tient ce détail. Bord ne garde donc rien ; il répond aux mêmes questions que les autres Batiment, en le lisant.
"""

from .batiments import NOUS, ORDINAIRE, Batiment
from .moteur import ECHELLE


class Bord(Batiment):
    def __init__(self, b):
        super().__init__(0, None, NOUS)
        self.b, self.n, self.id, self.avis, self.source = b, -1, "nous", "ami", "c'est nous"     # n : il passe avant tous les autres
        self.gabarit = {**ORDINAIRE, "cle": "bord", "nom": "notre vaisseau", "texte": "simulé en entier"}

    eux = property(lambda self: self.b.nous)

    @property
    def acc_lui(self):
        """Ce qu'il fait pour se dérober : ses moteurs, et ses tuyères latérales."""
        return self.b.acc_nous + self.b.cote

    @property
    def ennemi(self):
        """Ce qui reste de lui, sur 1000 : ses modules, en moyenne."""
        etats = self.b.p.modules.values()
        return sum(etats) // len(etats)

    @property
    def tranche(self):
        return 600 if self.b.posture == "profil" else ECHELLE

    def signature(self, b):
        return b.signature()
