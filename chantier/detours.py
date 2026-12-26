"""Se détourner en route : ce que cela coûte, puis le vol lui-même.

`chiffrer` dit d'avance les jours et les tonnes ; `inscrire` change la route. Un moteur faible vole vraiment jusqu'au
point de passage, s'y arrête à côté de ce qui dérive, puis repart vers son port (bord3d._transfert). Un moteur fort n'a pas
encore ce pilote : ses ergols sont brûlés d'avance et ses jours ajoutés.
"""
from math import ceil, exp

from . import bord3d as B3
from . import propulsions as PR
from . import transferts as TF
from .spatial3d import add, cross, dot, mul, norme, sub, unit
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
    if sim is not None:
        B3._garder_appoint(c)   # au retour d'une sauvegarde, rien n'a encore réglé les moteurs
    if sim is not None and 0 < B3.acceleration_disponible(c) < B3.FAIBLE and "arrivee" in solaire:   # vrai aussi juste après une reprise
        return _faible(c, sim, solaire, jours, ecart_km)
    return _estime(c, jours, ecart_km)


def _estime(c, jours, ecart_km):
    """Sans le volume, ou avec un moteur fort : aller, s'arrêter, revenir sur sa route."""
    plan = c.mission.get("plan") or {}
    moteur = plan.get("moteur") or PR.utile(c)[1]
    if not moteur:
        return _refus("aucun moteur ne répond")
    fiche, m = PR.caracteristiques(c, moteur), PR.masse(c)
    a = fiche["poussee"] / m
    if not a or not fiche["carburant"] or not fiche["ejection"]:
        return _refus("ce moteur ne permet pas de se détourner")
    duree = jours * JOUR if jours else _duree(a, ecart_km * 1000)
    retard, sorte = max(1, ceil(duree / JOUR)), fiche["carburant"]
    tonnes = m * (1 - exp(-a * duree / fiche["ejection"] / 1000))
    dispo = (sim.vol.ergols.get(sorte, 0) / 1000 if (sim := getattr(c, "bord3d", None)) is not None else PR.reste(c).get(sorte, 0) if plan else c.vaisseau.carburants().get(sorte, 0))
    prevu = plan.get("tonnes", {}).get(sorte, 0) * (1 - min(1, c.mission["jours"] / max(1, c.mission["duree"])))
    cout = {sorte: round(tonnes, 1)}
    if tonnes + prevu > MARGE * dispo:
        return _refus(f"il faudrait {ceil(tonnes + prevu)} t {PR.nom_carburant(sorte)} pour y aller puis freiner au port, il en reste {dispo:.0f}", retard, cout)
    return {"jours": retard, "tonnes": cout, "refus": None, "passage": None}


def _faible(c, sim, solaire, jours, ecart_km):
    if "passage" in solaire:
        return _refus("on se détourne déjà")
    a = B3.acceleration_disponible(c) * B3.PLEIN
    t, arrivee = float(solaire["secondes"]), solaire["arrivee"]
    if a <= 0:
        return _refus("aucun moteur ne répond")
    p, v = tuple(solaire["position"]), tuple(solaire["vitesse"])
    vers, jour0 = c.mission["contenu"]["vers"], float(solaire.get("jour0") or c.jour)
    port = lambda h: tuple(tuple(x) for x in B3._port(c, vers, jour0 + h / JOUR))
    duree = jours * JOUR if jours else _duree(a, ecart_km * 1000)
    un, deux, dv = TF.deux_poussees(p, v, *port(arrivee), arrivee - t, a)
    if solaire.get("finit") or un + deux > arrivee - t or duree > 0.6 * (arrivee - t - deux):
        return _refus("trop près du port : il faut déjà freiner")
    # Où notre route nous mène dans ce délai, poussée en cours comprise, puis l'écart sur le côté.
    q, w = TF.propager(p, v, duree)
    b = min(un, duree)
    if b > 60:
        q, w = add(q, mul(unit(dv), a * b * (duree - b / 2))), add(w, mul(unit(dv), a * b))
    cote = unit(cross(w, (0.0, 0.0, 1.0)))
    if dot(cote, q) > 0:
        cote = mul(cote, -1)   # vers le Soleil
    q = add(q, mul(cote, _ecart(a, duree)))
    aller = sum(TF.deux_poussees(p, v, q, w, duree, a)[:2])
    if aller > duree:
        return _refus("trop loin pour ce moteur dans ce délai")
    choix = None
    for retard in range(0, RETARD_MAX + 1):
        fin = arrivee + retard * JOUR
        reste = fin - t - duree
        suite = sum(TF.deux_poussees(q, w, *port(fin), reste, a)[:2])
        if suite <= 0.95 * reste and (choix is None or suite + 0.2 * retard * JOUR < choix[2]):
            choix = retard, suite, suite + 0.2 * retard * JOUR
        elif choix and retard > choix[0] + 15:
            break
    if not choix:
        return _refus("on ne pourrait plus rejoindre le port")
    retard, suite, _ = choix
    moteurs = [x for x in sim.vol.propulseurs if x.source not in sim.eteints]
    fort = max(moteurs, key=lambda x: x.poussee * x.ejection)
    par_seconde = a * sim.vol.masse / fort.ejection / 1000
    total, prevu, dispo = (aller + suite) * par_seconde, (un + deux) * par_seconde, sim.vol.ergols.get(fort.carburant, 0) / 1000
    cout = {fort.carburant: round(max(0.0, total - prevu), 1)}
    if total > MARGE * dispo:
        return _refus(f"il faudrait {ceil(total)} t {PR.nom_carburant(fort.carburant)} pour y aller puis freiner au port, il en reste {dispo:.0f}", retard, cout)
    return {"jours": retard, "tonnes": cout, "refus": None,
            "passage": {"position": list(q), "vitesse": list(w), "secondes": t + duree, "quand": t + duree, "ensuite": arrivee + retard * JOUR}}


def dire(devis):
    """Le prix, en clair, à côté du choix : « 2 jours de plus, 14 t de gaz »."""
    n = devis["jours"]
    return ", ".join([f"{n} jour{'s' if n > 1 else ''} de plus" if n else "sans retard", *(f"{(f'{x:.0f}' if x >= 10 else f'{x:.1f}'.replace('.', ','))} t {PR.nom_carburant(k)}" for k, x in devis["tonnes"].items())])


def inscrire(c, devis, nom="le point de rendez-vous"):
    """Change la route selon un devis de `chiffrer`, fait au même moment. Rend la ligne à montrer."""
    if devis["refus"]:
        raise Interdit(f"Impossible, {devis['refus']}.")
    if not c.mission:
        raise Interdit("On ne se détourne qu'en route.")
    solaire, sim, passage = c.vie.get("solaire") or {}, getattr(c, "bord3d", None), devis["passage"]
    if passage:
        solaire["passage"] = {**passage, "nom": nom}
        solaire["arrivee"] = passage["quand"]
        for k in ("file", "finit", "pousse"):
            solaire.pop(k, None)
    else:
        for k, n in devis["tonnes"].items():
            if sim is not None:
                sim.vol.ergols[k] = max(0.0, sim.vol.ergols.get(k, 0.0) - n * 1000)
            brule = c.mission.setdefault("brule", {})
            brule[k] = round(brule.get(k, 0) + n, 3)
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
    for k in ("file", "finit", "pousse"):
        solaire.pop(k, None)
    solaire["passe"] = {"nom": x["nom"], "secondes": secondes, "km": round(loin / 1000)}
    c.noter(f"Nous sommes à {x['nom']}. Ensuite, la route reprend.")
