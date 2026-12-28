"""Lecture du registre unique par le calcul tactique de carrière.
Aucun état de personne ni de module n'est conservé par cette vue.
"""
from hashlib import sha256
from types import MappingProxyType
from chantier import horloge as H, operateurs as OP, personnes as PE, repas as RP
from .sauvegarde import TUILE_DU_MODULE


class RegistreBord:
    carriere_reelle = True

    def __init__(self, c, module):
        self.c, self._module = c, module
        self.graine = f"{c.graine}|{H.instant(c)}"

    def _hasard(self, *adresse):
        texte = "|".join(map(str, (self.graine, *adresse)))
        return int.from_bytes(sha256(texte.encode()).digest()[:8], "big")

    def vivants(self):
        return OP.vivants(self.c)

    def nom(self, uid):
        return uid

    def capacite(self, uid):
        return OP.capacite(self.c, uid)

    def efficacite(self, uid, competence):
        return OP.efficacite(self.c, uid, competence)

    @property
    def equipage(self):
        # Compatibilité de lecture : « sante » est une capacité calculée,
        # jamais un stock de points de vie modifiable.
        return MappingProxyType({n: MappingProxyType({"nom": n,
            "role": PE.de(self.c, n)["specialite"], "sante": self.capacite(n),
            "fatigue": RP.fatigue(self.c, n) * 10,
            "confiance": PE.de(self.c, n).get("confiance", 550)}) for n in self.vivants()})

    @property
    def modules(self):
        return MappingProxyType({k: self._module(k) for k in TUILE_DU_MODULE})
