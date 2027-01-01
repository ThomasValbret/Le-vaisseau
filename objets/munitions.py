"""Assembler une munition : un corps, un moteur, une charge, un nez, et ce qui tient encore dedans.

Le même principe qu'un drone, en plus petit : chaque tronçon prend de la place et du poids. Plus de charge, c'est moins de
vitesse ; plus de leurres, moins de charge. Le résultat s'emploie partout où l'on attend une arme du catalogue.

Des étages s'accrochent derrière le corps : chacun brûle, puis se décroche avec son moteur et son enveloppe vides. Rien n'est
multiplié : les moteurs sortent de moteurs.py, et la réserve de vitesse est celle de l'équation de Tsiolkovski, étage par étage.
Pour comparer, un SM-3 IIA de 2026 pèse 1,5 t et atteint 4,5 km/s en partant du sol.
"""

from functools import cached_property
from math import log, sqrt

from .catalogue import OBJETS, Objet
from .drones import Refus

COURSE = 1800            # secondes : le vol qui donne la portée affichée, contre une cible qui suit la même route que le tireur
G = 9.81
FURTIF_MAX = 850         # une peau et une couche de peinture : on ne disparaît jamais tout à fait
JET = 1.0                # km/s : ce que ses petits jets de gaz froid donnent à toute munition, une seule fois
TOURNER = 24             # s : ce qu'il lui faut alors pour se retourner


VEILLE = 4               # jours que tiennent les piles d'une munition ordinaire


class Munition:
    def __init__(self, pieces, sues=(), nom="Munition", *, fabrication=None):
        self.nom, self.pieces = nom, tuple(pieces)
        for x in self.pieces:
            if x not in OBJETS or OBJETS[x].type != "munition":
                raise Refus(f"« {x} » n'entre pas dans une munition.")
        self.fabrication = fabrication
        v = ([OBJETS[x].ameliorees(sues) for x in self.pieces] if fabrication is None else
             [fiche["valeurs"] for _, fiche in zip(self.pieces, fabrication, strict=True)])
        self._valeurs = v

        def seul(cle, quoi):
            n = [i for i, x in enumerate(v) if cle in x and "etage" not in x]
            if len(n) != 1:
                raise Refus(f"Il faut {quoi}, et {'une seule' if quoi.startswith('une') else 'un seul'}.")
            return n[0]
        self.corps = v[seul("places", "un corps")]
        self.moteur = v[seul("poussee", "un moteur")]
        self._charge = seul("degats", "une charge")
        self.nez = [OBJETS[x] for x in self.pieces if "canal" in OBJETS[x].details]
        if not self.nez:
            raise Refus("Sans nez, elle ne trouvera personne.")
        self.prises = prises = sum(x.get("prises", 1) for x in v if "etage" not in x) - 1
        if prises > self.corps["places"]:
            raise Refus(f"Il faut {prises} places, ce corps en a {self.corps['places']}.")
        self.charge = OBJETS[self.pieces[self._charge]]
        derriere = [x for x in v if "etage" in x]
        if len(derriere) > self.corps["etages"]:
            raise Refus(f"Ce corps pousse {self.corps['etages']} étage{'s' if self.corps['etages'] > 1 else ''} au plus, pas {len(derriere)}.")
        self.ergols = sum(x.get("ergols", 0) for x in v if "etage" not in x)      # ceux du dernier étage, qui va jusqu'à la cible
        self.seche = sum(x["masse"] for x in v if "etage" not in x)
        self.masse = sum(x["masse"] + (x["ergols"] if "etage" in x else 0) for x in v) + self.ergols
        self.vol = []                  # [(réserve en km/s, accélération au départ en m/s², vitesse du jet en km/s)], dans l'ordre où cela brûle
        m = self.masse
        for x in sorted(derriere, key=lambda x: -x["masse"] - x["ergols"]) + [{**self.moteur, "ergols": self.ergols}]:
            self.vol.append((x["ejection"] / 1000 * log(m / (m - x["ergols"])), x["poussee"] / m, x["ejection"] / 1000))
            m -= x["ergols"] + x["masse"]
        self.tetes = 1 + self._somme("tetes")
        if self.tetes > 1 and "politique" in self.charge.details:
            raise Refus("Une charge politique ne se distribue pas en grappe : personne ne la compterait plus.")

    def _somme(self, cle):
        return sum(x.get(cle, 0) for x in self._valeurs)

    @property
    def acceleration(self):
        """En g, au départ."""
        g = self.vol[0][1] / G
        return round(g, 1 if g >= 1 else 4)

    @property
    def reserve(self):
        """En km/s, tous étages brûlés, comme un drone."""
        return round(sum(dv for dv, _, _ in self.vol), 2)

    @property
    def gaz(self):
        """km/s que ses jets froids lui donnent sans rien allumer."""
        return JET + self._somme("gaz") / 1000

    @property
    def tourner(self):
        """Secondes pour se retourner bout pour bout : plus de gaz, moins de temps."""
        return round(TOURNER / sqrt(self.gaz / JET))

    @property
    def veille(self):
        """Jours pendant lesquels il attend, éteint, sans se vider ni geler."""
        return VEILLE + self._somme("veille")

    @property
    def regime(self):
        return self.charge.details.get("politique")

    @property
    def prix(self):
        if self.fabrication is not None:
            return sum(f["prix"] for f in self.fabrication)
        return sum(OBJETS[x].prix for x in self.pieces)

    @cached_property
    def objet(self):
        """Une arme comme les autres pour le combat, la détection et les drones."""
        vitesse = round(self.reserve, 1)
        degats = self._valeurs[self._charge]["degats"]
        valeurs = {"degats": round(degats * (1.25 if self.tetes > 1 else 1)), "portee": round(self.reserve * COURSE), "vol": vitesse, "cadence": 1, "munitions": 1, "chaleur": 3, "masse": self.masse, "kw": 1,
                   "vue": max(v["vue"] for k, v in zip(self.pieces, self._valeurs) if "canal" in OBJETS[k].details) + self._valeurs[self._charge].get("vue", 0),
                   "tetes": self.tetes, "passes": 1 + self._somme("passes"), "acceleration": self.acceleration}
        valeurs |= {k: n for k in ("tri", "pointage", "leurres", "furtif") if (n := self._somme(k))}
        if "furtif" in valeurs:
            valeurs["furtif"] = min(FURTIF_MAX, valeurs["furtif"])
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
    "burin": ("Burin", ("corps_long", "moteur_liquide", "ergols_munition", "charge_percante", "nez_optique", "cerveau_final", "cerveau_tenace", "etage_poudre")),
    "ombre": ("Ombre", ("corps_long", "moteur_liquide", "ergols_munition", "charge_percante", "nez_thermique", "peau_munition")),
    "fusee": ("Fusée à deux étages", ("corps_long", "moteur_liquide", "ergols_munition", "charge_eclats", "nez_thermique", "nez_radar", "etage_poudre")),
    "patient": ("Patient", ("corps_long", "moteur_liquide", "ergols_munition", "charge_percante", "nez_thermique", "peau_munition", "jets_froids", "coeur_veille", "etage_liquide")),
    "longue_vue": ("Longue vue", ("corps_lourd", "moteur_etage_fusion", "charge_percante", "nez_thermique", "nez_radar", "cerveau_munition", "fantomes", "fantomes")),
    "serment": ("Serment rompu", ("corps_lourd", "moteur_liquide", "ergols_munition", "ergols_munition", "charge_fission_petite", "nez_radar", "nez_thermique", "fantomes", "etage_poudre", "etage_poudre")),
}


# Le missile de série de 2156 : deux étages à poudre, 1,8 t, 6 km/s. Ce que tout le monde sait faire cette année-là entre dans son enveloppe et sa poudre.
COMMUN = ("ergols_denses", "propergol_solide", "reservoirs_tresses")
SERIE = Munition(("corps_court", "moteur_poudre", "charge_eclats", "nez_thermique", "etage_poudre"), COMMUN, "Missile de série")


def modele(id_, sues=()):
    nom, pieces = MODELES[id_]
    return Munition(pieces, sues, nom)



def contre_de_serie(sues=()):
    """Le stock agrégé défensif utilise provisoirement la recette courte existante.
    Propulsion, masse, encombrement et autonomie ne sont pas inventés au tir.
    """
    return Munition(MODELES["aiguille"][1], sues, "Contre-missile de série")


def assemblables(sues, titres=()):
    """Les modèles que ces technologies et ces titres permettent."""
    return [k for k, (_, p) in MODELES.items() if all(OBJETS[x].ouvert(sues) and OBJETS[x].details.get("politique") in (None, *titres) for x in p)]
