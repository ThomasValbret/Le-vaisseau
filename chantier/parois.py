"""Parois 3D lues dans le catalogue du chantier.

Une surface porte `coque`, `cloison` ou `pont`. La masse, la résistance,
l'étanchéité et le coût viennent de `contenu.TUILES` et `contenu.MATERIAUX`,
par `vaisseau.recette`. Une paroi partagée entre deux volumes ne compte qu'une fois.
"""

from . import contenu as C
from .spatial3d import Surface
from .vaisseau import FACES, Interdit, decaler, recette

SORTES = ("coque", "cloison", "pont")
STRUCTURE = ("coque", "cloison", "pont", "porte", "sas", "echelle", "chassis")
HABITABLES = ("pont", "porte", "sas")
PAROI_CASE = ("coque", "cloison", "sas")
# Direction du chantier, du volume vers la face.
VERS_FACE = {
    "sol": (0, 0, -1),
    "plafond": (0, 0, 1),
    "nord": (0, 1, 0),
    "sud": (0, -1, 0),
    "ouest": (-1, 0, 0),
    "est": (1, 0, 0),
}


def fiche(sorte, materiau):
    """Masse, résistance, étanchéité et coût d'une tuile de structure."""
    if sorte not in C.TUILES or C.TUILES[sorte]["couche"] != "structure":
        raise Interdit(f"Structure inconnue : {sorte}.")
    if materiau not in C.MATERIAUX:
        raise Interdit(f"Matériau inconnu : {materiau}.")
    tonnes, composants = recette(sorte, materiau)
    tuile, matiere = C.TUILES[sorte], C.MATERIAUX[materiau]
    return {
        "sorte": sorte,
        "materiau": materiau,
        "tonnes": tonnes,
        "composants": composants,
        "masse": (tonnes + composants * 0.5) * 1000,
        "resistance": matiere["resistance"],
        "etanche": bool(tuile.get("etanche")),
        "cout": tonnes * matiere["prix"] + composants * C.PRIX_COMPOSANT,
        "volume": tuile["volume"],
    }


def masse_tuile_kg(sorte, materiau):
    return fiche(sorte, materiau)["masse"]


def voisin(case, normale):
    """Case de l'autre côté de la face. La normale pointe vers l'intérieur du volume."""
    return tuple(case[i] - normale[i] for i in range(3))


def cle_paroi(case, normale):
    """Identifiant d'une paroi physique, indépendant du volume qui la décrit."""
    autre = voisin(case, normale)
    return (case, autre) if case <= autre else (autre, case)


def _cases(plan):
    return plan.cases if hasattr(plan, "cases") else plan


def _type(cell):
    return cell.type if hasattr(cell, "type") else cell["type"]


def _materiau(cell):
    return cell.materiau if hasattr(cell, "materiau") else cell["materiau"]


def _surfaces(cell):
    return cell.surfaces if hasattr(cell, "surfaces") else cell["surfaces"]


def _objets(cell):
    return cell.objets if hasattr(cell, "objets") else cell["objets"]


def _normale(surface):
    n = surface.normale if hasattr(surface, "normale") else surface["normale"]
    return tuple(n)


def _sorte(surface):
    if hasattr(surface, "sorte"):
        return surface.sorte
    return surface.get("sorte", "coque")


def _materiau_surface(surface):
    return surface.materiau if hasattr(surface, "materiau") else surface["materiau"]


def _masse_objet(objet):
    return objet.masse if hasattr(objet, "masse") else objet["masse"]


def surfaces_uniques(plan):
    """Une entrée par paroi physique. Si les deux volumes la décrivent, une seule reste."""
    cases = _cases(plan)
    vues = {}
    for case, cell in cases.items():
        for surface in _surfaces(cell):
            cle = cle_paroi(tuple(case), _normale(surface))
            if cle not in vues:
                vues[cle] = (tuple(case), surface)
    return vues


def _representee_par_case(plan, case, surface):
    """Vrai si une case de structure porte déjà cette paroi."""
    cases = _cases(plan)
    cell = cases[case]
    sorte = _sorte(surface)
    if sorte == "pont" and _type(cell) in HABITABLES + ("echelle",):
        return True
    if _type(cell) in PAROI_CASE:
        return True
    autre = voisin(case, _normale(surface))
    voisine = cases.get(autre)
    return bool(voisine) and _type(voisine) in PAROI_CASE


def _plan_du_chantier(plan):
    """Un plan converti a déjà des cases de coque ou de cloison : les tuiles font foi."""
    return any(_type(cell) in PAROI_CASE for cell in _cases(plan).values())


def masse_enveloppe_inventee_kg(plan):
    """Surfaces de coque sans tuile, par exemple le plafond d'un plan à un étage."""
    if not _plan_du_chantier(plan):
        return 0.0
    total = 0.0
    for case, surface in surfaces_uniques(plan).values():
        if _sorte(surface) != "coque" or _representee_par_case(plan, case, surface):
            continue
        total += masse_tuile_kg("coque", _materiau_surface(surface))
    return total


def masse_structure_kg(plan):
    """Masse sèche de structure et d'objets. Les cases du chantier comptent déjà leurs tuiles."""
    cases = _cases(plan)
    total = 0.0
    chantier = _plan_du_chantier(plan)
    for cell in cases.values():
        if _type(cell) in STRUCTURE:
            total += masse_tuile_kg(_type(cell), _materiau(cell))
        for objet in _objets(cell):
            total += _masse_objet(objet)
    if chantier:
        return total
    for case, surface in surfaces_uniques(plan).values():
        if _representee_par_case(plan, case, surface):
            continue
        sorte = _sorte(surface)
        if sorte == "pont" and _type(cases[case]) in HABITABLES:
            continue
        total += masse_tuile_kg(sorte, _materiau_surface(surface))
    return total


def masses_volume(plan):
    """Masse attribuée à chaque case, pour le centre. Une paroi partagée va au premier volume."""
    cases = _cases(plan)
    poids = {tuple(c): 0.0 for c in cases}
    chantier = _plan_du_chantier(plan)
    for case, cell in cases.items():
        case = tuple(case)
        if _type(cell) in STRUCTURE:
            poids[case] += masse_tuile_kg(_type(cell), _materiau(cell))
        for objet in _objets(cell):
            poids[case] += _masse_objet(objet)
    if chantier:
        return poids
    for case, surface in surfaces_uniques(plan).values():
        if _representee_par_case(plan, case, surface):
            continue
        sorte = _sorte(surface)
        if sorte == "pont" and _type(cases[case]) in HABITABLES:
            continue
        poids[case] += masse_tuile_kg(sorte, _materiau_surface(surface))
    return poids


def origine(plan, pas=2.0):
    poids = masses_volume(plan)
    total = sum(poids.values()) or 1.0
    return tuple(sum(c[i] * pas * poids[c] for c in poids) / total for i in range(3))


def masse_carriere_t(carriere):
    """Tonnes du vaisseau, de la charge et des ergols. Navigation, combat et vol lisent ceci."""
    return carriere.vaisseau.masse() + carriere.charge() + sum(carriere.vaisseau.carburants().values())


def masse_seche_banc(plan, personnes=0, reserves_kg=0.0):
    """Masse sèche d'un plan sans chantier : structure, objets, équipage, réserves."""
    return masse_structure_kg(plan) + 80.0 * personnes + reserves_kg


def marquer(plan, sol=(0, 0, 1)):
    """Donne à chaque surface la sorte du chantier, sans ajouter de seconde coque."""
    cases = _cases(plan)
    for case, cell in cases.items():
        if _type(cell) not in HABITABLES:
            continue
        for surface in _surfaces(cell):
            n = _normale(surface)
            autre = voisin(tuple(case), n)
            voisine = cases.get(autre)
            dehors = voisine is None or _type(voisine) == "exterieur"
            if hasattr(surface, "sorte"):
                if dehors:
                    surface.sorte = "coque"
                elif n in (sol, tuple(-x for x in sol)) or n[2]:
                    surface.sorte = "pont"
                else:
                    surface.sorte = "cloison"
            else:
                surface["sorte"] = "coque" if dehors else ("pont" if n in (sol, tuple(-x for x in sol)) or n[2] else "cloison")
    return plan


def completer_planchers(plan, sol=(0, 0, 1), ouvertures=()):
    """Pose un pont sur chaque volume, sauf si la face est déjà la coque extérieure.

    Les ouvertures sont des couples (case, normale) laissés ouverts, par exemple une trappe.
    """
    cases = _cases(plan)
    ouvertures = {(tuple(c), tuple(n)) for c, n in ouvertures}
    plafond = tuple(-x for x in sol)
    for case, cell in list(cases.items()):
        if _type(cell) not in HABITABLES:
            continue
        case = tuple(case)
        dessous = voisin(case, sol)
        voisine = cases.get(dessous)
        if voisine is None or _type(voisine) == "exterieur":
            continue
        if not hasattr(cell, "surface"):
            continue
        if cell.surface(sol) is None:
            ouverte = (case, sol) in ouvertures or (tuple(dessous), plafond) in ouvertures
            cell.surfaces.append(Surface(sol, cell.materiau, ouverte, sorte="pont"))
        haut = cases.get(tuple(case[i] + sol[i] for i in range(3)))
        if haut and _type(haut) in HABITABLES and haut.surface(plafond) is None:
            ouverte = (case, plafond) in ouvertures or (tuple(case[i] + sol[i] for i in range(3)), sol) in ouvertures
            haut.surfaces.append(Surface(plafond, haut.materiau, ouverte, sorte="pont"))
    return plan


def sorte_pour_face(plan, case, normale):
    cases = _cases(plan)
    autre = voisin(tuple(case), tuple(normale))
    voisine = cases.get(autre)
    if voisine is None or _type(voisine) == "exterieur":
        return "coque"
    if normale[2] != 0:
        return "pont"
    return "cloison"


def case_de_face(c, face):
    """Case de structure qui occupe cette face. Le sol est la case elle-même."""
    if face not in FACES:
        raise Interdit("Faces : " + ", ".join(FACES) + ".")
    if face == "sol":
        return decaler(c, 0, 0, 0)
    dx, dy, dz = VERS_FACE[face]
    return decaler(c, dx, dy, dz)


def _structure(vaisseau, case):
    d = vaisseau.cases.get(case) or vaisseau.cases.get(case[:2] if len(case) == 3 and not case[2] else case)
    return None if not d else d.get("structure")


def commander(carriere, action, case, face, type_=None, materiau=None):
    """Pose, retire ou change la structure d'une face, par le chantier."""
    cible = case_de_face(case, face)
    prevu = carriere.prevu()
    actuelle = _structure(prevu, cible)
    if action == "retirer":
        if not actuelle:
            raise Interdit("Aucune structure sur cette face.")
        if face != "sol" and actuelle["type"] in HABITABLES:
            raise Interdit("Cette face ouvre sur un volume : la paroi occupe la case voisine.")
        dessus = prevu.dessus(cible)
        if dessus and C.TUILES[dessus["type"]]["couche"] != "structure":
            raise Interdit("Un équipement occupe la case : retirez-le d'abord.")
        tuile = carriere.retirer(cible)
        return {"case": cible, "tuile": tuile, "action": "retirer"}
    if action not in ("poser", "changer"):
        raise Interdit("Paroi : poser, retirer ou changer.")
    if type_ not in SORTES:
        raise Interdit("La face reçoit une coque, une cloison ou un pont.")
    if action == "changer" and not actuelle:
        raise Interdit("Aucune structure à changer sur cette face.")
    if face == "sol" and type_ != "pont":
        raise Interdit("Le sol d'un volume est un pont.")
    if face != "sol" and type_ == "pont" and face != "plafond":
        raise Interdit("Un pont se pose au sol ou au plafond.")
    if face != "sol" and actuelle and actuelle["type"] in HABITABLES and type_ != "pont":
        raise Interdit("Cette face ouvre sur un volume : posez la paroi dans la case voisine.")
    resultat = carriere.poser(type_, [cible], materiau)
    return {"case": cible, "action": action, **resultat}
