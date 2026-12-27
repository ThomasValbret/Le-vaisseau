"""Ce que pèse, contient et craint chaque objet : de quoi le porter, le ranger, le perdre dans un incendie.

physique(id) vaut pour les objets du catalogue, les objets personnels de chantier/, les marchandises (rations, sang,
bouteilles) et les matériaux de l'atelier. Une salle, un métier ou un implant ne se rangent pas : None.
Les valeurs écrites sont dans donnees/physique.txt ; le reste se déduit du type.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import ceil

from .catalogue import DONNEES, OBJETS

CATEGORIES = ("vivres", "eau", "medicament", "vetement", "outil", "arme", "explosif", "ergol", "piece", "electronique", "materiau", "vivant", "document", "souvenir", "machine", "dechet")
# conservation : (ce qu'il faut, la soute ordinaire convient-elle ?)
CONSERVATIONS = {
    "ambiant": ("n'importe où à l'abri", True), "sec": ("un endroit sec", True), "froid": ("entre 2 et 8 °C", False), "congele": ("sous -18 °C", False),
    "cryogenique": ("sous -150 °C", False), "vivant": ("de l'air, de la lumière et une température douce", False), "blinde": ("une enceinte blindée", False),
}
DANGERS = ("", "explosif", "toxique", "radioactif")
CRAINTES = ("froid", "chaud", "vide", "eau", "rayons")
USAGES = ("porter", "poser", "monter", "manger", "soigner", "reparer", "bruler", "lire")
CASE = 1500            # litres utiles d'une case de rangement
UNE_PERSONNE, DEUX = 25, 50   # kg que portent sans peine une, puis deux mains ; au-delà, une personne de plus tous les 50 kg


@dataclass(frozen=True)
class Physique:
    id: str
    nom: str
    categorie: str
    conservation: str = "ambiant"
    masse: float = 1       # kg par unité
    litres: float = 1      # encombrement par unité
    inflammable: int = 0   # de 0, rien ne prend, à 100, une étincelle suffit
    danger: str = ""
    usure: int = 0         # jours d'usage pour passer l'état de 1000 à 0 ; 0 : l'usage ne l'use pas
    garde: int = 0         # jours pour passer de 1000 à 0 au mauvais endroit ; 0 : il attend
    craint: tuple = ()
    usages: tuple = ()

    @property
    def mains(self):
        """Mains nécessaires, en pesanteur terrestre : 1, 2, puis deux par personne de plus."""
        if self.masse <= UNE_PERSONNE and self.litres <= 60:
            return 1
        return 2 * max(1, ceil(self.masse / DEUX))

    @property
    def pile(self):
        """Unités dans une case. 0 : il occupe plus d'une case à lui seul, voir cases."""
        return int(CASE // self.litres)

    @property
    def fixations(self):
        """Comment on l'arrime : au casier s'il est petit, en berceau s'il est dangereux ou très lourd, sinon sanglé."""
        if self.danger or self.conservation == "blinde" or self.masse > 500:
            return ("berceau",)
        return ("casier", "sangle") if self.mains == 1 else ("sangle",)

    @property
    def cases(self):
        return max(1, ceil(self.litres / CASE))

    @property
    def soute(self):
        """La soute ordinaire suffit-elle ? Un explosif demande un local à lui."""
        return CONSERVATIONS[self.conservation][1] and self.danger != "explosif"


    # Se lit aussi comme un dictionnaire, grandeurs déduites comprises : p["masse"], p.get("mains"), {**p}.
    def keys(self):
        return (*self.__dataclass_fields__, "mains", "pile", "cases", "fixations", "soute")

    def __getitem__(self, cle):
        if cle not in self.keys():
            raise KeyError(cle)
        return getattr(self, cle)

    def __contains__(self, cle):
        return cle in self.keys()

    def __iter__(self):
        return iter(self.keys())

    def get(self, cle, defaut=None):
        return self[cle] if cle in self else defaut

    def items(self):
        return [(k, self[k]) for k in self.keys()]


# type du catalogue : (catégorie, litres par kg, inflammable, usure, craintes, usage)
DEDUITS = {
    "arme": ("arme", 1.6, 10, 2500, ("eau",), "monter"), "defense": ("arme", 1.8, 10, 2500, ("eau",), "monter"), "composant": ("piece", 1.5, 10, 2000, ("eau",), "monter"),
    "detecteur": ("electronique", 2.2, 10, 3000, ("eau", "rayons"), "monter"), "furtivite": ("piece", 3, 15, 1500, ("chaud",), "monter"), "liaison": ("electronique", 2.2, 10, 3000, ("eau", "rayons"), "monter"), "munition": ("piece", 0.8, 15, 0, ("eau",), "monter"),
}
PAR_TYPE = {"camera": ("electronique", 3000, "poser"), "materiel": ("machine", 3000, "poser"), "outil": ("outil", 1500, "porter"), "materiel_station": ("machine", 6000, "poser"), "marchandise": ("piece", 0, "porter"), "materiau": ("materiau", 0, "reparer")}
ELECTRONIQUES = ("cerveau", "liaison", "yeux", "neurones", "conduite", "nez_", "fantomes", "relais_drone", "garde_numerique", "saut_frequence", "coupe_circuit", "brouilleur", "contre_brouilleur", "voix_", "meneur")


def _deduit(o):
    """Armes, défenses, pièces de drone et de munition : leur masse est déjà au catalogue."""
    categorie, litres, feu, usure, craint, usage = DEDUITS[o.type]
    v, genre = o.valeurs, o.details.get("genre")
    p = Physique(o.id, o.nom, categorie, "ambiant", v["masse"], max(1, round(v["masse"] * litres)), feu, "", usure, 0, craint, (usage,))
    if o.id.startswith(ELECTRONIQUES):
        return replace(p, categorie="electronique", conservation="sec", inflammable=15, craint=("eau", "rayons"))
    if o.id == "neurones_culture" or o.id == "chassis_vivant":
        return replace(p, categorie="vivant", conservation="vivant", garde=6, craint=("froid", "chaud", "rayons"))
    regime = o.details.get("politique")
    if regime in ("nucleaire", "antimatiere"):
        return replace(p, categorie="explosif", conservation="blinde", danger="explosif", inflammable=20, usure=0, craint=("chaud",))
    if "ergols" in v and o.type == "munition":                                    # une munition se range pleine, un réservoir se range vide
        plein = v["masse"] + v["ergols"]
        return replace(p, categorie="explosif", conservation="sec", danger="explosif", inflammable=90, masse=plein, litres=round(plein * 0.8), garde=4000, craint=("chaud", "eau"))
    if genre in ("missile", "essaim", "antimissile") or o.id.startswith(("charge_", "mines", "champ_mines", "blindage_explosif", "bombe", "module_frappe")) and o.id != "charge_intrusion":
        return replace(p, categorie="explosif", conservation="sec", danger="explosif", inflammable=60, usure=0, craint=("chaud", "eau"))
    if "isotope" in o.id or "reacteur" in o.id or o.id == "tuyere_nucleaire":
        return replace(p, conservation="blinde", danger="radioactif", inflammable=0)
    return p


def _lire():
    fiches, section = {}, None
    for o in OBJETS.values():
        if o.type in DEDUITS:
            fiches[o.id] = _deduit(o)
    for ligne in (DONNEES / "physique.txt").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("["):
            section = ligne.strip("[] ")
        elif ligne and not ligne.startswith("#"):
            id_, *nom, kg, litres, feu, reste = (x.strip() for x in ligne.split("|"))
            plus = dict(x.split("=") for x in reste.split())
            categorie, usure, usage = PAR_TYPE[section]
            craint, usages = plus.get("craint", ""), plus.get("usages", usage)
            if id_ in fiches:
                raise ValueError(f"fiche physique en double : {id_}")
            fiches[id_] = Physique(id_, nom[0] if nom else "", plus.get("cat", categorie), plus.get("cons", "ambiant"), float(kg) or 0.2, float(litres), int(feu), plus.get("danger", ""),
                                   int(plus.get("usure", usure)), int(plus.get("garde", 0)), tuple(craint.split(",")) if craint else (), tuple(usages.split(",")))
    return fiches


FICHES = _lire()


@lru_cache(maxsize=None)
def physique(id_):
    """La fiche d'un objet, ou None s'il ne se range pas. « objet:carnet » et « carnet » désignent le même."""
    p = FICHES.get(id_.removeprefix("objet:"))
    if p and not p.nom:
        o = OBJETS.get(id_) or OBJETS.get("objet:" + p.id)
        p = replace(p, nom=o.nom if o else p.id.replace("_", " ").capitalize())
    return p


def abime(p, etat, jours, conserve=True, usage=0.0, subit=()):
    """L'état (0 à 1000) après ces jours. conserve : est-il au bon endroit ? usage : part du temps où il sert. subit : ce qu'il endure, parmi CRAINTES."""
    perte = jours * usage * 1000 / p.usure if p.usure else 0
    if p.garde and not conserve:
        perte += jours * 1000 / p.garde
    perte += jours * 40 * len(set(subit) & set(p.craint))      # vingt-cinq jours de ce qu'il craint le plus le détruisent
    return max(0, round(etat - perte))


def prend_feu(p, chaleur):
    """Chance, sur 1000 et par minute, de s'enflammer. chaleur : de 0, tiède, à 1000, les flammes le touchent."""
    return min(1000, round(p.inflammable * chaleur / 100))


def fumee(p, nombre=1):
    """(chaleur dégagée en mégajoules, toxique ?) si la pile brûle en entier."""
    return round(p.masse * nombre * p.inflammable * 0.3), p.danger == "toxique" or p.categorie in ("electronique", "piece")
