"""Où il est interdit de voler en faisant exploser des bombes derrière soi.

Personne n'écrit ces interdictions d'avance : on rejoue les années, de 2060 au début de la partie, et la graine décide. Un essai qui tourne mal,
un gouvernement qui tient à la vie, et une zone se ferme ; une guerre, une économie qui étouffe, et elle peut rouvrir.
Presque toutes les parties commencent donc avec la Terre, la Lune, Mars et l'espace qui les sépare fermés, mais pas toutes, ni depuis la même année.
Ces lois tombent sur les charges nucléaires et sur l'antimatière. Une charge chimique ne tombe sous aucune.
Une interdiction n'arrête aucun moteur : on peut passer outre. Voir propulsions.partir pour ce que cela coûte.
"""
from math import hypot
from random import Random

from chantier import histoire as H

from . import habitats as B
from . import orbites as O
from .catalogue import FACTION, OU

MONDES = ("Terre", "Lune", "Mars")
ENTRE = "entre"
UA = 149597870700.0
RAYONS = {"Terre": 0.01, "Lune": 0.00045, "Mars": 0.0072}   # ua : jusqu'où chaque monde fait la loi, à peu près là où son attraction l'emporte
DEBUT = 2060                 # premières charges de propulsion que l'on pouvait construire
FERME = {"Terre": 0.05, "Lune": 0.035, "Mars": 0.03, ENTRE: 0.05}   # par an, pour un gouvernement ordinaire
ROUVRE = 0.004
DEROGE, RETIRE = 0.02, 0.012
ACCIDENTS = ("une charge partie trop tôt", "des satellites aveuglés par une série d'explosions", "des poussières retombées sur une ville", "un équipage voisin irradié")


def etat(s):
    """{"interdit": {zone: {"depuis": année, "cause"}}, "derogation": année ou None}. Une vieille sauvegarde rejoue ses années ici."""
    if "sillages" not in s:
        s["sillages"] = _rejouer(s)
    return s["sillages"]


def _soin(s, zone):
    """Ce que le gouvernement de la zone accorde à la vie, de 0,5 à 1,5. Entre les mondes, c'est l'avis de la Terre."""
    o = s["pouvoir"].get(FACTION.get(zone, "ONU"))
    vie = s["orgs"][o]["culture"]["vie"] if o in s["orgs"] else 0
    return min(1.5, max(0.5, 1 + vie / 100))


def _rejouer(s):
    r, x = Random(f"sillages|{s['graine']}"), {"interdit": {}, "derogation": None}
    for annee in range(DEBUT, H.annee(H.MOIS_DE_DEPART)):
        _avancer(s, x, r, annee, 1.0)
    return x


def _avancer(s, x, r, annee, part):
    """Une année, ou une part d'année. Rend [(quoi, zone)]."""
    faits, interdit = [], x["interdit"]
    for zone in (*MONDES, ENTRE):
        deux = sum(m in interdit for m in MONDES) >= 2       # l'espace entre les mondes ne se ferme que si deux d'entre eux le veulent
        accident = r.random() < 0.01 * part
        if zone not in interdit:
            if (zone != ENTRE or deux) and (accident or r.random() < FERME[zone] * _soin(s, zone) * part):
                interdit[zone] = {"depuis": annee, "cause": r.choice(ACCIDENTS) if accident else None}
                faits.append(("ferme", zone))
        elif zone == ENTRE and not deux or r.random() < ROUVRE * (2 - _soin(s, zone)) * part:
            del interdit[zone]
            faits.append(("rouvre", zone))
    if "Mars" not in interdit:
        x["derogation"] = None
    elif x["derogation"] is None and r.random() < DEROGE * part:
        x["derogation"] = annee
        faits.append(("deroge", "Mars"))
    elif x["derogation"] is not None and r.random() < RETIRE * part:
        x["derogation"] = None
        faits.append(("retire", "Mars"))
    return faits


def avancer(s, m):
    """Un mois. Son propre hasard : il ne déplace aucun autre tirage du monde."""
    x = etat(s)
    for quoi, zone in _avancer(s, x, Random(f"sillages|{s['graine']}|{m['mois']}"), H.annee(m["mois"]), 1 / 12):
        ou = "entre la Terre, la Lune et Mars" if zone == ENTRE else OU[zone]
        cause = x["interdit"].get(zone, {}).get("cause")
        texte = {"ferme": f"les vols à explosions nucléaires sont proscrits {ou}" + (f", après {cause}" if cause else ""), "rouvre": f"les vols à explosions nucléaires ne sont plus proscrits {ou}",
                 "deroge": "l'armée martienne obtient le droit de voler aux explosions nucléaires autour de Mars", "retire": "l'armée martienne perd le droit de voler aux explosions nucléaires autour de Mars"}[quoi]
        B.fait(s, m, "traite_armes" if quoi in ("ferme", "retire") else "traite_rompu", "Terre" if zone == ENTRE else zone, texte, regime="nucleaire")


def zones(lieux):
    """Les zones qu'un trajet traverse, parmi celles qu'une loi peut fermer."""
    siens = [l for l in MONDES if l in lieux]
    return siens + ([ENTRE] if len(siens) > 1 else [])


def zones_du_trajet(s, trajet):
    """Les mêmes, pour une route par étapes : trajet = [(jour de la partie, place en mètres autour du Soleil), ...]."""
    vus = set()
    for jour, place in trajet:
        mois, pres = O.mois_du_jour(s, jour), []
        for l in MONDES:
            la = O.position(s, l, mois)
            ecart = hypot(*(p / UA - q for p, q in zip(place, la)))
            if ecart < RAYONS[l]:
                pres.append((ecart / RAYONS[l], l))
        if pres:
            vus.add(min(pres)[1])
    return zones(vus)


def proscrites(s, lieux, armee_martienne=False, trajet=None):
    """Lieux : les ports du voyage. trajet, s'il est donné, compte à leur place."""
    x = etat(s)
    return [z for z in (zones_du_trajet(s, trajet) if trajet else zones(lieux)) if z in x["interdit"] and not (z == "Mars" and armee_martienne and x["derogation"] is not None)]


def dire(liste):
    """« sur Terre, sur la Lune et entre les mondes »."""
    noms = [OU[z] if z != ENTRE else "entre ces mondes" for z in liste]
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def ecran(s):
    x = etat(s)
    lignes = ["VOLS À EXPLOSIONS NUCLÉAIRES OU À ANTIMATIÈRE"]
    for z in (*MONDES, ENTRE):
        i = x["interdit"].get(z)
        nom = "Entre ces mondes" if z == ENTRE else H.maj(OU[z])
        lignes.append(f"  {nom} : " + (f"proscrits depuis {i['depuis']}" + (f", après {i['cause']}" if i["cause"] else "") if i else "permis"))
    lignes.append("  Armée martienne, autour de Mars : " + (f"dérogation depuis {x['derogation']}" if x["derogation"] is not None else "aucune dérogation"))
    lignes.append("  Ailleurs, et avec des charges chimiques : permis. Une loi n'arrête pas un moteur ; elle se paie auprès de ceux qui l'ont votée.")
    return "\n".join(lignes)
