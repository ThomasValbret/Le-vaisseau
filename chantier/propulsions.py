"""Ce qui pousse un vaisseau, et les façons de s'en servir.

Une propulsion donne une poussée et mange des ergols. Une allure dit quand on pousse et quand on dérive.
Le reste est de la mécanique : on accélère, on dérive peut-être, on se retourne, on freine.
Les corps décident de la limite. Sans équipage, seule la structure compte.

d : distance (m) ; a : accélération ressentie à bord (m/s2) ; phi : part du temps passée moteurs coupés.
Rien ne dépasse la lumière : pousser plus longtemps rapproche de c sans l'atteindre, et le temps du bord ralentit.
"""
from math import asinh, ceil, inf, sinh, sqrt

from societe import arsenal as AR

from . import contenu as C
from . import histoire as H
from . import personnel as P

G = 9.80665
UA = 1.496e11
JOUR = 86400
LUMIERE = 299792458.0
STRUCTURE = 30 * G      # ce que supporte une coque sans personne dedans
MARGE = 0.9             # part des ergols que l'allure « reserves » accepte de brûler

ALLURES = {
    "continue": {"nom": "Poussée continue", "phi": 0, "texte": "Accélérer la moitié du trajet, freiner l'autre."},
    "derive": {"nom": "Demi-dérive", "phi": 0.5, "texte": "Moteurs coupés la moitié du temps."},
    "longue_derive": {"nom": "Longue dérive", "phi": 0.9, "texte": "Un élan, un long silence, un freinage."},
    "reserves": {"nom": "Selon les réserves", "phi": None, "texte": "Brûler presque tous les ergols, dériver le reste du temps."},
    "voile_frein": {"nom": "Freinage à la voile magnétique", "phi": 0.5, "brule": 0.5, "exige": "voile_magnetique", "texte": "Accélérer, dériver, puis freiner sur le vent solaire sans ergols."},
    "relais": {"nom": "Freinage à la fusion", "phi": 0, "exige": "moteur", "texte": "Un émetteur vous lance, vos propres moteurs vous arrêtent."},
    "survol": {"nom": "Survol sans freinage", "phi": 0, "texte": "Accélérer jusqu'au bout et passer sans s'arrêter. Sondes et drones seulement."},
}
THERMIQUE = ("continue", "derive", "longue_derive", "reserves", "voile_frein", "survol")
BREF = ("continue", "reserves", "voile_frein", "survol")  # poussée trop forte et trop courte pour choisir sa dérive

LASERS = ("Terre", "Lune", "Vénus", "Mars")
# tuiles : ce qui la porte ; la poussée de chacune, en kN, est dans C.TUILES. conso : jours d'ergols brûlés par jour de pleine poussée.
# soleil : la poussée baisse avec l'éloignement. ports : là où un laser peut la pousser, donc aussi l'arrêter. sale : crédits relationnels perdus au départ.
# frein : elle porte déjà le champ qui freine sur le vent solaire. titre : régime d'armes politiques exigé. route : la seule liaison préparée d'avance.
PROPULSIONS = {
    "fusion": {"nom": "Fusion continue", "tuiles": ("moteur", "moteur_plasma"), "conso": 1, "allures": THERMIQUE},
    "chimique": {"nom": "Chimique", "tuiles": ("moteur_chimique",), "conso": 20000, "allures": BREF},
    "nucleaire": {"nom": "Nucléaire thermique", "tuiles": ("moteur_nucleaire",), "conso": 2500, "allures": BREF, "sale": 2},
    "ionique": {"nom": "Ionique", "tuiles": ("moteur_ionique",), "conso": 0.05, "allures": THERMIQUE},
    "fragments": {"nom": "Fragments de fission", "tuiles": ("moteur_fragments",), "conso": 0.1, "allures": THERMIQUE, "sale": 3},
    "voile_solaire": {"nom": "Voile solaire", "tuiles": ("voile_solaire",), "conso": 0, "allures": ("continue", "survol"), "soleil": True},
    "voile_laser": {"nom": "Voile laser", "tuiles": ("voile_laser",), "conso": 0, "allures": ("continue", "derive", "voile_frein", "relais", "survol"), "ports": LASERS},
    "pulsee": {"nom": "Fusion pulsée", "tuiles": ("moteur_pulse",), "conso": 8, "allures": THERMIQUE},
    "sel": {"nom": "Eau salée nucléaire", "tuiles": ("moteur_sel",), "conso": 6, "allures": ("continue", "derive", "reserves"), "sale": 5},
    "explosions": {"nom": "Explosions extérieures", "tuiles": ("plateau_impulsion",), "conso": 4, "allures": ("continue", "derive", "reserves"), "sale": 6, "titre": "nucleaire"},
    "voile_fragments": {"nom": "Voile à fragments de fission", "tuiles": ("voile_fragments",), "conso": 0.05, "allures": ("continue", "longue_derive")},
    "photons": {"nom": "Laser à photons recyclés", "tuiles": ("miroir_photons",), "conso": 0, "allures": ("continue", "relais"), "ports": LASERS},
    "faisceau": {"nom": "Voile magnétique poussée par faisceau", "tuiles": ("magnetovoile",), "conso": 0, "allures": ("relais", "voile_frein"), "ports": LASERS, "frein": True},
    "projectiles": {"nom": "Chapelet de projectiles", "tuiles": ("anneau_projectiles",), "conso": 0, "allures": ("relais", "voile_frein"), "ports": ("Lune", "Mars"), "frein": True},
    "piste": {"nom": "Piste d'ergols", "tuiles": ("ramasseur",), "conso": 0.2, "allures": ("derive", "longue_derive"), "route": ("Terre", "Mars")},
    "photonique": {"nom": "Fusée photonique", "tuiles": ("miroir_annihilation",), "conso": 0.02, "allures": ("continue", "derive"), "sale": 4},
    "antimatiere": {"nom": "Antimatière", "tuiles": ("moteur_antimatiere",), "conso": 40, "allures": THERMIQUE},
}
# Trop fortes, trop lourdes ou trop lentes à prendre pour un vaisseau qui revient au port : (technologie, m/s2, consommation, allures, pourquoi).
SANS_PORT = {
    "micro_ondes": ("voile_micro_ondes", 250 * G, 0, ("survol",), "des centaines de g : des sondes, jamais personne"),
    "collecteur": ("collecteur_interstellaire", 0.3, 0, ("longue_derive", "voile_frein"), "ne prend qu'au-delà de 3 % de la vitesse de la lumière"),
    "trou_noir": ("moteur_trou_noir", 0.5, 0, ("continue",), "une masse de montagne qui ne s'éteint pas : aucun port n'en veut"),
}
SOLEIL = {"Vénus": 0.72, "Terre": 1, "Lune": 1, "Mars": 1.52, "Ceinture": 2.7}  # en unités astronomiques


# --- Le corps ----------------------------------------------------------------------------
def endurance(heures):
    """Accélération, en g, qu'un corps ordinaire et allongé supporte pendant ce temps. Au-delà de dix jours, on ne fait guère mieux qu'un g."""
    return min(6, 1 + 2.5 * max(heures, 1e-3) ** -0.35)


def resistance(c, nom, fiche):
    """Facteur propre à une personne : où elle a grandi, son âge, ses blessures, ce qu'elle porte."""
    n = 1.0 if H.origine(c.monde, nom) in ("ONU", "Vénus") else 0.75  # un corps qui a grandi sous une faible pesanteur
    n *= 1 - 0.01 * max(0, c.age(fiche) - 45)
    n *= 0.6 if fiche.get("repos", 0) > c.jour else 1
    return max(0.2, n * (1 + P.effet(fiche, "endurance_g") / 100))


def fragile(c):
    """(nom, facteur) de qui supportera le moins. Le vaisseau va au rythme de cette personne."""
    return min(((n, resistance(c, n, f)) for n, f in [(c.capitaine["nom"], c.capitaine), *c.equipage.items()]), key=lambda x: (x[1], x[0]))


def limite(c, mission=None):
    """Fonction heures -> m/s2 pour ce bord, ses passagers et son équipement."""
    n = fragile(c)[1]
    if (mission or {}).get("passagers"):
        n = min(n, 0.8)
    places = c.vaisseau.somme("immersion")
    aide = 1 + c.effet("endurance_g") + 0.6 * min(1, places / c.personnes(mission))
    return lambda heures: G * endurance(heures) * n * aide


# --- Un tronçon --------------------------------------------------------------------------
def _elan(a, t):
    """(distance, vitesse, temps du bord) après avoir poussé t secondes, vu du Système solaire."""
    u = a * t / LUMIERE
    return a * t * t / (1 + sqrt(1 + u * u)), a * t / sqrt(1 + u * u), LUMIERE / a * asinh(u)


def _duree(d, a, phi, bouts):
    """Temps total pour parcourir d. bouts : 2 si l'on freine, 1 sinon."""
    bas, haut = 0.0, 2 * sqrt(2 * d / (a * (1 - phi))) + 2 * d / LUMIERE / (1 - phi)
    for _ in range(60):
        t = (bas + haut) / 2
        x, v, _tau = _elan(a, t * (1 - phi) / bouts)
        bas, haut = (t, haut) if bouts * x + v * t * phi < d else (bas, t)
    return haut


def voler(d, a, allure, conso=0.0, ergols=inf, tolere=None, frein=0.0):
    """Le vol sur d mètres : jours, jours_bord, ergols, derive, acceleration, vitesse (part de celle de la lumière).
    tolere : heures -> m/s2, ou None sans équipage. frein : accélération des moteurs qui prennent le relais pour freiner. None si le vol est impossible."""
    x = ALLURES[allure]
    if a <= 0 or allure == "survol" and tolere or allure == "relais" and frein <= 0:
        return None
    tolere, pleine, bouts = tolere or (lambda heures: STRUCTURE), a, 1 if allure == "survol" else 2
    a = min(a, tolere(1e-3))
    for _ in range(12):  # plus on pousse longtemps, moins on supporte : la durée et la limite se répondent
        phi, debit = x["phi"], conso * a / pleine
        if allure == "relais":
            gamma = 1 + d / (LUMIERE ** 2 * (1 / a + 1 / frein))
            v = sqrt(1 - 1 / gamma ** 2)
            pousse, t = gamma * v * LUMIERE / a, gamma * v * LUMIERE * (1 / a + 1 / frein)
            tau = asinh(gamma * v) * LUMIERE * (1 / a + 1 / frein)
            brule = asinh(gamma * v) * LUMIERE / frein
        else:
            if phi is None:
                phi = 0
                if debit:
                    tau = ergols * JOUR / debit / 2  # ce que l'on peut brûler à chaque bout
                    if tau <= 0:
                        return None
                    pousse = LUMIERE / a * sinh(min(50, a * tau / LUMIERE))
                    loin, v, _tau = _elan(a, pousse)
                    phi = 0 if 2 * loin >= d else (d - 2 * loin) / v / ((d - 2 * loin) / v + 2 * pousse)
            t = _duree(d, a, phi, bouts)
            pousse = t * (1 - phi) / bouts
            _x, v, tau = _elan(a, pousse)
            v /= LUMIERE
            brule = bouts * tau * x.get("brule", 1) * debit
            tau = bouts * tau + t * phi * sqrt(1 - v * v)
        borne = min(pleine, tolere(pousse / 3600))
        if abs(borne - a) < 1e-3 * a:
            break
        a = borne if borne < a else (a + borne) / 2
    return {"jours": t / JOUR, "jours_bord": tau / JOUR, "ergols": brule / JOUR, "derive": phi, "acceleration": a, "vitesse": v}


def phase(plan, f):
    """(phase, accélération ressentie) à la fraction f, de 0 à 1, d'un tronçon."""
    if plan["allure"] == "survol":
        return "accélération", plan["acceleration"]
    demi = (1 - plan["derive"]) / 2
    if f < demi:
        return "accélération", plan["acceleration"]
    if f <= 1 - demi and plan["derive"]:
        return "dérive", 0.0
    return "freinage", plan["acceleration"]


# --- Un voyage ---------------------------------------------------------------------------
def poussee(vaisseau, moteur):
    actifs = [t["type"] for _, t in vaisseau.tuiles() if t["type"] in PROPULSIONS[moteur]["tuiles"] and t["etat"] >= 300]
    return sum(C.TUILES[t].get("poussee", C.TUILES[t].get("jet", 0)) * vaisseau.facteur(t, "poussee") for t in actifs)


def moteurs(vaisseau):
    """Les propulsions montées et en état de marche."""
    return [k for k in PROPULSIONS if poussee(vaisseau, k) > 0]


def _refus(c, mission, x, allure):
    if "ports" in x:
        bouts = [mission.get("de", c.lieu)] + [mission.get("vers", c.lieu)] * (allure in ("continue", "derive"))
        if not set(bouts) <= set(x["ports"]) or "troncons" in mission or mission.get("ua"):
            return "il faut un émetteur " + ("au départ" if len(bouts) == 1 else "aux deux bouts")
    if "route" in x and {mission.get("de"), mission.get("vers")} != set(x["route"]) or "route" in x and "troncons" in mission:
        return "la piste ne relie que {} et {}".format(*x["route"])
    if "titre" in x and not AR.titre(c.societe, "Parole", x["titre"]):
        return "il faut un titre pour détenir des charges nucléaires"
    exige = ALLURES[allure].get("exige")
    if x.get("frein") and exige == "voile_magnetique":
        exige = None
    if exige and not c.vaisseau.nombre(exige):
        return f"il faut : {C.TUILES[exige]['nom'].lower()}"
    return None


def plans(c, mission):
    """Toutes les façons de faire ce voyage, de la plus rapide à la plus lente, avec ce qui en empêche certaines."""
    v, r = c.vaisseau, []
    ergols, vivres = v.somme("poussee_jours"), c.autonomie(mission)
    masse = v.masse() + c.charge()
    ua = mission.get("troncons") or [mission.get("ua") or C.DISTANCES.get((mission["de"], mission["vers"])) or C.DISTANCES[mission["vers"], mission["de"]]]
    fois = 2 if mission.get("ua") and "troncons" not in mission else 1  # une escorte compte l'aller et le retour
    fourni = 2 if mission.get("ravitaille") else 1                      # le vaisseau escorté donne de quoi faire l'aller
    racines, tolere, fusion = sum(sqrt(x) for x in ua), limite(c, mission), poussee(v, "fusion")
    for k in moteurs(v):
        x, kn = PROPULSIONS[k], poussee(v, k)
        if x.get("soleil"):
            kn /= SOLEIL.get(mission.get("de"), 1) * SOLEIL.get(mission.get("vers"), 1) if not mission.get("ua") else mission["ua"]
        for allure in x["allures"]:
            if allure == "survol":
                continue  # il faut s'arrêter à quai
            vols = [voler(u * UA, kn / masse, allure, x["conso"], MARGE * ergols * fourni / fois * sqrt(u) / racines, tolere, fusion / masse) for u in ua]
            if not all(vols) or allure == "reserves" and not any(y["derive"] for y in vols):
                continue  # rien à brûler, ou assez pour pousser tout le long : c'est la poussée continue
            manque, pilote = [_refus(c, mission, x, allure)], 1 - 0.1 * c.talent("navigation")
            jours = max(1, round(sum(y["jours"] for y in vols) * pilote)) * fois
            bord = max(1, round(sum(y["jours_bord"] for y in vols) * pilote)) * fois
            brule = sum(y["ergols"] for y in vols) * fois / fourni
            if brule > ergols:
                manque.append(f"ergols pour {ergols} jours, il en faut {ceil(brule)}")
            if bord // fourni > vivres:
                manque.append(f"vivres pour {vivres} jours, il en faut {bord // fourni}")
            forte, long = max(vols, key=lambda y: y["acceleration"]), max(vols, key=lambda y: y["jours"])
            r.append({"moteur": k, "allure": allure, "jours": jours, "jours_bord": bord, "ergols": round(brule, 1), "derive": round(long["derive"], 3), "acceleration": forte["acceleration"],
                      "vitesse": long["vitesse"], "bridee": forte["acceleration"] < 0.98 * kn / masse, "refus": " ; ".join(x for x in manque if x) or None})
    return sorted(r, key=lambda p: (p["jours"], p["ergols"]))


def plan(c, mission):
    """Celui que le capitaine a choisi s'il est possible, sinon la poussée continue, sinon le plus rapide possible, sinon le choix du capitaine et ce qui l'empêche."""
    tous = plans(c, mission)
    voulu = [p for p in tous if (p["moteur"], p["allure"]) == tuple(c.vol or ())]
    if voulu and not voulu[0]["refus"]:
        return voulu[0]
    possibles = [p for p in tous if not p["refus"]]
    simple = [p for p in tous if p["moteur"] == "fusion" and p["allure"] == "continue"]
    return next(iter([*(p for p in simple if not p["refus"]), *possibles, *voulu, *simple, *tous]), None)


def utile(c, heures=1, habite=True):
    """La plus forte accélération (m/s2) que ce vaisseau peut tenir pendant ce temps, pour une manœuvre : (accélération, moteur)."""
    v = c.vaisseau
    masse, ergols, tolere = v.masse() + c.charge(), v.somme("poussee_jours"), limite(c)(heures) if habite else STRUCTURE
    # une voile ne sert pas à manœuvrer ; un moteur trop gourmand se retient pour tenir la durée voulue
    r = [(min(poussee(v, k) / masse * min(1, ergols * 24 / (heures * PROPULSIONS[k]["conso"])), tolere), k) for k in moteurs(v) if PROPULSIONS[k]["conso"]]
    return max(r, default=(0.0, None))


def partir(c, p):
    """Ce que le départ coûte : un jet radioactif se voit du port, et une forte poussée fatigue."""
    sale = PROPULSIONS[p["moteur"]].get("sale")
    if sale:
        f = C.LIEUX[c.lieu]["faction"]
        c.relations[f] -= sale
        c.noter(f"Le port n'aime pas votre sillage radioactif : {-sale} auprès de {H.LE[f]}.")
    g = p["acceleration"] / G
    if g > 1:
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + round(8 * (g - 1)))
        c.noter(f"{g:.1f} g au départ. ".replace(".", ",", 1) + f"{fragile(c)[0]} serre les dents plus que les autres.")
