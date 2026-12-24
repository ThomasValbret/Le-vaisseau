"""Le système solaire d'une partie : les vrais astres, et des petits corps tirés au sort.

Rien ici ne change pendant la partie. Les gisements réels sont connus du programme, pas des
organisations : elles ne disposent que de ce qui a été prospecté, et de ce que l'on en dit.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from random import Random

EXTRAITS = ("métaux", "eau", "azote", "carburant")


@dataclass(frozen=True)
class Corps:
    id: str
    nom: str
    genre: str          # planète, lune, naine, astéroïde, comète
    region: str         # le lieu de catalogue.LIEUX auquel il est rattaché
    ua: float           # distance au Soleil
    rayon: float        # kilomètres
    g: float            # pesanteur, Terre = 1
    t: int              # température moyenne au sol, en degrés
    pression: float     # bars
    radiation: int      # de 0 (Terre) à 100 (Io)
    glace: int          # de 0 à 100
    traits: tuple = ()  # laves, vivant (une vie y est possible), nuages
    gisements: dict = field(default_factory=dict, hash=False)  # ressource : richesse réelle, de 0 à 100

    @property
    def soleil(self):
        return 1 / self.ua ** 2


# id | nom | genre | région | ua | rayon | g | température | pression | radiation | glace | traits | gisements
REELS = """
mercure | Mercure | planète | Vénus | 0.39 | 2440 | 0.38 | 167 | 0 | 45 | 15 | laves | métaux=85 eau=20
venus | Vénus | planète | Vénus | 0.72 | 6052 | 0.90 | 464 | 92 | 2 | 0 | nuages | azote=60 métaux=20
terre | la Terre | planète | Terre | 1 | 6371 | 1 | 15 | 1 | 0 | 5 | vivant | métaux=25 eau=100 azote=100 carburant=20
lune | la Lune | lune | Lune | 1 | 1737 | 0.17 | -20 | 0 | 25 | 20 | laves | métaux=40 eau=22 carburant=60
mars | Mars | planète | Mars | 1.52 | 3390 | 0.38 | -63 | 0.006 | 18 | 35 | laves vivant | métaux=45 eau=45 azote=6
phobos | Phobos | lune | Mars | 1.52 | 11 | 0.0006 | -40 | 0 | 25 | 5 | | métaux=20
deimos | Déimos | lune | Mars | 1.52 | 6 | 0.0003 | -40 | 0 | 25 | 5 | | métaux=15
ceres | Cérès | naine | Ceinture | 2.77 | 473 | 0.029 | -105 | 0 | 28 | 80 | vivant | métaux=30 eau=90 azote=20
vesta | Vesta | astéroïde | Ceinture | 2.36 | 263 | 0.025 | -95 | 0 | 28 | 3 | | métaux=65
pallas | Pallas | astéroïde | Ceinture | 2.77 | 256 | 0.021 | -110 | 0 | 28 | 20 | | métaux=40 eau=30
hygie | Hygie | astéroïde | Ceinture | 3.14 | 217 | 0.009 | -110 | 0 | 28 | 55 | | eau=65 azote=22
psyche | Psyché | astéroïde | Ceinture | 2.92 | 111 | 0.015 | -110 | 0 | 28 | 0 | | métaux=95
io | Io | lune | Confins | 5.2 | 1822 | 0.18 | -130 | 0 | 100 | 0 | laves | métaux=40
europe | Europe | lune | Confins | 5.2 | 1561 | 0.13 | -160 | 0 | 88 | 95 | vivant | eau=98
ganymede | Ganymède | lune | Confins | 5.2 | 2634 | 0.15 | -160 | 0 | 50 | 80 | vivant | eau=90 métaux=15
callisto | Callisto | lune | Confins | 5.2 | 2410 | 0.13 | -140 | 0 | 15 | 75 | | eau=88 métaux=15
titan | Titan | lune | Confins | 9.58 | 2575 | 0.14 | -179 | 1.45 | 3 | 70 | vivant | carburant=98 azote=95 eau=75
encelade | Encelade | lune | Confins | 9.58 | 252 | 0.011 | -198 | 0 | 12 | 98 | vivant | eau=98
rhea | Rhéa | lune | Confins | 9.58 | 764 | 0.027 | -190 | 0 | 14 | 90 | | eau=92
japet | Japet | lune | Confins | 9.58 | 735 | 0.023 | -175 | 0 | 14 | 85 | | eau=88
titania | Titania | lune | Confins | 19.2 | 789 | 0.039 | -203 | 0 | 16 | 70 | | eau=75
oberon | Obéron | lune | Confins | 19.2 | 761 | 0.035 | -200 | 0 | 16 | 70 | | eau=75
triton | Triton | lune | Confins | 30.1 | 1353 | 0.079 | -235 | 0 | 16 | 80 | | azote=95 eau=70
pluton | Pluton | naine | Confins | 39.5 | 1188 | 0.063 | -229 | 0 | 20 | 85 | | azote=95 eau=70
"""
NOMS = ("Adria", "Baïkal", "Calypso", "Dione-la-Petite", "Elpis", "Fjord", "Garance", "Hécube", "Ixion", "Jonque", "Kalliste", "Lyre", "Mélusine", "Nausicaa", "Ondine", "Pirogue", "Quetzal", "Roxane",
        "Sirocco", "Tamaris", "Ulysse", "Vigie", "Wakan", "Xanthe", "Yamina", "Zéphyr", "Amarante", "Boréale", "Cendre", "Dakini", "Ébène", "Falaise", "Goémon", "Harmattan", "Isba", "Jade", "Kora", "Lagune",
        "Mistral", "Nacre", "Oriflamme", "Palabre", "Querelle", "Ressac", "Solstice", "Toundra", "Utopia", "Verveine", "Yourte", "Zibeline")
# composition : (part de la Ceinture, rayon le plus grand en km, glace, gisements possibles)
CLASSES = {"C": (55, 90, (30, 75), {"eau": (35, 80), "azote": (5, 30), "métaux": (5, 25)}), "S": (32, 70, (0, 10), {"métaux": (25, 60), "eau": (0, 10)}), "M": (13, 45, (0, 2), {"métaux": (60, 95)})}
PETITS = {"Ceinture": 46, "Lune": 12, "Confins": 14}  # la Ceinture, les géocroiseurs, puis troyens et centaures


def _lire():
    for ligne in REELS.strip().splitlines():
        x = [c.strip() for c in ligne.split("|")]
        mines = {k: int(v) for k, v in (c.split("=") for c in x[12].split())}
        yield Corps(x[0], x[1], x[2], x[3], float(x[4]), float(x[5]), float(x[6]), int(x[7]), float(x[8]), int(x[9]), int(x[10]), tuple(x[11].split()), mines)


@lru_cache(maxsize=16)
def generer(graine):
    """{identifiant: Corps}. Les grands astres sont vrais ; seuls leurs gisements varient un peu."""
    r, corps = Random(f"systeme|{graine}"), {}
    for c in _lire():
        mines = {k: v if c.id == "terre" else max(1, min(99, round(v + r.gauss(0, 7)))) for k, v in c.gisements.items()}
        corps[c.id] = Corps(*(getattr(c, k) for k in ("id", "nom", "genre", "region", "ua", "rayon", "g", "t", "pression", "radiation", "glace", "traits")), mines)
    noms = r.sample(NOMS, len(NOMS))
    for region, combien in PETITS.items():
        for i in range(combien):
            classe = r.choices(list(CLASSES), [x[0] for x in CLASSES.values()])[0]
            _, grand, glace, mines = CLASSES[classe]
            ua = {"Ceinture": r.uniform(2.1, 3.3), "Lune": r.uniform(0.9, 1.4), "Confins": r.choice((5.2, 5.2, r.uniform(8, 25)))}[region]
            glace = r.randint(60, 95) if region == "Confins" else r.randint(*glace)
            mines = {"eau": glace, "azote": r.randint(5, 40)} if region == "Confins" else {k: r.randint(*v) for k, v in mines.items()}
            rayon = min(grand, 0.4 * r.paretovariate(0.9)) * (0.03 if region == "Lune" else 1)  # beaucoup de petits, très peu de gros
            id_ = f"{region[:2].lower()}{i}"
            nom = noms.pop() if noms and rayon > (0.02 if region == "Lune" else 1) else f"{2030 + r.randrange(120)} {r.choice('ABCDEFGHJKLMNOP')}{r.choice('ABCDEFGHJKLMNOP')}{r.randint(1, 99)}"
            genre = "comète" if region == "Confins" and glace > 85 else "astéroïde"
            corps[id_] = Corps(id_, nom, genre, region, round(ua, 2), round(rayon, 2), round(rayon * 0.00006, 6), round(278 / ua ** 0.5 - 273), 0, 28, glace, (), mines)
    return corps


def lieu(corps, nature=""):
    """« sur Mars », « à Lyre », « autour de Titan » pour ce qui tourne sans s'y poser."""
    n = corps.nom
    if nature in ("anneau", "orbitale") and corps.rayon >= 100:
        return f"autour {"d'" if n[0] in "AEÉHIO" else "de "}{n}"
    if corps.id == "terre":
        return "sur Terre"
    return f"sur {n}" if corps.genre in ("planète", "lune", "naine") else f"dans {n}" if corps.rayon >= 100 else f"à {n}"
