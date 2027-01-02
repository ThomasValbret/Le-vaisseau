"""Ce que chaque pièce d'un drone supporte avant de s'arracher ou de casser, en g.

La nature de la pièce donne la base ; son matériau, ses attaches, les technologies et la qualité de fabrication la font varier.
Le drone vaut sa pièce la plus fragile. Le pilote automatique, le délai avant la casse et les dégâts sont dans effort.py.
"""

from zlib import crc32

from technologies.catalogue import TECHNOS

from .catalogue import OBJETS

ECART = 10              # la qualité va de -10 à +10 %
# nature : (g supportés, matériau habituel)
NATURES = {
    "chassis": (25, "aluminium"), "moteur": (25, "alliage_refractaire"), "tuyere": (18, "alliage_refractaire"), "voile": (9, "aluminium"), "reservoir": (15, "aluminium"),
    "reacteur": (14, "acier"), "batterie": (17, "aluminium"), "radiateur": (10, "aluminium"), "gyroscope": (11, "acier"), "cerveau": (28, "aluminium"), "oeil": (12, "aluminium"),
    "antenne": (11, "aluminium"), "blindage": (30, "acier"), "arme": (17, "acier"), "faisceau": (12, "aluminium"), "berceau": (15, "acier"), "cabine": (18, "titane"), "peau": (20, "composite"),
    "machine": (15, "acier"),
}
# matériau : (résistance, prix, technologie)
MATERIAUX = {
    "aluminium": (1.0, 1.0, None), "acier": (1.05, 1.0, None), "titane": (1.2, 1.3, "titane"), "composite": (1.15, 1.25, "composite"), "alliage_refractaire": (1.1, 1.3, "alliage_refractaire"),
    "verre_metallique": (1.3, 1.6, "verre_metallique"), "graphene": (1.4, 2.0, "graphene"), "nanotubes": (1.55, 2.5, "nanotubes"), "carbone_diamant": (1.8, 4.0, "carbone_diamant"),
}
CHASSIS = {"chassis_leger": "composite", "chassis_moyen": "titane", "chassis_lourd": "titane", "chassis_vivant": "composite"}


def nature(id_):
    o = OBJETS[id_]
    v = o.valeurs
    if "charge" in v:
        return "chassis"
    if o.type == "furtivite" or id_.startswith("peau"):
        return "peau"
    if o.type == "arme":
        return "faisceau" if o.details["genre"] in ("faisceau", "brouilleur", "intrusion") else "arme"
    if o.type == "defense":
        return "blindage" if o.details["genre"] in ("blindage", "durcissement") else "machine"
    if "voile" in id_ or id_ == "filet_micro_ondes":
        return "voile"
    if "passagers" in v:
        return "cabine"
    if "gyroscope" in id_:
        return "gyroscope"
    if v.get("poussee") and "couple" not in v:
        return "moteur"
    if "couple" in v:
        return "tuyere"
    for cle, n in (("ergols", "reservoir"), ("evacue", "radiateur"), ("emports", "berceau")):
        if cle in v:
            return n
    if "energie" in v:
        return "reacteur" if v.get("chaleur", 0) >= 200 else "batterie"
    if "canal" in o.details:
        return "oeil"
    if v.get("ia"):
        return "cerveau"
    return "antenne" if "liaison" in v else "blindage" if "blindage" in v else "machine"


def materiau_habituel(id_):
    return CHASSIS.get(id_) or NATURES[nature(id_)][1]


def qualite_de(*adresse):
    """De -10 à +10 : toujours la même pour la même pièce au même endroit."""
    return crc32("|".join(map(str, adresse)).encode()) % (2 * ECART + 1) - ECART


def apport(sues):
    """Ce que les technologies de fixation et de structure ajoutent, en part."""
    return max(-0.5, sum(TECHNOS[x].vaisseau.get("tenue_g", 0) for x in sues if x in TECHNOS and TECHNOS[x].palier) / 100)


def gain_assemblage(nombre):
    """Résorber par moitié les défauts de montage dans la tolérance de fabrication."""
    return ECART / 100 * (1 - 0.5 ** nombre)


def base_g(id_, materiau, gain, resistance_matiere=0):
    """Tenue de la pièce nue, avant charge, appuis, renforts, qualité et usure."""
    return NATURES[nature(id_)][0] * MATERIAUX[materiau][0] * (1 + gain) * (1 + resistance_matiere / 100)


def resistance(id_, sues=(), materiau=None, qualite=0, charge=None, appui=1.0, etat=1000, renfort=0, *, fabrication=None):
    """g que la pièce supporte. charge : kg par attache. appui : part de ses côtés tenue par le châssis. renfort : ossature, en %."""
    if fabrication is None:
        o = OBJETS[id_]
        valeurs = o.valeurs
        n = base_g(id_, materiau or materiau_habituel(id_), gain_assemblage(o.version(sues, "tenue_g", materiau=materiau) - 1))
        structure = apport(sues)
    else:
        valeurs = fabrication["valeurs"]
        n, structure = fabrication["base_g"], fabrication["structure"]
    if "charge" not in valeurs:
        charge = charge if charge is not None else (valeurs.get("masse", 0) + valeurs.get("ergols", 0)) / valeurs.get("prises", 1)
        n *= min(1.25, max(0.65, (200 / max(1, charge)) ** 0.15)) * (0.8 + 0.2 * appui)
    n *= (1 + structure + renfort / 100) * (1 + max(-ECART, min(ECART, qualite)) / 100)
    return round(n * (0.4 + 0.6 * etat / 1000), 1)


def chassis(plan):
    """g que le châssis d'un Plan supporte."""
    return resistance(plan.chassis, plan.sues, plan.materiau, plan.qualite, renfort=_renfort(plan), fabrication=plan.fabrication)


def tenues(plan):
    """g supportés par chaque pièce de plan.actives, dans le même ordre. Aucune ne tient mieux que le châssis qui la porte."""
    fond, renfort, r = chassis(plan), _renfort(plan), []
    for p in plan.actives:
        n = len(p["cases"])
        appui = 1 - sum(len(plan.libres(c)) for c in p["cases"]) / (4 * n)
        r.append(min(fond, resistance(p["id"], plan.sues, p.get("materiau"), p.get("qualite", 0), plan.masse_piece(p) / n, appui, p["etat"], renfort,
                                     fabrication=p.get("fabrication"))))
    return r


def _renfort(plan):
    return sum(plan.mecanique(p).get("solidite", 0) for p in plan.actives)
