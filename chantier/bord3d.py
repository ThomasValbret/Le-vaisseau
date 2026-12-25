"""Liaison entre la carrière et le moteur physique 3D.

`Carriere` tient le monde, la carrière, les personnes, les stocks et les quarts.
`Simulation3D` tient le plan, l'air, l'énergie, la chaleur, le feu, les portes et le vol.
Une seule valeur pour chaque stock : les piles de `objets_bord` et la cale de la carrière.
Les compteurs de faim restent ceux de `besoins` et `repas`.
"""

from . import gravite as GR
from . import objets_bord as OB
from . import pesanteur as PS
from . import plan3d as P3
from . import quarts as Q
from math import cos, radians, sin

from .spatial3d import AXES, G, Personne, Plan3D, Vol3D, add, cross, mul, norme, sub
from .simulation3d import Simulation3D

PAS_CALME = 300.0  # secondes : hors incendie et fuite, un pas de cinq minutes de jeu


def coupe_du_pont(plan):
    """Coupe qui montre un pont, pas une tranche vide de la coque.

    Après conversion, une coque couchée n'a qu'un plan en z, et une tour range
    ses étages sur x. On prend le pont où le plus de cases sont praticables.
    Renvoie (angle de la normale, niveau).
    """
    bornes = plan.bornes()
    spans = [hi - lo for lo, hi in bornes]
    if spans[2] == 0:
        indice, angle = 2, 4
    elif spans[0] <= spans[1] and spans[0] <= spans[2]:
        indice, angle = 0, 0
    else:
        indice, angle = 2, 4
    accessibles = [c for c, cell in plan.cases.items() if cell.accessible] or list(plan.cases)
    par = {}
    for c in accessibles:
        par[c[indice]] = par.get(c[indice], 0) + 1
    if not par:
        lo, hi = bornes[indice]
        return angle, max(lo, min(0, hi))
    milieu = (min(par) + max(par)) / 2
    niveau = max(par, key=lambda n: (par[n], -abs(n - milieu)))
    return angle, niveau


def correspondance(v, tours=None):
    """Case du chantier -> case du moteur, dans le même ordre que `plan3d.convertir`."""
    b = P3._Plan(v)
    t = v.tambours[0] if v.tambours else None
    if t and tours is not None:
        t = dict(t, tours_minute=tours, g=PS.g_rotation(t["rayon"], tours))
    if t and t["tours_minute"]:
        b.anneau(t)
    ref = getattr(b, "ref", (0, 0))
    return {c: b.case(c, ref) for c in v.cases}


def _quarts(c):
    """Les quarts, s'ils tiennent déjà le bord. Les ouvrir ici passerait la carrière au temps continu."""
    return c.vie.get("quarts")


def _gens(c):
    q = _quarts(c)
    if not q:
        return []
    bottes = PS.bottes(c)
    gens = []
    for nom in (*c.equipage, c.capitaine["nom"]):
        g = q["gens"].get(nom)
        if not g:
            continue
        gens.append({"nom": nom, "case": g["case"], "bottes": bottes})
    connus = {x["nom"] for x in gens}
    for nom, g in q["gens"].items():
        if nom not in connus:
            gens.append({"nom": nom, "case": g["case"], "bottes": bottes})
    return gens


def _stocks(c):
    if _quarts(c):
        stocks = {k: float(OB.nombre(c, k)) for k in ("rations", "medicaments", "composants", "extincteur", "outils")}
    else:
        d = OB.dotation(c)
        stocks = {k: float(d.get(k, 0)) for k in ("rations", "medicaments", "composants", "extincteur", "outils")}
    stocks["eau"] = max(0.0, float(c.vaisseau.somme("eau") or 0) + 40.0 * (len(c.equipage) + 1))
    stocks["air"] = 80.0
    return stocks


def _vol(c, plan):
    bilan = c.vaisseau.bilan(c.charge(), c.personnes())
    ergols = {k: max(0.0, float(v) * 1000) for k, v in bilan["carburants"].items()}
    masse = max(1.0, float(bilan["masse"]) * 1000)
    seche = max(1.0, masse - sum(ergols.values()))
    xs = [c3[0] for c3 in plan.cases] or [0]
    ys = [c3[1] for c3 in plan.cases] or [0]
    zs = [c3[2] for c3 in plan.cases] or [0]
    dx, dy, dz = ((max(a) - min(a) + 1) * 2 for a in (xs, ys, zs))
    inertie = tuple(max(1.0, seche * d / 12) for d in (dy * dy + dz * dz, dx * dx + dz * dz, dx * dx + dy * dy))
    return Vol3D(seche, ergols, inertie)


PROTOTYPE = {"pont": "fixe", "arrime": "sanglee", "renforce": "renforcee", "haute_g": "integrale"}


def _accorder_montages(c, plan):
    """Le garant de départ vit en apesanteur : ses équipements sont sanglés, comme le prévoit son aménagement."""
    for cell in plan.cases.values():
        for o in cell.objets:
            o.variante = PROTOTYPE.get(o.variante, o.variante)
            if GR.actif(c) and o.variante == "fixe" and c.technos.get("sangles_poches"):
                o.variante = "sanglee"


def reconstruire(c, tours=None):
    """Ouvre ou rouvre le bord 3D à partir du vaisseau et des gens de la carrière."""
    plan_d, _jets = P3.convertir(c.vaisseau, _gens(c), tours=tours)
    plan = Plan3D.importer(plan_d)
    _accorder_montages(c, plan)
    vol = _vol(c, plan)
    sim = Simulation3D(plan, vol, _stocks(c))
    sim.besoins_externes = True
    sim.pas_max = PAS_CALME
    _ouvrir_portes_interieures(sim)
    c.bord3d = sim
    c.cases3d = correspondance(c.vaisseau, tours=tours)
    c.cases_chantier = {tuple(p): tuple(k) if isinstance(k, tuple) else k for k, p in c.cases3d.items()}
    brancher(c)
    synchroniser(c)
    return sim


def _ouvrir_portes_interieures(sim):
    """Dans la carrière, une porte de coursive est un passage. Le sas reste fermé tant qu'il donne sur le vide."""
    for case, cell in sim.plan.cases.items():
        if case not in sim.portes or cell.type != "porte":
            continue
        try:
            sim.porte(case, True)
        except ValueError:
            pass


def ouvrir(c, sauve=None):
    """Reprend une simulation enregistrée, ou en construit une."""
    if sauve:
        try:
            sim = Simulation3D.importer(sauve)
            sim.besoins_externes = True
            sim.pas_max = PAS_CALME
            c.bord3d = sim
            c.cases3d = correspondance(c.vaisseau)
            c.cases_chantier = {tuple(p): k for k, p in c.cases3d.items()}
            brancher(c)
            synchroniser(c)
            return sim
        except (KeyError, TypeError, ValueError):
            pass
    return reconstruire(c)


PILES = ("rations", "medicaments", "composants", "extincteur", "outils", "combinaison", "livres", "tissus", "dechets")


def brancher(c):
    """Le moteur 3D prélève les piles de la carrière, pas un second stock."""
    sim = c.bord3d
    sim.prendre_carriere = lambda k, n: _prendre_carriere(c, k, n)
    sim.apres_colmater = lambda case, n: _colmater_carriere(c, case, n)


def _prendre_carriere(c, k, n):
    sim = c.bord3d
    n = max(0.0, float(n))
    if k not in PILES or not _quarts(c):
        eu = min(sim.stock(k), n)
        sim.stocks[k] = sim.stock(k) - eu
        return eu
    q = c.vie["quarts"]
    acc = q.setdefault("prelevements3d", {})
    dispo = float(OB.nombre(c, k)) - float(acc.get(k, 0.0))
    eu = min(max(0.0, dispo), n)
    acc[k] = float(acc.get(k, 0.0)) + eu
    while acc[k] >= 1 and OB.nombre(c, k):
        case = getattr(sim, "case_prelevement", None)
        if case is not None:
            OB.prendre_case(c, k, 1, case)
        else:
            OB.consommer(c, k, 1)
        acc[k] -= 1
    sim.stocks[k] = max(0.0, float(OB.nombre(c, k)) - float(acc.get(k, 0.0)))
    return eu


def _colmater_carriere(c, case3d, normale):
    """Le colmatage 3D remet aussi la tuile de la carrière."""
    inverse = getattr(c, "cases_chantier", {})
    q = add(tuple(case3d), tuple(-x for x in normale))
    c.bord3d.case_prelevement = inverse.get(q) or inverse.get(tuple(case3d))
    for p in (tuple(case3d), q):
        k = inverse.get(p)
        if k is None:
            continue
        for tuile in (c.vaisseau.cases.get(k) or {}).values():
            if tuile:
                tuile["etat"] = 1000
    c.bord3d.case_prelevement = None


def case_volume(c, case):
    """Case 3D d'une case du chantier, sans repli vers une case voisine."""
    if getattr(c, "bord3d", None) is None:
        return None
    if not getattr(c, "cases3d", None) or set(c.cases3d) != set(c.vaisseau.cases):
        c.cases3d = correspondance(c.vaisseau)
        c.cases_chantier = {tuple(p): k for k, p in c.cases3d.items()}
    case = tuple(case)
    if len(case) == 2:
        case = (*case, 0)
    return c.cases3d.get(case) or c.cases3d.get(tuple(case[:2]))


def pas_volume(c, case):
    """Cases du chantier joignables d'un pas, selon les ouvertures du volume 3D."""
    p = case_volume(c, case)
    sim = getattr(c, "bord3d", None)
    if p is None or sim is None:
        return None
    inverse = getattr(c, "cases_chantier", {})
    voisines = []
    urgence = not sim.respirable(p)
    for d in AXES:
        q = add(p, d)
        if q not in sim.plan.cases:
            continue
        if (p in sim.portes and not sim.portes[p]) or (q in sim.portes and not sim.portes[q]):
            continue
        if not sim._pas_possible(p, q, urgence):
            continue
        k = inverse.get(tuple(q))
        if k is not None:
            voisines.append(k)
    return voisines


def _case_volume(c, case):
    """Case 3D d'une case du chantier, ou la case accessible la plus proche."""
    case = tuple(case)
    if len(case) == 2:
        case = (*case, 0)
    p = c.cases3d.get(case) or c.cases3d.get(tuple(case[:2]))
    sim = c.bord3d
    if p in sim.plan.cases and sim.plan.cases[p].accessible:
        return p
    if p is None:
        return None
    proches = [q for q, cell in sim.plan.cases.items() if cell.accessible]
    if not proches:
        return p if p in sim.plan.cases else None
    return min(proches, key=lambda q: (abs(q[0] - p[0]) + abs(q[1] - p[1]) + abs(q[2] - p[2]), q))


def _feux(c):
    """Les feux de la carrière sont reportés sur le volume. Le moteur 3D ne les propage pas à part."""
    sim = c.bord3d
    feux = {}
    if not _quarts(c):
        sim.feux = feux
        return
    for f in OB.etat(c)["feux"]:
        p = _case_volume(c, f[:-1])
        if p in sim.plan.cases:
            feux[p] = min(1.0, max(0.05, float(f[-1]) / 1000.0))
    sim.feux = feux


def synchroniser(c):
    """Les positions des quarts deviennent celles du plan 3D. Le plan reste la projection du chantier."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    if not getattr(c, "cases3d", None) or set(c.cases3d) != set(c.vaisseau.cases):
        c.cases3d = correspondance(c.vaisseau)
        c.cases_chantier = {tuple(p): k for k, p in c.cases3d.items()}
    bottes = PS.bottes(c)
    voulus = {}
    for nom, g in (_quarts(c) or {}).get("gens", {}).items():
        case = tuple(g["case"])
        if len(case) == 2:
            case = (*case, 0)
        p = c.cases3d.get(case) or c.cases3d.get(tuple(g["case"]))
        if p is None or p not in sim.plan.cases or not sim.plan.cases[p].accessible:
            continue
        personne = sim.plan.gens.get(nom)
        if personne is None:
            sim.plan.gens[nom] = Personne(nom, p, bottes=bottes)
        else:
            personne.case = p
            personne.bottes = bottes
        voulus[nom] = sim.plan.gens[nom]
    for nom in list(sim.plan.gens):
        if nom not in voulus:
            del sim.plan.gens[nom]
    sim.reconcilier()
    _feux(c)
    for k, n in _stocks(c).items():
        sim.stocks[k] = n
    bilan = c.vaisseau.bilan(c.charge(), c.personnes())
    for k, v in bilan["carburants"].items():
        sim.vol.ergols[k] = max(0.0, float(v) * 1000)
    _consigne(c)


def _consigne(c):
    sim = c.bord3d
    if not c.mission:
        if sim.mode != "manuel" or any(p.gaz for p in sim.vol.propulseurs):
            sim.arreter()
        return
    g = PS.poussee(c)
    if g < 0.002:
        sim.arreter()
        return
    axe = sim.plan.axe
    _croisiere(sim, tuple(a * g * G for a in axe))
    if sim.mode == "manuel" and not any(gaz > 0 for gaz, _ in sim.commandes.values()):
        q = c.vie.get("quarts") or {}
        if g >= 0.002 and not q.get("poussee3d_refusee"):
            c.noter("Poussée 3D coupée : l'agencement ne tient pas la consigne de vol.")
            q["poussee3d_refusee"] = True


def _cout(force_obtenue, couple, force):
    return norme(sub(force_obtenue, force)) ** 2 + 400 * norme(couple) ** 2


def _candidats_tuyere(p):
    ref = (0, 0, 1) if abs(p.axe[2]) < 0.9 else (0, 1, 0)
    a = cross(p.axe, ref)
    n = norme(a) or 1.0
    a = mul(a, 1 / n)
    b = cross(p.axe, a)
    dirs = [p.axe]
    if p.angle:
        pas = 2 if p.angle <= 12 else 5
        deg = pas
        while deg <= p.angle + 1e-9:
            ang = radians(min(deg, p.angle))
            for x in (a, mul(a, -1), b, mul(b, -1)):
                dirs.append(add(mul(p.axe, cos(ang)), mul(x, sin(ang))))
            deg += pas
    return dirs


def _croisiere(sim, acc):
    """Poussée de croisière : gaz et débattement choisis pour la force et un couple presque nul.

    L'allocateur du banc peut braquer toutes les tuyères du même côté. En carrière, on répartit
    pour tenir l'axe du plan et amortir la rotation.
    """
    if norme(acc) < 1e-9 or not sim.vol.propulseurs:
        sim.arreter()
        return
    masse = sim.vol.masse
    force = mul(acc, masse)
    deja = getattr(sim, "_croisiere_force", None)
    if deja == force and sim.mode == "manuel" and sim.commandes and norme(sim.vol.omega) < 0.03 and any(g > 0 for g, _ in sim.commandes.values()):
        return
    colonnes = {}
    for p in sim.vol.propulseurs:
        colonnes[p.source] = []
        for d in _candidats_tuyere(p):
            f = mul(d, p.poussee)
            m = cross(sub(p.position, sim.vol.centre_masse), f)
            colonnes[p.source].append((d, f, m))
    gaz = {p.source: 0.0 for p in sim.vol.propulseurs}
    dirs = {p.source: p.axe for p in sim.vol.propulseurs}
    forces = {p.source: (0.0, 0.0, 0.0) for p in sim.vol.propulseurs}
    couples = {p.source: (0.0, 0.0, 0.0) for p in sim.vol.propulseurs}
    total_f = (0.0, 0.0, 0.0)
    total_m = (0.0, 0.0, 0.0)
    dispo = sum(p.poussee for p in sim.vol.propulseurs) or 1.0
    for p in sim.vol.propulseurs:
        ancien = sim.commandes.get(p.source)
        if ancien and ancien[0] > 0:
            g0, d0 = ancien
        else:
            g0, d0 = min(1.0, norme(force) / dispo), p.axe
        f = mul(d0, p.poussee * g0)
        m = cross(sub(p.position, sim.vol.centre_masse), f)
        gaz[p.source], dirs[p.source], forces[p.source], couples[p.source] = g0, d0, f, m
        total_f, total_m = add(total_f, f), add(total_m, m)
    for _ in range(8):
        for p in sim.vol.propulseurs:
            sans_f = sub(total_f, forces[p.source])
            sans_m = sub(total_m, couples[p.source])
            best = (_cout(total_f, total_m, force), gaz[p.source], dirs[p.source], forces[p.source], couples[p.source])
            plafond = 1.0 if sim.vol.ergols.get(p.carburant, 0) > 0 else 0.0
            for d, f1, m1 in colonnes[p.source]:
                for k in range(0, 21):
                    g = plafond * k / 20
                    f = mul(f1, g)
                    m = mul(m1, g)
                    err = _cout(add(sans_f, f), add(sans_m, m), force)
                    if err < best[0] - 1e-9:
                        best = (err, g, d, f, m)
            _, g, d, f, m = best
            gaz[p.source], dirs[p.source], forces[p.source], couples[p.source] = g, d, f, m
            total_f, total_m = add(sans_f, f), add(sans_m, m)
    force_obtenue = total_f
    erreur_force = norme(sub(force, force_obtenue)) / max(1.0, norme(force))
    # Le couple est amorti au mieux ; un résidu n'autorise pas à tout braquer de travers.
    if erreur_force > 0.2:
        if any(p.gaz > 0 for p in sim.vol.propulseurs):
            return
        sim.arreter()
        return
    erreur = erreur_force
    sim.mode = "manuel"
    sim.commandes = {}
    sim.erreur_pilotage = erreur
    for p in sim.vol.propulseurs:
        sim.commandes[p.source] = (gaz[p.source], dirs[p.source])
        p.regler(gaz[p.source], dirs[p.source])
    sim._croisiere_force = force


def _rapporter(c, avant):
    sim = c.bord3d
    nouvelles = [a for a in sim.alertes if a not in avant]
    q = c.vie.get("quarts") or {}
    deja = set(q.get("alertes3d") or [])
    for texte in nouvelles:
        if texte in deja:
            continue
        c.noter(texte)
        deja.add(texte)
    q["alertes3d"] = list(deja)[-20:]
    q["bord3d"] = {
        "alertes": list(sim.alertes),
        "chaleur": round(sim.chaleur, 2),
        "energie": dict(sim.reseau),
        "zones": len(sim.zones),
        "fuites": sum(sim.fuites.values()),
        "feux": len(sim.feux),
    }


def avancer(c, minutes):
    """Avance le bord physique du même nombre de minutes que les quarts."""
    if minutes <= 0:
        return
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    synchroniser(c)
    avant = set(c.bord3d.alertes)
    reste = float(minutes) * 60.0
    _consigne(c)
    while reste > 1e-9:
        h = min(PAS_CALME, reste)
        if norme(c.bord3d.vol.omega) >= 0.03:
            _consigne(c)
        try:
            c.bord3d.avancer(h)
        except ValueError:
            # Un pas refusé (domaine physique) ne doit pas arrêter la carrière : on recale le vol.
            c.bord3d.arreter()
            break
        reste -= h
    _rapporter(c, avant)


def vue(c):
    """Ce que la page et le client 3D peuvent montrer, sans second état."""
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    t = c.bord3d.tableau()
    gens = {}
    inverse = getattr(c, "cases_chantier", {})
    for nom, g in c.bord3d.plan.gens.items():
        gens[nom] = {"case3d": list(g.case), "case": list(inverse.get(tuple(g.case), ())), "appui": c.bord3d.plan.appui(g, c.bord3d.vol),
                     "pression": round(c.bord3d.p(g.case)), "respirable": c.bord3d.respirable(g.case)}
    return {"temps": t["temps"], "alertes": t["alertes"], "chaleur": t["chaleur"], "energie": t["energie"],
            "zones": t["zones"], "fuites": t["fuites"], "feux": len(c.bord3d.feux), "gens": gens, "stocks_index": dict(c.bord3d.stocks)}


def exporter(c):
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    synchroniser(c)
    d = c.bord3d.exporter()
    d["besoins_externes"] = True
    d["pas_max"] = PAS_CALME
    return d


def cases_habitables(c):
    ouvrir(c) if getattr(c, "bord3d", None) is None else None
    return sum(1 for x in c.bord3d.plan.cases.values() if x.accessible)


def etages_plan(plan):
    return sorted({c[2] for c in plan.cases} | {c[0] for c in plan.cases})
