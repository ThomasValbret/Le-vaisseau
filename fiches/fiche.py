"""La fiche d'une pièce : une machine, un meuble, un mur, un sol ou une plaque de blindage.

Le modèle est commun à toutes les pièces du même type. L'exemplaire garde ce qui est arrivé à l'une d'elles :
son usure, sa version, ce que l'on y a changé.
"""
from dataclasses import dataclass, field, replace

GENRES = ("equipement", "structure", "blindage", "objet")
VOIES = ("mise_a_jour", "remplacement", "bidouillage")  # par où une pièce change ; découvrir une technique ne change rien seul


@dataclass(frozen=True)
class Fiche:
    id: str
    nom: str
    genre: str
    fonction: str
    masse: float                    # kg
    volume: float                   # m³ occupés
    contenance: dict = field(default_factory=dict)    # ce qu'elle garde, une fois pleine
    consommation: dict = field(default_factory=dict)  # ce qu'elle use, par heure à plein service
    production: dict = field(default_factory=dict)    # ce qu'elle rend, par heure à plein service
    electricite: float = 0.0        # produite si positive, consommée si négative
    accumule: float = 0.0           # électricité gardée, en unités × heures
    chaleur: float = 0.0            # chaleur dégagée à plein service
    au_local: float = 1.0           # part de cette chaleur qui reste dans la pièce ; un circuit emporte le reste
    evacue: float = 0.0             # chaleur que la pièce rejette au-dehors
    froid: float = -40.0            # °C : en dessous, elle faiblit
    chaud: float = 60.0             # °C : au-dessus, elle faiblit
    resistance: float = 0.0         # part d'un choc absorbée, sur 1000
    transmission: float = 0.0       # W/K que laisse passer un mur ; 0 pour une machine
    tenue: float = 500.0            # surtension supportée, de 0 à 1000
    materiau: str = ""
    exige: tuple = ()               # techniques sans lesquelles on ne la fait pas
    profite: tuple = ()             # techniques qui peuvent l'améliorer
    informatique: bool = False      # se met à jour, et donc se pirate
    propre: dict = field(default_factory=dict)        # caractéristiques liées à sa fonction

    def verifier(self):
        """Les défauts de la fiche, en clair. Une liste vide : elle est complète."""
        r = []
        if self.genre not in GENRES:
            r.append(f"genre inconnu : {self.genre}")
        if not self.fonction:
            r.append("fonction absente")
        if self.masse <= 0 or self.volume <= 0:
            r.append("masse ou volume nul")
        if self.froid >= self.chaud:
            r.append("plage de température vide")
        if not 0 <= self.au_local <= 1:
            r.append("part de chaleur hors de 0 à 1")
        if not 0 <= self.tenue <= 1000 or not 0 <= self.resistance <= 1000:
            r.append("résistance hors de 0 à 1000")
        if min((self.accumule, self.chaleur, self.evacue, self.transmission,
                *self.contenance.values(), *self.consommation.values(), *self.production.values())) < 0:
            r.append("quantité négative")
        return r

    def service(self, temperature):
        """Ce que rend la pièce à cette température : 1 dans sa plage, 0 à vingt degrés au-delà."""
        ecart = max(self.froid - temperature, temperature - self.chaud, 0.0)
        return max(0.0, 1.0 - ecart / 20.0)

    def surtension(self, force):
        """État perdu, sur 1000, quand une surtension de cette force la traverse."""
        return max(0.0, force - self.tenue)

    def modifiee(self, modifs):
        """La fiche de l'exemplaire : le modèle, et ce que ses modifications changent, en pour cent."""
        total = {}
        for m in modifs:
            for k, n in m["effets"].items():
                total[k] = total.get(k, 0) + n
        change, propre = {}, dict(self.propre)
        for k, n in total.items():
            part = max(0.05, 1 + n / 100)
            if k in NOMBRES:
                change[k] = getattr(self, k) * part
            elif isinstance(propre.get(k), (int, float)):
                propre[k] = propre[k] * part
            else:
                for bloc in ("contenance", "consommation", "production"):
                    if k in getattr(self, bloc):
                        change[bloc] = {**change.get(bloc, getattr(self, bloc)), k: getattr(self, bloc)[k] * part}
        return replace(self, propre=propre, **change)


NOMBRES = ("masse", "volume", "electricite", "accumule", "chaleur", "au_local", "evacue", "resistance", "transmission", "tenue")


def modification(voie, effets, par="", jour=0, **plus):
    """Une ligne de l'histoire d'un exemplaire. `effets` : {caractéristique: %}."""
    if voie not in VOIES:
        raise ValueError(f"Voie inconnue : {voie}.")
    if not effets or not all(isinstance(k, str) and isinstance(n, (int, float)) for k, n in effets.items()):
        raise ValueError("Une modification change au moins une caractéristique.")
    return {"voie": voie, "effets": dict(effets), "par": par, "jour": jour, **plus}


def traverser(force, couches):
    """Ce qu'il reste d'un choc derrière des couches (part absorbée sur 1000, épaisseur rapportée à celle de référence).

    Deux plaques l'une sur l'autre valent une plaque deux fois plus épaisse.
    """
    for resistance, epaisseur in couches:
        force *= (1 - min(950, max(0, resistance)) / 1000) ** max(0.0, epaisseur)
    return force


def lire(texte):
    """{section: {id: {champ: valeur}}} : « id | fonction | m³ | froid..chaud | tenue | clé=valeur … »."""
    r, section = {}, None
    for n, ligne in enumerate(texte.splitlines(), 1):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        if ligne.startswith("["):
            section = r.setdefault(ligne.strip("[] "), {})
            continue
        try:
            id_, fonction, volume, plage, tenue, *reste = (x.strip() for x in ligne.split("|"))
            froid, chaud = (float(x) for x in plage.split(".."))
            d = {"fonction": fonction, "volume": float(volume), "froid": froid, "chaud": chaud, "tenue": float(tenue)}
            for mot in (reste[0].split() if reste else ()):
                cle, valeur = mot.split("=", 1)
                d[cle] = _quantites(valeur) if ":" in valeur else float(valeur)
        except ValueError as e:
            raise ValueError(f"ligne {n} illisible : {ligne}") from e
        if section is None or id_ in section:
            raise ValueError(f"ligne {n} : {id_} en double, ou hors d'une section")
        section[id_] = d
    return r


def _quantites(valeur):
    return {k: float(n) for k, n in (x.split(":") for x in valeur.split(","))}
