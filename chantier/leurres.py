"""Leurres mobiles du monde : matériel lancé, jamais simple écho d'une vue.

La propulsion et l'autonomie d'émission reprennent le modèle de sosie existant.
Leur épuisement coupe une fonction, pas l'existence de l'objet. La trajectoire
balistique d'un objet inerte se lit à la date du monde, sans l'animer à l'écran.
"""
from copy import deepcopy
from math import isfinite

from . import horloge as H, registre_spatial as RS
from .spatial3d import mul, norme, unit, ZERO

# Paramètres du contenu historique (s, km/s², s, signature de jeu).
SOSIE = {"duree": 900, "acc": .02, "pousse": 180, "thermique": 450}


def lancer(c, direction, lot, proprietaire="bord"):
    """Le lanceur a déjà consommé la munition. Hériter de l'état réel du bord.

    La direction est un axe de largage dans le repère mondial, pas une vitesse
    créée de toutes pièces. Les propriétés de cet exemplaire sont sauvegardées.
    """
    from vaisseau.arsenal import MISSILES
    t = H.instant_du_pas(c)
    if len(direction) != 3 or not all(isfinite(x) for x in direction) or not norme(direction):
        raise ValueError("Il faut une direction de largage finie et non nulle.")
    p, v = RS._position_bord(c, t)
    m = MISSILES["sosie"]
    f = {"id": RS.identifiant(c, "sosie-"), "mode": "leurre", "type": "sosie",
         "proprietaire": proprietaire, "p": list(p), "v": list(v), "instant": t,
         "naissance": t, "fin_poussee": t + SOSIE["pousse"],
         "fin_emission": t + SOSIE["duree"], "lot": deepcopy(lot),
         "direction": list(unit(direction)), "acceleration": min(m["acc"], SOSIE["acc"]) * 1000,
         "delta_v_restant": m["dv"] * 1000, "thermique": SOSIE["thermique"], "etat": "intact"}
    return RS.enregistrer(c, f)


def emet(f, instant):
    return f["etat"] == "intact" and f["naissance"] <= instant < f["fin_emission"]


def a_avancer(f, instant):
    return f["mode"] == "leurre" and f["etat"] == "intact" and instant < max(f["fin_emission"], f["fin_poussee"])


def avancer(c, f, instant):
    """Un échantillon SI à la date commune ; un second appel est sans effet.

    La dernière portion est purement balistique. Après extinction, le dernier
    échantillon reste l'origine d'une propagation à la demande (aucune suppression).
    """
    if instant != H.instant_du_pas(c):
        raise ValueError("Seule l'horloge mondiale peut dater l'avancement d'un objet.")
    if f["instant"] > instant:
        raise ValueError("L'échantillon du leurre est dans le futur du monde.")
    _integrer(f, instant)


def _integrer(f, instant):
    """Même calcul pour l'état réel et une projection temporaire en lecture."""
    if f["instant"] >= instant:
        return
    if f["etat"] != "intact":
        return
    fin = min(instant, max(f["fin_emission"], f["fin_poussee"]))
    if f["instant"] >= fin:
        return
    while f["instant"] < fin:
        dt = min(1., fin - f["instant"])
        temps_pousse = max(0., min(dt, f["fin_poussee"] - f["instant"]))
        dv = min(f["delta_v_restant"], f["acceleration"] * temps_pousse)
        p, v = RS.pas(f["p"], f["v"], mul(f["direction"], dv / dt) if dv else ZERO, dt)
        f.update(p=list(p), v=list(v), instant=f["instant"] + dt,
                 delta_v_restant=max(0., f["delta_v_restant"] - dv))


def position(c, f, instant=None):
    """État à une date : aucune lecture ne consomme d'énergie ni de temps."""
    t = H.instant_du_pas(c) if instant is None else instant
    if t < f["instant"]:
        raise ValueError("La trajectoire d'un leurre ne se lit pas dans le passé.")
    # Normalement l'ordonnanceur l'a déjà avancé. Une prévisualisation pendant
    # le pas emploie la même fonction sur une copie de calcul, jamais sauvegardée.
    if a_avancer(f, f["instant"]) and t > f["instant"]:
        provisoire = deepcopy(f)
        _integrer(provisoire, t)
        return RS.etat_a(c, provisoire, t)
    return RS.etat_a(c, f, t)


def detruire(c, f, cause):
    """Une destruction constatée coupe les équipements ; la matière ne disparaît pas."""
    if f["etat"] == "detruit":
        return False
    t = H.instant_du_pas(c)
    p, v = position(c, f, t)
    f.update(p=list(p), v=list(v), instant=t, etat="detruit", destruction={"instant": t, "cause": cause})
    return True
