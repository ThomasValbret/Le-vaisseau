"""Le catalogue d'objets : lit donnees/*.txt et relie chaque objet à ses technologies.

Une ligne de donnees/ : type | identifiant | nom | technologies | usage [valeurs]

- type : voir TYPES. « X » cite un objet qui existe déjà ailleurs dans le jeu, sous la forme source:identifiant.
- technologies : « a, b/c, +d » veut dire a, et b ou c ; d n'est pas nécessaire, mais l'améliore.
- valeurs : des grandeurs du bord (technologies.catalogue.VAISSEAU, en %), du monde (MONDE, en points),
  d'une personne (chantier.personnel) ou d'un drone (drones.py), selon le type. Un moteur dit son procédé, jamais sa poussée : voir moteurs.py.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from math import atanh, tanh
from pathlib import Path
import re

from technologies.bord import COMPRISE, UTILISEE
from technologies.catalogue import TECHNOS

from . import moteurs

DONNEES = Path(__file__).parent / "donnees"
# type : (nom, prix de base en crédits, composants, heures). Conventions de jeu, multipliées selon le palier.
TYPES = {
    "salle": ("salle du vaisseau", 600, 6, 40), "materiel": ("matériel de salle", 150, 2, 12), "personnel": ("métier", 30, 0, 0), "outil": ("outil personnel", 10, 0, 2),
    "salle_station": ("salle de station", 20000, 100, 2000), "materiel_station": ("matériel de station", 1500, 10, 120),
    "arme": ("arme", 400, 4, 24), "defense": ("défense", 300, 4, 20), "composant": ("composant de drone", 80, 1, 6), "detecteur": ("détecteur", 350, 5, 20), "furtivite": ("furtivité", 300, 3, 24),
    "munition": ("pièce de munition", 25, 1, 3), "existant": ("déjà dans le jeu", 0, 0, 0), "camera": ("caméra", 60, 1, 4),
    "liaison": ("appareil de liaison", 250, 3, 16),
}
LETTRES = dict(zip("SMPOHEADCTFUXKL", TYPES))
GENRES_ARME = ("cinetique", "faisceau", "missile", "essaim", "brouilleur", "intrusion")
GENRES_DEFENSE = ("canon", "laser", "antimissile", "leurre", "bouclier", "blindage", "durcissement", "garde_ia")
SUPPORTS = {"d": "drone", "b": "bord", "s": "station"}
TEXTES = ("dans", "specialite", "place", "genre", "sur", "risque", "canal", "mode", "niveau", "chercheur", "famille", "politique", "support", "procede", "voie")   # valeurs qui ne sont pas des nombres
GAIN_VERSION = 0.08
# Ce qu'une version n'améliore pas : poids, besoins, et ce qui décrit l'objet.
FIXES = {"masse", "kw", "chaleur", "prises", "attaches", "longueur", "g_max", "passagers", "cadence", "portee", "munitions", "signature", "nombre", "vue", "emet", "porte", "emports", "places", "ergols_munition", "tetes", "vol", "champ", "nuit", "fumee", "mur", "watts", "mobile", "intime", "suppose", "lit", "chaud", "etage", "etages", "vif", "duree", "pointe", "gene", "muet", "liens"}
CANAUX = ("thermique", "optique", "radar", "emissions", "sillage", "neutrinos")   # par où l'on se trahit, voir detection.py


def rendement(nombre, premier=GAIN_VERSION):
    """Gain relatif. Chaque apport réduit la marge de progrès sur la même grandeur."""
    return tanh(nombre * atanh(premier))


@dataclass(frozen=True)
class Objet:
    id: str
    nom: str
    type: str
    requis: tuple          # chaque élément est un tuple d'alternatives
    aides: tuple           # technologies qui en font une meilleure version
    usage: str = ""
    valeurs: dict = field(default_factory=dict)
    details: dict = field(default_factory=dict)   # salle où il se pose, spécialité, genre, supports…
    proprietes: dict = field(default_factory=dict)  # grandeur -> aides compatibles

    @property
    def palier(self):
        return max(min(TECHNOS[x].palier for x in g) for g in self.requis)

    @property
    def prix(self):
        base = TYPES[self.type][1]
        return round(base * (1 + self.palier) ** 1.5 * max(1, self.valeurs.get("masse", 0) / 1000)) if base else 0

    @property
    def composants(self):
        return round(TYPES[self.type][2] * (1 + self.palier / 2))

    @property
    def heures(self):
        return round(TYPES[self.type][3] * (1 + self.palier / 2))

    def ouvert(self, sues):
        """Les technologies nécessaires sont-elles toutes dans sues ?"""
        return all(any(x in sues for x in g) for g in self.requis)

    def _variable(self, cle):
        if cle not in self.valeurs:
            return False
        if cle == "portee" and ("canal" in self.details or self.type == "liaison"):
            return True
        if self.type == "furtivite" and cle in CANAUX and self.valeurs[cle] < 0:
            return True
        return cle not in FIXES and self.valeurs[cle] > 0

    def aides_pour(self, cle, sues):
        """Sources d'une grandeur. Le procédé moteur a son propre calcul."""
        if cle != "tenue_g" and not self._variable(cle):
            return ()
        if self.proprietes or cle == "tenue_g" or "procede" in self.details:
            aides = self.proprietes.get(cle, ())
        else:
            # Contrat historique de +technologie sans précision, à l'échelle de l'équipement.
            aides = self.aides
        return tuple(dict.fromkeys(x for x in aides if x in sues))

    def version(self, sues, propriete=None):
        """Numéro indicatif de l'équipement ou d'une propriété, sans quota."""
        if propriete is None:
            return 1 + len(set(self.aides).intersection(sues))
        return 1 + len(self.aides_pour(propriete, sues))

    def ameliorees(self, sues):
        """Les apports se cumulent séparément, avec un seul arrondi par grandeur."""
        return self._calcul(sues, lambda k: rendement(self.version(sues, k) - 1))

    def _calcul(self, sues, gain):
        r = self.valeurs.copy()
        for cle, valeur in self.valeurs.items():
            if self._variable(cle):
                n = round(valeur * (1 + gain(cle)))
                r[cle] = max(-90, n) if valeur < 0 else n
        if "procede" in self.details:
            r.update(_moteur(self.valeurs, self.details, sues))
        return r

    def sur(self, support):
        """L'arme ou la défense se monte-t-elle sur un « drone », le « bord » ou une « station » ?"""
        return any(SUPPORTS[x] == support for x in self.details.get("sur", ""))


def _valeurs(texte):
    nombres, details = {}, {}
    usage, _, codes = texte.partition("[")
    codes, _, reste = codes.partition("]")
    for cle, valeur in re.findall(r"([a-z_]+)=?([+-]?\d+)(?!\S)", codes):
        nombres[cle] = int(valeur)
    for cle in TEXTES:  # « risque=perte de contact » se lit jusqu'au bout de la ligne
        if m := re.search(rf"\b{cle}=([^=\]]+?)(?=\s+[a-z_]+=|$)", codes) or re.search(rf"\b{cle}=([^=]+?)(?=\s+[a-z_]+=|$)", reste):
            details[cle] = m[1].strip()
    return usage.strip(), nombres, details


def _moteur(v, d, sues=()):
    """Ce que le modèle des moteurs dit d'une pièce de cette masse : poussée (N), vitesse du jet (m/s), durée au plus (s), et le courant s'il en faut."""
    r = moteurs.regime(d["procede"], v["masse"] / 1000, sues, v.get("vif", 1))
    return {"poussee": round(r["poussee"], 2 if r["poussee"] < 100 else None), "ejection": round(r["ejection"]), "duree": round(r["duree"])} | ({"kw": round(r["kw"])} if r["kw"] else {})


def _camera(v, d):
    """Ce que lit l'écran du bord. support : « tuile » si un équipement la porte d'origine, sinon celui qu'on a écrit, ou « mur »."""
    voit = ["visible", *(["thermique"] if v.get("chaud") else []), *(["noir"] if v.get("nuit") else [])]
    return {"portee": v["portee"], "angle": v["champ"], "voit": voit, "lit": bool(v.get("lit")), "support": "tuile" if d.get("dans") else d.get("support", "mur")}


def _lire():
    objets = {}
    for fichier in sorted(DONNEES.glob("[0-9]*.txt")):
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if not ligne.strip() or ligne.startswith("#"):
                continue
            lettre, id_, nom, technos, texte = (x.strip() for x in ligne.split("|"))
            if id_ in objets:
                raise ValueError(f"objet en double : {id_}")
            technos = [x.strip() for x in technos.split(",")]
            usage, nombres, details = _valeurs(texte)
            if "procede" in details:
                nombres |= _moteur(nombres, details)
                technos += [f"+{t}" for t in sorted(moteurs.besoins(details["procede"])) if t not in {x.strip("+") for x in technos}]
            if lettre == "K":
                details["camera"] = _camera(nombres, details)
            objets[id_] = [id_, nom, LETTRES[lettre], tuple(tuple(x.split("/")) for x in technos if x[0] != "+"), [x[1:] for x in technos if x[0] == "+"], usage, nombres, details]
    for ligne in (DONNEES / "liens.txt").read_text(encoding="utf-8").splitlines():
        if ligne and not ligne.startswith("#"):
            techno, cibles = (x.strip() for x in ligne.split("|"))
            for id_ in cibles.split(","):
                objets[id_.strip()][4].append(techno)
    fiches = {k: Objet(*v[:4], tuple(dict.fromkeys(v[4])), *v[5:]) for k, v in objets.items()}
    for ligne in (DONNEES / "proprietes.txt").read_text(encoding="utf-8").splitlines():
        if not ligne.strip() or ligne.startswith("#"):
            continue
        ident, champ, sources = (x.strip() for x in ligne.split("|"))
        o = fiches[ident]
        aides = tuple(sources.split())
        if (champ in o.proprietes or not aides or not set(aides) <= set(o.aides)
                or len(set(aides)) != len(aides) or (champ != "tenue_g" and not o._variable(champ))
                or ("procede" in o.details and champ in ("poussee", "ejection"))):
            raise ValueError(f"Amélioration incompatible ou en double : {ligne}")
        o.proprietes[champ] = aides
    for o in fiches.values():
        if o.proprietes and "procede" not in o.details:
            absentes = set(o.aides).difference(*o.proprietes.values())
            if absentes:
                raise ValueError(f"{o.id} : propriété manquante pour {sorted(absentes)}")
    return fiches


OBJETS = _lire()


@lru_cache(maxsize=None)
def de_techno(id_):
    """(objets qu'elle ouvre, objets qu'elle améliore)"""
    return (tuple(k for k, o in OBJETS.items() if any(id_ in g for g in o.requis)), tuple(k for k, o in OBJETS.items() if id_ in o.aides))


def sues(bord, etat=UTILISEE):
    """Les technologies que ce bord connaît au moins à cet état."""
    return {k for k, e in bord.etats.items() if e >= etat}


def permis(id_, titres=()):
    """Une arme politique ne s'obtient ni par le savoir ni par l'argent : il faut un titre, voir societe/. titres : régimes détenus."""
    regime = OBJETS[id_].details.get("politique")
    return regime is None or regime in titres


def accessibles(bord, titres=()):
    """{objet: « fabriquer » ou « acheter »} pour un bord. On ne fabrique que ce que l'on comprend."""
    utilisees, comprises = sues(bord), sues(bord, COMPRISE)
    return {k: "fabriquer" if o.ouvert(comprises) else "acheter" for k, o in OBJETS.items() if not o.type.endswith("station") and o.ouvert(utilisees) and permis(k, titres)}


def fabricables(monde, lieu, titres=()):
    """Ce qu'un lieu sait faire à la date du monde, et a le droit de faire."""
    ici = {k for k in monde.connues if monde.disponible(k, lieu)}
    return [k for k, o in OBJETS.items() if o.ouvert(ici) and permis(k, titres)]


def arme(id_, sues=()):
    """Une arme telle que le combat la lit."""
    o = OBJETS[id_]
    v = o.ameliorees(sues)
    return {"id": id_, "nom": o.nom, "genre": o.details["genre"], **{k: v.get(k, 0) for k in ("degats", "portee", "cadence", "munitions", "chaleur")}}


def defense(id_, sues=(), *, valeurs=None):
    """Une défense telle que le combat la lit. efficacite : sur 1000, contre chaque genre d'arme."""
    o = OBJETS[id_]
    v = o.ameliorees(sues) if valeurs is None else valeurs
    return {"id": id_, "nom": o.nom, "genre": o.details["genre"], "efficacite": {g: min(950, v.get(g, 0)) for g in GENRES_ARME},
            **{k: v.get(k, 0) for k in ("degats", "portee", "cadence", "munitions", "protection")}}


def parade(genre, defenses):
    """Part arrêtée, sur 1000, d'une attaque de ce genre par plusieurs défenses : chacune agit sur ce que les autres laissent passer."""
    reste = 1.0
    for d in defenses:
        reste *= 1 - d["efficacite"].get(genre, 0) / 1000
    return round(1000 * (1 - reste))
