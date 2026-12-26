"""Profil d'espace et adresses de placement.

La résolution est un paramètre de l'espace, pas une constante universelle.
Le profil de construction de Le Vaisseau place au demi-mètre. Les volumes
historiques restent des régions de 2 m : une ancienne case devient 4 × 4 × 4
adresses, pas 64 copies de gaz, de stock ou de structure.

Ce module n'importe ni la carrière, ni le catalogue de *La Parole*, ni Qt.
"""

from itertools import product
from math import ceil, isfinite

PAS_REGION = 2.0
PAS_CONSTRUCTION = 0.5
VERSION_GRILLE = 1


def _fini_positif(valeur, nom):
    valeur = float(valeur)
    if not isfinite(valeur) or valeur <= 0:
        raise ValueError(f"{nom} invalide")
    return valeur


def subdivisions(region_m=PAS_REGION, pas=PAS_CONSTRUCTION):
    """Nombre d'adresses de placement le long d'une arête de région."""
    region_m = _fini_positif(region_m, "Taille de région")
    pas = _fini_positif(pas, "Pas de placement")
    n = region_m / pas
    if abs(n - round(n)) > 1e-9:
        raise ValueError("Le pas de placement doit diviser la région")
    return int(round(n))


def adresse_origine(case, region_m=PAS_REGION, pas=PAS_CONSTRUCTION):
    n = subdivisions(region_m, pas)
    return tuple(int(c) * n for c in case)


def adresses_de_region(case, region_m=PAS_REGION, pas=PAS_CONSTRUCTION):
    """Adresses de placement couvertes par une région, sans créer de matière."""
    n = subdivisions(region_m, pas)
    base = adresse_origine(case, region_m, pas)
    return [tuple(base[i] + d[i] for i in range(3)) for d in product(range(n), repeat=3)]


def region_de_adresse(adresse, region_m=PAS_REGION, pas=PAS_CONSTRUCTION):
    n = subdivisions(region_m, pas)
    return tuple(int(a) // n for a in adresse)


def position_region(case, origine, region_m=PAS_REGION):
    """Centre métrique d'une région. Indépendant du pas de placement."""
    region_m = _fini_positif(region_m, "Taille de région")
    return tuple(float(case[i]) * region_m - float(origine[i]) for i in range(3))


def position_adresse(adresse, origine, pas=PAS_CONSTRUCTION):
    pas = _fini_positif(pas, "Pas de placement")
    return tuple(float(adresse[i]) * pas - float(origine[i]) for i in range(3))


def migrer_profil(plan, pas=PAS_CONSTRUCTION, region_m=None):
    """Passe un plan au profil de placement, sans changer les dimensions métriques.

    Les clés de `plan.cases` restent des régions. Une région absente du stockage
    n'est pas créée. Une région inconnue n'est pas une brèche.
    """
    if region_m is None:
        region_m = float(getattr(plan, "region_m", PAS_REGION) or PAS_REGION)
    pas = _fini_positif(pas, "Pas de placement")
    region_m = _fini_positif(region_m, "Taille de région")
    subdivisions(region_m, pas)
    deja = getattr(plan, "migration_grille", None) or {}
    if deja.get("version") == VERSION_GRILLE and deja.get("pas") == pas and deja.get("region_m") == region_m:
        plan.pas = pas
        plan.region_m = region_m
        return deja
    avant = {
        "cases": len(getattr(plan, "cases", {}) or {}),
        "origine": tuple(getattr(plan, "origine", (0.0, 0.0, 0.0))),
    }
    plan.pas = pas
    plan.region_m = region_m
    fiche = {
        "version": VERSION_GRILLE,
        "pas": pas,
        "region_m": region_m,
        "regions": avant["cases"],
        "adresses_par_region": subdivisions(region_m, pas) ** 3,
        "convention": "adresses de placement, volumes historiques inchangés",
    }
    plan.migration_grille = fiche
    return fiche


def region_chargee(plan, case):
    """Vrai seulement si la région est dans le stockage. L'absence n'est pas le vide."""
    return tuple(case) in getattr(plan, "cases", {})


def etat_region(plan, case):
    """`chargee`, `absente` ou `inconnue`. Une case non chargée n'est pas une brèche."""
    case = tuple(case)
    if case in getattr(plan, "cases", {}):
        return "chargee"
    if getattr(plan, "regions_inconnues", None) and case in plan.regions_inconnues:
        return "inconnue"
    return "absente"


def cellules_emprise(dimensions_m, pas=PAS_CONSTRUCTION):
    """Nombre d'adresses occupées par un objet, selon ses dimensions propres."""
    pas = _fini_positif(pas, "Pas de placement")
    dims = tuple(float(x) for x in dimensions_m)
    if len(dims) != 3 or not all(isfinite(x) and x > 0 for x in dims):
        raise ValueError("Dimensions d'emprise invalides")
    return tuple(max(1, int(ceil(d / pas - 1e-12))) for d in dims)


def adresses_emprise(origine, dimensions_m, pas=PAS_CONSTRUCTION):
    """Adresses couvertes par une instance unique. L'objet n'est pas recopié."""
    nx, ny, nz = cellules_emprise(dimensions_m, pas)
    ox, oy, oz = (int(x) for x in origine)
    return [(ox + i, oy + j, oz + k) for i in range(nx) for j in range(ny) for k in range(nz)]


def cable_occupe_volume(diametre_m, pas=PAS_CONSTRUCTION):
    """Un câble plus fin que le pas n'occupe pas un cube plein."""
    return float(diametre_m) >= float(pas)


def collision_emprises(a, b):
    return bool(set(a) & set(b))


def occupation_possible(existantes, candidate, plein=True):
    """Plusieurs éléments fins peuvent partager une adresse. Un volume plein non."""
    if not plein:
        return True
    pris = set()
    for adresses, occupe_plein in existantes:
        if occupe_plein:
            pris.update(adresses)
    return not (pris & set(candidate))
