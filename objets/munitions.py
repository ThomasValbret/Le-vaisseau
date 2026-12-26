"""Assembler une munition : un corps, un moteur, une charge, un nez, et ce qui tient encore dedans.

Le même principe qu'un drone, en plus petit : chaque tronçon prend de la place et du poids. Plus de charge, c'est moins de
vitesse ; plus de leurres, moins de charge. Le résultat s'emploie partout où l'on attend une arme du catalogue.
"""

from functools import cached_property
from math import log, sqrt

from .catalogue import OBJETS, Objet
from .drones import Refus

VOL = 25                 # km/s de vol de jeu pour un km/s de réserve : les distances du combat sont, elles aussi, raccourcies
AUTONOMIE = 240          # secondes pendant lesquelles une munition vit
G = 9.81
JET = 1.0                # km/s : ce que ses petits jets de gaz froid donnent à toute munition, une seule fois
TOURNER = 24             # s : ce qu'il lui faut alors pour se retourner


class Munition:
    def __init__(self, pieces, sues=(), nom="Munition"):
        self.nom, self.pieces = nom, tuple(pieces)
        for x in self.pieces:
            if x not in OBJETS or OBJETS[x].type != "munition":
                raise Refus(f"« {x} » n'entre pas dans une munition.")
        v = [OBJETS[x].ameliorees(sues) for x in self.pieces]
        self._valeurs = v

        def seul(cle, quoi):
            n = [i for i, x in enumerate(v) if cle in x]
            if len(n) != 1:
                raise Refus(f"Il faut {quoi}, et {'une seule' if quoi.startswith('une') else 'un seul'}.")
            return n[0]
        self.corps = v[seul("places", "un corps")]
        self.moteur = v[seul("poussee", "un moteur")]
        self._charge = seul("degats", "une charge")
        self.nez = [OBJETS[x] for x in self.pieces if "canal" in OBJETS[x].details]
        if not self.nez:
            raise Refus("Sans nez, elle ne trouvera personne.")
        self.prises = prises = sum(x.get("prises", 1) for x in v) - 1
        if prises > self.corps["places"]:
            raise Refus(f"Il faut {prises} places, ce corps en a {self.corps['places']}.")
        self.charge = OBJETS[self.pieces[self._charge]]
        self.ergols = sum(x.get("ergols", 0) for x in v)
        self.masse = sum(x["masse"] for x in v) + self.ergols
        self.tetes = 1 + self._somme("tetes")
        if self.tetes > 1 and "politique" in self.charge.details:
            raise Refus("Une charge politique ne se distribue pas en grappe : personne ne la compterait plus.")

    def _somme(self, cle):
        return sum(x.get(cle, 0) for x in self._valeurs)

    @property
    def acceleration(self):
        """En g, au départ."""
        return round(self.moteur["poussee"] / self.masse / G, 1)

    @property
    def reserve(self):
        """En km/s, comme un drone."""
        return round(self.moteur["ejection"] * log(self.masse / (self.masse - self.ergols)) / 1000, 2)

    @property
    def gaz(self):
        """km/s que ses jets froids lui donnent sans rien allumer."""
        return JET + self._somme("gaz") / 1000

    @property
    def tourner(self):
        """Secondes pour se retourner bout pour bout : plus de gaz, moins de temps."""
        return round(TOURNER / sqrt(self.gaz / JET))

    @property
    def regime(self):
        return self.charge.details.get("politique")

    @property
    def prix(self):
        return sum(OBJETS[x].prix for x in self.pieces)

    @cached_property
    def objet(self):
        """Une arme comme les autres pour le combat, la détection et les drones."""
        vitesse = round(VOL * self.reserve)
        degats = self._valeurs[self._charge]["degats"]
        valeurs = {"degats": round(degats * (1.25 if self.tetes > 1 else 1)), "portee": vitesse * AUTONOMIE, "vol": vitesse, "cadence": 1, "munitions": 1, "chaleur": 3, "masse": self.masse, "kw": 1,
                   "vue": max(x.valeurs["vue"] for x in self.nez) + self._valeurs[self._charge].get("vue", 0), "tetes": self.tetes, "passes": 1 + self._somme("passes"), "acceleration": round(self.acceleration)}
        valeurs |= {k: n for k in ("tri", "pointage", "leurres", "furtif") if (n := self._somme(k))}
        genre = "brouilleur" if self.charge.details["famille"] == "impulsion" else "missile"
        details = {"genre": genre, "famille": self.charge.details["famille"], "sur": "dbs", "chercheur": "+".join(dict.fromkeys(x.details["canal"] for x in self.nez))}
        if self.regime:
            details["politique"] = self.regime
        requis = tuple(dict.fromkeys(g for x in self.pieces for g in OBJETS[x].requis))
        return Objet("+".join(self.pieces), self.nom, "arme", requis, (), "assemblée à bord", valeurs, details)


MODELES = {
    "aiguille": ("Aiguille", ("corps_court", "moteur_poudre", "charge_eclats", "nez_thermique")),
    "limier": ("Limier", ("corps_long", "moteur_liquide", "ergols_munition", "charge_eclats", "nez_thermique", "nez_radar", "cerveau_munition")),
    "sourd": ("Sourd-muet", ("corps_court", "moteur_poudre", "charge_impulsion", "nez_emissions")),
    "gerbe": ("Gerbe", ("corps_long", "moteur_liquide", "ergols_munition", "charge_eclats", "distributeur", "nez_thermique", "fantomes")),
    "burin": ("Burin", ("corps_long", "moteur_liquide", "ergols_munition", "charge_percante", "nez_optique", "cerveau_final", "cerveau_tenace")),
    "ombre": ("Ombre", ("corps_long", "moteur_liquide", "ergols_munition", "charge_percante", "nez_thermique", "peau_munition")),
    "longue_vue": ("Longue vue", ("corps_lourd", "moteur_etage_fusion", "charge_percante", "nez_thermique", "nez_radar", "cerveau_munition", "fantomes", "fantomes")),
    "serment": ("Serment rompu", ("corps_lourd", "moteur_liquide", "ergols_munition", "ergols_munition", "charge_fission_petite", "nez_radar", "nez_thermique", "fantomes")),
}


def modele(id_, sues=()):
    nom, pieces = MODELES[id_]
    return Munition(pieces, sues, nom)


def assemblables(sues, titres=()):
    """Les modèles que ces technologies et ces titres permettent."""
    return [k for k, (_, p) in MODELES.items() if all(OBJETS[x].ouvert(sues) and OBJETS[x].details.get("politique") in (None, *titres) for x in p)]
