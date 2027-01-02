"""Se détourner en route : ce que cela coûte, puis le vol lui-même.

`chiffrer` dit d'avance les jours et les tonnes ; `inscrire` change la route. Le vaisseau vole vraiment jusqu'au point de
passage, s'y arrête à côté de ce qui dérive, puis repart vers son port (bord3d._transfert). Sans le volume du bord, personne
ne pilote : les ergols sont brûlés d'avance et les jours ajoutés.
"""
from math import ceil, exp

from . import bord3d as B3
from . import evasion as EV
from . import horloge as H
from . import longues as LG
from . import navigation as NAV
from . import propulsions as PR
from . import puits as PU
from . import transferts as TF
from .spatial3d import add, cross, dot, mul, norme, qrot, sub, unit
from .vaisseau import Interdit

JOUR = 86400.0
MARGE = 0.97       # part du gaz restant que l'on accepte d'engager
RETARD_MAX = 120   # jours


def _refus(texte, jours=None, tonnes=None):
    return {"jours": jours, "tonnes": tonnes or {}, "refus": texte, "passage": None}


def _ecart(a, duree):
    """Distance que l'on rattrape en `duree` secondes, moteurs allumés la moitié du temps : accélérer, filer, freiner."""
    t = duree / 4
    return a * t * (duree - t)


def _duree(a, ecart):
    return (ecart * 16 / 3 / a) ** 0.5


def chiffrer(c, jours=None, ecart_km=None):
    """Ce que coûte un détour, sans rien changer : {"jours": retard, "tonnes": {ergol: t}, "refus": texte ou None, "passage"}.

    `jours` : temps d'approche voulu, converti en distance ; ou `ecart_km` : distance à notre route. Un des deux.
    """
    if not c.mission:
        return _refus("on ne se détourne qu'en route")
    if (jours is None) == (ecart_km is None) or (jours or ecart_km) <= 0:
        raise ValueError("Donner jours ou ecart_km, plus grand que zéro.")
    sim, solaire = getattr(c, "bord3d", None), c.vie.get("solaire") or {}
    if sim is not None and "arrivee" in solaire:
        if B3.acceleration_disponible(c) <= 0:
            return _refus("aucun moteur ne répond")
        if not solaire.get("spirale") and not solaire.get("evasion"):
            return _voler(c, solaire, jours, ecart_km)
    return _estime(c, jours, ecart_km)


def _estime(c, jours, ecart_km):
    """Sans le volume : aller, s'arrêter, revenir sur sa route."""
    plan = c.mission.get("plan") or {}
    moteur = plan.get("moteur") or PR.utile(c)[1]
    if not moteur:
        return _refus("aucun moteur ne répond")
    fiche, m = PR.usage_du_vol(c, plan) if plan.get("moteur") == moteur else PR.caracteristiques(c, moteur), PR.masse(c)
    a = fiche["poussee"] / m
    if not a or not fiche["carburant"] or not fiche["ejection"]:
        return _refus("ce moteur ne permet pas de se détourner")
    duree = jours * JOUR if jours else _duree(a, ecart_km * 1000)
    solaire = c.vie.get("solaire") or {}
    if (solaire.get("spirale") or (solaire.get("evasion") or {}).get("sens") == -1) and duree > solaire.get("arrivee", 0.0) - solaire["secondes"]:
        return _refus("le détour durerait plus que le voyage")
    retard, sorte = max(1, ceil(duree / JOUR)), fiche["carburant"]
    tonnes = m * (1 - exp(-a * duree / fiche["ejection"] / 1000))
    dispo = (sim.vol.ergols.get(sorte, 0) / 1000 if (sim := getattr(c, "bord3d", None)) is not None else PR.reste(c).get(sorte, 0) if plan else c.vaisseau.carburants().get(sorte, 0))
    prevu = plan.get("tonnes", {}).get(sorte, 0) * (1 - min(1, c.mission["jours"] / max(1, c.mission["duree"])))
    cout = {sorte: round(tonnes, 1)}
    if tonnes + prevu > MARGE * dispo:
        return _refus(f"il faudrait {ceil(tonnes + prevu)} t {PR.nom_carburant(sorte)} pour y aller puis freiner au port, il en reste {dispo:.0f}", retard, cout)
    return {"jours": retard, "tonnes": cout, "refus": None, "passage": None}


def en_vol(c, sans_route=False):
    """Le pilote mène vraiment le vaisseau, et le port n'est pas atteint : les durées viennent de la route, pas du récit."""
    solaire = c.vie.get("solaire") or {}
    return bool(c.mission) and getattr(c, "bord3d", None) is not None and (sans_route or "arrivee" in solaire) and bool(solaire.get("vol_solaire")) and not B3.au_port(c)


def _pilote(c):
    """(solaire, a, port à telle seconde, ergol, tonnes par seconde de poussée, tonnes de cet ergol), ou None sans moteur."""
    # La consigne appartient au pilote. La sauvegarde restitue déjà les débits et les moteurs éteints.
    sim, solaire = c.bord3d, c.vie["solaire"]
    a = min(B3.acceleration_disponible(c), B3._supportable(c)) * B3.PLEIN
    moteurs = [x for x in sim.vol.propulseurs if x.source not in sim.eteints]
    if a <= 0 or not moteurs:
        return None
    vers, jour0 = c.mission["contenu"]["vers"], float(solaire.get("jour0") or c.jour)
    port = lambda h: cible(solaire, h) if solaire.get("passage", {}).get("etape") else tuple(tuple(x) for x in B3._but(c, solaire, h))   # une étape ordonnée est le port du moment
    fort = max(moteurs, key=lambda x: x.poussee * x.ejection)
    descente = sim.vol.masse * (1 - exp(-B3._pour_la_porte(solaire) / fort.ejection))   # gardé pour s'arrêter près de la planète
    return solaire, a, port, fort.carburant, a * sim.vol.masse / fort.ejection / 1000, (sim.vol.ergols.get(fort.carburant, 0) - descente) / 1000


def couper(c, jours):
    """Ce que coûtent `jours` moteurs éteints, ou, si `jours` est négatif, ce que coûte de gagner ce temps. Comme chiffrer.

    Sur l'erre, couper ne retarde rien : on garde son élan. Pendant une poussée, on perd plus ou moins que ce temps, selon la
    place du port. Pendant le freinage, ou si couper ferait perdre bien plus que ce temps, on ne coupe pas : le travail attend le quai.
    """
    au_quai = {"jours": max(0, jours), "tonnes": {}, "refus": None, "passage": None, "quai": max(0, jours)}
    pilote = _pilote(c) if en_vol(c) else None
    if not pilote:
        return au_quai
    solaire, a, port, ergol, par_seconde, dispo = pilote
    if "passage" in solaire:
        return {**au_quai, "sur_place": max(0, jours)}
    t, arrivee, p, v = float(solaire["secondes"]), solaire["arrivee"], tuple(solaire["position"]), tuple(solaire["vitesse"])
    if solaire.get("spirale") or solaire.get("evasion"):   # moteurs éteints, on tourne sans monter
        if jours < 0:
            return {**au_quai, "refus": "le moteur donne déjà tout ce qu'il peut"}
        return {"jours": jours, "tonnes": {}, "refus": None, "passage": None, "coupe": jours, "arrivee": arrivee + jours * JOUR}
    if solaire.get("plongee"):   # au bas de la plongée, une poussée manquée ne se rattrape pas
        return au_quai if jours > 0 else {**au_quai, "refus": "on tourne déjà au plus près de la planète"}
    if solaire.get("longue"):
        return _couper_longue(c, solaire, jours, a, port, ergol, par_seconde, dispo)
    un, deux, _ = TF.deux_poussees(p, v, *port(arrivee), arrivee - t, a)
    prevu = min(un + deux, arrivee - t)
    debut = max(t, float(solaire.get("coupe") or 0.0))   # déjà éteints : la nouvelle coupure suit l'autre
    fin = debut + max(0, jours) * JOUR
    if jours < 0 and solaire.get("finit"):
        return {**au_quai, "refus": "on freine déjà"}
    if solaire.get("finit") or jours > 0 and arrivee - max(min(deux, prevu), _plongee_a_venir(solaire)) < fin:
        return au_quai
    q, w = TF.propager(p, v, fin - t) if fin > t else (p, v)
    choix = None
    for i in range(0, 4 * jours + 3) if jours > 0 else range(4 * jours, 0):
        h = arrivee + i * JOUR / 4
        reste = h - fin
        if reste < 3600.0:
            continue
        pousse = sum(TF.deux_poussees(q, w, *port(h), reste, a)[:2])
        if pousse > 0.95 * reste and pousse > prevu * 1.001 or pousse * par_seconde > MARGE * dispo or pousse > reste:
            continue
        if choix is None or pousse < choix[1]:
            choix = h, pousse
        if jours < 0 or pousse <= 1.02 * prevu + 1800.0:
            break   # la première arrivée qui ne coûte guère plus d'ergols
    if not choix:
        return au_quai if jours > 0 else {**au_quai, "refus": "le moteur donne déjà tout ce qu'il peut"}
    h, pousse = choix
    cout = round(max(0.0, pousse - prevu) * par_seconde, 1)
    return {"jours": round((h - arrivee) / JOUR, 1), "tonnes": {ergol: cout} if cout else {}, "refus": None, "passage": None, "coupe": max(0, jours), "arrivee": h}


def _couper_longue(c, solaire, jours, a, port, ergol, par_seconde, dispo):
    """Comme couper, sur une route où l'on pousse presque tout le long : ce qui n'est pas donné maintenant le sera plus tard."""
    t, arrivee, p, v = float(solaire["secondes"]), solaire["arrivee"], tuple(solaire["position"]), tuple(solaire["vitesse"])
    fin = max(t, float(solaire.get("coupe") or 0.0)) + max(0, jours) * JOUR
    q, w = TF.propager(p, v, fin - t) if fin > t else (p, v)
    elans, prevu = [tuple(e) for e in solaire["longue"]["elans"]], LG.total(solaire["longue"]["elans"]) / a
    for i in range(0, 4 * jours + 9) if jours > 0 else range(4 * jours, 0):
        h = arrivee + i * JOUR / 2
        if h - fin < 4 * JOUR:
            continue
        x = LG.suivre(q, w, *port(h), h - fin, elans)
        x = x and LG.tenir(q, w, *port(h), h - fin, x, a)
        if x and LG.total(x) / a * par_seconde <= MARGE * dispo:
            cout = round(max(0.0, LG.total(x) / a - prevu) * par_seconde, 1)
            return {"jours": round((h - arrivee) / JOUR, 1), "tonnes": {ergol: cout} if cout else {}, "refus": None, "passage": None, "coupe": max(0, jours), "arrivee": h}
    au_quai = {"jours": max(0, jours), "tonnes": {}, "refus": None, "passage": None, "quai": max(0, jours)}
    return au_quai if jours > 0 else {**au_quai, "refus": "le moteur donne déjà tout ce qu'il peut"}


def _plongee_a_venir(solaire):
    """Secondes, avant l'arrivée, où le vaisseau commence à tomber vers la planète. 0 s'il va droit au port."""
    fin, dure = solaire.get("bas") or (None, 0.0)
    return dure if fin == solaire["arrivee"] else 0.0


def retarder(c, jours, devis=None):
    """Tout ce qui prend ou fait gagner du temps en route passe ici. Le récit dit combien de temps les moteurs se taisent ;
    c'est le vol qui dit quand on arrive. Rend la ligne à montrer, ou None. Sans pilote, on compte les jours."""
    if not c.mission or not jours:
        return None
    m, solaire = c.mission, c.vie.get("solaire") or {}
    if not en_vol(c):
        m["duree"] = max(m.get("jours", 0), m["duree"] + jours)
        if jours > 0 and getattr(c, "bord3d", None) is not None and B3.au_port(c):
            _amarrer(solaire, jours)
        return None
    d = devis or couper(c, jours)
    if d["refus"]:
        return f"Impossible d'arriver plus tôt : {d['refus']}."
    if d.get("sur_place"):
        solaire["passage"]["sejour"] = solaire["passage"].get("sejour", 0) + jours
        solaire["passage"]["ensuite"] += jours * JOUR
    elif d.get("quai"):
        solaire["quai"] = solaire.get("quai", 0) + jours
    else:
        if jours > 0:
            solaire["coupe"] = max(float(solaire["secondes"]), float(solaire.get("coupe") or 0.0)) + jours * JOUR
        solaire["arrivee"] = d["arrivee"]
        for k in ("file", "finit", "pousse"):
            solaire.pop(k, None)
    prevoir(c, dire_retard=False)
    return dire(d)[:1].upper() + dire(d)[1:] + "."


def _amarrer(solaire, jours):
    solaire["escale"] = max(float(solaire.get("secondes") or 0.0), float(solaire.get("escale") or 0.0)) + jours * JOUR


def amarre(c):
    """Vrai tant que le vaisseau, arrivé, reste à quai pour finir ce qu'il avait à faire."""
    solaire = c.vie.get("solaire") or {}
    return float(solaire.get("escale") or 0.0) > float(solaire.get("secondes") or 0.0)


def port_amarrage(c):
    """Port attesté par une escale en cours ou par l'ancrage du bord au port."""
    solaire = c.vie.get("solaire") or {}
    if amarre(c):
        return solaire.get("lieu")
    voyage = (c.vie.get("quarts") or {}).get("voyage")
    if solaire.get("integre") is False and not solaire.get("vol_solaire") and not voyage:
        if solaire.get("lieu") == c.lieu and "position" in solaire and "vitesse" in solaire:
            return c.lieu
    # Dans l'ancien terminal, le lieu enregistré est le port tant que la carrière est hors trajet.
    if ("solaire" not in c.vie and "quarts" not in c.vie and c.mission is None
            and getattr(c, "bord3d", None) is None and getattr(c, "activite_spatiale", None) is None):
        return c.lieu
    return None


def accoster(c):
    """Au port : s'il reste du travail remis au quai, on s'amarre. Vrai si l'on attend encore."""
    solaire = c.vie.get("solaire") or {}
    if solaire.get("quai"):
        _amarrer(solaire, solaire.pop("quai"))
    return amarre(c)


def _arrivee(solaire):
    """Heure prévue au port, étapes et détours compris. Ce que le pilote perd avant une étape, il ne le rattrape pas ensuite."""
    x = solaire.get("passage")
    return x["ensuite"] + max(0.0, solaire["arrivee"] - x["quand"]) if x else solaire["arrivee"]


def prevoir(c, dire_retard=True):
    """La durée du voyage suit l'arrivée que le pilote calcule. Renvoie les jours pleins qui restent, ou None sans pilote."""
    solaire, voyage = c.vie.get("solaire") or {}, (c.vie.get("quarts") or {}).get("voyage")
    if amarre(c):
        fin = solaire["escale"]
    elif en_vol(c):
        fin = _arrivee(solaire) + B3._descente(solaire) + solaire.get("quai", 0) * JOUR
    else:
        return None
    reste = max(1, ceil((fin - float(solaire["secondes"]) + H.dans_le_jour(c)) / JOUR))
    c.mission["duree"] = c.mission["jours"] + reste
    if voyage and voyage.get("but", "arrivee") == "arrivee":
        voyage["jours"] = reste
    n, solaire["annonce"] = round((fin - solaire.get("annonce", fin)) / JOUR), fin
    if dire_retard and n > 0:
        c.noter(f"L'arrivée recule de {n} jour{'s' if n > 1 else ''} : {B3.dire_distance(c)}.")
    return reste


def _voler(c, solaire, jours, ecart_km):
    if "passage" in solaire and not solaire["passage"].get("etape"):
        return _refus("on se détourne déjà")
    if solaire.get("plongee"):
        return _refus("on tourne au plus près de la planète")
    pilote = _pilote(c)
    if not pilote:
        return _refus("aucun moteur ne répond")
    _, a, port, ergol, par_seconde, dispo = pilote
    t, arrivee, p, v = float(solaire["secondes"]), solaire["arrivee"], tuple(solaire["position"]), tuple(solaire["vitesse"])
    duree = jours * JOUR if jours else _duree(a, ecart_km * 1000)
    un, deux, dv = TF.deux_poussees(p, v, *port(arrivee), arrivee - t, a)
    if solaire.get("longue"):
        un, deux = LG.total(solaire["longue"]["elans"]) / a, 0.0
        dv = tuple(solaire["longue"]["elans"][0])
    if solaire.get("finit") or un + deux > arrivee - t or duree > 0.6 * (arrivee - t - max(deux, _plongee_a_venir(solaire))):
        return _refus("trop près du port : il faut déjà freiner")
    # Où notre route nous mène dans ce délai, poussée en cours comprise, puis l'écart sur le côté.
    q, w = TF.propager(p, v, duree)
    b = min(un, duree)
    if b > 60:   # l'écart prend les trois quarts de la poussée de côté : on n'en garde que la moitié pour avancer (0,5² + 0,75² < 1)
        q, w = add(q, mul(unit(dv), 0.5 * a * b * (duree - b / 2))), add(w, mul(unit(dv), 0.5 * a * b))
    cote = unit(cross(w, (0.0, 0.0, 1.0)))
    if dot(cote, q) > 0:
        cote = mul(cote, -1)   # vers le Soleil
    q = add(q, mul(cote, _ecart(a, duree)))
    aller = sum(TF.deux_poussees(p, v, q, w, duree, a)[:2])
    if aller > duree:
        return _refus("trop loin pour ce moteur dans ce délai")
    choix = None
    for retard in range(0, RETARD_MAX + 1, 5 if solaire.get("longue") else 1):
        fin = arrivee + retard * JOUR
        reste = fin - t - duree
        suite = LG.cout(q, w, *port(fin), reste, a) if solaire.get("longue") else sum(TF.deux_poussees(q, w, *port(fin), reste, a)[:2])
        if suite <= 0.95 * reste and (choix is None or suite + 0.2 * retard * JOUR < choix[2]):
            choix = retard, suite, suite + 0.2 * retard * JOUR
        elif choix and retard > choix[0] + 15:
            break
    if not choix:
        return _refus("on ne pourrait plus rejoindre le port")
    retard, suite, _ = choix
    total, prevu = (aller + suite) * par_seconde, (un + deux) * par_seconde
    cout = {ergol: round(max(0.0, total - prevu), 1)}
    if total > MARGE * dispo:
        a_bord = c.bord3d.vol.ergols.get(ergol, 0) / 1000   # dispo ne compte pas ce que l'on garde pour la descente
        return _refus(f"il faudrait {ceil(total + a_bord - dispo)} t {PR.nom_carburant(ergol)} pour y aller puis freiner au port, il en reste {a_bord:.0f}", retard, cout)
    return {"jours": retard, "tonnes": cout, "refus": None,
            "passage": {"position": list(q), "vitesse": list(w), "secondes": t + duree, "quand": t + duree, "ensuite": arrivee + retard * JOUR}}


def position(c):
    """Où en est vraiment le vol, pour la carte et le poste de pilotage, ou None sans pilote.

    distance : m jusqu'au port ; vitesse : m/s par rapport à lui ; arrivee : jour ; ergols : {ergol: tonnes} ; phase ;
    trace : [(jour, place)] du chemin fait ; route : [(jour, place)] de ce qui reste, comme le pilote le prévoit.
    """
    if not en_vol(c):
        return None
    pilote, solaire = _pilote(c), c.vie["solaire"]
    jour0 = float(solaire.get("jour0") or c.jour)
    t, p, v = float(solaire["secondes"]), tuple(solaire["position"]), tuple(solaire["vitesse"])
    but = cible if "passage" in solaire else None
    fin = solaire["arrivee"]
    dist, vitesse, _ = B3._rendez_vous(c)
    r = {"distance": dist, "vitesse": vitesse, "arrivee": jour0 + (_arrivee(solaire) + B3._descente(solaire)) / JOUR, "ergols": {k: n / 1000 for k, n in c.bord3d.vol.ergols.items() if n > 0},
         "trace": [(jour0 + x[0] / JOUR, tuple(x[1:])) for x in solaire.get("trace", ())], "route": [], "but": solaire["passage"]["nom"] if but else None}
    # Le guidage peut changer de régime ou d'étape. Lire la dernière
    # accélération propre dans le repère solaire sans commander le pilote.
    vol = c.bord3d.vol
    acceleration = qrot(vol.attitude, vol.acceleration)
    pousse = pilote and norme(acceleration) / B3.G >= B3.poussee_mini(c)
    _, vport = B3._port(c, c.mission["contenu"]["vers"], jour0 + t / JOUR)
    r["phase"] = "moteurs coupés" if float(solaire.get("coupe") or 0.0) > t else "sur l'erre" if not pousse else "montée en spirale" if solaire.get("spirale") or (solaire.get("evasion") or {}).get("sens") == 1 else "descente en spirale" if solaire.get("evasion") else "poussée au plus près de la planète" if solaire.get("plongee") else "poussée en tournant autour du Soleil" if solaire.get("longue") else "freinage" if dot(acceleration, sub(v, tuple(vport))) < 0 else "accélération"
    if fin <= t:
        return r   # aucune route future à tracer avant la prochaine révision
    if pilote and solaire.get("plongee"):
        r["route"] = _autour(c, solaire, jour0, t, pilote)
    elif pilote and solaire.get("evasion"):
        r["route"] = _en_tournant(c, solaire, jour0, t, pilote)
    elif pilote and solaire.get("longue"):
        r["route"] = [(jour0 + (t + s) / JOUR, q) for s, q in LG.places(p, v, fin - t, [tuple(e) for e in solaire["longue"]["elans"]])]
    elif pilote:
        lieu, vlieu = cible(solaire, fin) if but else pilote[2](fin)
        x = solaire.get("spirale")
        r["route"] = [(jour0 + (t + s) / JOUR, q) for s, q in _tours(c, solaire, x, fin - t)] if x else [(jour0 + (t + s) / JOUR, q) for s, q in TF.prevoir(p, v, lieu, vlieu, fin - t, pilote[1])]
    return r


def _autour(c, solaire, jour0, t, pilote, n=60):
    """[(jour, place)] de la plongée qui reste, puis de la route qui suit."""
    x, fin = solaire["plongee"], B3.sortie_de_plongee(c, solaire)
    passe = t - x["debut"]
    r = [(jour0 + (x["debut"] + s) / JOUR, add(tuple(B3._port(c, x["lieu"], jour0 + (x["debut"] + s) / JOUR)[0]), PU.plongee(x, s)[0])) for s in (passe + (x["duree"] - passe) * i / n for i in range(1, n + 1))]
    if x["sens"] > 0 and solaire["arrivee"] - fin["secondes"] > 3600.0:
        r += [(jour0 + (fin["secondes"] + s) / JOUR, q) for s, q in TF.prevoir(tuple(fin["position"]), tuple(fin["vitesse"]), *pilote[2](solaire["arrivee"]), solaire["arrivee"] - fin["secondes"], pilote[1])]
    return r


def _en_tournant(c, solaire, jour0, t, pilote, n=60):
    """[(jour, place)] de la sortie ou de la descente en cours, puis de la route qui suit."""
    x, duree = solaire["evasion"], EV.secondes(solaire["evasion"], pilote[1])
    centre = lambda s: tuple(B3._port(c, EV.CENTRE.get(x["lieu"], x["lieu"]), jour0 + (t + s) / JOUR)[0])
    r = [(jour0 + (t + s) / JOUR, add(centre(s), EV.ici(x, x["donne"] + s * pilote[1])[0])) for s in (duree * i / n for i in range(1, n + 1))]
    fin = B3.sortie_en_tournant(c, solaire, pilote[1])
    if x["sens"] > 0 and solaire["arrivee"] - fin["secondes"] > 3600.0:
        ou, reste = (tuple(fin["position"]), tuple(fin["vitesse"])), solaire["arrivee"] - fin["secondes"]
        suite = LG.places(*ou, reste, [tuple(e) for e in solaire["longue"]["elans"]]) if solaire.get("longue") else TF.prevoir(*ou, *pilote[2](solaire["arrivee"]), reste, pilote[1])
        r += [(jour0 + (fin["secondes"] + s) / JOUR, q) for s, q in suite]
    return r


def _tours(c, solaire, x, duree, n=60):
    """[(seconde, place)] de la spirale qui reste."""
    return [(duree * i / n, PU.place(x["de"], x["vers"], x["reste"] * (1 - i / n), x["acceleration"], *B3._terre_et_lune(c, {**solaire, "secondes": solaire["secondes"] + duree * i / n}))[0]) for i in range(1, n + 1)]


def arrivee_estimee(c, vol):
    """Instant prévu en secondes du monde, même si le rendez-vous est dépassé."""
    return H.instant(c) + round((vol["arrivee"] - H.date(c)) * JOUR)


def dire_vol(c, vol=None):
    """« sur l'erre, à 118 millions de km du port (Mars), 96,8 km/s par rapport à lui, arrivée dans 18 jours ; il reste 270 t de deutérium », ou None sans pilote."""
    vol = vol or position(c)
    if not vol:
        return None
    secondes = arrivee_estimee(c, vol) - H.instant(c)
    if secondes <= 0:
        annonce = "arrivée à réévaluer"
    elif secondes < 60:
        annonce = f"arrivée estimée dans {secondes} s"
    elif secondes < 3600:
        annonce = f"arrivée estimée dans {round(secondes / 60)} min"
    elif secondes < JOUR:
        annonce = f"arrivée estimée dans {round(secondes / 3600)} h"
    else:
        jours = secondes / JOUR
        annonce = f"arrivée estimée dans {_nombre(jours)} jour{'s' * (jours >= 2)}"
    gaz = ", ".join(f"{_nombre(x)} t {PR.nom_carburant(k)}" for k, x in vol["ergols"].items())
    return (f"{vol['phase']}, " + (f"en route pour {vol['but']}, " if vol["but"] else "") + f"à {PR._millions(vol['distance'] / PR.UA)} du port ({c.mission['contenu']['vers']}), {vol['vitesse'] / 1000:.1f} km/s par rapport à lui".replace(".", ",")
            + ", " + annonce + (f" ; il reste {gaz}" if gaz else ""))


def _nombre(x):
    return f"{x:.0f}" if x >= 10 or x == int(x) else f"{x:.1f}".replace(".", ",")


def dire(devis):
    """Le prix, en clair, à côté du choix : « 2 jours de plus, 14 t de gaz »."""
    n, r = devis["jours"], []
    if devis.get("coupe"):
        r.append(f"moteurs coupés {devis['coupe']} jour{'s' * (devis['coupe'] > 1)}")
    if devis.get("quai") and not devis.get("sur_place"):
        r.append(f"{devis['quai']} jour{'s' * (devis['quai'] > 1)} à quai")
    elif n < 0:
        r.append(f"{_nombre(-n)} jour{'s' * (n <= -2)} de moins")
    else:
        r.append(f"arrivée {_nombre(n)} jour{'s' * (n >= 2)} plus tard" if n and devis.get("coupe") else f"{_nombre(n)} jour{'s' * (n >= 2)} de plus" if n else "sans retard")
    return ", ".join([*r, *(f"{_nombre(x)} t {PR.nom_carburant(k)}" for k, x in devis["tonnes"].items())])


def inscrire(c, devis, nom="le point de rendez-vous"):
    """Change la route selon un devis de `chiffrer`, fait au même moment. Rend la ligne à montrer."""
    if devis["refus"]:
        raise Interdit(f"Impossible, {devis['refus']}.")
    if not c.mission:
        raise Interdit("On ne se détourne qu'en route.")
    solaire, sim, passage = c.vie.get("solaire") or {}, getattr(c, "bord3d", None), devis["passage"]
    if passage:
        if solaire.get("passage", {}).get("etape"):   # l'étape ordonnée attendra
            retard = devis["jours"] * JOUR
            solaire["etapes"] = [{**x, "quand": x["quand"] + retard, "ensuite": x["ensuite"] + retard} for x in (solaire["passage"], *solaire.get("etapes", ()))]
        solaire["passage"] = {**passage, "nom": nom}
        if solaire.get("etapes"):
            solaire["passage"]["ensuite"] = solaire["etapes"][-1]["ensuite"]
        solaire["arrivee"] = passage["quand"]
        for k in ("file", "finit", "pousse"):
            solaire.pop(k, None)
    else:
        for k, n in devis["tonnes"].items():
            if sim is not None:
                sim.vol.ergols[k] = max(0.0, sim.vol.ergols.get(k, 0.0) - n * 1000)
            brule = c.mission.setdefault("brule", {})
            brule[k] = round(brule.get(k, 0) + n, 3)
        if (solaire.get("spirale") or solaire.get("evasion")) and devis["jours"]:   # le temps du détour, on ne monte plus
            solaire["coupe"] = max(float(solaire["secondes"]), float(solaire.get("coupe") or 0.0)) + devis["jours"] * JOUR
            solaire["arrivee"] += devis["jours"] * JOUR
    if devis["jours"]:
        PR._decaler(c, c.mission["duree"] + devis["jours"])
    prix = dire(devis)
    texte = f"Cap sur {nom} : {prix}."
    c.noter(texte)
    return texte


def cible(solaire, secondes):
    """(place, vitesse) du point de passage à cette heure du voyage : il dérive lui aussi autour du Soleil."""
    x = solaire["passage"]
    return TF.propager(tuple(x["position"]), tuple(x["vitesse"]), secondes - x["secondes"])


def proche(solaire, secondes):
    """Assez près et assez lent pour envoyer du monde : finir au mètre demanderait des heures de petites corrections."""
    p, v = cible(solaire, secondes)
    return norme(sub(tuple(solaire["position"]), p)) < 2e6 and norme(sub(tuple(solaire["vitesse"]), v)) < 25.0


def atteint(c, solaire, secondes):
    """Au point de passage : on le dit, et la route reprend vers le port."""
    x = solaire.pop("passage")
    loin = norme(sub(tuple(solaire["position"]), TF.propager(tuple(x["position"]), tuple(x["vitesse"]), secondes - x["secondes"])[0]))
    solaire["arrivee"] = max(x["ensuite"], secondes + 3600.0)
    if x.get("sejour"):
        solaire["coupe"] = secondes + x["sejour"] * JOUR   # on reste à côté, moteurs éteints
    for k in ("file", "finit", "pousse"):
        solaire.pop(k, None)
    if x.get("etape"):
        NAV.atteinte(c)
    if x.get("etape") or solaire.get("etapes"):   # la suite de la route se calcule au départ du tronçon
        NAV.suivante(solaire)
        solaire["engager"] = True
        solaire.pop("longue", None)
    solaire["passe"] = {"nom": x["nom"], "secondes": secondes, "km": round(loin / 1000)}
    c.noter(f"Nous sommes à {x['nom']}. Ensuite, la route reprend." if not x.get("etape") else f"Étape : {x['nom']}. " + (f"On y reste {x['sejour']} jour{'s' * (x['sejour'] > 1)}, moteurs éteints." if x.get("sejour") else "On passe sans s'arrêter."))
