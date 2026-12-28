"""Parois 3D lues dans le catalogue du chantier.

Une surface porte `coque`, `cloison` ou `pont`. La masse, la résistance,
l'étanchéité et le coût viennent de `contenu.TUILES` et `contenu.MATERIAUX`,
par `vaisseau.recette`. Une paroi partagée entre deux volumes ne compte qu'une fois.
"""

from objets.physique import physique

from . import contenu as C
from .reseaux import Reseau
from .spatial3d import Surface
from .vaisseau import FACES, Interdit, decaler, recette

SORTES = ("coque", "cloison", "pont")
STRUCTURE = ("coque", "cloison", "pont", "porte", "sas", "echelle", "chassis")
HABITABLES = ("pont", "porte", "sas")
PAROI_CASE = ("coque", "cloison", "sas")
FACE_M2 = 4.0  # une case de 2 m × 2 m
MASSE_PERSONNE_KG = 80.0
MIGRATION = 3
# Épaisseur d'acier équivalente d'une paroi que le passage en volume a créée sans tuile :
# une peau étanche et ses raidisseurs, pas un blindage. Le chantier n'a jamais compté ces
# faces. Les peser comme des tuiles pleines (0,25 m d'acier) ajoutait 1 177,5 t à La Parole,
# sans un newton de plus. Une épaisseur choisie, à régler par l'équilibrage.
# Une tuile posée au chantier garde son volume, donc sa masse.
EPAISSEUR_PAROI = {"coque": 0.025, "cloison": 0.010, "pont": 0.0075}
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
    face = fiche_face(sorte, materiau)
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
        "surface_m2": face["surface_m2"],
        "epaisseur_m": face["epaisseur_m"],
        "masse_surfacique": face["masse_surfacique"],
    }


def fiche_face(sorte, materiau, surface_m2=FACE_M2, epaisseur_m=None):
    """Paroi définie par sa surface, l'épaisseur déjà portée par la tuile, et le matériau.

    `epaisseur_m` remplace l'épaisseur de la tuile, pour une paroi qui n'en est pas une.

    La tuile historique donne un volume pour une face de case. L'épaisseur
    équivalente est ce volume divisé par 4 m² : 0,25 m pour une coque,
    0,10 m pour une cloison, 0,075 m pour un pont. Ce n'est pas une
    épaisseur choisie pour retrouver une masse.
    """
    if sorte not in C.TUILES or C.TUILES[sorte]["couche"] != "structure":
        raise Interdit(f"Structure inconnue : {sorte}.")
    if materiau not in C.MATERIAUX:
        raise Interdit(f"Matériau inconnu : {materiau}.")
    surface_m2 = float(surface_m2)
    if surface_m2 <= 0:
        raise Interdit("Surface de paroi invalide.")
    tuile, matiere = C.TUILES[sorte], C.MATERIAUX[materiau]
    pleine = tuile["volume"] / FACE_M2
    epaisseur = pleine if epaisseur_m is None else float(epaisseur_m)
    if epaisseur <= 0:
        raise Interdit("Épaisseur de paroi invalide.")
    volume = surface_m2 * epaisseur
    tonnes = volume * matiere["densite"]
    composants = tuile.get("composants", 0) * (surface_m2 / FACE_M2) * (epaisseur / pleine)
    return {
        "sorte": sorte,
        "materiau": materiau,
        "surface_m2": surface_m2,
        "epaisseur_m": epaisseur,
        "volume": volume,
        "tonnes": tonnes,
        "composants": composants,
        "masse": (tonnes + composants * 0.5) * 1000,
        "masse_surfacique": (tonnes + composants * 0.5) * 1000 / surface_m2,
        "resistance": matiere["resistance"],
        "etanche": bool(tuile.get("etanche")),
    }


def masse_tuile_kg(sorte, materiau):
    return fiche(sorte, materiau)["masse"]


def masse_face_kg(sorte, materiau, surface_m2=FACE_M2):
    return fiche_face(sorte, materiau, surface_m2)["masse"]


def fiche_paroi(sorte, materiau, surface_m2=FACE_M2):
    """Paroi créée par le passage en volume : une peau, à l'épaisseur de `EPAISSEUR_PAROI`."""
    return fiche_face(sorte, materiau, surface_m2, EPAISSEUR_PAROI.get(sorte))


def masse_paroi_kg(sorte, materiau, surface_m2=FACE_M2):
    return fiche_paroi(sorte, materiau, surface_m2)["masse"]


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


def _blindage_kg(cell):
    return float((cell.blindage_kg if hasattr(cell, "blindage_kg") else cell.get("blindage_kg", 0.0)) or 0.0)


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


def sol_de(plan, case):
    """Normale du sol de cette case. Le nom « sol » et l'axe Z ne décident pas seuls."""
    sols = getattr(plan, "sols", None) or {}
    if tuple(case) in sols:
        return tuple(sols[tuple(case)])
    cases = _cases(plan)
    cell = cases.get(tuple(case)) if hasattr(cases, "get") else None
    if cell is not None:
        for surface in _surfaces(cell):
            if _sorte(surface) == "pont":
                return _normale(surface)
    gens = getattr(plan, "gens", None) or {}
    for personne in gens.values():
        lieu = personne.case if hasattr(personne, "case") else personne.get("case")
        if tuple(lieu) == tuple(case):
            face = personne.face if hasattr(personne, "face") else personne.get("face")
            if face:
                return tuple(face)
    return tuple(getattr(plan, "sol", (0, 0, 1)))


def _tuile_porte_sorte(type_, sorte):
    """Une tuile ne paie que la sorte matérielle qu'elle est vraiment."""
    if sorte == "pont":
        return type_ in HABITABLES + ("echelle",)
    if sorte == "cloison":
        return type_ in ("cloison", "porte", "sas")
    if sorte == "coque":
        return type_ in ("coque", "sas", "chassis")
    return False


def _representee_par_case(plan, case, surface):
    """Vrai seulement si une tuile déjà pesée est le même élément matériel.

    Un plancher historique ne paie pas une coque extérieure. Une paroi
    partagée n'est comptée qu'une fois, du côté de la tuile qui la porte.
    """
    cases = _cases(plan)
    cell = cases[case]
    sorte = _sorte(surface)
    if _tuile_porte_sorte(_type(cell), sorte):
        return True
    voisine = cases.get(voisin(case, _normale(surface)))
    return bool(voisine) and _tuile_porte_sorte(_type(voisine), sorte)


def id_paroi(cle):
    return "|".join(",".join(str(x) for x in case) for case in cle)


def masse_parois_creees_kg(plan):
    """Parois réelles sans tuile, pesées par surface, épaisseur et matériau."""
    total = 0.0
    for case, surface in surfaces_uniques(plan).values():
        if _representee_par_case(plan, case, surface):
            continue
        total += masse_paroi_kg(_sorte(surface), _materiau_surface(surface))
    return total


def masse_enveloppe_inventee_kg(plan):
    """Ancien nom. Les parois créées sans tuile pèsent désormais dans la structure."""
    return masse_parois_creees_kg(plan)


def oublier_masse(plan):
    """Le cache de masse ne survit pas à une tuile, une paroi, une prise ou un plein."""
    if hasattr(plan, "_masse_structure"):
        plan._masse_structure = None
    if hasattr(plan, "_masses_volume"):
        plan._masses_volume = None
    if hasattr(plan, "_masses_volume_cle"):
        plan._masses_volume_cle = None


def _cle_gens(plan):
    gens = getattr(plan, "gens", None) or {}
    cle=tuple(sorted(
        (nom, tuple(personne.case if hasattr(personne, "case") else personne.get("case")))
        for nom, personne in gens.items()
    ))
    masses=getattr(plan,"masses_personnes",{})
    return (cle,tuple(sorted(masses.items()))) if masses else cle


def masse_reseaux_kg(plan):
    reseaux = getattr(plan, "reseaux", None)
    if reseaux is None:
        return 0.0
    return float(reseaux.masse_kg())


def masse_structure_kg(plan):
    """Masse sèche : tuiles de structure, objets, et chaque paroi réelle une seule fois."""
    cache = getattr(plan, "_masse_structure", None)
    if cache is not None:
        return cache
    cases = _cases(plan)
    total = 0.0
    for cell in cases.values():
        if _type(cell) in STRUCTURE:
            total += masse_tuile_kg(_type(cell), _materiau(cell)) + _blindage_kg(cell)
        for objet in _objets(cell):
            total += _masse_objet(objet)
    total += masse_parois_creees_kg(plan)
    total += masse_reseaux_kg(plan)
    if hasattr(plan, "__dict__"):
        plan._masse_structure = total
    return total


def masses_volume(plan):
    """Masse attribuée à chaque case, pour le centre. Une paroi partagée va au premier volume."""
    cle = _cle_gens(plan)
    cache = getattr(plan, "_masses_volume", None)
    if cache is not None and getattr(plan, "_masses_volume_cle", None) == cle:
        return cache
    cases = _cases(plan)
    poids = {tuple(c): 0.0 for c in cases}
    for case, cell in cases.items():
        case = tuple(case)
        if _type(cell) in STRUCTURE:
            poids[case] += masse_tuile_kg(_type(cell), _materiau(cell)) + _blindage_kg(cell)
        for objet in _objets(cell):
            poids[case] += _masse_objet(objet)
    for case, surface in surfaces_uniques(plan).values():
        if _representee_par_case(plan, case, surface):
            continue
        poids[case] += masse_paroi_kg(_sorte(surface), _materiau_surface(surface))
    gens = getattr(plan, "gens", None) or {}
    for nom,personne in gens.items():
        lieu = tuple(personne.case if hasattr(personne, "case") else personne.get("case"))
        if lieu in poids:
            poids[lieu] += getattr(plan,"masses_personnes",{}).get(nom,MASSE_PERSONNE_KG)
    if hasattr(plan, "__dict__"):
        plan._masses_volume = poids
        plan._masses_volume_cle = cle
    return poids


def origine(plan, pas=2.0):
    poids = masses_volume(plan)
    total = sum(poids.values()) or 1.0
    return tuple(sum(c[i] * pas * poids[c] for c in poids) / total for i in range(3))


def ergols_presents_t(carriere):
    """Ergols réellement présents. La fiche dit la capacité ; `vie["reserves"]` dit le reste."""
    reserves = (getattr(carriere, "vie", None) or {}).get("reserves")
    if isinstance(reserves, dict) and "ergols" in reserves:
        reste = reserves.get("ergols") or {}
        return {k: max(0.0, float(v)) for k, v in reste.items()}
    return {k: float(v) for k, v in carriere.vaisseau.carburants().items()}


def _empreinte_materielle(carriere):
    tuiles = tuple(sorted(
        (tuple(c) if isinstance(c, tuple) else c, t.get("type"), t.get("materiau"), t.get("etat"), *(t.get("blindage") or {}).values())
        for c, t in carriere.vaisseau.tuiles()))
    if "prises" in carriere.vie:
        prises = ("presentes", tuple(sorted(
            (str(p.get("case")), str(p.get("face")), p.get("etat", 1000))
            for p in (carriere.vie.get("prises") or []))))
    else:
        prises = ("absentes",)
    cle=(MIGRATION, tuiles, prises, round(float(carriere.charge()), 6), int(carriere.personnes()))
    masse=_masse_familiale(carriere)
    return cle+(round(masse,6),) if masse else cle


def migrer_materiel(carriere, persister=True):
    """Migration matérielle explicite : parois créées, persistées, reproductibles.

    Elle ne dépend pas de l'ouverture du volume ni du client. Une tuile déjà
    pesée reste la masse de sa paroi. Une face sans tuile reçoit la masse de
    sa surface, de `EPAISSEUR_PAROI` et de son matériau.
    Une consultation peut calculer sans écrire la carrière.
    """
    vie = carriere.vie
    empreinte = _empreinte_materielle(carriere)
    deja = vie.get("migration_materielle") or {}
    if deja.get("version") == MIGRATION and deja.get("empreinte") == empreinte:
        return deja
    memoire = getattr(carriere, "_migration_lue", None)
    if not persister and memoire and memoire.get("version") == MIGRATION and memoire.get("empreinte") == empreinte:
        return memoire
    from .plan3d import convertir
    from .spatial3d import Plan3D
    plan_d, _ = convertir(carriere.vaisseau)
    plan = Plan3D.importer(plan_d)
    unifier_parois(plan)
    parois = []
    for cle, (case, surface) in surfaces_uniques(plan).items():
        representee = _representee_par_case(plan, case, surface)
        face = fiche_paroi(_sorte(surface), _materiau_surface(surface))
        parois.append({
            "id": id_paroi(cle),
            "cases": [list(cle[0]), list(cle[1])],
            "sorte": _sorte(surface),
            "materiau": _materiau_surface(surface),
            "surface_m2": face["surface_m2"],
            "epaisseur_m": face["epaisseur_m"],
            "masse_surfacique": face["masse_surfacique"],
            "masse_kg": 0.0 if representee else face["masse"],
            "tuile": representee,
            "etat": surface.etat if hasattr(surface, "etat") else surface.get("etat", 1000),
        })
    phys = physique("guide_fils")
    if phys is None:
        raise ValueError("La masse de la poignée vient de sa fiche.")
    masse_prise = float(phys.masse)
    if "prises" in vie:
        prises_kg = masse_prise * sum(1 for p in (vie.get("prises") or []) if float(p.get("etat", 1000)) >= 300)
    elif vie.get("prises_posees"):
        prises_kg = 0.0
    else:
        prises_kg = masse_prise * sum(1 for _, t in carriere.vaisseau.tuiles() if t["type"] in HABITABLES)
    fiche_m = {
        "version": MIGRATION,
        "empreinte": empreinte,
        "parois": parois,
        "parois_creees_kg": sum(p["masse_kg"] for p in parois),
        "prises_kg": prises_kg,
        "personnes_kg": MASSE_PERSONNE_KG * carriere.personnes()+_masse_familiale(carriere),
    }
    carriere._migration_lue = fiche_m
    if persister:
        vie["migration_materielle"] = fiche_m
        carriere._masse_seche = None
    return fiche_m


def masse_seche_carriere_t(carriere):
    """Masse à sec : tuiles, parois migrées, poignées, charge, personnes. Indépendante du client."""
    cache = getattr(carriere, "_masse_seche", None)
    mig = migrer_materiel(carriere, persister=False)
    cle = (mig["empreinte"], mig["parois_creees_kg"], mig["prises_kg"], mig["personnes_kg"],
           None if not (carriere.vie or {}).get("reseaux") else (carriere.vie["reseaux"].get("suite"),),
           tuple(sorted((k, n) for k, n in carriere.vaisseau.effets.items() if k.endswith(("masse", ".densite")))))   # une technologie posée allège sans changer une tuile
    if cache and cache[0] == cle:
        return cache[1]
    reseaux_kg = 0.0
    plan = getattr(getattr(carriere, "bord3d", None), "plan", None)
    if plan is not None:
        reseaux_kg = masse_reseaux_kg(plan)
    elif (carriere.vie or {}).get("reseaux"):
        reseaux_kg = Reseau.importer(carriere.vie["reseaux"]).masse_kg()
    seche = (carriere.vaisseau.masse() + mig["parois_creees_kg"] / 1000.0 + mig["prises_kg"] / 1000.0
             + float(carriere.charge()) + mig["personnes_kg"] / 1000.0 + reseaux_kg / 1000.0)
    carriere._masse_seche = (cle, seche)
    return seche


def masse_carriere_t(carriere):
    """Masse sèche plus les ergols réellement présents. Les ergols se relisent sans repeser la coque."""
    return masse_seche_carriere_t(carriere) + sum(ergols_presents_t(carriere).values())


def unifier_parois(plan):
    """Une paroi physique, un état. Les deux faces référencent le même enregistrement."""
    registre = {}
    cases = _cases(plan)
    for case, cell in cases.items():
        for surface in _surfaces(cell):
            cle = cle_paroi(tuple(case), _normale(surface))
            pid = id_paroi(cle)
            if hasattr(surface, "paroi"):
                surface.paroi = pid
            else:
                surface["paroi"] = pid
            if pid not in registre:
                registre[pid] = {
                    "id": pid,
                    "sorte": _sorte(surface),
                    "materiau": _materiau_surface(surface),
                    "etat": surface.etat if hasattr(surface, "etat") else surface.get("etat", 1000),
                    "ouverture": surface.ouverture if hasattr(surface, "ouverture") else surface.get("ouverture", False),
                }
    for case, cell in cases.items():
        for surface in _surfaces(cell):
            pid = surface.paroi if hasattr(surface, "paroi") else surface.get("paroi")
            rec = registre.get(pid)
            if not rec:
                continue
            if hasattr(surface, "etat"):
                surface.etat = rec["etat"]
                surface.materiau = rec["materiau"]
                surface.ouverture = rec["ouverture"]
                surface.sorte = rec["sorte"]
            else:
                surface["etat"] = rec["etat"]
                surface["materiau"] = rec["materiau"]
                surface["ouverture"] = rec["ouverture"]
                surface["sorte"] = rec["sorte"]
    if hasattr(plan, "parois"):
        plan.parois = registre
    oublier_masse(plan)
    return registre


def appliquer_etat_paroi(plan, case, normale, etat=None, ouverture=None):
    """Écrit l'état unique de la paroi, des deux côtés s'ils existent."""
    unifier_parois(plan)
    pid = id_paroi(cle_paroi(tuple(case), tuple(normale)))
    rec = getattr(plan, "parois", {}).get(pid)
    if rec is None:
        return None
    if etat is not None:
        rec["etat"] = etat
    if ouverture is not None:
        rec["ouverture"] = ouverture
    cases = _cases(plan)
    for cell in cases.values():
        for surface in _surfaces(cell):
            autre = surface.paroi if hasattr(surface, "paroi") else surface.get("paroi")
            if autre != pid:
                continue
            if hasattr(surface, "etat"):
                surface.etat = rec["etat"]
                surface.ouverture = rec["ouverture"]
            else:
                surface["etat"] = rec["etat"]
                surface["ouverture"] = rec["ouverture"]
    oublier_masse(plan)
    return rec


def centre_vol(plan):
    """Centre de masse dans le repère du vol. Une paroi partagée n'est pesée qu'une fois."""
    o = origine(plan)
    origine_plan = getattr(plan, "origine", (0.0, 0.0, 0.0))
    return tuple(o[i] - origine_plan[i] for i in range(3))


def masse_seche_banc(plan, personnes=0, reserves_kg=0.0):
    """Masse sèche d'un plan sans chantier : structure, objets, équipage, réserves."""
    return masse_structure_kg(plan) + MASSE_PERSONNE_KG * personnes + reserves_kg


def marquer(plan, sol=None):
    """Donne à chaque surface la sorte du chantier, sans ajouter de seconde coque."""
    cases = _cases(plan)
    for case, cell in cases.items():
        if _type(cell) not in HABITABLES:
            continue
        plancher = tuple(sol) if sol is not None else sol_de(plan, case)
        plafond = tuple(-x for x in plancher)
        for surface in _surfaces(cell):
            n = _normale(surface)
            autre = voisin(tuple(case), n)
            voisine = cases.get(autre)
            dehors = voisine is None or _type(voisine) == "exterieur"
            sorte = "coque" if dehors else ("pont" if n in (plancher, plafond) else "cloison")
            if hasattr(surface, "sorte"):
                surface.sorte = sorte
            else:
                surface["sorte"] = sorte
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
    """La sorte suit le voisinage : vide, volume voisin, ouverture. L'axe Z ne décide pas."""
    cases = _cases(plan)
    normale = tuple(normale)
    autre = voisin(tuple(case), normale)
    voisine = cases.get(autre)
    if voisine is None or _type(voisine) == "exterieur":
        return "coque"
    plancher = sol_de(plan, case)
    if normale == plancher or normale == tuple(-x for x in plancher):
        return "pont"
    return "cloison"


def _dessous_chantier(vaisseau, case):
    """Case sous le sol, dans le repère du chantier. Une tour monte selon son axe."""
    c = tuple(case) if not isinstance(case, str) else case
    if isinstance(c, tuple) and len(c) == 2:
        c = (*c, 0)
    if vaisseau.axe[2]:
        return decaler(c, -1, 0, 0)
    return decaler(c, 0, 0, -1)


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
    if face == "sol" and type_ == "cloison":
        raise Interdit("Le sol d'un volume est un pont, ou une coque s'il donne sur le vide.")
    if face == "sol" and type_ == "coque":
        dessous = _dessous_chantier(carriere.vaisseau, case)
        if dessous in prevu.cases:
            raise Interdit("Ce sol ouvre sur un volume : posez un pont.")
    if face != "sol" and type_ == "pont" and face != "plafond":
        raise Interdit("Un pont se pose au sol ou au plafond.")
    if face != "sol" and actuelle and actuelle["type"] in HABITABLES and type_ != "pont":
        raise Interdit("Cette face ouvre sur un volume : posez la paroi dans la case voisine.")
    resultat = carriere.poser(type_, [cible], materiau)
    return {"case": cible, "action": action, **resultat}


def _masse_familiale(c):
    from . import familles as FAM
    return FAM.masse_dependants(c)+FAM.masse_grossesses(c)-MASSE_PERSONNE_KG*len(FAM.presents(c))
