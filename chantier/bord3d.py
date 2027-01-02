"""Liaison entre la carrière et le moteur physique 3D.

`Carriere` tient le monde, la carrière, les personnes, les stocks et les quarts.
`Simulation3D` tient le plan, l'air, l'énergie, la chaleur, le feu, les portes et le vol.
Une seule valeur pour chaque stock : les piles de `objets_bord` et la cale de la carrière.
Les compteurs de faim restent ceux de `besoins` et `repas`.
"""

from . import contenu as CT
from . import gravite as GR
from . import histoire as H
from . import objets_bord as OB
from . import pesanteur as PS
from . import capacites3d as CAP
from . import climat as CLI
from . import courant as CR
from . import tenues as TN
from . import plan3d as P3
from . import conduites as CD
from . import eau as EAU
from . import parois as PA
from . import transferts as TF
from . import propulsions as PR
from . import puits as PU
from . import evasion as EV
from . import longues as LG
from . import navigation as NAV
from . import deux_temps as DX
from . import quarts as Q
from .horloge import MINUTE
from math import acos, atan2, ceil, inf, log, pi, radians, sin, sqrt

from objets.catalogue import OBJETS
from objets.physique import physique

from .spatial3d import AXES, G, ZERO, Effort, Objet, Personne, Plan3D, Vol3D, add, cross, dot, mul, norme, qrot, sub, unit
from .simulation3d import AIR, CO2_S, HORIZON, O2_S, O_MIN, P_MIN, R as GAZ_R, TEMP, VOLUME, Simulation3D
from . import composition as COMP
from . import espace as ESP
from .reseaux import Reseau
from societe import orbites as R

UA = 149597870700.0
RAYON_PORT = 1000.0  # m, enveloppe du rendez-vous

PAS_CALME = 300.0  # secondes : hors incendie et fuite, un pas de cinq minutes de jeu
GYROSCOPES = 3.5e-5  # rad/s² : un demi-tour en dix minutes, comme dans les combats (espace.DEMI_TOUR)
PAS_TRACE = 21600.0  # secondes entre deux points de la route gardée pour la carte
PAS_LARGE = 1800.0  # rien ne presse : à quai, ou des mois durant avec un moteur faible, une demi-heure suffit
ALIGNEMENT_POUSSEE = 0.97  # cosinus minimal pour allumer le moteur pendant le virage
SEUIL_ROTATION = 2e-4  # rad/s : au-delà, le pilote freine la rotation sur l'erre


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
    gens = []
    for nom in (*c.equipage, c.capitaine["nom"]):
        g = q["gens"].get(nom)
        if not g:
            continue
        gens.append({"nom": nom, "case": g["case"], "bottes": PS.bottes_de(c, nom)})
    connus = {x["nom"] for x in gens}
    for nom, g in q["gens"].items():
        if nom not in connus:
            gens.append({"nom": nom, "case": g["case"], "bottes": PS.bottes_de(c, nom)})
    return gens


def _stocks(c):
    if _quarts(c):
        stocks = {k: float(OB.nombre(c, k)) for k in ("rations", "medicaments", "composants", "extincteur", "outils")}
    else:
        d = OB.dotation(c)
        stocks = {k: float(d.get(k, 0)) for k in ("rations", "medicaments", "composants", "extincteur", "outils")}
    if getattr(c, "bord3d", None) is None:
        stocks["oxygene"] = capacite_oxygene(c)
    stocks["eau"] = max(0.0, EAU.etat(c)["propre"] if EAU.actif(c) else float(c.vaisseau.somme("eau") or 0))
    sim = getattr(c, "bord3d", None)
    if sim is not None and sim.gaz:
        stocks["air"] = _air_du_volume(sim)
    else:
        stocks["air"] = float(len(c.vaisseau.cases))
    return stocks


OXYGENE = 200.0      # kg d'oxygène en réserve par recycleur d'air, sur un vaisseau sans bouteilles


def capacite_oxygene(c):
    """Ce que les bouteilles du bord contiennent, une fois pleines."""
    v = c.vaisseau
    return float(v.somme("oxygene")) if CD.actif(v, "oxygene") else OXYGENE * v.nombre("recycleur")


ELECTROLYSE = 5.4    # kg d'oxygène par jour et par recycleur d'air : le rythme normal de l'appareil de la Station spatiale internationale
EAU_PAR_KG = 1.125   # litres d'eau pour un kilo d'oxygène ; l'hydrogène part au vide
EAU_GARDEE = 10      # jours de boisson que l'on ne touche pas : la soif tue aussi


def _eau_a_casser(c):
    """Litres d'eau potable que l'on peut changer en oxygène sans donner soif."""
    return max(0.0, EAU.etat(c)["propre"] - EAU.BOIRE * c.personnes() * EAU_GARDEE) if EAU.actif(c) else 0.0


def _electrolyse(sim):
    """kg d'oxygène par jour que les recycleurs d'air en marche savent tirer de l'eau."""
    return ELECTROLYSE * sum(min(1.0, m.service) for m in sim.machines.values() if m.fiche.get("air"))


def electrolyser(c):
    """Un jour de bord : le recyclage perd un sixième de l'oxygène respiré, et l'eau du bord le remplace tant qu'il y en a."""
    sim = getattr(c, "bord3d", None)
    if sim is None or not c.mission or not CD.actif(c.vaisseau, "oxygene"):
        return
    kg = min(max(0.0, capacite_oxygene(c) - sim.stock("oxygene")), _electrolyse(sim), _eau_a_casser(c) / EAU_PAR_KG)
    if kg > 0:
        sim.stocks["oxygene"] = sim.stock("oxygene") + kg
        EAU.etat(c, True)["propre"] -= kg * EAU_PAR_KG


def renouveler_air(c):
    """À quai, le port remplit les bouteilles et change l'air des pièces qui le gardent. Une pièce vidée se remet en pression à part."""
    sim = getattr(c, "bord3d", None)
    if sim is None or c.mission:
        return
    sim.stocks["oxygene"] = capacite_oxygene(c)
    for i, zone in enumerate(sim.zones):
        if not sim.fuites[i]:
            for case in zone:
                if sim.p(case) >= P_MIN:
                    sim.gaz[case] = tuple(AIR)
                    from . import humidite as HU
                    sim.vapeur[case]=HU.masse_reference(sim.temperature_air.get(case,20.),VOLUME)


def autonomie_air(c):
    """Jours avant que l'air du bord ne nourrisse plus personne, au rythme actuel. None s'il se renouvelle."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return None
    pires = []
    for i, zone in enumerate(sim.zones):
        gens = sum(sim.zone_case.get(g.case) == i and n not in sim.en_tenue for n, g, _ in sim._vivants())
        if not gens:
            continue
        recycle = sum(m.service * m.fiche.get("air", 0) for m in sim.machines.values() if sim.zone_case.get(m.case) == i)
        n, case = len(zone), zone[0] if isinstance(zone, (list, tuple)) else next(iter(zone))
        perte = (O2_S * gens - min(gens, recycle) * CO2_S * 32 / 44) * 86400
        if sim.fuites[i]:
            perte += sum(sim.gaz[case]) * n * sim.fuites[i] * 86400 / (4 * n)
        mini = sim.gaz[case][1] * (1 - O_MIN / max(sim.o2(case), 1e-9))
        reserve = max(0.0, mini) * n
        if sim.zones_oxygene is None or i in sim.zones_oxygene:
            reserve += sim.stock("oxygene")
            if CD.actif(c.vaisseau, "oxygene") and _electrolyse(sim) >= perte:
                reserve += _eau_a_casser(c) / EAU_PAR_KG
        jours = reserve / perte if perte > 0 else inf
        monte = (gens - recycle) * CO2_S * 86400
        if monte > 0:
            jours = min(jours, max(0.0, CO2_MORTEL - sim.co2(case)) / (monte / n * GAZ_R[2] * TEMP / VOLUME))
        pires.append(jours)
    pire = min(pires, default=inf)
    return None if pire == inf else pire


def elan_restant(c, moteurs=None):
    """m/s que les ergols du bord peuvent encore donner ou retirer, avec ces propulseurs (tous si rien n'est dit)."""
    vol = c.bord3d.vol
    masse, dv = vol.masse, 0.0
    for k, kg in vol.ergols.items():
        jets = [p.ejection for p in (vol.propulseurs if moteurs is None else moteurs) if p.carburant == k]
        if jets and kg > 0:
            dv += max(jets) * log(masse / max(masse - kg, 1.0))
            masse -= kg
    return dv


def marge_freinage(c):
    """Vitesse que les ergols du bord peuvent encore retirer, divisée par celle à retirer pour s'arrêter au port. None hors d'un trajet."""
    etat = _rendez_vous(c) if c.mission else None
    if etat is None or etat[1] < 100.0 or not c.bord3d.vol.propulseurs:
        return None
    if (c.vie.get("solaire") or {}).get("spirale"):
        return elan_restant(c) / max(c.vie["solaire"]["spirale"]["reste"], 1.0)
    if (c.vie.get("solaire") or {}).get("passage", {}).get("etape"):
        besoin = _reste_par_etapes(c)
        if besoin is not None:
            return elan_restant(c) / max(besoin, 1.0)
    elif (c.vie.get("solaire") or {}).get("etape"):
        besoin = _reste_en_deux_temps(c)
        if besoin is not None:
            return elan_restant(c) / max(besoin, 1.0)
    elif any((c.vie.get("solaire") or {}).get(k) for k in ("evasion", "porte", "longue")):
        besoin = _reste_en_tournant(c)
        if besoin is not None:
            return elan_restant(c) / max(besoin, 1.0)
    if (c.vie.get("solaire") or {}).get("plongee") or (not (c.vie.get("solaire") or {}).get("route_interrompue") and c.mission["plan"].get("plongees")):
        besoin = _reste_a_donner(c)
        if besoin is not None:
            return elan_restant(c) / max(besoin, 1.0)
    # D'une planète à l'autre, le Soleil change notre vitesse en route : la vitesse du moment ne dit pas ce qu'il faudra retirer.
    solaire = c.vie.get("solaire") or {}
    reste, t = etat[1], float(solaire.get("secondes") or 0.0)
    a = PLEIN * acceleration_disponible(c)
    if a > 0 and "passage" not in solaire and (solaire.get("arrivee") or 0.0) - t > 86400.0:
        for jours in (0, 5, 10, 20, 40):   # sans route pour ce jour-là, le pilote arrive un peu plus tard : ce n'est pas une panne d'ergols
            arrivee = solaire["arrivee"] + jours * 86400.0
            port, vport = _but(c, solaire, arrivee)
            pousse = sum(TF.deux_poussees(tuple(solaire["position"]), tuple(solaire["vitesse"]), tuple(port), tuple(vport), arrivee - t, a)[:2])
            if pousse < inf:
                reste = pousse * a
                break
    return elan_restant(c) / max(reste, 1.0)


def _air_du_volume(sim):
    """L'air affiché est la somme des pressions. Ce n'est pas une réserve que l'on remplit."""
    return sum(sim.p(k) for k in sim.gaz) / 101325.0


def _reserves(c):
    """Ergols restants, en tonnes. Les réservoirs du chantier disent la capacité, pas le reste."""
    r = c.vie.setdefault("reserves", {})
    if "ergols" not in r:
        r["ergols"] = {k: float(v) for k, v in c.vaisseau.carburants().items()}
    return r


def faire_les_pleins(c):
    """Au départ, le port remplit les réservoirs. Sans cela, le plan comptait des pleins que le vaisseau n'avait plus."""
    c.vie.setdefault("reserves", {})["ergols"] = {k: float(v) for k, v in c.vaisseau.carburants().items()}
    if getattr(c, "bord3d", None) is not None:
        _poser_ergols(c, c.bord3d)


def _poser_ergols(c, sim):
    for k, tonnes in _reserves(c)["ergols"].items():
        sim.vol.ergols[k] = max(0.0, float(tonnes) * 1000.0)


def _reprendre_ergols(c):
    if getattr(c, "bord3d", None) is None:
        return
    r = _reserves(c)["ergols"]
    for k, kg in c.bord3d.vol.ergols.items():
        r[k] = max(0.0, float(kg) / 1000.0)


def _port(c, lieu, jour=None):
    mois = R.mois_du_jour(c.societe, c.jour if jour is None else jour)
    position = [x * UA for x in R.position(c.societe, lieu, mois)]
    vitesse = [x * UA / (H.MOIS * 86400) for x in R.vitesse(c.societe, lieu, mois)]
    return position, vitesse


def placer_solaire(c):
    """Tient la position solaire. Une fois le voyage commencé, la carte ne replace plus le vaisseau."""
    if not getattr(c, "societe", None) or not getattr(c, "lieu", None):
        return None
    actuel = c.vie.get("solaire")
    if c.mission and actuel and actuel.get("integre"):
        actuel["lieu"] = (c.mission.get("contenu") or {}).get("vers") or c.lieu
        actuel["jour"] = c.jour
        return actuel
    if c.mission:
        depart = (c.mission.get("contenu") or {}).get("de") or c.lieu
        from .horloge import date
        jour0 = date(c)   # la carte et les astres tournent à l'heure du bord
        position, vitesse = _port(c, depart, jour0)
        lieu = (c.mission.get("contenu") or {}).get("vers") or c.lieu
        c.vie["solaire"] = {"repere": "solaire", "lieu": lieu, "jour": c.jour, "jour0": jour0, "secondes": 0.0, "position": position, "vitesse": vitesse, "integre": True}
        return c.vie["solaire"]
    position, vitesse = _port(c, c.lieu)
    c.vie["solaire"] = {"repere": "solaire", "lieu": c.lieu, "jour": c.jour, "position": position, "vitesse": vitesse, "integre": False}
    return c.vie["solaire"]


def delegation_navigation(c):
    """Préférence absente : prudent. Délégation coupée par le capitaine : aucune reprise implicite."""
    nav = c.vie.get("navigation") or {}
    if "delegation" not in nav:
        return "prudent"
    return nav.get("delegation") or None


def regime_poussee(c, facteur):
    """Régime demandé. 1 en croisière. Seule une fiche qui déclare `regime` peut le prendre.

    Le facteur est borné par ce champ. Durée, chaleur, consommation et usure
    restent celles de la fiche ; la consommation et la chaleur suivent la
    poussée obtenue. Un moteur sans `regime` garde sa poussée nominale.
    """
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    facteur = float(facteur)
    if facteur > 1.0:
        sim.eteints = frozenset()   # au combat, tout ce qui pousse peut servir
    voulu = []
    for p in sim.vol.propulseurs:
        base = _poussee_nominale(sim, p)
        if not base:
            continue
        m = sim.machines.get(p.source)
        k = CAP.facteur_regime(m.fiche, facteur) if m is not None else 1.0
        voulu.append((p, base * k))
    if float(getattr(sim, "facteur_poussee", 1.0) or 1.0) == facteur and all(abs(p.poussee - v) < 1e-6 for p, v in voulu):
        return
    sim.facteur_poussee = facteur
    for p, v in voulu:
        p.poussee = v


def _poussee_nominale(sim, p):
    m = sim.machines.get(p.source)
    if m is None:
        return 0.0
    lu = CAP.propulsion(m.fiche)
    return 0.0 if lu is None else float(lu["force"]) * 1000.0


def _garder_appoint(c):
    """En croisière, le moteur chimique attend : son élan sert à esquiver ou à finir un freinage, pas à faire route.
    S'il ne reste que lui, le pilote s'en sert."""
    sim = c.bord3d
    prevu = (c.mission or {}).get("plan") or {}
    appoint = {k for cle, x in PR.PROPULSIONS.items() if x.get("appoint") and cle != prevu.get("moteur") for k in x["tuiles"]}
    froids, chauds = set(), False
    for p in sim.vol.propulseurs:
        m = sim.machines.get(p.source)
        if m is not None and m.objet.type in appoint:
            froids.add(p.source)
        elif m is not None and m.service > 0 and sim.vol.ergols.get(p.carburant, 0) > 0:
            chauds = True
    sim.eteints = frozenset(froids) if chauds else frozenset()
    types = PR.PROPULSIONS.get(prevu.get("moteur"), {}).get("tuiles", ())
    regime = prevu.get("deux_temps") if (c.vie.get("solaire") or {}).get("etape") == "route" else None
    regime = regime or prevu   # entre ses deux coups forts, le moteur peut prendre son régime sobre : voir deux_temps.py
    k = float(regime.get("debit", 1.0))
    ergol = (prevu["usage"][2],) if prevu.get("usage") else ()   # le même moteur peut en brûler un autre que celui de sa fiche
    debits = {t: (k, float(regime.get("jet", 1 / k)), *ergol) for t in types if k != 1.0 or ergol}
    if debits != sim.debits:   # autre poussée, autre heure d'arrivée
        sim.regler_debit(debits)
        if not any((c.vie.get("solaire") or {}).get(x) for x in ("evasion", "etape", "longue", "engager")):   # là, l'heure d'arrivée tient déjà compte de la poussée du moment
            (c.vie.get("solaire") or {}).pop("arrivee", None)


def _lance(c):
    """(m/s que l'appoint doit encore donner, ses propulseurs) pendant l'élan du départ, sinon (0, [])."""
    solaire, sim = c.vie.get("solaire") or {}, c.bord3d
    prevu = ((c.mission or {}).get("plan") or {}).get("lance")
    if not prevu or solaire.get("lance") is False:
        return 0.0, []
    kg = sim.vol.ergols.get(prevu["carburant"], 0.0)
    if "lance" not in solaire:
        solaire["lance"] = max(0.0, kg - prevu["tonnes"] * 1000) if float(solaire.get("secondes") or 0.0) < 3600.0 else False
    types = PR.PROPULSIONS[c.mission["plan"]["appoint"]]["tuiles"]
    jets = [p for p in sim.vol.propulseurs if p.source in sim.machines and sim.machines[p.source].objet.type in types]
    reste = kg - solaire["lance"] if solaire["lance"] is not False else 0.0
    ejection = max((p.ejection for p in jets), default=0.0)
    elan = ejection * log(sim.vol.masse / (sim.vol.masse - reste)) if ejection and reste > 0 else 0.0
    if elan < 1.0 or solaire.get("file") or solaire.get("finit") or float(solaire.get("secondes") or 0.0) > 2 * 86400.0 or not any(sim.machines[p.source].service > 0 for p in jets):
        solaire["lance"] = False   # donné, inutile, ou le moteur ne répond pas : le moteur de route fait le reste
        return 0.0, []
    return elan, jets


def _freinage_disponible(c):
    """Décélération retenue pour le freinage. La poussée de pointe n'est pas tenue pendant le demi-tour."""
    disponible = acceleration_disponible(c) or 1e-6
    return 0.45 * disponible


def acceleration_disponible(c):
    """m/s² de la résultante des propulseurs placés, selon leur axe, si leurs ergols restent."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return float(PR.utile(c)[0] or 0.0)
    # Un réacteur usé pendant des mois sur l'erre donnera moins au freinage : on le lit avant d'en avoir besoin.
    partage = sim.part_prevue()
    force = (0.0, 0.0, 0.0)
    lance = {p.source for p in _lance(c)[1]}   # l'élan du départ ne dure pas : la route se calcule sans lui
    for p in sim.vol.propulseurs:
        if p.source in sim.eteints or p.source in lance or sim.vol.ergols.get(p.carburant, 0) <= 0 or norme(p.axe) < 1e-9:
            continue
        m = sim.machines.get(p.source)
        part = sim._plafond(p) * (partage if m is not None and m.fiche.get("source") == "reseau" else 1.0)
        force = add(force, mul(unit(p.axe), p.poussee * part))
    return norme(force) * sim.rendement(lance) / max(sim.vol.masse, 1.0)


def placer_vol_solaire(c):
    """Le vol 3D prend la position solaire déjà commencée. Il ne la recalcule pas à part."""
    solaire = placer_solaire(c)
    sim = getattr(c, "bord3d", None)
    if not solaire or sim is None or not solaire.get("integre"):
        return solaire
    if sim.vol.champ is None:   # le Soleil attire tout le monde, moteur fort ou non, et une ancienne sauvegarde aussi
        sim.vol.champ = TF.soleil()
    if solaire.get("vol_solaire"):
        return solaire
    sim.vol.position = tuple(solaire["position"])
    sim.vol._vitesse(tuple(solaire["vitesse"]))
    _garder_appoint(c)
    solaire["vol_solaire"] = True
    return solaire


def suivre_vol(c, secondes, *, piloter=True):
    """La position solaire est celle du vol. Un pas sans volume garde l'ancien calcul de jours."""
    solaire = placer_vol_solaire(c)
    sim = getattr(c, "bord3d", None)
    if not solaire or sim is None or not solaire.get("vol_solaire"):
        return False
    solaire["secondes"] = float(solaire.get("secondes") or 0.0) + float(secondes)
    if not piloter:
        # Les constructions analytiques de route ne sont plus valables quand
        # un autre ordre a pris la main. Ne jamais replacer le vol à la reprise.
        if not solaire.get("sous_ordres"):
            solaire["sous_ordres"] = solaire["route_interrompue"] = True
            for k in ("spirale", "evasion", "plongee", "entraine", "porte", "longue", "etape", "coup", "bas", "file", "finit", "pousse", "escale", "compte"):
                solaire.pop(k, None)
            if "passage" not in solaire:
                solaire.pop("arrivee", None)
            solaire["lance"] = False
    elif solaire.get("escale") and float(solaire["escale"]) >= solaire["secondes"]:
        # Le bord a passé le dernier intervalle amarré, même si les travaux
        # se terminent exactement à la fin de ce pas.
        place, vitesse = _port(c, c.mission["contenu"]["vers"], float(solaire.get("jour0") or c.jour) + solaire["secondes"] / 86400.0)
        sim.vol.position = tuple(place)
        sim.vol._vitesse(tuple(vitesse))
    elif solaire.get("spirale"):
        _tourner(c, solaire, sim, float(secondes))
    elif solaire.get("evasion"):
        _evader(c, solaire, sim, float(secondes))
    elif solaire.get("plongee"):
        _frolant(c, solaire, sim, float(secondes))
    elif solaire.get("entraine"):
        _entrainer(c, solaire, sim.vol, float(secondes))
    if piloter:
        solaire.pop("sous_ordres", None)
    solaire["position"] = list(sim.vol.position)
    solaire["vitesse"] = list(sim.vol.vitesse)
    solaire["jour"] = c.jour
    solaire["delegation"] = delegation_navigation(c)
    trace = solaire.setdefault("trace", [])
    if not trace or solaire["secondes"] - trace[-1][0] >= PAS_TRACE:
        trace.append([solaire["secondes"], *solaire["position"]])
        if len(trace) > 200:
            del trace[1:-1:2]
    return True


PRES_DE_LA_PORTE = 2e7   # m : l'écart de place que l'on accepte en commençant une descente
MARGE_CAP = 0.97     # part de la poussée employée en ligne droite
PUITS = 6.6e7        # m : plus près de la Lune, une approche manquée se finit sur place, la Terre entraînant le vaisseau avec elle
PLEIN = 0.94         # part de la poussée sur laquelle un transfert compte : le reste corrige


def _transfert(c, solaire, vers, a):
    """Pousser, filer sur l'erre, freiner, vers la place où sera le port à l'arrivée.

    Le port tourne autour du Soleil pendant le voyage, et le Soleil courbe la route : viser le port là où il est ne mène
    nulle part. Voir transferts.py. L'heure d'arrivée est la plus économe d'ici à la date du plan, ou la plus proche en mode
    rapide ; on la repousse si la poussée ou les ergols n'y suffisent plus. Renvoie comme _guidage.
    """
    t = float(solaire.get("secondes") or 0.0)
    jour0 = float(solaire.get("jour0") or c.jour)
    pos, vit = tuple(solaire["position"]), tuple(solaire["vitesse"])
    a *= PLEIN
    from . import detours as DT  # il a besoin de ce fichier
    if "passage" in solaire and (solaire["arrivee"] - t < 60.0 or DT.proche(solaire, t)):
        DT.atteint(c, solaire, t)

    mode = delegation_navigation(c)
    if solaire.get("mode", mode) != mode and "passage" not in solaire:   # le capitaine a changé d'avis : on choisit une autre heure
        solaire.pop("arrivee", None)
    solaire["mode"] = mode

    def but(h):
        return DT.cible(solaire, h) if "passage" in solaire else _but(c, solaire, h)

    elan = _lance(c)[0]

    def essai(arrivee):
        """(poussée au départ, poussée à l'arrivée, élan à donner, écart de place et de vitesse au port si l'on ne pousse plus)."""
        port, vport = but(arrivee)
        un, deux, dv, _coup, _ = TF.lancer(pos, vit, tuple(port), tuple(vport), arrivee - t, a, elan)
        return un, deux, dv, tuple(port), tuple(vport)

    if "arrivee" not in solaire:
        prevu = max(float(c.mission.get("duree") or 0) * 86400.0 - _descente(solaire), t + 3600.0)
        droit = 2 * sqrt(norme(sub(tuple(but(t)[0]), pos)) / a)   # tout près du port, on ne passe pas des jours à dériver
        if droit < 86400.0:   # un moteur faible, lui, met des jours même de près : la date du plan décide
            prevu = min(prevu, t + max(3600.0, 4 * droit))
        permis = 0.97 * (_elan_du_pilote(c) - _pour_la_porte(solaire)) / a
        tenables = [(x[0] + x[1], h) for i in range(1, 41) if (h := t + (prevu - t) * i / 40) and (x := essai(h))[0] + x[1] <= 0.98 * (h - t)]
        tenables = [x for x in tenables if x[0] <= permis] or tenables
        choix = min(tenables, key=lambda x: x[1]) if delegation_navigation(c) == "rapide" and tenables else min(tenables, default=(0, prevu))
        if delegation_navigation(c) != "rapide" and tenables:   # entre deux heures essayées, il y a parfois mieux
            h, large = choix[1], (prevu - t) / 40
            for _ in range(8):
                large /= 2
                choix = min([choix, *((x[0] + x[1], k) for k in (h - large, h + large) if t + 60.0 < k <= prevu and (x := essai(k))[0] + x[1] <= 0.98 * (k - t))])
                h = choix[1]
        solaire["arrivee"] = choix[1]
    if "passage" not in solaire:
        _menager(c, solaire, t, a, essai)
        if solaire.get("entraine"):
            return _approche(solaire, t, a, pos, vit, *map(tuple, but(t)))
    souple = "passage" in solaire or "force" in (solaire.get("porte") or {})   # on vise un point du vide, pas un quai
    for _ in range(200):
        reste = solaire["arrivee"] - t
        if reste >= 60.0:
            if not solaire.get("finit"):
                un, deux, dv, port, vport = essai(solaire["arrivee"])
            else:
                un, deux, dv, (port, vport) = 0.0, 0.0, None, but(solaire["arrivee"])
            if not solaire.get("finit") and un + deux <= reste:
                if reste > deux * 1.015 + 900.0:   # freiner plus tôt obligerait à finir plus fort que le moteur ne peut
                    # Un écart laissé trop grand avant le freinage coûte bien plus cher à rattraper pendant.
                    large = "force" in (solaire.get("porte") or {}) and "passage" not in solaire   # une descente en tournant se passe d'un tel soin
                    if norme(dv) < a * (min(2400.0, max(1800.0 if large else 120.0, 0.004 * deux)) if solaire.get("file") else 600.0 if large else 60.0):
                        solaire["file"] = True
                        return None   # sur l'erre : on ne corrige que ce qui le mérite
                    solaire.pop("file", None)
                    solaire["pousse"] = un
                    return "transfert", mul(unit(dv), min(a, norme(dv) / 60.0))
                solaire["finit"] = True
            if solaire.get("finit"):
                # La poussée, linéaire dans le temps, qui annule ensemble l'écart de place et l'écart de vitesse.
                p, v = TF.propager(pos, vit, reste)
                voulue = sub(mul(sub(tuple(port), p), 6 / reste ** 2), mul(sub(tuple(vport), v), 2 / reste))
                trop = norme(voulue) - a / PLEIN
                if trop <= 0 or souple and trop * reste ** 2 / 2 < PRES_DE_LA_PORTE:   # tout donner laisse un écart infime ; refaire une route coûterait un mois
                    return ("transfert", mul(unit(voulue), min(a / PLEIN, norme(voulue)))) if norme(voulue) > 1e-9 else None
                if "passage" not in solaire and norme(sub(tuple(but(t)[0]), pos)) < PUITS and _entrainement(c, vers, jour0 + t / 86400.0):
                    solaire["entraine"] = True   # tout près de la Lune : refaire une route entière ferait attendre son prochain tour
                    return _approche(solaire, t, a, pos, vit, *map(tuple, but(t)))
                solaire.pop("finit")   # le moteur n'y suffit plus : on refait une route entière, qui arrive un peu plus tard
            if "force" in (solaire.get("porte") or {}) and reste < 86400.0 and norme(sub(tuple(port), TF.propager(pos, vit, reste)[0])) < PRES_DE_LA_PORTE:
                solaire["finit"] = True
                return RIEN   # la descente commence si loin de la planète que ce petit écart se donne en descendant
        solaire["arrivee"] += max(60.0, 0.01 * max(reste, 0.0))
    ecart = sub(tuple(but(t)[1]), vit)
    return ("transfert", mul(unit(ecart), a)) if norme(ecart) > 1e-6 else None


def _terre_et_lune(c, solaire):
    jour = float(solaire.get("jour0") or c.jour) + float(solaire.get("secondes") or 0.0) / 86400.0
    return _port(c, "Terre", jour), _port(c, "Lune", jour)


def _monter(c, solaire, vers, a):
    """De la Terre à la Lune avec un moteur faible : pousser vers l'avant, en tournant autour de la Terre. Voir puits.py.
    Même réponse que _guidage, ou None si l'on n'y va pas ainsi."""
    de = c.mission["contenu"].get("de")
    x = solaire.get("spirale")
    if "plan" not in c.mission or solaire.get("passage"):
        return None
    if x is None:
        dv = c.mission["plan"].get("spirale") if "arrivee" not in solaire and not float(solaire.get("secondes") or 0.0) else None
        if dv is None:
            return None
        x = solaire["spirale"] = {"de": de, "vers": vers, "reste": dv, "acceleration": a}
    elif not c.mission["plan"].get("spirale"):   # un moteur fort a pris le relais : il va droit au port
        solaire.pop("spirale")
        solaire.pop("arrivee", None)
        return None
    solaire["arrivee"] = float(solaire.get("secondes") or 0.0) + x["reste"] / (PR.PLEIN_ROUTE * a)
    vitesse = PU.place(x["de"], x["vers"], x["reste"], x["acceleration"], *_terre_et_lune(c, solaire))[1]
    avant = sub(vitesse, tuple(_terre_et_lune(c, solaire)[0][1]))
    return "transfert", mul(unit(avant), a if PU.orbitale(vers) < PU.orbitale(de) else -a)


def _rotation_de_route(c):
    """Rotation que la route demande, dans le repère du vaisseau : en spirale, l'axe de poussée fait un tour par orbite.

    Tournant à ce rythme, le vaisseau garde son cap tout seul. Sans cela, il le reprenait sans cesse, et chaque reprise se calcule."""
    solaire = c.vie.get("solaire") or {}
    if solaire.get("evasion") and c.mission:
        x, h = solaire["evasion"], 600.0
        avant, apres = (EV.ici(x, x["donne"] + PLEIN * k * h * acceleration_disponible(c))[2] for k in (0, 1))
        w, *axe = c.bord3d.vol.attitude
        return qrot((w, *(-k for k in axe)), mul(cross(avant, apres), 1 / h))
    if not solaire.get("spirale") or not c.mission:
        return (0.0, 0.0, 0.0)
    terre = _terre_et_lune(c, solaire)[0]
    loin, vite = sub(tuple(solaire["position"]), tuple(terre[0])), sub(tuple(solaire["vitesse"]), tuple(terre[1]))
    w, x, y, z = c.bord3d.vol.attitude
    return qrot((w, -x, -y, -z), mul(cross(loin, vite), 1.0 / max(dot(loin, loin), 1.0)))


def _tourner(c, solaire, sim, dt):
    """Après un pas : ce que les moteurs ont vraiment donné fait monter le vaisseau d'autant sur sa spirale."""
    x, vol = solaire["spirale"], sim.vol
    terre, lune = _terre_et_lune(c, solaire)
    # Le vol en volume n'a compté que le Soleil : le reste du changement de vitesse vient des moteurs.
    donne = sub(sub(tuple(vol.vitesse), tuple(solaire["vitesse"])), mul(TF.soleil().acceleration(tuple(solaire["position"])), dt))
    _, vitesse = PU.place(x["de"], x["vers"], x["reste"], x["acceleration"], terre, lune)
    avant = unit(sub(vitesse, tuple(terre[1])))
    x["reste"] = max(0.0, x["reste"] - dot(donne, avant) * (1 if PU.orbitale(x["vers"]) < PU.orbitale(x["de"]) else -1))
    if x["reste"] > 0:
        lieu, vitesse = PU.place(x["de"], x["vers"], x["reste"], x["acceleration"], terre, lune)
    else:
        lieu, vitesse = lune if x["vers"] == "Lune" else terre
        solaire.pop("spirale")
        solaire["finit"] = solaire["entraine"] = True   # à quai, le vaisseau suit son port autour de la Terre
    vol.position = tuple(lieu)
    vol._vitesse(tuple(vitesse))


# --- Quitter une planète en tournant, et s'y arrêter de même ---------------------------------
# Voir evasion.py. Trois morceaux : la sortie (`evasion`, sens 1), la route autour du Soleil, la descente (`evasion`, sens -1).
# Pendant les deux premiers, `porte` retient la descente à venir, et `arrivee` est l'heure où elle commence, pas celle du port.
def _descente(solaire):
    """Secondes que prendra la descente vers le port, une fois la route finie. 0 si l'on va droit au port, ou si l'on descend déjà."""
    return (solaire.get("porte") or {}).get("duree", 0.0)


def _pour_la_porte(solaire):
    """m/s à garder pour cette descente."""
    return (solaire.get("porte") or {}).get("elan", 0.0)


def _but(c, solaire, h):
    """(place, vitesse) où la route doit mener le vaisseau à cette heure : le port, ou l'endroit où la descente commence."""
    x, vers, jour = solaire.get("porte"), c.mission["contenu"]["vers"], float(solaire.get("jour0") or c.jour) + h / 86400.0
    if not x:
        return _port(c, vers, jour)
    if "frein" in x:   # la route s'arrête où le dernier coup commence, avec la vitesse qu'il retirera
        place, vitesse = _port(c, vers, jour)
        return add(tuple(place), tuple(x["recul"])), sub(tuple(vitesse), tuple(x["frein"]))
    (place, vitesse), (q, w) = _port(c, EV.CENTRE.get(vers, vers), jour), EV.passage(x)
    return add(tuple(place), q), add(tuple(vitesse), w)


def _tournant(c, solaire, vers, a):
    """Le début et la fin du voyage d'un moteur faible. Même réponse que _guidage, ou None si l'on vole autrement."""
    x, prevu, t = solaire.get("evasion"), (c.mission.get("plan") or {}).get("tours"), float(solaire.get("secondes") or 0.0)
    if x is None:
        if not prevu or "passage" in solaire or solaire.get("entraine"):
            return None
        debut = "arrivee" not in solaire and t < 3600.0 and prevu.get("depart")
        if debut or prevu.get("arrivee") and not solaire.get("porte") and not solaire.get("finit"):
            _choisir_tours(c, solaire, vers, a, debut)
        elif solaire.get("porte") and "arrivee" in solaire and solaire["arrivee"] - t < 120.0:
            _descendre(c, solaire, vers)
        x = solaire.get("evasion")
        if x is None:
            return None
    fin = t + EV.secondes(x, PLEIN * a)
    if x["sens"] < 0:
        solaire["arrivee"] = fin
    elif "arrivee" not in solaire:
        solaire["arrivee"] = max(float(c.mission.get("duree") or 0) * 86400.0 - _descente(solaire), fin + 86400.0)
    return "transfert", mul(EV.ici(x)[2], min(a, max(1e-9, x["elan"] - x["donne"]) / 20.0))


def _choisir_tours(c, solaire, vers, a, debut):
    """Calcule la sortie et la descente comme le plan l'a fait. Sans réponse, on finit comme les autres, droit au port."""
    t, jour0 = float(solaire.get("secondes") or 0.0), float(solaire.get("jour0") or c.jour)
    de = c.mission["contenu"].get("de") if debut else None
    duree = max(float(c.mission.get("duree") or 0) * 86400.0, t + 86400.0) - t
    lieu = lambda nom, s: _port(c, nom, jour0 + (t + s) / 86400.0)
    ou, elan = (tuple(solaire["position"]), tuple(solaire["vitesse"])), _lance(c)[0]
    longue = c.mission["plan"].get("longue")
    for i in range(12):   # le bord pousse un peu moins fort que prévu : on arrive un peu plus tard
        r = LG.traverser(de, vers, lieu, ou, duree * 1.02 ** i, PLEIN * a, tient=PLEIN * a) if longue else EV.traverser(de, vers, lieu, ou, duree * 1.02 ** i, PLEIN * a, elan)
        if r:
            break
    if not r:
        c.mission["plan"].pop("tours")
        return
    sortie, entree = r[0], r[2 if longue else 3]
    if longue:
        solaire["longue"] = {"elans": r[1]}
        solaire["arrivee"] = t + duree * 1.02 ** i
    if entree:
        solaire["porte"] = {**entree, "duree": EV.secondes(entree, PLEIN * a)}
        if longue:
            solaire["arrivee"] -= _descente(solaire)
        else:
            solaire.pop("arrivee", None)
    elif not sortie:
        c.mission["plan"].pop("tours")
    if sortie:
        solaire["arrivee"] = t + duree * 1.02 ** i - _descente(solaire)
        _au_port_vrai(c, solaire, sortie, t)
        solaire["evasion"] = sortie


# --- Les étapes ordonnées par le commandant ---------------------------------------------------
# Voir navigation.py. `etapes` : les points de passage à venir ; `passage` : celui où l'on va ; `engager` : le tronçon reste à calculer.
def _etapes(c, solaire, vers, a):
    """Au début de chaque tronçon, refait la route de là où l'on est vraiment jusqu'à l'étape, ou jusqu'au port."""
    prevu, t = (c.mission.get("plan") or {}).get("etapes"), float(solaire.get("secondes") or 0.0)
    if prevu and "etapes" not in solaire and t < 3600.0:
        NAV._charger(solaire, prevu, prevu[0]["ensuite"])
    if not solaire.get("engager") or solaire.get("evasion"):   # on finit d'abord de quitter la planète
        return
    from . import detours as DT  # il a besoin de ce fichier
    solaire.pop("engager")
    a, jour0, passage = PLEIN * a, float(solaire.get("jour0") or c.jour), "passage" in solaire
    but, de = "étape" if passage else vers, c.mission["contenu"].get("de") if t < 3600.0 else None
    lieu = lambda nom, s: DT.cible(solaire, t + s) if nom == "étape" else _port(c, nom, jour0 + (t + s) / 86400.0)
    ou, duree, r = (tuple(solaire["position"]), tuple(solaire["vitesse"])), max(solaire["arrivee"] - t, 3600.0), None
    for i in range(12):   # le bord pousse un peu moins fort que prévu : on arrive un peu plus tard
        d = duree * 1.02 ** i
        r = EV.traverser(de, but, lieu, ou, d, a)
        if r and r[1] + r[2] + sum(EV.secondes(x, a) for x in (r[0], r[3]) if x) <= 0.98 * d:
            r = r[0], None, r[3]
            break
        r = LG.traverser(de, but, lieu, ou, d, a, tient=a) if a < LG.FAIBLE and d > 20 * 86400.0 else None
        if r:
            break
    if not r:
        return   # le pilote ordinaire repoussera l'arrivée jusqu'à ce que la route existe
    sortie, elans, entree = r
    for k in ("porte", "longue", "file", "finit", "pousse"):
        solaire.pop(k, None)
    solaire["arrivee"] = t + d
    if elans:
        solaire["longue"] = {"elans": elans}
    if entree:
        solaire["porte"] = {**entree, "duree": EV.secondes(entree, a)}
        solaire["arrivee"] -= _descente(solaire)
    if sortie:
        _au_port_vrai(c, solaire, sortie, t)
        solaire["evasion"] = sortie


def _reste_par_etapes(c):
    """m/s à donner encore jusqu'au port, étapes comprises. None si l'on ne va pas vers une étape."""
    from . import detours as DT
    solaire, a = c.vie["solaire"], PLEIN * acceleration_disponible(c)
    x, sortie = solaire["passage"], solaire.get("evasion")
    if a <= 0:
        return None
    reste = max(0.0, sortie["elan"] - sortie["donne"]) if sortie else 0.0
    if solaire.get("longue"):
        return reste + LG.total(solaire["longue"]["elans"]) + x["apres"]
    ici, fin = sortie_en_tournant(c, solaire, a) if sortie else solaire, solaire["arrivee"]
    duree = fin - float(ici["secondes"])
    pousse = sum(TF.deux_poussees(tuple(ici["position"]), tuple(ici["vitesse"]), *DT.cible(solaire, fin), duree, a)[:2]) if duree > 60.0 else 0.0
    return reste + (pousse * a if pousse < inf else 0.0) + x["apres"]


DOUX = 0.3             # part de la poussée au-dessous de laquelle on préfère s'arrêter plus tôt
REPRISE = 2 * 86400.0   # s : si près de la fin de la route, deux poussées suffisent


def _longer(c, solaire, vers, a):
    """Une route longue : garder une poussée et un cap pendant un tronçon, puis refaire le compte. Voir longues.py. Même réponse
    que _guidage, ou None si l'on vole autrement."""
    x, t = solaire.get("longue"), float(solaire.get("secondes") or 0.0)
    if x is None:
        if not (c.mission.get("plan") or {}).get("longue") or "arrivee" in solaire or "passage" in solaire or solaire.get("entraine"):
            return None
        _choisir_tours(c, solaire, vers, a, False)   # ni sortie ni descente à faire en tournant, ou bien l'on est déjà en route
        x = solaire.get("longue")
        if x is None:
            c.mission["plan"].pop("longue")
            return None
    reste = solaire["arrivee"] - t
    if reste < REPRISE:
        solaire.pop("longue")
        return None
    if "refaire" not in x or t >= x["refaire"] or t - x["vu"] > 86400.0:
        if not _refaire_longue(c, solaire, t, PLEIN * a):
            solaire.pop("longue")   # plus de route ainsi : on finit comme les autres
            return None
        x = solaire["longue"]
    x["vu"] = t
    voulue = mul(tuple(x["elans"][0]), 1 / x["pas"])
    force = norme(voulue)
    if force < DOUX * a:   # si peu, le moteur ne sait pas le donner sans s'éteindre : il pousse plus fort, moins longtemps
        if force < 1e-9 or t - (x["refaire"] - x["pas"]) > x["pas"] * force / (DOUX * a):
            return RIEN
        return "transfert", mul(voulue, DOUX * a / force)
    return "transfert", mul(voulue, min(1.0, a / force))


def _refaire_longue(c, solaire, t, a):
    """Refait le compte, de là où l'on est vraiment. L'arrivée recule si la poussée ne suffit plus. Faux si rien ne convient."""
    from . import detours as DT  # il a besoin de ce fichier
    x = solaire["longue"]
    elans = [tuple(e) for e in x["elans"][1 if "refaire" in x and t >= x["refaire"] - 60.0 else 0:]]
    n = len(elans) if len(elans) > 4 else 8
    ici, reste = (tuple(solaire["position"]), tuple(solaire["vitesse"])), solaire["arrivee"] - t
    for i in range(20):
        duree = reste * 1.01 ** i
        port = tuple(map(tuple, DT.cible(solaire, t + duree) if "passage" in solaire else _but(c, solaire, t + duree)))
        r = LG.suivre(*ici, *port, duree, elans or [(0.0, 0.0, 0.0)], n)
        r = r and LG.tenir(*ici, *port, duree, r, a)
        if r:
            solaire["arrivee"] = t + duree
            solaire["longue"] = {"elans": [list(e) for e in r], "pas": duree / n, "refaire": t + duree / n, "vu": t}
            return True
    return False


def _au_port_vrai(c, solaire, x, h):
    """Cale la route sur la vraie place de la Lune autour de la Terre à cette heure."""
    if x["lieu"] in EV.CENTRE:
        jour = float(solaire.get("jour0") or c.jour) + h / 86400.0
        EV.viser(x, sub(tuple(_port(c, x["lieu"], jour)[0]), tuple(_port(c, EV.CENTRE[x["lieu"]], jour)[0])))


def _descendre(c, solaire, vers):
    """La route est finie : on commence à tourner autour de la planète. Ce qui reste d'écart de vitesse se donne en descendant."""
    t, x = float(solaire["secondes"]), solaire.pop("porte")
    ecart = norme(sub(tuple(solaire["vitesse"]), tuple(_but(c, {**solaire, "porte": x}, t)[1])))
    duree = x.pop("duree")
    x["rab"] = min(ecart, 0.05 * x["elan"])
    _au_port_vrai(c, solaire, x, t + duree)
    solaire["evasion"], solaire["arrivee"] = x, t + duree
    for k in ("file", "finit", "pousse"):
        solaire.pop(k, None)


def _evader(c, solaire, sim, dt):
    """Après un pas près de la planète : la place suit ce que les moteurs ont vraiment donné."""
    x, vol = solaire["evasion"], sim.vol
    pousse = sub(sub(tuple(vol.vitesse), tuple(solaire["vitesse"])), mul(TF.soleil().acceleration(tuple(solaire["position"])), dt))
    donne = max(0.0, dot(pousse, EV.ici(x)[2]))
    pris = min(donne, x.get("rab", 0.0))
    if pris:
        x["rab"] -= pris
    x["donne"] += donne - pris
    jour = float(solaire.get("jour0") or c.jour) + solaire["secondes"] / 86400.0
    fini = x["donne"] >= x["elan"] - 0.5
    if fini and x["sens"] < 0:
        solaire.pop("evasion")
        solaire["finit"] = solaire["entraine"] = True   # à quai, le vaisseau suit son port
        place, vitesse = _port(c, x["lieu"], jour)
        ecart, vite = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    else:
        place, vitesse = _port(c, EV.CENTRE.get(x["lieu"], x["lieu"]), jour)
        ecart, vite = EV.ici(x)[:2]
        if fini:
            solaire.pop("evasion")
            solaire.pop("file", None)
            vite = EV.passage(x)[1]
    vol.position = add(tuple(place), ecart)
    vol._vitesse(add(tuple(vitesse), vite))


def _reste_en_tournant(c):
    """m/s à donner encore, corrections à part, quand le vol commence ou finit en tournant. None si ce calcul ne convient pas."""
    solaire, a = c.vie["solaire"], PLEIN * acceleration_disponible(c)
    x = solaire.get("evasion")
    reste = max(0.0, x["elan"] - x["donne"]) if x else 0.0
    if x and x["sens"] < 0:
        return reste
    if a <= 0 or "arrivee" not in solaire or "passage" in solaire:
        return None
    if solaire.get("longue"):
        return reste + LG.total(solaire["longue"]["elans"]) + _pour_la_porte(solaire)
    ici = sortie_en_tournant(c, solaire, a) if x else solaire
    for jours in (0, 5, 10, 20, 40):
        fin = solaire["arrivee"] + jours * 86400.0
        port, vport = _but(c, solaire, fin)
        if fin - float(ici["secondes"]) > 60.0:
            pousse = sum(TF.deux_poussees(tuple(ici["position"]), tuple(ici["vitesse"]), tuple(port), tuple(vport), fin - float(ici["secondes"]), a)[:2])
            if pousse < inf:
                return reste + pousse * a + _pour_la_porte(solaire)
    return None


def sortie_en_tournant(c, solaire, a):
    """Où l'on sera, à quelle vitesse et à quelle heure, en cessant de tourner autour de la planète que l'on quitte."""
    x = solaire["evasion"]
    fin = max(float(solaire["secondes"]), float(solaire.get("coupe") or 0.0)) + EV.secondes(x, a)
    (place, vitesse), (q, w) = _port(c, EV.CENTRE.get(x["lieu"], x["lieu"]), float(solaire.get("jour0") or c.jour) + fin / 86400.0), EV.passage(x)
    return {"position": list(add(tuple(place), q)), "vitesse": list(add(tuple(vitesse), w)), "secondes": fin}


# --- Fort aux deux bouts, sobre en route -----------------------------------------------------
# Voir deux_temps.py. `etape` : « depart » (le coup fort, en plongeant ou tout droit), « route » (le régime sobre), « arrivee » (le
# coup fort qui arrête). Jusqu'au dernier coup, `porte` retient ce qu'il aura à faire, et `arrivee` est l'heure où il commence.
def _deux_temps(c, solaire, vers, a):
    """Même réponse que _guidage, ou None si l'on vole autrement."""
    prevu, etape, t = (c.mission.get("plan") or {}).get("deux_temps"), solaire.get("etape"), float(solaire.get("secondes") or 0.0)
    if not prevu:
        return None
    if etape is None:
        if "arrivee" in solaire or "passage" in solaire or t > 3600.0 or not _choisir_coups(c, solaire, vers, a, prevu):
            c.mission["plan"].pop("deux_temps")   # le régime fort sait finir seul
            return None
        etape = "depart"
    if etape == "depart":
        if solaire.get("plongee"):
            return _plonger(c, solaire, vers, a)
        x = solaire.get("coup")
        reste = norme(x["elan"]) - _donne(c, x) if x else 0.0
        if reste > max(0.5, 0.5 * a):
            return "transfert", mul(unit(tuple(x["elan"])), min(a, reste / 20.0))
        solaire.pop("coup", None)
        solaire["etape"] = "route"
        _garder_appoint(c)
        a = min(acceleration_disponible(c), _supportable(c))
        _viser_le_frein(c, solaire, vers, a, prevu)
        return RIEN   # la poussée a changé : on refait le compte au pas suivant
    elif etape == "arrivee":
        return _plonger(c, solaire, vers, a) if solaire.get("plongee") else None
    if "passage" in solaire or "arrivee" not in solaire:
        return None
    reste, x = solaire["arrivee"] - t, solaire["porte"]
    if reste < 120.0:
        _dernier_coup(c, solaire, vers)
        return RIEN   # le pas suivant pousse déjà fort
    if reste < 3600.0:
        return RIEN   # le régime sobre n'y changerait plus rien : le dernier coup donnera ce petit reste
    ici, but = (tuple(solaire["position"]), tuple(solaire["vitesse"])), tuple(map(tuple, _but(c, solaire, solaire["arrivee"])))
    if solaire.get("finit"):   # on arrive bien trop vite pour que repousser l'heure aide un moteur si faible
        p, v = TF.propager(*ici, reste)
        voulue = sub(mul(sub(but[0], p), 6 / reste ** 2), mul(sub(but[1], v), 2 / reste))
        if (norme(voulue) - a) * reste ** 2 / 6 < ECART_SOBRE:
            return "transfert", mul(voulue, min(1.0, a / (norme(voulue) or 1.0)))
        solaire.pop("finit")
        tenable = False
    else:
        tenable = sum(TF.deux_poussees(*ici, *but, reste, PLEIN * a)[:2]) <= reste
    if tenable and (t - x["vu"] <= 5 * 86400.0 or reste <= 10 * 86400.0):
        return None
    # La route a un peu bougé, ou le régime sobre n'y suffit plus : le dernier coup la suit.
    if _viser_le_frein(c, solaire, vers, a, prevu) or tenable:
        return None
    c.mission["plan"].pop("deux_temps")   # rien n'y fait : le régime fort finit seul, avec ce qui était gardé pour le dernier coup
    c.mission["plan"]["plongees"] = {"depart": False, "arrivee": x["plonge"]}
    solaire["arrivee"] += x["duree"]
    for k in ("etape", "porte", "file", "pousse"):
        solaire.pop(k, None)
    return RIEN


DEMI_TOUR = 1800.0   # s, pour retourner le vaisseau avant un dernier coup donné tout droit
ECART_SOBRE = 2.0e6   # m : manquer la place du port de si peu ne vaut pas une autre route


def _donne(c, x):
    """m/s donnés depuis le début de ce coup, d'après les ergols partis."""
    vol = c.bord3d.vol
    return max((p.ejection for p in vol.propulseurs if p.source not in c.bord3d.eteints), default=0.0) * log(max(1.0, x["masse"] / vol.masse))


def _porte_du_frein(x, fort, jet, t):
    """Ce qu'il faut retenir du dernier coup. « elan » : ce que le régime sobre, au jet plus rapide, tirerait des mêmes ergols."""
    dure, plonge = x["durees"][1], x["bas"][1]
    recul = (0.0, 0.0, 0.0) if plonge else mul(x["frein"], dure / 2 + DEMI_TOUR)   # sans plongée, on freine avant le port, le temps de se retourner compris
    return {"frein": list(x["frein"]), "recul": list(recul), "duree": dure if plonge else dure + DEMI_TOUR, "elan": x["elans"][1] * jet, "fort": fort, "vu": t, "plonge": plonge}


def _choisir_coups(c, solaire, vers, a, prevu):
    """Calcule les deux coups comme le plan l'a fait, et commence le premier. Faux s'il n'y a pas de route."""
    t, jour0, de = float(solaire.get("secondes") or 0.0), float(solaire.get("jour0") or c.jour), c.mission["contenu"].get("de")
    duree = max(float(c.mission.get("duree") or 0) * 86400.0, t + 86400.0) - t
    lieu, ou = lambda nom, s: _port(c, nom, jour0 + (t + s) / 86400.0), (tuple(solaire["position"]), tuple(solaire["vitesse"]))
    x = None
    for i in range(12):   # le bord pousse un peu moins fort que prévu : on arrive un peu plus tard
        x = DX.etapes(de, vers, lieu, ou, duree * 1.02 ** i, PLEIN * a, PLEIN * a * prevu["debit"], prevu["coups"])
        if x:
            break
    if not x:
        return False
    solaire["porte"] = _porte_du_frein(x, PLEIN * a, prevu["jet"], t)
    solaire["porte"]["apres"] = (x["un"] + x["deux"]) * PLEIN * a * prevu["debit"] / prevu["jet"] + x["elans"][1]
    solaire["arrivee"], solaire["etape"] = t + duree * 1.02 ** i - solaire["porte"]["duree"], "depart"
    if x["bas"][0]:
        solaire["plongee"] = PU.ouvrir(de, 1, x["depart"], PLEIN * a, t)
    else:
        solaire["coup"] = {"elan": list(x["depart"]), "masse": c.bord3d.vol.masse}
    return True


def _viser_le_frein(c, solaire, vers, a, prevu):
    """Refait le compte du dernier coup, de là où l'on est vraiment. Faux si aucun ne convient."""
    t, jour0, fort = float(solaire["secondes"]), float(solaire.get("jour0") or c.jour), solaire["porte"]["fort"]
    lieu, ou = lambda nom, s: _port(c, nom, jour0 + (t + s) / 86400.0), (tuple(solaire["position"]), tuple(solaire["vitesse"]))
    duree = solaire["arrivee"] + _descente(solaire) - t
    # Freiner plus fort coûte des ergols, mais tient la date. Tout près du port, le dernier coup prend ce qu'il faut, à quelques heures près.
    if duree > 20 * 86400.0:
        essais = [(duree * plus_tard, plus_fort) for plus_tard, plus_fort in ((1.0, 1.0), (1.0, 1.1), (1.0, 1.25), (1.02, 1.0), (1.02, 1.25), (1.05, 1.25))]
    else:
        essais = [(duree, 1.0), (duree, 1.1)]
    for d, plus_fort in (*essais, *((duree + s * h * 1200.0, inf) for h in range(20) for s in (1, -1))):
        x = DX.etapes(None, vers, lieu, ou, d, fort, PLEIN * a, (0.0, prevu["coups"][1] * plus_fort), _descente(solaire) if solaire["porte"]["plonge"] else 0.0)
        if x:
            solaire["porte"] = _porte_du_frein(x, fort, prevu["jet"], t)
            solaire["arrivee"] = t + d - solaire["porte"]["duree"]
            return True
    solaire["porte"]["vu"] = t
    return False


def _dernier_coup(c, solaire, vers):
    """La route sobre est finie : le moteur repasse au régime fort et donne d'un coup ce qui reste d'écart."""
    t, jour0 = float(solaire["secondes"]), float(solaire.get("jour0") or c.jour)
    solaire["etape"] = "arrivee"
    for k in ("porte", "file", "finit", "pousse"):
        solaire.pop(k, None)
    _garder_appoint(c)
    a = PLEIN * min(acceleration_disponible(c), _supportable(c))
    port, vport = _port(c, vers, jour0 + t / 86400.0)
    ecart = sub(tuple(solaire["vitesse"]), tuple(vport))
    x = PU.ouvrir(vers, -1, ecart, a, t) if vers in PU.PLONGE and a > 0 else None
    if x:
        solaire["plongee"], solaire["arrivee"] = x, t + x["duree"]
    else:   # filer jusqu'au port, et le temps que le freinage fait perdre : la suite est celle de tous les moteurs
        vite = max(norme(ecart), 1.0)
        solaire["arrivee"] = t + norme(sub(tuple(port), tuple(solaire["position"]))) / vite + vite / 2 / max(a, 1e-9) + 60.0


def _reste_en_deux_temps(c):
    """m/s à donner encore, comptés au régime du moment. None si ce calcul ne convient pas."""
    solaire = c.vie["solaire"]
    if solaire["etape"] == "depart":
        x, y = solaire.get("plongee"), solaire.get("coup")
        reste = x["elan"] - x["donne"] if x else norme(y["elan"]) - _donne(c, y) if y else 0.0
        return reste + solaire["porte"].get("apres", 0.0)
    return (_reste_en_tournant(c) or _pour_la_porte(solaire)) if solaire["etape"] == "route" else None


RIEN = ("plongée", (0.0, 0.0, 0.0))   # ni poussée, ni route à refaire


def _fin_de_route(c, solaire, a):
    """(élan au départ, élan à l'arrivée, plongée d'arrivée, m/s à donner en route, secondes où elle commence) pour rejoindre la planète puis plonger.

    L'heure de cette plongée est choisie une fois pour toutes : sinon chaque correction la déplacerait, et la route avec elle."""
    t, jour0, vers = float(solaire.get("secondes") or 0.0), float(solaire.get("jour0") or c.jour), c.mission["contenu"]["vers"]
    choisie = solaire.get("bas") or (None, 0.0)
    dure = choisie[1] if choisie[0] == solaire["arrivee"] else None
    for _ in range(1 if dure is not None else 4):   # la plongée prend du temps, et ce temps change la vitesse d'arrivée
        fin = solaire["arrivee"] - (dure or 0.0)
        if fin - t < 60.0:
            return None
        port, vport = _port(c, vers, jour0 + fin / 86400.0)
        x = TF.bref(tuple(solaire["position"]), tuple(solaire["vitesse"]), tuple(port), tuple(vport), fin - t)
        if x is None:
            return None
        plongee, avant = PU.plonger(vers, norme(x[1]), a), dure
        if plongee is None:
            return x[0], x[1], None, x[2], fin
        if choisie[0] != solaire["arrivee"]:
            dure = plongee.secondes
            if avant is not None and abs(avant - dure) < 60.0:
                break
    return x[0], x[1], plongee, x[2], solaire["arrivee"] - dure


def _reste_a_donner(c):
    """m/s à donner encore, corrections à part, quand le plan plonge près des planètes. None si ce calcul ne convient pas."""
    solaire, a = c.vie["solaire"], PLEIN * acceleration_disponible(c)
    x = solaire.get("plongee")
    reste = x["elan"] - x["donne"] if x else 0.0
    if x and x["sens"] < 0 or a <= 0 or "arrivee" not in solaire:
        return reste if x else None
    if not x and not c.mission["plan"]["plongees"].get("arrivee"):
        return None
    ici = {**solaire, **sortie_de_plongee(c, solaire)} if x else solaire
    fin = _fin_de_route(c, ici, a)
    return None if fin is None else reste + fin[3] + (0.0 if x else norme(fin[0])) + (fin[2].elan if fin[2] else norme(fin[1]))


def sortie_de_plongee(c, solaire):
    """Où l'on sera, et à quelle vitesse, en quittant la planète."""
    x = solaire["plongee"]
    fin = max(x["debut"] + x["duree"], float(solaire.get("secondes") or 0.0))
    place, vitesse = _port(c, x["lieu"], float(solaire.get("jour0") or c.jour) + fin / 86400.0)
    return {"position": list(place), "vitesse": list(add(tuple(vitesse), tuple(x["vitesse"]))) if x["sens"] > 0 else list(vitesse), "secondes": fin}


def _plonger(c, solaire, vers, a):
    """Tomber vers la planète et pousser au plus bas, au départ et à l'arrivée. Voir puits.py. Même réponse que _guidage, ou None
    si l'on vole autrement."""
    prevu, x = (c.mission.get("plan") or {}).get("plongees"), solaire.get("plongee")
    t = float(solaire.get("secondes") or 0.0)
    if x is None and (not prevu or "passage" in solaire or solaire.get("finit")):
        return None
    if x is None and "arrivee" not in solaire:
        solaire["arrivee"] = max(float(c.mission.get("duree") or 0) * 86400.0, t + 3600.0)
        if prevu.get("depart") and t < 3600.0:
            x = _partir_en_plongeant(c, solaire, a)
    if x is None and not prevu.get("arrivee"):
        return None
    if x is None:
        choisie, dure = solaire.get("bas") or (None, 0.0)
        attente = choisie - dure - t if choisie == solaire["arrivee"] else inf
        if 120.0 <= attente < 3600.0:   # trop près pour viser encore : le petit écart qui reste se donne avec le freinage
            solaire["file"] = True
            return RIEN
        if attente < 120.0:
            vport = _port(c, vers, float(solaire.get("jour0") or c.jour) + t / 86400.0)[1]
            x = PU.ouvrir(vers, -1, sub(tuple(solaire["vitesse"]), tuple(vport)), PLEIN * a, t)
            if x:
                solaire["plongee"], solaire["arrivee"] = x, t + x["duree"]
    if x is None:
        fin = _fin_de_route(c, solaire, PLEIN * a)
        if fin is None or fin[2] is None:
            c.mission["plan"].pop("plongees")   # trop lent, ou trop tard : on finit comme les autres
            solaire.pop("arrivee", None)
            return None
        dv, _, _, _, debut = fin
        solaire["bas"] = [solaire["arrivee"], solaire["arrivee"] - debut]
        if debut - t < 3600.0 or norme(dv) < (max(3.0, 60.0 * a) if solaire.get("file") else max(1.0, 10.0 * a)):   # se retourner pour si peu en donnerait davantage
            solaire["file"] = True
            return RIEN
        solaire.pop("file", None)
        solaire["pousse"] = norme(dv) / a
        return "transfert", mul(unit(dv), min(a, norme(dv) / 60.0))
    du, _ = PU.permis(x, t - x["debut"])
    manque = min(du, x["elan"]) - x["donne"]
    return ("plongée", mul(PU.cap(x), min(a, manque / 20.0))) if manque > 0.2 else RIEN


def _partir_en_plongeant(c, solaire, a):
    """Choisit la vitesse à laquelle quitter la planète, et ouvre la plongée."""
    de, vers, jour0 = c.mission["contenu"].get("de"), c.mission["contenu"]["vers"], float(solaire.get("jour0") or c.jour)
    t, avant, apres = float(solaire.get("secondes") or 0.0), 0.0, 0.0
    for _ in range(4):
        depart, fin = t + avant, solaire["arrivee"] - apres
        if fin - depart < 86400.0:
            return None
        p, v = _port(c, de, jour0 + depart / 86400.0)
        port, vport = _port(c, vers, jour0 + fin / 86400.0)
        x = TF.bref(tuple(p), tuple(v), tuple(port), tuple(vport), fin - depart)
        bas = x and PU.plonger(de, norme(x[0]), PLEIN * a)
        if not bas:
            return None
        la_bas = c.mission["plan"]["plongees"].get("arrivee") and PU.plonger(vers, norme(x[1]), PLEIN * a)
        avant, apres = bas.secondes, la_bas.secondes if la_bas else 0.0
    solaire["plongee"] = PU.ouvrir(de, 1, x[0], PLEIN * a, t)
    return solaire["plongee"]


def _frolant(c, solaire, sim, dt):
    """Après un pas près de la planète : son attraction fait la route, et ce que les moteurs ont vraiment donné s'ajoute."""
    x, vol = solaire["plongee"], sim.vol
    donne = sub(sub(tuple(vol.vitesse), tuple(solaire["vitesse"])), mul(TF.soleil().acceleration(tuple(solaire["position"])), dt))
    x["donne"] += max(0.0, dot(donne, PU.cap(x)))
    passe = solaire["secondes"] - x["debut"]
    place, vitesse = _port(c, x["lieu"], float(solaire.get("jour0") or c.jour) + solaire["secondes"] / 86400.0)
    if PU.finie(x, passe):
        solaire.pop("plongee")
        solaire.pop("file", None)
        if x["sens"] < 0:
            solaire["finit"] = solaire["entraine"] = True
        ecart, vite = (0.0, 0.0, 0.0), tuple(x["vitesse"]) if x["sens"] > 0 else (0.0, 0.0, 0.0)
    else:
        ecart, vite = PU.plongee(x, passe)
        solaire["arrivee"] = max(solaire["arrivee"], solaire["secondes"] + 600.0)
    vol.position = add(tuple(place), ecart)
    vol._vitesse(add(tuple(vitesse), vite))


def _entrainer(c, solaire, vol, dt):
    """La gravité de la Terre sur le vaisseau, près de la Lune où il va."""
    vers = (c.mission.get("contenu") or {}).get("vers")
    jour = float(solaire.get("jour0") or c.jour) + (solaire["secondes"] - dt / 2) / 86400.0
    if vers and (g := _entrainement(c, vers, jour)):
        vol.position = add(vol.position, mul(g, dt * dt / 2))
        vol._vitesse(add(vol.vitesse, mul(g, dt)))


def _entrainement(c, vers, jour):
    """m/s² que la planète donne à la fois à sa lune et au vaisseau qui s'en approche, en plus du Soleil. Nul pour un port qui tourne seul."""
    avant, apres = (_port(c, vers, jour + h / 86400.0)[1] for h in (-60.0, 60.0))
    r = sub(mul(sub(tuple(apres), tuple(avant)), 1 / 120.0), TF.soleil().acceleration(tuple(_port(c, vers, jour)[0])))
    return r if norme(r) > 1e-4 else None


def _approche(solaire, t, a, pos, vit, port, vport):
    """Près d'une lune, la planète entraîne les deux : on finit dans le repère du port, par une poussée linéaire dans le temps.
    S'il faut plus que le moteur ne donne, on prend plus de temps. Il en existe toujours un qui suffit."""
    loin, ecart, reste = sub(port, pos), sub(vport, vit), max(60.0, solaire["arrivee"] - t)
    while True:
        debut = add(mul(loin, 6 / reste ** 2), mul(ecart, 4 / reste))
        fin = add(mul(loin, 6 / reste ** 2), mul(ecart, 2 / reste))
        if max(norme(debut), norme(fin)) <= a:
            break
        reste *= 1.02
    solaire["arrivee"], solaire["finit"] = t + reste, True
    return ("transfert", debut) if norme(debut) > 1e-9 else None


def _elan_du_pilote(c):
    return elan_restant(c, [p for p in c.bord3d.vol.propulseurs if p.source not in c.bord3d.eteints])


def _menager(c, solaire, t, a, essai):
    """Quand les ergols ne paient plus la route prévue, on arrive plus tard plutôt que de ne pas pouvoir freiner."""
    if solaire.get("finit") or solaire.get("compte", -inf) > t - 3600.0:
        return
    solaire["compte"], permis = t, (_elan_du_pilote(c) - _pour_la_porte(solaire)) / a
    if sum(essai(solaire["arrivee"])[:2]) <= permis:
        return
    reste = max(solaire["arrivee"] - t, 3600.0)
    for i in range(1, 41):
        x = essai(t + reste * 1.05 ** i)
        if x[0] + x[1] <= min(0.97 * permis, reste * 1.05 ** i):
            solaire["arrivee"] = t + reste * 1.05 ** i
            solaire.pop("file", None)
            return


def _guidage(c):
    """Phase du vol et accélération voulue (m/s², repère solaire), ou None s'il n'y a rien à corriger.

    Rien ne s'arrête tout seul : l'élan pris reste, et il faut pousser autant dans l'autre sens pour le perdre.
    """
    solaire = c.vie.get("solaire")
    vers = (c.mission.get("contenu") or {}).get("vers") if c.mission else None
    if not solaire or not vers or "position" not in solaire:
        return None
    secondes = float(solaire.get("secondes") or 0.0)
    if max(float(solaire.get("coupe") or 0.0), float(solaire.get("escale") or 0.0)) > secondes:
        return None   # moteurs éteints, ou vaisseau amarré : voir detours.py
    port, vport = _port(c, vers, float(solaire.get("jour0") or c.jour) + secondes / 86400.0)
    rel = sub(tuple(port), tuple(solaire["position"]))
    vel = sub(tuple(solaire["vitesse"]), tuple(vport))
    dist, vitesse = norme(rel), norme(vel)
    if dist <= RAYON_PORT:
        # Dans l'enveloppe, on annule la vitesse relative.
        return ("maintien", mul(vel, -1 / 20.0)) if vitesse > 0.2 else None
    a = min(acceleration_disponible(c), _supportable(c))
    if a <= 1e-5:
        return None
    if solaire.get("route_interrompue"):
        # Le pilote de transfert calcule depuis p/v réels. Les étapes déjà
        # ordonnées restent au registre, sans rappeler leur ancien tronçon.
        if "passage" in solaire and "arrivee" not in solaire:
            solaire["arrivee"] = secondes + max(3600.0, float(c.mission.get("duree") or 0) * 86400.0 - secondes)
        return _transfert(c, solaire, vers, a)
    _etapes(c, solaire, vers, a)
    guide = _monter(c, solaire, vers, a) or _deux_temps(c, solaire, vers, a) or _tournant(c, solaire, vers, a) or _longer(c, solaire, vers, a) or _plonger(c, solaire, vers, a)
    return guide or _transfert(c, solaire, vers, a)


def _supportable(c):
    """m/s² que l'équipage accepte pendant ce vol, si le plan a dû brider le moteur pour lui."""
    plan = (c.mission or {}).get("plan") or {}
    return float(plan["acceleration"]) * 1.02 if plan.get("bridee") and plan.get("acceleration") else inf


def _angle_poussee(c, direction):
    """Angle, en radians, entre l'axe de poussée du vaisseau et une direction du repère solaire."""
    sim = getattr(c, "bord3d", None)
    if sim is None or norme(sim.plan.axe) < 1e-9:
        return pi
    axe, direction = unit(qrot(sim.vol.attitude, sim.plan.axe)), unit(direction)
    return atan2(norme(cross(axe, direction)), dot(axe, direction))


def direction_poussee(c):
    """Direction inertielle de la poussée de rendez-vous, ou None si rien n'est à corriger."""
    guide = _guidage(c)
    return unit(guide[1]) if guide and norme(guide[1]) > 1e-12 else None


def _omega_attitude(sim, direction, avant=None, taux=0.035, pas=1.0):
    """Consigne de rotation qui amène l'axe de poussée sur la direction et l'y garde.

    Loin du cap, la vitesse reste celle que les tuyères savent encore freiner.
    Près du cap, elle est proportionnelle à l'écart : l'ancienne consigne freinait
    en grand puis repartait, et le vaisseau oscillait sans fin autour de son cap.
    La raideur baisse quand le pas s'allonge, pour qu'une commande tenue une minute
    ne dépasse pas le cap.
    """
    axe = avant if avant is not None else sim.plan.axe
    if norme(axe) < 1e-9 or direction is None or norme(direction) < 1e-9:
        return (0.0, 0.0, 0.0), 1.0
    avant = unit(axe)
    inverse = (sim.vol.attitude[0], -sim.vol.attitude[1], -sim.vol.attitude[2], -sim.vol.attitude[3])
    cible = unit(qrot(inverse, direction))
    align = max(-1.0, min(1.0, dot(avant, cible)))
    pivot = cross(avant, cible)
    angle = atan2(norme(pivot), align)  # acos perd les petits angles
    if norme(pivot) < 1e-9:
        if align > 0:
            return (0.0, 0.0, 0.0), align
        pivot = cross(avant, (0.0, 0.0, 1.0) if abs(avant[2]) < 0.9 else (0.0, 1.0, 0.0))
    # Le couple vient du débattement : une tuyère à 8° ne donne pas toute sa poussée en travers.
    inertie = max(sim.vol.inertie) if sim.vol.inertie else 1.0
    autorite = sum(
        p.poussee * max(norme(sub(p.position, sim.vol.centre_masse)), 1.0) * max(sin(radians(p.angle)), 0.08)
        for p in sim.vol.propulseurs if p.source not in sim.eteints and sim.vol.ergols.get(p.carburant, 0) > 0
    )   # un moteur éteint ne tourne personne : le compter faisait tourner sans fin autour du cap
    alpha = 0.4 * autorite / max(inertie, 1.0) + 0.5 * sim.gyroscopes
    freinable = sqrt(max(0.0, 2.0 * alpha * angle))
    raideur = 1.0 / (4.0 * max(HORIZON, pas))
    return mul(unit(pivot), min(taux, freinable, raideur * angle)), align


def _cap_a_prendre(c):
    """Angle, en radians, entre l'axe de poussée et la direction de rendez-vous."""
    if getattr(c, "bord3d", None) is None:
        return 0.0
    with c.bord3d.fige():
        direction = direction_poussee(c)
        if direction is None or consigne_poussee(c) < poussee_mini(c):
            return 0.0
        return _angle_poussee(c, direction)


def prise_de_cap(c):
    """Le pilote tourne encore la coque avant de pouvoir pousser.

    Pendant cette manœuvre, le dernier effort et la masse déplacée par
    l'équipage changent la commande dès la prochaine seconde du monde.
    """
    sim = getattr(c, "bord3d", None)
    if sim is None or not c.mission or not delegation_navigation(c):
        return False
    with sim.fige():
        g = consigne_poussee(c)
        if g <= 0 or g < poussee_mini(c):
            return False
        direction = direction_poussee(c)
        return direction is not None and _angle_poussee(c, direction) > acos(ALIGNEMENT_POUSSEE)


def _reste_a_quai(c):
    solaire = c.vie.get("solaire") or {}
    return float(solaire.get("escale") or 0.0) - float(solaire.get("secondes") or 0.0)


def freinage_a_quai(c):
    """Un déplacement du bord change le couple dès la seconde suivante."""
    sim = getattr(c, "bord3d", None)
    if sim is None or _reste_a_quai(c) <= 0:
        return False
    return bool(sim.maintien_restant(ZERO) or
                (norme(sim.vol.omega) > SEUIL_ROTATION and delegation_navigation(c)))


def _pas_de_vol(c, reste):
    """Durée du prochain pas : fine en manœuvre et en approche, longue quand le cap est tenu."""
    sim = c.bord3d
    a_quai = _reste_a_quai(c)
    if a_quai > 0:
        # Le bord peut être interrompu à chaque seconde. Garder ce pas pour
        # les efforts du freinage, sans réallouer les tuyères à chaque tranche.
        tenue = sim.maintien_restant(ZERO)
        if tenue:
            return min(1.0, tenue, reste, a_quai)
        limite = 1.0 if sim.mode == "auto" and norme(sim.vol.omega) > SEUIL_ROTATION else PAS_LARGE
        return min(limite, reste, a_quai)
    pousse = any(p.gaz > 0 for p in sim.vol.propulseurs) or any(norme(e.force()) > 1e-12 for e in sim.vol.efforts)
    cap, omega = _cap_a_prendre(c), norme(sub(tuple(sim.vol.omega), _rotation_de_route(c)))
    lent = (c.vie.get("solaire") or {}).get("arrivee") is not None   # un moteur faible tourne le vaisseau en un quart d'heure
    h = min(PAS_CALME, reste)
    if (lent or not c.mission) and (omega * PAS_LARGE < 0.005 if pousse or cap else omega <= SEUIL_ROTATION):
        h = min(PAS_LARGE, reste)   # la coque ne tourne presque pas, et rien n'arrive plus vite que cela
    if cap > 0.06 or omega > 0.004:
        h = min(h, min(20.0, max(2.0, 0.02 / max(omega, 1e-9))) if lent else 2.0)
    elif cap > 0.02 or omega > 0.0005:
        h = min(h, 30.0 if lent else 10.0)
    elif pousse and omega > 0.0001:
        h = min(h, 60.0)
    elif pousse and cap > 0.005:   # un moteur mal centré laisse un degré d'écart, stable : la route se corrige d'elle-même
        h = min(h, 120.0)
    if pousse and norme(sim.cible_acc) > 0.05:   # un moteur fort, mal centré, renverse le vaisseau en deux minutes sans pilote
        h = min(h, 30.0)
    elan, jets = _lance(c)
    debit = sum(p.poussee * p.gaz * p.consommation / p.ejection for p in jets if p.ejection)
    if elan and debit:   # l'élan du départ s'arrête à la seconde prévue
        h = min(h, 60.0, max(1.0, (sim.vol.ergols[jets[0].carburant] - c.vie["solaire"]["lance"]) / debit))
    x = (c.vie.get("solaire") or {}).get("coup")
    if x:   # le premier coup s'arrête à la vitesse prévue
        h = min(h, max(1.0, 0.5 * (norme(x["elan"]) - _donne(c, x)) / max(acceleration_disponible(c), 1e-9)))
    x = (c.vie.get("solaire") or {}).get("plongee")
    if x:   # ni plus long que la poussée en cours, ni au-delà de l'heure de la prochaine
        passe = float(c.vie["solaire"].get("secondes") or 0.0) - x["debut"]
        du, attente = PU.permis(x, passe)
        manque = min(du, x["elan"]) - x["donne"]
        if manque > 0.2:
            return min(h, max(5.0, 0.5 * manque / x["acceleration"]))
        return min(h, max(5.0, attente if attente < inf else x["duree"] - passe))
    etat = _rendez_vous(c)
    arrivee = (c.vie.get("solaire") or {}).get("arrivee")
    if etat and arrivee is not None:   # moteur faible : le pas suit le temps qui reste
        fin, part = (60.0, 0.06) if "passage" in c.vie["solaire"] else (2.0, 0.02)   # on s'arrête à côté d'une épave, on ne s'y amarre pas
        h = min(h, max(fin, part * (arrivee - float(c.vie["solaire"].get("secondes") or 0.0))))
        fin, dure = c.vie["solaire"].get("bas") or (None, 0.0)
        if fin == arrivee:   # sans passer l'heure où la plongée commence
            h = min(h, max(10.0, fin - dure - 60.0 - float(c.vie["solaire"].get("secondes") or 0.0)))
        # Le moteur peut n'être pas encore allumé : sans la poussée à venir, un moteur fort dépassait de loin une petite correction.
        if (pousse or cap and not c.vie["solaire"].get("file")) and not c.vie["solaire"].get("finit") and not c.vie["solaire"].get("spirale") and not c.vie["solaire"].get("evasion"):   # ni plus long que la poussée qui reste à donner
            h = min(h, max(10.0, 0.5 * float(c.vie["solaire"].get("pousse") or h)))
    elif etat and (etat[0] < 20000.0 or etat[1] < 40.0):
        h = min(h, 2.0)
    return h


def integrer_vol(c, secondes):
    """Enregistre le vol. Avec le volume, la position solaire est celle de Vol3D."""
    if secondes <= 0 or not c.mission:
        return
    if suivre_vol(c, secondes):
        return
    solaire = placer_solaire(c)
    if not solaire:
        return
    vers = (c.mission.get("contenu") or {}).get("vers")
    if not vers:
        return
    # Sans volume, le plan historique peut encore estimer le trajet.
    delegation = delegation_navigation(c)
    poussee = float(PR.utile(c)[0] or 0.0) if delegation else 0.0
    moteurs = [t for _, t in c.vaisseau.tuiles() if "poussee" in CT.TUILES[t["type"]] and t["etat"] >= 300]
    if not moteurs or sum(_reserves(c)["ergols"].values()) <= 1e-6 or not delegation:
        poussee = 0.0
    solaire["secondes"] = float(solaire.get("secondes") or 0.0)
    pos = list(solaire["position"])
    vel = list(solaire["vitesse"])
    reste = float(secondes)
    while reste > 1e-9:
        h = min(60.0, reste)
        dest, vdest = _port(c, vers, float(solaire.get("jour0") or c.jour) + solaire["secondes"] / 86400.0)
        rel = sub(tuple(dest), tuple(pos))
        dist = norme(rel)
        if poussee > 0 and dist > 1.0:
            rapprochement = max(0.0, dot(rel, sub(tuple(vel), tuple(vdest))) / dist)
            reserve = 400.0 + rapprochement * 240.0
            vmax = sqrt(max(0.0, 2.0 * _freinage_disponible(c) * max(dist - reserve, 0.0)))
            if dist < 20000.0:
                vmax = min(vmax, max(1.5, (dist - 800.0) / 80.0))
            voulu = add(tuple(vdest), mul(rel, min(vmax, dist / max(h, 1.0)) / dist))
            ecart = sub(voulu, tuple(vel))
            n = norme(ecart)
            if n > 1e-6:
                dv = min(poussee * h, n)
                vel = list(add(tuple(vel), mul(ecart, dv / n)))
        elif dist <= 1.0:
            vel = list(vdest)
        pos = list(add(tuple(pos), mul(tuple(vel), h)))
        solaire["secondes"] += h
        reste -= h
    solaire["position"] = pos
    solaire["vitesse"] = vel
    solaire["jour"] = c.jour
    solaire["delegation"] = delegation


def _inertie(plan, masse):
    xs = [c3[0] for c3 in plan.cases] or [0]
    ys = [c3[1] for c3 in plan.cases] or [0]
    zs = [c3[2] for c3 in plan.cases] or [0]
    dx, dy, dz = ((max(a) - min(a) + 1) * 2 for a in (xs, ys, zs))
    return tuple(max(1.0, masse * d / 12) for d in (dy * dy + dz * dz, dx * dx + dz * dz, dx * dx + dy * dy))


def _vol(c, plan):
    ergols = {k: max(0.0, float(v) * 1000) for k, v in PA.ergols_presents_t(c).items()}
    # Même masse que la navigation : tuiles, parois migrées, poignées, charge, personnes.
    seche = max(1.0, PA.masse_seche_carriere_t(c) * 1000.0)
    return Vol3D(seche, ergols, _inertie(plan, seche + sum(ergols.values())), centre_masse=PA.centre_vol(plan))


def rafraichir_masse(c, oublier=True):
    """Met à jour masse, centre et inertie. Le cache de structure n'est oublié qu'après un changement."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    if oublier:
        PA.oublier_masse(sim.plan)
    vol = _vol(c, sim.plan)
    sim.vol.masse_seche = vol.masse_seche
    sim.vol.inertie = vol.inertie
    sim.vol.centre_masse = vol.centre_masse
    sim.masse_plan = sim.plan.masse_ajoutee
    _poser_ergols(c, sim)


PROTOTYPE = {"pont": "fixe", "arrime": "sanglee", "renforce": "renforcee", "haute_g": "integrale"}


def _accorder_montages(c, plan):
    """Le garant de départ vit en apesanteur : ses équipements sont sanglés, comme le prévoit son aménagement."""
    for cell in plan.cases.values():
        for o in cell.objets:
            o.variante = PROTOTYPE.get(o.variante, o.variante)
            if GR.actif(c) and o.variante == "fixe" and c.technos.get("sangles_poches"):
                o.variante = "sanglee"


PRISES = "guide_fils"  # câbles et poignées de traversée, objet du catalogue
PRISE_COMPOSANTS = 1


def _fiche_prise():
    return CAP.definition(PRISES)


def _masse_prise():
    phys = physique(PRISES)
    if phys is None:
        raise ValueError("La masse de la poignée vient de sa fiche.")
    return float(phys.masse)


def _prise_utile(o):
    return CAP.maintien(o)


def _prises_presentes(plan):
    return any(CAP.maintien(o) for cell in plan.cases.values() for o in cell.objets)


def _objet_prise(face, etat=1000, payee=False):
    fiche_ = _fiche_prise()
    capacites = {"maintien": 1}
    if payee:
        capacites["payee"] = 1
    # Le prix du catalogue sert à l'achat. La pose dans le volume ne repasse pas par le devis d'essai.
    return Objet(fiche_["nom"], face, 0, "arrime", PRISES, _masse_prise(), etat, capacites=capacites)


def _case_chantier(case):
    case = tuple(case) if not isinstance(case, str) else case
    if isinstance(case, tuple) and len(case) == 2:
        return (*case, 0)
    return tuple(case)


def _noter_prises(c, sim=None):
    """La liste de carrière suit le volume. Une poignée détruite y reste, à l'état nul."""
    sim = sim or getattr(c, "bord3d", None)
    if sim is None:
        return
    inverse = getattr(c, "cases_chantier", {}) or {}
    liste = []
    for case, cell in sim.plan.cases.items():
        chantier = inverse.get(tuple(case))
        if chantier is None:
            continue
        chantier = _case_chantier(chantier)
        for o in cell.objets:
            if o.type == PRISES:
                liste.append({"case": list(chantier), "face": list(o.face), "etat": int(o.etat),
                              "payee": bool(o.capacites.get("payee"))})
    c.vie["prises"] = liste


def _poser_prises(c, plan):
    """Dotation de départ : une poignée par volume habitable. Ce n'est pas une reconstruction."""
    if c.vie.get("prises_posees"):
        return
    table = correspondance(c.vaisseau)
    echelles = {table.get(p) for p, t in c.vaisseau.tuiles() if CT.TUILES[t["type"]].get("monte")}   # on s'y tient aux barreaux
    for case, cell in plan.cases.items():
        if not cell.accessible or case in echelles or any(o.type == PRISES for o in cell.objets):
            continue
        occupees = {o.face for o in cell.objets}
        face = next((s for s in cell.surfaces if s.ferme and s.etat >= 300 and s.normale not in occupees), None)
        if face is None:   # au milieu d'une grande salle, elle se visse au carter de la machine, ou au bord de la trappe
            face = next(iter(cell.surfaces), None)
        if face is None:
            continue
        cell.objets.append(_objet_prise(face.normale))
        plan.masse_ajoutee += _masse_prise()
    c.vie["prises_posees"] = True


def _reprendre_prises(plan, ancien):
    """Une reconstruction garde les poignées déjà posées, y compris celles qui sont détruites."""
    if ancien is None:
        return
    for case, cell in plan.cases.items():
        vieux = ancien.plan.cases.get(case)
        if not vieux:
            continue
        cell.objets = [o for o in cell.objets if o.type != PRISES]
        cell.objets.extend(o for o in vieux.objets if o.type == PRISES)


def _projeter_prises(c, plan, tours=None):
    """Replace les poignées de carrière après un changement de plan."""
    table = correspondance(c.vaisseau, tours=tours)
    for prise in c.vie.get("prises") or []:
        vol = table.get(_case_chantier(prise["case"]))
        if vol is None or vol not in plan.cases:
            continue
        face = tuple(prise["face"])
        cell = plan.cases[vol]
        deja = next((o for o in cell.objets if o.type == PRISES and tuple(o.face) == face), None)
        if deja is not None:
            deja.etat = int(prise.get("etat", 1000))
            if prise.get("payee"):
                deja.capacites["payee"] = 1
            continue
        if cell.surface(face) is None:
            continue
        cell.objets.append(_objet_prise(face, int(prise.get("etat", 1000)), bool(prise.get("payee"))))
        plan.masse_ajoutee += _masse_prise()


def _face_volume(c, case, face):
    if isinstance(face, (list, tuple)):
        return tuple(face)
    nom = str(face)
    if nom not in P3.PAROIS:
        raise ValueError("Face inconnue")
    return tuple(P3._Plan(c.vaisseau).direction(_case_chantier(case), P3.PAROIS[nom]))


def poser_prise(c, case, face, payer=False):
    """Installe une poignée. Refuse une face absente, ouverte, trop abîmée ou déjà prise."""
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    volume = case_volume(c, case) if not (isinstance(case, (list, tuple)) and tuple(case) in c.bord3d.plan.cases) else tuple(case)
    if volume is None:
        volume = tuple(case)
    face = _face_volume(c, case if case_volume(c, case) else volume, face)
    sim = c.bord3d
    cell = sim.plan.cases.get(tuple(volume))
    if cell is None or not cell.accessible:
        raise ValueError("Volume non habitable")
    surface = cell.surface(face)
    if surface is None or not surface.ferme or surface.etat < 300:
        raise ValueError("Face incompatible")
    if any(tuple(o.face) == face for o in cell.objets):
        raise ValueError("Face occupée")
    if payer:
        if OB.nombre(c, "composants") < PRISE_COMPOSANTS:
            raise ValueError("Il faut un composant pour poser une poignée.")
        prix = round(c.prix_composant())
        if c.credits < prix:
            raise ValueError("Crédits insuffisants pour poser une poignée.")
        OB.consommer(c, "composants", PRISE_COMPOSANTS)
        c.credits -= prix
    objet = _objet_prise(face, payee=payer)
    sim.plan.poser(tuple(volume), objet)
    _noter_prises(c)
    rafraichir_masse(c)
    return objet


def retirer_prise(c, case, face):
    """Démonte une poignée. La moitié du composant revient."""
    if getattr(c, "bord3d", None) is None:
        raise ValueError("Le volume n'est pas ouvert.")
    volume = case_volume(c, case)
    if volume is None and tuple(case) in c.bord3d.plan.cases:
        volume = tuple(case)
    if volume is None:
        raise ValueError("Case inconnue")
    face = _face_volume(c, case, face)
    cell = c.bord3d.plan.cases[tuple(volume)]
    objet = next((o for o in cell.objets if o.type == PRISES and tuple(o.face) == face), None)
    if objet is None:
        raise ValueError("Aucune poignée sur cette face")
    cell.objets.remove(objet)
    c.bord3d.plan.masse_ajoutee = max(0, c.bord3d.plan.masse_ajoutee - objet.masse)
    rafraichir_masse(c)
    if objet.etat >= 300 and objet.capacites.get("payee"):
        piles = [tuple(p["case"]) for p in OB.etat(c)["piles"] if p["objet"] == "composants"]
        ou = piles[0] if piles else next(iter(c.vaisseau.cases))
        OB.poser(c, "composants", 1, ou)
        c.credits += round(c.prix_composant()) // 2
    _noter_prises(c)
    c.vie["prises_posees"] = True
    return objet


def reparer_prises(c):
    """Remet en état les poignées abîmées, contre un composant chacune."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return 0
    n = 0
    for cell in sim.plan.cases.values():
        for o in cell.objets:
            if o.type != PRISES or o.etat >= 1000:
                continue
            if OB.nombre(c, "composants") < 1:
                _noter_prises(c)
                return n
            OB.consommer(c, "composants", 1)
            o.etat = 1000
            n += 1
    if n:
        _noter_prises(c)
    return n


def projeter_degats(c, reconcilier=True):
    """Reporte l'état des tuiles sur le volume déjà ouvert, sans nouveau vol."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    ici = {}
    for machine in sim.machines.values():
        ici.setdefault(tuple(machine.case), []).append(machine)
    for case, d in c.vaisseau.cases.items():
        p = case_volume(c, case)
        if p is None or p not in sim.plan.cases:
            continue
        cell = sim.plan.cases[p]
        tuile = d.get("structure") or d.get("equipement")
        if tuile:
            cell.etat = tuile["etat"]
        equipement = d.get("equipement")
        if not equipement:
            continue
        for machine in ici.get(tuple(p), ()):
            if machine.objet.type == equipement["type"] and machine.objet.modifs != equipement.get("modifs", []):
                machine.objet.modifs = list(equipement.get("modifs", ()))
            # Une usure de moins d'un point, prise dans le volume, attend d'en faire un entier.
            if machine.objet.type == equipement["type"] and not 0 <= equipement["etat"] - machine.objet.etat < 1:
                machine.objet.etat = equipement["etat"]
    if reconcilier:
        sim.reconcilier()


def _reprendre_vol(sim, ancien):
    """Une nouvelle géométrie garde le vol déjà commencé."""
    if ancien is None:
        return
    vol, avant = sim.vol, ancien.vol
    vol.position = tuple(avant.position)
    vol._vitesse(tuple(avant.vitesse))
    vol.attitude = tuple(avant.attitude)
    vol.omega = tuple(avant.omega)
    vol.alpha = tuple(avant.alpha)
    vol.acceleration = tuple(avant.acceleration)
    vol.propre = avant.propre
    vol.temps = avant.temps
    vol.ergols = dict(avant.ergols)
    sim.chaleur, sim.charge = ancien.chaleur, ancien.charge
    sim.chaleur_locale, sim.regime, sim.en_tenue = ancien.chaleur_locale, ancien.regime, ancien.en_tenue
    for case, gaz in ancien.gaz.items():
        if case in sim.gaz:
            sim.gaz[case] = tuple(gaz)
            sim.vapeur[case]=ancien.vapeur.get(case,0.)
            sim.temperature_air[case]=ancien.temperature_air.get(case,20.)
    for case in sim.gaz:
        if case not in ancien.gaz:sim.vapeur[case]=0.
    sim.condensat=ancien.condensat;sim.eau_latente=ancien.eau_latente
    sim.perte_vapeur=ancien.perte_vapeur+sum(x for k,x in ancien.vapeur.items() if k not in sim.gaz)
    for case, ouverte in ancien.portes.items():
        if case in sim.portes:
            sim.portes[case] = ouverte
    for nom, vie in ancien.vies.items():
        if nom in sim.vies:
            sim.vies[nom].sante = vie.sante
            sim.vies[nom].fatigue = vie.fatigue
    sim.journal = list(ancien.journal)
    for case, cell in sim.plan.cases.items():
        vieux = ancien.plan.cases.get(case)
        if not vieux:
            continue
        avant = {tuple(s.normale): s for s in vieux.surfaces}
        for surface in cell.surfaces:
            ancienne = avant.get(tuple(surface.normale))
            if ancienne is not None:
                surface.etat = ancienne.etat
                surface.ouverture = ancienne.ouverture


def empreinte_plan(c):
    """Cases, types, matériaux, faces et réglages. L'état d'usure n'y entre pas."""
    lignes = []
    for case in sorted(c.vaisseau.cases, key=lambda k: tuple(k) if isinstance(k, tuple) else (k,)):
        d = c.vaisseau.cases[case]
        for couche in ("structure", "equipement"):
            t = d.get(couche)
            if not t:
                continue
            lignes.append((tuple(case) if isinstance(case, (tuple, list)) else case, couche, t.get("type"), t.get("materiau"),
                           t.get("face"), t.get("config"), t.get("orientation"), *(t.get("blindage") or {}).values()))
    return tuple(lignes)


def actualiser(c):
    """Réparation ou usure : on reporte les états. Un changement de plan reconstruit, en gardant le vol."""
    if getattr(c, "bord3d", None) is None:
        return None
    if not getattr(c, "cases3d", None) or set(c.cases3d) != set(c.vaisseau.cases) or getattr(c, "empreinte3d", None) != empreinte_plan(c):
        return reconstruire(c)
    projeter_degats(c)
    return c.bord3d


def reconstruire(c, tours=None):
    """Met à jour la géométrie. Le vol, l'air et les personnes déjà là ne repartent pas de zéro."""
    ancien = getattr(c, "bord3d", None)
    if ancien is not None:
        _noter_prises(c, ancien)
    plan_d, _jets = P3.convertir(c.vaisseau, _gens(c), tours=tours)
    plan = Plan3D.importer(plan_d)
    PA.unifier_parois(plan)
    PA.migrer_materiel(c)
    ESP.migrer_profil(plan)
    if ancien is not None and getattr(ancien.plan, "reseaux", None) is not None:
        plan.reseaux = ancien.plan.reseaux
    elif c.vie.get("reseaux"):
        plan.reseaux = Reseau.importer(c.vie["reseaux"])
    else:
        plan.reseaux = Reseau()
    _accorder_montages(c, plan)
    _reprendre_prises(plan, ancien)
    if c.vie.get("prises"):
        _projeter_prises(c, plan, tours=tours)
    if not _prises_presentes(plan):
        _poser_prises(c, plan)
    elif not c.vie.get("prises_posees"):
        c.vie["prises_posees"] = True
    vol = _vol(c, plan)
    sim = Simulation3D(plan, vol, _stocks(c) if ancien is None else dict(ancien.stocks))
    sim.besoins_externes = True
    sim.pas_max = PAS_LARGE
    sim.gyroscopes = GYROSCOPES
    effets = dict(getattr(c.vaisseau, "effets", None) or {})
    if effets:
        sim.appliquer_technologies(effets)
    _ouvrir_portes_interieures(sim)
    _reprendre_vol(sim, ancien)
    if ancien is None:
        _poser_ergols(c, sim)
    c.bord3d = sim
    c.cases3d = correspondance(c.vaisseau, tours=tours)
    c.cases_chantier = {tuple(p): tuple(k) if isinstance(k, tuple) else k for k, p in c.cases3d.items()}
    c.empreinte3d = empreinte_plan(c)
    brancher(c)
    if ancien is None:
        synchroniser(c)
    else:
        _replacer_gens(c)
    _noter_prises(c)
    _preparer_profil(c)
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
    """Reprend une simulation enregistrée, ou en construit une. Une sauvegarde illisible n'est pas remplacée en silence."""
    if sauve:
        try:
            sim = Simulation3D.importer(sauve)
        except (KeyError, TypeError, ValueError) as erreur:
            raise ValueError("Le bord physique de cette sauvegarde est illisible : " + str(erreur)) from erreur
        sim.besoins_externes = True
        sim.pas_max = PAS_LARGE
        sim.gyroscopes = GYROSCOPES
        c.bord3d = sim
        c.cases3d = correspondance(c.vaisseau)
        c.cases_chantier = {tuple(p): k for k, p in c.cases3d.items()}
        c.empreinte3d = empreinte_plan(c)
        brancher(c)
        _reprendre_ergols(c)
        effets = dict(getattr(c.vaisseau, "effets", None) or {})
        if effets and not sim.effets_techno:
            sim.appliquer_technologies(effets)
        if not _prises_presentes(sim.plan):
            _poser_prises(c, sim.plan)
        elif not c.vie.get("prises_posees"):
            c.vie["prises_posees"] = True
        _noter_prises(c)
        _preparer_profil(c)
        return sim
    return reconstruire(c)


def _preparer_profil(c):
    """Ouvre le profil de construction. Une lecture de masse n'appelle pas cette fonction."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    ESP.migrer_profil(sim.plan)
    if sim.plan.reseaux is None:
        sauve = c.vie.get("reseaux")
        sim.plan.reseaux = Reseau.importer(sauve) if sauve else Reseau()
    COMP.assurer(c)
    if sim.plan.reseaux.present():
        COMP.declarer(c, "reseaux", "detaille")
        c.vie["reseaux"] = sim.plan.reseaux.exporter()
    _avancer_travaux_reseau(c, 0.0)


def _port_de(reseau, proprietaire, domaine):
    return next((p["id"] for p in reseau.ports.values()
                 if p["proprietaire"] == proprietaire and p["domaine"] == domaine), None)


def raccorder_machine(c, uid, domaine=None):
    """Enregistre le port d'une machine. Ne la relie pas toute seule au réseau."""
    _preparer_profil(c)
    sim = c.bord3d
    machine = sim.machines.get(uid)
    if machine is None:
        raise ValueError("Machine inconnue")
    domaine = domaine or ("electricite" if machine.fiche.get("energie") else "liquide")
    type_ = getattr(machine.objet, "type", "")
    proprietaire = ("reservoir:" + uid) if str(type_).startswith("reservoir") else uid
    existant = _port_de(sim.plan.reseaux, proprietaire, domaine)
    if existant:
        return existant
    port = sim.plan.reseaux.ajouter_port(
        proprietaire, domaine, position=sim.plan.position(machine.case), orientation=machine.objet.face)
    c.vie["reseaux"] = sim.plan.reseaux.exporter()
    COMP.declarer(c, "reseaux", "detaille")
    return port


def _avancer_travaux_reseau(c, minutes):
    travaux = list(c.vie.get("travaux_reseau") or [])
    if not travaux:
        return
    reste = []
    for job in travaux:
        job = dict(job)
        job["minutes"] = float(job.get("minutes") or 0.0) - float(minutes)
        if job["minutes"] > 1e-9:
            reste.append(job)
            continue
        _poser_segment_paye(c, job)
    c.vie["travaux_reseau"] = reste


PILES = ("rations", "medicaments", "composants", "extincteur", "outils", "combinaison", "livres", "tissus", "dechets")


def brancher(c):
    """Le moteur 3D prélève les piles de la carrière, pas un second stock."""
    sim = c.bord3d
    sim.prendre_carriere = lambda k, n: _prendre_carriere(c, k, n)
    sim.apres_colmater = lambda case, n: _colmater_carriere(c, case, n)
    from . import operateurs as OP
    from . import familles as FAM, sante as SA
    sim.vivants_carriere = lambda: set(OP.vivants(c)) | {n for n in FAM.presents(c) if not (SA.corps(c,n) or {}).get("decede")}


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
    if getattr(c, "bord3d", None) is None or not getattr(c, "cases3d", None):
        return None
    case = tuple(case)
    if len(case) == 2:
        case = (*case, 0)
    return c.cases3d.get(case) or c.cases3d.get(tuple(case[:2]))


def pas_volume(c, case, nom=None):
    """Cases du chantier joignables d'un pas, selon les ouvertures du volume 3D."""
    p = case_volume(c, case)
    sim = getattr(c, "bord3d", None)
    if p is None or sim is None:
        return None
    inverse = getattr(c, "cases_chantier", {})
    voisines = []
    urgence = not sim.respirable(p) or nom in sim.en_tenue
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


def _replacer_gens(c):
    """Les quarts restent l'autorité des ordres. Le volume reçoit seulement qui est où."""
    sim = c.bord3d
    if not getattr(c, "cases3d", None) or set(c.cases3d) != set(c.vaisseau.cases):
        c.cases3d = correspondance(c.vaisseau)
        c.cases_chantier = {tuple(p): k for k, p in c.cases3d.items()}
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
            sim.plan.gens[nom] = Personne(nom, p, bottes=PS.bottes_de(c, nom))
        else:
            personne.case = p
            personne.bottes = PS.bottes_de(c, nom)
        voulus[nom] = sim.plan.gens[nom]
    from . import familles as FAM, sante as SA
    sim.dependants={}
    masses={};tailles={}
    for nom,e in FAM.presents(c).items():
        p=case_volume(c,tuple(e["case"])) if e.get("case") is not None else None
        sim.dependants[nom]=(p,FAM.respiration_dependant(c,nom))
        if p not in sim.plan.cases or not sim.plan.cases[p].accessible:continue
        personne=sim.plan.gens.get(nom)
        if personne is None:personne=sim.plan.gens[nom]=Personne(nom,p,bottes=False)
        personne.case=p
        voulus[nom]=personne
        masses[nom]=(SA.corps(c,nom) or {}).get("masse_kg",3.3)
        tailles[nom]=e.get("taille_m",.50)
    sim.plan.masses_personnes=masses
    sim.plan.tailles_personnes=tailles
    for nom in list(sim.plan.gens):
        if nom not in voulus:
            del sim.plan.gens[nom]
    # Une marche modifie le bras de levier sans attendre la poussée suivante.
    # La clé de masse du plan tient compte des cases et des masses humaines.
    sim.vol.centre_masse = PA.centre_vol(sim.plan)
    sim.reconcilier()
    _feux(c)


def synchroniser(c, *, piloter=True):
    """Relie les ordres de carrière au volume, sans recréer le vol."""
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return
    # L'état des tuiles reste l'autorité : un moteur détruit ne pousse plus.
    if not getattr(c, "cases3d", None) or set(c.cases3d) != set(c.vaisseau.cases) or getattr(c, "empreinte3d", None) != empreinte_plan(c):
        actualiser(c)
        sim = c.bord3d
    else:
        projeter_degats(c, reconcilier=False)
    if CR.surveiller(c):
        projeter_degats(c, reconcilier=False)
    sim.en_tenue = frozenset(TN.portees(c))
    _replacer_gens(c)
    for k, n in _stocks(c).items():
        if k in ("eau",) and k in sim.stocks and not EAU.actif(c):
            continue
        sim.stocks[k] = n
    if sim.gaz:
        sim.stocks["air"] = _air_du_volume(sim)
    _distribuer_oxygene(c)
    _reprendre_ergols(c)
    # Les ergols restants se relisent. La structure déjà pesée reste en cache.
    rafraichir_masse(c, oublier=False)
    placer_solaire(c)
    if piloter:
        _consigne(c)
    _noter_prises(c)


def _distribuer_oxygene(c):
    """Les bouteilles ne comblent que les pièces que leurs tuyaux atteignent. Elles ne gardent pas plus que ce qui tient encore."""
    sim, v = c.bord3d, c.vaisseau
    if not CD.actif(v, "oxygene"):
        sim.zones_oxygene = None
        return
    ici = CD.desservies(v, "oxygene")
    sim.zones_oxygene = {z for case in ici if (z := sim.zone_case.get(case_volume(c, case))) is not None}
    sim.stocks["oxygene"] = min(sim.stock("oxygene"), capacite_oxygene(c))


def fuites_oxygene(c):
    """Un jour de fuite : chaque paroi rompue laisse filer l'oxygène de sa conduite."""
    sim = getattr(c, "bord3d", None)
    if sim is not None and CD.actif(c.vaisseau, "oxygene") and "oxygene" in sim.stocks:
        sim.stocks["oxygene"] = max(0.0, sim.stocks["oxygene"] - CD.FUITE_OXYGENE * len(CD.percees(c.vaisseau)))


def _rendez_vous(c):
    """Distance et vitesse relatives au port, ou None si le référentiel solaire manque."""
    solaire = c.vie.get("solaire")
    vers = ((c.mission or {}).get("contenu") or {}).get("vers")
    if not solaire or not vers or "position" not in solaire or "vitesse" not in solaire:
        return None
    secondes = float(solaire.get("secondes") or 0.0)
    jour0 = float(solaire.get("jour0") or c.jour)
    port, vport = _port(c, vers, jour0 + secondes / 86400.0)
    rel = sub(tuple(port), tuple(solaire["position"]))
    vel = sub(tuple(solaire["vitesse"]), tuple(vport))
    dist = norme(rel)
    rapprochement = dot(rel, vel) / dist if dist > 1.0 else 0.0
    return dist, norme(vel), rapprochement


def consigne_poussee(c):
    """Poussée demandée, en g. Le plan estime ; le rendez-vous commande une poussée que le bord peut tenir."""
    if not c.mission or not delegation_navigation(c):
        return 0.0
    limite = acceleration_disponible(c) / G
    if limite <= 0:
        return 0.0
    guide = _guidage(c)
    if guide is None:
        return 0.0
    return min(limite, norme(guide[1]) / G)


POUSSEE_MINI = 5e-5   # g : sous ce seuil, le moteur s'arrête


def poussee_mini(c):
    """g : la plus petite poussée qui vaut la peine d'allumer. Un moteur ionique ne donne qu'un cinquante millième de g, mais pendant des mois."""
    return min(POUSSEE_MINI, 0.1 * acceleration_disponible(c) / G)


def _consigne(c, pas=1.0):
    with c.bord3d.fige():
        _commander(c, pas)


def _commander(c, pas):
    """Règle les moteurs pour le prochain pas."""
    sim = c.bord3d
    if not c.mission:
        if sim.mode != "manuel" or any(p.gaz for p in sim.vol.propulseurs):
            sim.arreter()
        return
    if not delegation_navigation(c):
        if sim.mode != "manuel" or any(p.gaz for p in sim.vol.propulseurs):
            sim.arreter()
        return
    _garder_appoint(c)   # avant de choisir l'heure d'arrivée : l'appoint fausserait la poussée dont on dispose
    a_quai = _reste_a_quai(c)
    if a_quai > 0 and sim.maintien_restant(ZERO):
        # La masse diminue même sans synchronisation par le client.
        sim.vol.inertie = _inertie(sim.plan, sim.vol.masse)
        return  # la relecture du bord ne révoque pas le freinage en cours
    g = consigne_poussee(c)
    # Sans ergols, la poussée disponible et son seuil valent tous deux
    # zéro. Au quai, les gyroscopes gardent la même échéance de freinage.
    if (a_quai > 0 and g == 0) or g < poussee_mini(c):
        if (c.vie.get("solaire") or {}).get("arrivee") is not None and norme(sim.vol.omega) > SEUIL_ROTATION:
            # À quai, le pilote vise la rotation nulle sur une minute du bord,
            # même si la demande d'avance se termine pendant cette minute.
            sim.tenir(ZERO, pas=min(MINUTE, a_quai) if a_quai > 0 else pas)
        else:
            sim.arreter()
        return
    placer_vol_solaire(c)
    suivre_vol(c, 0.0)
    etat = _rendez_vous(c)
    sim._approche = bool(etat and etat[0] < 20000.0)
    direction = direction_poussee(c)
    omega, align = _omega_attitude(sim, direction, sim.plan.axe, pas=pas) if direction is not None else ((0.0, 0.0, 0.0), 1.0)
    omega = add(omega, _rotation_de_route(c))
    # Même allocateur que le combat et le banc : la carrière demande une accélération et une rotation.
    # Les propulseurs placés produisent la force ; on ne règle pas chaque tuyère à la main.
    # Tant que l'axe n'est pas à peu près pris, on tourne sans pousser. Ensuite on pousse et on corrige ensemble.
    if direction is not None and align < ALIGNEMENT_POUSSEE:
        sim.tenir((0.0, 0.0, 0.0), omega, pas)
        return
    # Une petite marge de poussée reste pour tenir le cap : à fond partout, plus rien n'annule le couple.
    g = min(g, MARGE_CAP * acceleration_disponible(c) / G)
    elan, jets = _lance(c)
    if elan:   # le coup de départ : l'appoint s'allume, sans dépasser ce que le plan promet à l'équipage
        sim.eteints -= {p.source for p in jets}
        pleine = sum(p.poussee * sim._plafond(p) for p in jets) / sim.vol.masse
        g = MARGE_CAP * min(pleine * sim.rendement(), c.mission["plan"]["lance"]["acceleration"]) / G
    sim.tenir(mul(sim.plan.axe, g * G), omega, pas)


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


CO2_MORTEL = 12000.0   # Pa de gaz carbonique où l'on ne tient plus ; dès 4 000 Pa, la tête tourne


def _souffle(sim, case):
    """De 1000 (air sain) à 0. On faiblit bien avant de mourir : oxygène sous 16 kPa, gaz carbonique au-delà de 4 kPa."""
    if sim.p(case) < P_MIN:
        return 0
    oxygene = (sim.o2(case) - 8000.0) / 8000.0
    carbone = (CO2_MORTEL - sim.co2(case)) / (CO2_MORTEL - 4000.0)
    return round(1000 * min(1.0, max(0.0, min(oxygene, carbone))))


def _oxygene(c, minutes=1.0, *, ceinture=None):
    """L'air de la case, ou celui de la tenue, règle l'apport d'oxygène du corps anatomique."""
    gens = (c.vie.get("sante") or {}).get("gens") or {}
    if not gens or getattr(c, "bord3d", None) is None:
        return
    from . import sante as SA
    souffles = {}
    for nom, p in gens.items():
        personne = c.bord3d.plan.gens.get(nom)
        if personne is None or p.get("decede") or nom in getattr(c.bord3d,"dependants",{}):
            continue
        souffles[nom] = _souffle(c.bord3d, personne.case)
    tenues = TN.avancer(c, minutes, souffles)
    for nom, apport in souffles.items():
        p, apport = gens[nom], tenues.get(nom, apport)
        from . import physiologie as PH
        personne = c.bord3d.plan.gens[nom]
        if nom not in tenues:
            pression = c.bord3d.pression_totale(personne.case)
            azote = max(0., c.bord3d.p(personne.case)-c.bord3d.o2(personne.case)-c.bord3d.co2(personne.case))
            PH.pression(c, nom, p, pression, minutes=minutes, azote_pa=azote)
        else:
            PH.pression(c,nom,p,TN.PRESSION_INTERNE_PA,minutes=minutes,azote_pa=0.)
        PH.rayonnement(c, p, minutes, nom=nom,ceinture=ceinture)
        if apport != p["apport_o2"]:
            SA.regler_oxygene(c, nom, apport, int(p["minute"]))
    from . import medecine_bord as MB, physiologie as PH
    for nom,(case,_) in getattr(c.bord3d,"dependants",{}).items():
        p=gens.get(nom)
        if not p or p["decede"]:continue
        sim=c.bord3d
        apport=_souffle(sim,case) if case in sim.gaz else 0
        SA.regler_oxygene(c,nom,apport,p["minute"])
        if case in sim.gaz:
            PH.pression(c,nom,p,sim.pression_totale(case),minutes=minutes,azote_pa=max(0.,sim.p(case)-sim.o2(case)-sim.co2(case)))
            from .spatial3d import norme,G
            SA.regler_milieu(c,nom,p["minute"],gravite=min(1000,round(1000*norme(sim._pesanteur(case))/G)))
            PH.temperature(p,sim.temperature_air.get(case,20.),minutes,humidite=sim.humidite_relative(case))
        if c.mission:
            doses=PH.debit_local(c,case if case in sim.gaz else None,p["minute"],minutes,ceinture=ceinture)
            PH.irradier(p,sum(doses.values()))
    PH.mesurer_rayonnement(c,minutes,ceinture=ceinture)
    MB.actualiser(c, minutes)


def _pas_physique(c, h, *, piloter=True, ceinture=None):
    """Un seul volume, un seul vol, mêmes systèmes continus quel que soit l'ordre."""
    try:
        c.bord3d.avancer(h, tableau=False)
    except ValueError as erreur:
        c.vie.setdefault("horloge", {})["physique_refusee"] = str(erreur)
        c.noter("Pas physique refusé : " + str(erreur))
        raise
    CLI.avancer(c, h)
    solaire=c.vie.get("solaire") or {}
    pos=tuple(solaire["position"]) if solaire.get("position") else None
    jour=float(solaire.get("jour0") or c.jour)+float(solaire.get("secondes",0.))/86400.
    if piloter:
        integrer_vol(c, h)
    else:
        suivre_vol(c, h, piloter=False)
    if ceinture is not None and c.mission and pos is not None:
        from . import rayonnement as RAD
        solaire=c.vie.get("solaire") or {}
        fin=solaire.get("position")
        if fin is not None:
            jfin=float(solaire.get("jour0") or c.jour)+float(solaire.get("secondes",0.))/86400.
            dp,de=RAD.ceintures(c,pos,fin,h/60.,jour,jfin)
            ceinture[0]+=dp;ceinture[1]+=de
    _avancer_travaux_reseau(c, h / 60.0)
    from . import acceleration as AC, quarts as Q
    AC.avancer_bord(c, h)
    if Q.actif(c):
        Q.accorder_effectif(c)


def _fin_pas_physique(c, secondes, avant, ceinture=None):
    _reprendre_ergols(c)
    if c.bord3d.gaz:
        c.bord3d.stocks["air"] = _air_du_volume(c.bord3d)
    _rapporter(c, avant)
    _oxygene(c, secondes / 60, ceinture=ceinture)
    _rendre_usure(c)


def avancer(c, minutes):
    """Avance la physique du bord, sous les ordres du pilote de route."""
    if minutes <= 0:
        return
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    synchroniser(c)
    avant = set(c.bord3d.alertes)
    reste = float(minutes) * 60.0
    placer_vol_solaire(c)
    _consigne(c)
    ceinture=[0.,0.]
    while reste > 1e-9:
        h = _pas_de_vol(c, reste)
        _consigne(c, h)
        _pas_physique(c, h, ceinture=ceinture)
        reste -= h
    _fin_pas_physique(c, minutes * 60, avant, tuple(ceinture))


def avancer_sous_ordres(c, secondes):
    """Le solveur de vol a reçu des ordres de manœuvre explicites. Ni changement
    de repère ni recalage sur une trajectoire de croisière pendant ce pas.
    Le même environnement continue à évoluer, jusque dans les conduites.
    """
    avant = set(c.bord3d.alertes)
    ceinture=[0.,0.]
    _pas_physique(c, secondes, piloter=False, ceinture=ceinture)
    _fin_pas_physique(c, secondes, avant, tuple(ceinture))


def _rendre_usure(c):
    """Ce que la surchauffe et les régimes forcés ont usé dans le volume revient aux tuiles, qui font autorité."""
    for m in c.bord3d.machines.values():
        case = c.cases_chantier.get(tuple(m.case))
        t = case is not None and c.vaisseau.cases.get(case, {}).get("equipement")
        if t and t["type"] == m.objet.type and t["etat"] - m.objet.etat >= 1:
            t["etat"] = ceil(m.objet.etat)


def vue(c, connus=None, vues=None):
    """Ce que la page et le client 3D peuvent montrer. Une lecture n'ouvre pas le volume."""
    if getattr(c, "bord3d", None) is None:
        return None
    t = c.bord3d.tableau()
    gens = {}
    inverse = getattr(c, "cases_chantier", {})
    for nom, g in c.bord3d.plan.gens.items():
        dependants=getattr(c.bord3d,"dependants",{})
        if connus is not None and nom not in connus and not (nom in dependants and vues is not None and tuple(g.case) in vues):
            continue
        gens[nom] = {"case3d": list(g.case), "case": list(inverse.get(tuple(g.case), ())), "appui": c.bord3d.plan.appui(g, c.bord3d.vol),
                     "pression": round(c.bord3d.p(g.case)), "respirable": c.bord3d.respirable(g.case)}
        if nom in dependants:
            from . import familles as FAM
            e=FAM.presents(c).get(nom)
            if e:gens[nom].update(dependant=True,age=round(FAM.age(c,e),2),taille_m=e["taille_m"],activite=e.get("activite",""))
    feux = c.bord3d.feux
    if vues is not None:
        visibles = {tuple(p) for p in vues}
        feux = {case: force for case, force in feux.items() if tuple(case) in visibles}
    reseaux = getattr(c.bord3d.plan, "reseaux", None)
    couches = None
    if reseaux is not None:
        couches = {
            "conduites": sum(1 for s in reseaux.segments.values() if s["sorte"] == "conduite" and s["etat"] >= 300),
            "cables": sum(1 for s in reseaux.segments.values() if s["sorte"] == "cable" and s["etat"] >= 300),
            "connexions": len(reseaux.liaisons),
        }
    if connus is not None:
        from . import cameras as CAM
        # Être visible ne vaut pas porter un manomètre : les images ne sont pas
        # un diagnostic des réseaux, de l'air ou de l'ensemble des avaries.
        for g in gens.values():
            g["pression"] = g["respirable"] = None
        return {"temps": t["temps"], "alertes": [], "chaleur": None, "energie": None,
                "zones": None, "fuites": None, "feux": len(feux), "gens": gens,
                "stocks_index": {}, "reseaux": None, "rapport_machines": CAM.rapport_bord(c, "machines")}
    return {"temps": t["temps"], "alertes": t["alertes"], "chaleur": t["chaleur"], "energie": t["energie"],
            "zones": t["zones"], "fuites": t["fuites"], "feux": len(feux), "gens": gens, "stocks_index": dict(c.bord3d.stocks),
            "reseaux": couches}


def exporter(c):
    """Sérialise le bord déjà ouvert. N'ouvre pas et ne synchronise pas : une sauvegarde ne change pas la partie."""
    if getattr(c, "bord3d", None) is None:
        return None
    d = c.bord3d.exporter()
    d["besoins_externes"] = True
    d["pas_max"] = PAS_LARGE
    return d


def _case3d(c, case):
    if getattr(c, "bord3d", None) is None:
        ouvrir(c)
    if len(case) == 3:
        return tuple(case)
    return tuple(c.cases3d.get(tuple(case), tuple(case) + (0,)))


COUT_INFRA = {
    "cable": {"composants": 1, "materiau": None, "tonnes": 0.0, "minutes": 8.0, "credits": 20},
    "conduite": {"composants": 1, "materiau": "acier", "tonnes": 0.004, "minutes": 12.0, "credits": 15},
    "vanne": {"composants": 1, "materiau": "acier", "tonnes": 0.002, "minutes": 10.0, "credits": 25},
    "interrupteur": {"composants": 1, "materiau": None, "tonnes": 0.0, "minutes": 6.0, "credits": 15},
    "raccord": {"composants": 1, "materiau": "acier", "tonnes": 0.001, "minutes": 6.0, "credits": 10},
    "traversee": {"composants": 1, "materiau": "acier", "tonnes": 0.003, "minutes": 15.0, "credits": 30},
    "support": {"composants": 0, "materiau": "acier", "tonnes": 0.001, "minutes": 4.0, "credits": 5},
}


def _devis_infra(c, sorte):
    fiche = COUT_INFRA[sorte]
    if fiche["composants"] and OB.nombre(c, "composants") < fiche["composants"]:
        raise ValueError("Composant absent")
    if fiche["materiau"] and float(c.stock.get(fiche["materiau"], 0.0)) + 1e-12 < fiche["tonnes"]:
        raise ValueError("Matière absente")
    if c.credits < fiche["credits"]:
        raise ValueError("Crédits insuffisants")
    return fiche


def _payer_infra(c, fiche):
    if fiche["composants"]:
        OB.consommer(c, "composants", fiche["composants"])
    if fiche["materiau"]:
        c.stock[fiche["materiau"]] = round(float(c.stock.get(fiche["materiau"], 0.0)) - fiche["tonnes"], 6)
    c.credits -= fiche["credits"]


def _poser_segment_paye(c, job):
    plan = c.bord3d.plan
    reseau = plan.reseaux
    case3 = tuple(job["case"])
    normale = tuple(job["face"])
    sorte = job["sorte"]
    domaine = job["domaine"]
    a = reseau.ajouter_port(f"{sorte}:{case3}:a", domaine, position=plan.position(case3), orientation=normale,
                            debit_max=8.0 if domaine == "electricite" else 1.5)
    b = reseau.ajouter_port(f"{sorte}:{case3}:b", domaine, position=plan.position(case3), orientation=normale,
                            debit_max=8.0 if domaine == "electricite" else 1.5)
    diametre = 0.008 if sorte == "cable" else 0.04
    masse = 0.4 if sorte == "cable" else 3.2
    uid = reseau.ajouter_segment(sorte, domaine, a, b, float(plan.pas), diametre, masse,
                                materiau="cuivre" if sorte == "cable" else "acier",
                                debit_max=8.0 if domaine == "electricite" else 1.5)
    adresse = ESP.adresse_origine(case3, plan.region_m, plan.pas)
    reseau.placer(uid, adresse, case3)
    PA.oublier_masse(plan)
    c._masse_seche = None
    c.vie["reseaux"] = reseau.exporter()
    COMP.declarer(c, "reseaux", "detaille")
    return uid


def poser_infrastructure(c, sorte, case, face, domaine=None, payer=True):
    """Prépare la pose. Au quai, le segment est posé. En vol, le travail reste engagé."""
    if sorte not in COUT_INFRA:
        raise ValueError("Infrastructure inconnue")
    domaine = domaine or ("electricite" if sorte in ("cable", "interrupteur") else "liquide")
    _preparer_profil(c)
    plan = c.bord3d.plan
    case3 = _case3d(c, case)
    if ESP.etat_region(plan, case3) != "chargee":
        raise ValueError("Région absente")
    faces = {"sol": (0, 0, -1), "plafond": (0, 0, 1), "nord": (0, 1, 0), "sud": (0, -1, 0), "ouest": (-1, 0, 0), "est": (1, 0, 0)}
    normale = faces.get(face, face if isinstance(face, tuple) else None)
    if normale not in AXES:
        raise ValueError("Face inconnue")
    cell = plan.cases[case3]
    surface = cell.surface(normale)
    if surface is not None and surface.sorte == "coque" and sorte != "traversee":
        if not plan.reseaux.traversee_presente(case3):
            raise ValueError("Traversée de coque absente")
    fiche = _devis_infra(c, sorte) if payer else {"minutes": 0.0, "composants": 0, "materiau": None, "tonnes": 0.0, "credits": 0}
    if payer:
        _payer_infra(c, fiche)
    job = {"sorte": sorte, "case": list(case3), "face": list(normale), "domaine": domaine, "minutes": fiche["minutes"]}
    if c.mission is None or not payer:
        return _poser_segment_paye(c, job)
    c.vie.setdefault("travaux_reseau", []).append(job)
    return "travail"


def relier_ports(c, a, b):
    _preparer_profil(c)
    uid = c.bord3d.plan.reseaux.relier(a, b)
    c.vie["reseaux"] = c.bord3d.plan.reseaux.exporter()
    return uid


def commander_organe(c, uid, ouvert):
    _preparer_profil(c)
    c.bord3d.plan.reseaux.ouvrir(uid, ouvert)
    c.vie["reseaux"] = c.bord3d.plan.reseaux.exporter()


def surveiller_escale(c, horizon):
    """Faut-il vérifier le quai chaque minute dans cet horizon en secondes ?

    On anticipe l'entrée dans l'enveloppe avec la vitesse relative et la poussée
    disponible. Cette estimation règle seulement le pas. Seul au_port autorise
    l'amarrage et seuls les travaux déjà engagés donnent une échéance de sortie.
    """
    solaire = c.vie.get("solaire") or {}
    if not solaire.get("vol_solaire"):
        return False
    t = float(solaire.get("secondes") or 0.0)
    restant = float(solaire.get("escale") or 0.0) - t
    if restant > 0:
        return restant <= horizon
    if not solaire.get("quai"):
        return False
    etat = _rendez_vous(c)
    if not etat:
        return False
    distance, vitesse, _ = etat
    return distance <= RAYON_PORT + vitesse * horizon + acceleration_disponible(c) * horizon ** 2 / 2


def peut_arriver(c):
    """Vrai si la position et la vitesse permettent le rendez-vous, ou si le vol n'est pas encore le référentiel d'arrivée."""
    if not c.mission or not c.societe:
        return True
    solaire = c.vie.get("solaire")
    if not solaire or "position" not in solaire or "vitesse" not in solaire:
        return False
    vers = (c.mission.get("contenu") or {}).get("vers")
    if not vers:
        return False
    secondes = float(solaire.get("secondes") or 0.0)
    jour0 = float(solaire.get("jour0") or c.jour)
    port, vport = _port(c, vers, jour0 + secondes / 86400.0)
    dist = norme(sub(tuple(solaire["position"]), tuple(port)))
    dv = norme(sub(tuple(solaire["vitesse"]), tuple(vport)))
    return dist <= RAYON_PORT and dv <= 2.0


def au_port(c):
    """Vrai quand le vol a réellement amené le vaisseau dans l'enveloppe du port."""
    contenu = (c.mission or {}).get("contenu") or {}
    if not (c.vie.get("solaire") or {}).get("vol_solaire") or contenu.get("de") == contenu.get("vers"):
        return False
    return peut_arriver(c)


def dire_distance(c):
    """Ce qui sépare le vaisseau de son port, en mots."""
    from . import detours as DT  # il a besoin de ce fichier
    if DT.amarre(c):
        return "le vaisseau est à quai, et il reste du travail à y finir"
    etat = _rendez_vous(c)
    if etat is None:
        return "le vaisseau n'est pas encore au port"
    dist, vitesse, _ = etat
    if dist <= RAYON_PORT:
        return f"le vaisseau est devant le port, mais passe encore à {vitesse:.0f} m/s"
    return f"le port est encore à {round(dist / 1000):,} km".replace(",", " ")


def cases_habitables(c):
    if getattr(c, "bord3d", None) is None:
        return 0
    return sum(1 for x in c.bord3d.plan.cases.values() if x.accessible)


def etages_plan(plan):
    return sorted({c[2] for c in plan.cases} | {c[0] for c in plan.cases})
