"""Faim individuelle et service des repas, au même rythme avec ou sans les quarts."""

from . import sante as SA
from .histoire import tirage
from .vaisseau import Interdit

JOUR = 1440
HORAIRES = {"matin": 6 * 60, "midi": 12 * 60, "soir": 19 * 60}
CRENEAUX = tuple(HORAIRES)
MODES = ("collectif", "personnel")
PORTIONS_PAQUET = len(CRENEAUX)
RASSASIE = 42
DUREE_A_TABLE = 30
RESERVE = 2 * RASSASIE
EFFORT_JOUR = 8 * 60
INTENSITES = ("moderee", "intense")
# Apports et réserves sont exprimés en jours du besoin de référence de la
# personne. La ration ordinaire couvre une journée de chaque nutriment.
# Les durées sont des paramètres de jeu, pas des constantes médicales.
NUTRIMENTS = {
    "energie": {"nom": "Énergie", "reserve": 2.0, "symptome": "fatigue et perte de masse"},
    "sodium": {"nom": "Sodium", "reserve": 3.0, "symptome": "faiblesse et troubles de l’équilibre"},
    "proteines": {"nom": "Protéines", "reserve": 14.0, "symptome": "fonte musculaire et récupération lente"},
    "vitamine_c": {"nom": "Vitamine C", "reserve": 30.0, "symptome": "fatigue et gencives fragiles"},
    "vitamine_d": {"nom": "Vitamine D", "reserve": 60.0, "symptome": "douleurs musculaires et osseuses"},
    "fer": {"nom": "Fer", "reserve": 90.0, "symptome": "essoufflement et pâleur"},
    "calcium": {"nom": "Calcium", "reserve": 120.0, "symptome": "fragilité musculaire et osseuse"},
    "vitamine_b12": {"nom": "Vitamine B12", "reserve": 180.0, "symptome": "fatigue et troubles neurologiques"},
    "folates": {"nom": "Folates (vitamine B9)", "reserve": 30.0, "symptome": "fatigue et trouble de la production sanguine"},
}


def _etat(c):
    return c.vie.setdefault("repas", {})


def _lire(c):
    return c.vie.get("repas", {})


def creneaux(c):
    """Créneaux ouverts au repas, dans l'ordre de la journée."""
    fermes = _lire(c).get("fermes", ())
    return tuple(nom for nom in CRENEAUX if nom not in fermes)


def regler(c, creneau, ouvrir):
    """Ordre du capitaine. Les repas déjà pris restent comptés."""
    if creneau not in CRENEAUX:
        raise Interdit("Créneau attendu : matin, midi ou soir.")
    fermes = set(_lire(c).get("fermes", ()))
    if ouvrir:
        fermes.discard(creneau)
    else:
        fermes.add(creneau)
    _etat(c)["fermes"] = [k for k in CRENEAUX if k in fermes]


def distribuer(c, mode):
    """Choisit la réserve commune ou l'ouverture de paquets nominatifs."""
    if mode not in MODES:
        raise Interdit("Distribution attendue : collectif ou personnel.")
    _etat(c)["mode"] = mode


def attribuer(c, nom, rations):
    """Autorise des rations supplémentaires pour une personne chaque jour."""
    if not isinstance(rations, int) or rations < 0:
        raise Interdit("Indiquez un nombre entier de rations supplémentaires.")
    if nom not in _presents(c):
        raise Interdit("Cette personne n’est pas à bord.")
    attributions = _etat(c).setdefault("attributions", {})
    if rations:
        attributions[nom] = rations
    else:
        attributions.pop(nom, None)


def declarer_urgence(c, code, personnes, debut, fin=None, nature="urgence"):
    """Mobilise des personnes pendant [debut, fin). Le temps est en minutes du bord.

    Le fil des évènements donne les noms des personnes réellement engagées :
    avarie, incendie, combat ou chacun des deux camps d'un abordage, etc.
    Une fin peut être ajoutée plus tard avec lever_urgence().
    """
    if not code or not isinstance(code, str):
        raise Interdit("Donnez un identifiant texte à cette urgence.")
    if not nature or not isinstance(nature, str):
        raise Interdit("Donnez une nature texte à cette urgence.")
    if not isinstance(debut, int) or debut < 0 or fin is not None and (not isinstance(fin, int) or fin < debut):
        raise Interdit("Les bornes de l’urgence doivent être des minutes entières et ordonnées.")
    e = _etat(c)
    if code in e.get("urgences", {}):
        raise Interdit("Cette urgence existe déjà.")
    if debut < e.get("jusque", debut):
        raise Interdit("Une urgence ne peut pas réécrire un repas déjà joué.")
    noms = list(dict.fromkeys(personnes))
    inconnu = next((n for n in noms if n not in _presents(c)), None)
    if inconnu is not None:
        raise Interdit(f"Cette personne n’est pas à bord : {inconnu}.")
    if not noms:
        raise Interdit("Il faut au moins une personne mobilisée.")
    e.setdefault("urgences", {})[code] = {
        "nature": nature, "personnes": noms, "debut": debut, "fin": fin,
        "reports": {}, "rattrape": False,
    }


def lever_urgence(c, code, fin):
    """Termine une mobilisation. Un repas de reprise sera proposé à cette minute."""
    e = _etat(c)
    u = e.get("urgences", {}).get(code)
    if u is None:
        raise Interdit("Cette urgence n’existe pas.")
    if u["fin"] is not None:
        raise Interdit("Cette urgence est déjà terminée.")
    if not isinstance(fin, int) or fin < u["debut"] or fin < e.get("jusque", fin):
        raise Interdit("La fin doit suivre le début et ne peut pas être placée dans le passé déjà joué.")
    u["fin"] = fin


def _mobilisations(c, nom, minute):
    return [u for u in _lire(c).get("urgences", {}).values()
            if nom in u["personnes"] and u["debut"] <= minute and (u["fin"] is None or minute < u["fin"])]


def enregistrer_effort(c, nom, jour, minutes, intensite):
    """Ajoute du travail physique réellement effectué avant la clôture du jour.

    intensite vaut moderee ou intense. Les autres tâches n'ajoutent rien au
    besoin de référence ; aucune spécialité n'est supposée dans ce module.
    """
    if nom not in _presents(c):
        raise Interdit("Cette personne n’est pas à bord.")
    if not isinstance(jour, int) or jour < 0 or not isinstance(minutes, int) or minutes <= 0:
        raise Interdit("Le jour et la durée de travail doivent être des entiers positifs.")
    if intensite not in INTENSITES:
        raise Interdit("Intensité attendue : moderee ou intense.")
    e = _etat(c)
    if jour * JOUR + JOUR <= e.get("jusque", 0):
        raise Interdit("Ce jour est déjà clôturé.")
    activites = e.setdefault("activites", {}).setdefault(str(jour), {}).setdefault(nom, {})
    activites[intensite] = activites.get(intensite, 0) + minutes


def _presents(c):
    noms = [c.capitaine["nom"], *sorted(c.equipage)]
    mission = c.mission.get("contenu", {}) if c.mission else {}
    return noms + [f"passager/{i + 1}" for i in range(mission.get("passagers", 0))]


def _dependants(c):
    from . import familles as FAM
    return FAM.presents(c)


def _personnes(c, jour):
    """Ajoute les arrivants, retire les absents, sans limite de taille d'équipage."""
    e = _etat(c)
    gens = e.setdefault("gens", {})
    noms = _presents(c)
    dependants = _dependants(c)
    for nom in set(gens).difference(set(noms)|set(dependants)):
        reste = gens.pop(nom).get("portions_ouvertes", 0)
        if reste:
            e["portions_ouvertes"] = e.get("portions_ouvertes", 0) + reste
    for nom in set(e.get("attributions", ())).difference(noms):
        del e["attributions"][nom]
    for nom in [*noms, *dependants]:
        if nom not in gens:
            debut = max(jour * JOUR, e["origine"])
            gens[nom] = {"faim": 0, "minute": debut, "arrivee": debut}
        _nutrition(gens[nom])
    return noms, gens


def _besoin(c, nom):
    """Les trois portions journalières couvrent même le plus fort appétit."""
    return 100 + tirage(c.graine, "appetit", nom) % (PORTIONS_PAQUET * RASSASIE - 99)


def _faim(c, nom, p, minute):
    return min(100, p["faim"] + max(0, minute - p["minute"]) * _besoin(c, nom) / JOUR)


def faim(c, nom, minute):
    """Indicateur observable. Lire la faim ne fait pas avancer le temps."""
    p = _lire(c).get("gens", {}).get(nom)
    return round(_faim(c, nom, p, minute)) if p else 0


def portions_stock(c, paquets):
    e = _lire(c)
    personnelles = sum(p.get("portions_ouvertes", 0) for p in e.get("gens", {}).values())
    return PORTIONS_PAQUET * paquets + e.get("portions_ouvertes", 0) + personnelles


def _obtenir(quantite, stock):
    return min(quantite, max(0, int(stock(quantite)))) if quantite else 0


def _portions(c, demande, prendre_paquets):
    """Ouvre le minimum de paquets, même si le stock fournit moins que prévu."""
    if not demande:
        return 0
    e = _etat(c)
    disponibles = e.get("portions_ouvertes", 0)
    manque = max(0, demande - disponibles)
    demandes = (manque + PORTIONS_PAQUET - 1) // PORTIONS_PAQUET
    disponibles += PORTIONS_PAQUET * _obtenir(demandes, prendre_paquets)
    servies = min(disponibles, demande)
    e["portions_ouvertes"] = disponibles - servies
    return servies


def _distribuer_un(c, demandes, gens, prendre_paquets, nominatif):
    """Une portion par demande, dans l'ordre de priorité donné."""
    deja_servis, a_servir = set(), []
    for nom in demandes:
        personne = gens[nom]
        if personne.get("portions_ouvertes", 0):
            personne["portions_ouvertes"] -= 1
            deja_servis.add(nom)
        else:
            a_servir.append(nom)
    if nominatif:
        # Les portions communes d'un paquet déjà ouvert sont attribuées d'abord.
        communes = min(len(a_servir), _lire(c).get("portions_ouvertes", 0))
        if communes:
            _etat(c)["portions_ouvertes"] -= communes
            deja_servis.update(a_servir[:communes])
            a_servir = a_servir[communes:]
        nouveaux = a_servir[:_obtenir(len(a_servir), prendre_paquets)]
        for nom in nouveaux:
            gens[nom]["portions_ouvertes"] = PORTIONS_PAQUET - 1
    else:
        nouveaux = a_servir[:_portions(c, len(a_servir), prendre_paquets)]
    deja_servis.update(nouveaux)
    return [nom for nom in demandes if nom in deja_servis]


def _servir(c, jour, nom_creneau, minute, prendre_paquets):
    from . import equite as EQ  # il a besoin de ce fichier
    if nom_creneau not in creneaux(c):
        return {"jour": jour, "creneau": nom_creneau, "ferme": True,
                "servis": [], "supplements": [], "sautes": [], "manques": [],
                "mobilises": [], "sautes_urgence": []}
    noms, gens = _personnes(c, jour)
    mobilises = {n for n in noms if _mobilisations(c, n, minute)}
    demandes, sautes, valeurs, encore = [], [], {}, []
    for nom in noms:
        valeurs[nom] = _faim(c, nom, gens[nom], minute)
        seuil = 20 + tirage(c.graine, "envie_de_manger", nom, jour, nom_creneau) % 18
        if nom in mobilises:
            continue
        gout = EQ.appetit(c, nom, jour, nom_creneau)
        if gout < 0:
            sautes.append(nom)
            continue
        if gout > 0:
            encore.append(nom)
        (demandes if valeurs[nom] >= seuil else sautes).append(nom)
    # En cas de pénurie, les plus affamés passent d'abord. Le départage est
    # stable et varie à chaque repas, indépendamment de l'ordre des personnages.
    demandes.sort(key=lambda nom: (-valeurs[nom], tirage(c.graine, "service_repas", jour, nom_creneau, nom), nom))
    e = _etat(c)
    for code, u in e.get("urgences", {}).items():
        for nom in noms:
            if nom not in mobilises or nom not in u["personnes"]:
                continue
            actif = u["debut"] <= minute and (u["fin"] is None or minute < u["fin"])
            reports = u["reports"].setdefault(nom, []) if actif else []
            cle = f"{jour}:{nom_creneau}"
            if actif and cle not in reports:
                reports.append(cle)
    servis = _distribuer_un(c, demandes, gens, prendre_paquets, e.get("mode") == "personnel") if c.mission else demandes
    ont_mange = set(servis)
    manques = [nom for nom in demandes if nom not in ont_mange]
    attributions = e.get("attributions", {})
    supplements = []
    if attributions:
        if e.get("jour_supplements") != jour:
            e.update(jour_supplements=jour, supplements_servis={})
        compte = e["supplements_servis"]
        eligibles = [n for n in servis if valeurs[n] >= RASSASIE + 20
                     and compte.get(n, 0) < PORTIONS_PAQUET * attributions.get(n, 0)]
        supplements = _distribuer_un(c, eligibles, gens, prendre_paquets, True) if c.mission else eligibles
        for nom in supplements:
            compte[nom] = compte.get(nom, 0) + 1

    voraces = [n for n in encore if n in servis and n not in supplements]
    supplements = supplements + (_distribuer_un(c, voraces, gens, prendre_paquets, e.get("mode") == "personnel") if c.mission else voraces)
    en_plus = set(supplements)
    _exposition_service(c,servis+supplements)
    for nom in servis:
        gens[nom].update(faim=max(0, valeurs[nom] - RASSASIE * (2 if nom in en_plus else 1)), minute=minute)
    return {"jour": jour, "creneau": nom_creneau, "ferme": False,
            "servis": servis, "supplements": supplements, "sautes": sautes, "manques": manques,
            "mobilises": [n for n in noms if n in mobilises],
            "sautes_urgence": [n for n in noms if n in mobilises]}


def _rattraper(c, code, minute, prendre_paquets):
    """Une portion hors créneau après une mobilisation, au plus une par urgence."""
    e = _etat(c)
    u = e.get("urgences", {}).get(code)
    if not u or u["fin"] != minute or u.get("rattrape"):
        return None
    u["rattrape"] = True
    # Si le collectif sert au même instant, ce service ordinaire suffit et
    # évite de faire manger deux fois une personne à la même minute.
    if any(minute % JOUR == h and nom in creneaux(c) for nom, h in HORAIRES.items()):
        return None
    jour = minute // JOUR
    noms, gens = _personnes(c, jour)
    rapportes = [n for n in noms if u["reports"].get(n)]
    if not rapportes:
        return None
    demandes, sautes, valeurs = [], [], {}
    for nom in rapportes:
        valeurs[nom] = _faim(c, nom, gens[nom], minute)
        seuil = 20 + tirage(c.graine, "envie_de_manger", nom, jour, "rattrapage", code) % 18
        (sautes if _mobilisations(c, nom, minute) or valeurs[nom] < seuil else demandes).append(nom)
    demandes.sort(key=lambda nom: (-valeurs[nom], tirage(c.graine, "service_repas", jour, "rattrapage", code, nom), nom))
    servis = _distribuer_un(c, demandes, gens, prendre_paquets, e.get("mode") == "personnel") if c.mission else demandes
    manges = set(servis)
    _exposition_service(c,servis)
    for nom in servis:
        gens[nom].update(faim=max(0, valeurs[nom] - RASSASIE), minute=minute)
    evenement = {"jour": jour, "creneau": "rattrapage", "urgence": code,
                 "nature": u["nature"], "ferme": False, "servis": servis,
                 "supplements": [], "sautes": sautes,
                 "manques": [n for n in demandes if n not in manges],
                 "mobilises": [], "sautes_urgence": [],
                 "reports": sum(len(u["reports"].get(n, ())) for n in rapportes)}
    e.setdefault("rattrapages", {}).setdefault(str(jour), []).append(evenement)
    return evenement


def fatigue(c, nom):
    return round(_lire(c).get("gens", {}).get(nom, {}).get("fatigue", 0))


def rendement(c, nom):
    return 1 - fatigue(c, nom) / 250


def _nutrition(p):
    reserves = p.setdefault("reserves", {})
    carences = p.setdefault("carences", {})
    p.setdefault("diagnostics", {})
    p.setdefault("traitements", {})
    for k, fiche in NUTRIMENTS.items():
        reserves.setdefault(k, fiche["reserve"])
        carences.setdefault(k, 0.0)
    return reserves, carences


def _besoins_nutritionnels(c, nom, p, jour):
    minute = (jour + 1) * JOUR
    presence = max(0, min(JOUR, minute - p.get("arrivee", jour * JOUR))) / JOUR
    # La ration de référence suit le métabolisme déjà représenté par l'appétit.
    # Sauter un repas sans faim n'est donc pas une sous-nutrition automatique.
    presence *= _besoin(c, nom) / (PORTIONS_PAQUET * RASSASIE)
    activites = _lire(c).get("activites", {}).get(str(jour), {}).get(nom, {})
    modere = activites.get("moderee", 0) / EFFORT_JOUR
    intense = activites.get("intense", 0) / EFFORT_JOUR
    besoins = dict.fromkeys(NUTRIMENTS, presence)
    besoins["energie"] += 0.30 * modere + 0.65 * intense
    besoins["proteines"] += 0.10 * modere + 0.25 * intense
    besoins["sodium"] += 0.20 * modere + 0.60 * intense
    from . import familles as FAM
    for k,v in FAM.besoins_grossesse(c,nom).items():
        if k in besoins:besoins[k]+=v*min(1.,presence)
    return besoins


def _administrer(c, jour, noms, gens, prendre_supplements):
    """Apports thérapeutiques du jour. Une dose vaut un besoin de référence."""
    e = _etat(c)
    doses = {nom: dict.fromkeys(NUTRIMENTS, 0.0) for nom in noms}
    journal = []
    for nom in noms:
        p = gens[nom]
        for k, t in list(p.get("traitements", {}).items()):
            if t["debut"] > jour:
                continue
            demande = t["doses"]
            if not c.mission:
                recu = demande
            elif prendre_supplements:
                recu = max(0, min(demande, int(prendre_supplements(nom, k, demande) or 0)))
            else:
                recu = 0
            doses[nom][k] += recu
            if recu == demande:
                t["reste"] -= 1
            journal.append({"nom": nom, "nutriment": k, "demande": demande, "recu": recu})
            if t["reste"] <= 0:
                del p["traitements"][k]
    e["traitements_du_jour"] = journal
    return doses


def _avancer_nutrition(c, jour, noms, gens, apports, prendre_supplements):
    doses = _administrer(c, jour, noms, gens, prendre_supplements)
    for nom in noms:
        p = gens[nom]
        _appliquer_nutrition(c,nom,p,_besoins_nutritionnels(c,nom,p,jour),apports[nom]/RASSASIE/PORTIONS_PAQUET,doses[nom])


def _appliquer_nutrition(c,nom,p,besoins,ration_reference,doses):
    reserves, carences = _nutrition(p)
    exces = p.setdefault("exces", {})
    from . import physiologie as PH
    for k in NUTRIMENTS:
        delta = ration_reference + doses[k] - besoins[k]
        surplus = max(0.0, delta - PH.TOLERANCE[k])
        exces[k] = round(max(0.0, min(100.0, exces.get(k, 0) + 6 * surplus - (2 if not surplus else 0))), 6)
        if delta >= 0:
            reserves[k] = min(NUTRIMENTS[k]["reserve"], reserves[k] + delta)
            carences[k] = max(0.0, carences[k] - 12 * delta)
        else:
            deficit = -delta
            puise = min(reserves[k], deficit)
            reserves[k] -= puise
            carences[k] = min(100.0, carences[k] + 12 * (deficit - puise))
        reserves[k] = round(reserves[k], 6)
        carences[k] = round(carences[k], 6)
    corps = SA.corps(c, nom)
    if corps and not corps.get("decede"):
        PH.nutrition(corps, carences, exces)


def apport_dependant(c,nom,part,jour):
    """Réserves du même registre, en jours de besoins pédiatriques, sans second repas."""
    e=_etat(c)
    e.setdefault("origine",jour*JOUR)
    _,gens=_personnes(c,jour)
    p=gens[nom]
    if p.get("jour_apport_dependant",-1)>=jour:return
    from . import intendance as INT
    journal=e.get("traitements_du_jour",[])
    doses=_administrer(c,jour,[nom],gens,INT._supplements(c))
    e["traitements_du_jour"]=journal+e.get("traitements_du_jour",[])
    _appliquer_nutrition(c,nom,p,dict.fromkeys(NUTRIMENTS,1.),max(0.,min(1.,part)),doses[nom])
    p["jour_apport_dependant"]=jour


def diagnostiquer(c, nom, jour, qualite):
    """Révèle les carences que l'examen peut distinguer, sans modifier leur évolution.

    qualite est un entier de 0 à 1000 fourni par le système de soins. Un bon
    examen détecte plus tôt ; il ne révèle jamais les réserves des autres
    nutriments et ne crée pas de faux positif.
    """
    if nom not in _presents(c) and nom not in _dependants(c):
        raise Interdit("Cette personne n’est pas à bord.")
    if not isinstance(jour, int) or jour < 0 or not isinstance(qualite, int) or not 0 <= qualite <= 1000:
        raise Interdit("Le jour et la qualité de l’examen (0 à 1000) sont invalides.")
    e = _etat(c)
    e.setdefault("origine", jour * JOUR)
    _, gens = _personnes(c, jour)
    p = gens[nom]
    _, carences = _nutrition(p)
    seuil = 45 - 35 * qualite / 1000
    trouves = []
    for k, fiche in NUTRIMENTS.items():
        if carences[k] < seuil:
            continue
        p["diagnostics"][k] = {"jour": jour, "gravite": round(carences[k])}
        trouves.append({"nutriment": k, "nom": fiche["nom"], "gravite": round(carences[k]),
                        "symptome": fiche["symptome"]})
    return trouves


def carences(c, nom):
    """Carences déjà diagnostiquées et encore actives, sans révéler les autres."""
    p = _lire(c).get("gens", {}).get(nom, {})
    return {k: {"nom": NUTRIMENTS[k]["nom"], "gravite": round(p.get("carences", {}).get(k, 0)),
                "diagnostique": dict(d)}
            for k, d in p.get("diagnostics", {}).items() if p.get("carences", {}).get(k, 0) > 0}


def prescrire(c, nom, nutriment, jour, doses=1, jours=1):
    """Prescrit un apport ciblé après diagnostic. Le stock est fourni à avancer()."""
    if nom not in _presents(c) and nom not in _dependants(c):
        raise Interdit("Cette personne n’est pas à bord.")
    if nutriment not in NUTRIMENTS:
        raise Interdit("Nutriment inconnu : " + str(nutriment))
    if not isinstance(jour, int) or jour < 0 or not isinstance(doses, int) or doses <= 0 \
            or not isinstance(jours, int) or jours <= 0:
        raise Interdit("Le jour, le nombre de doses et la durée doivent être des entiers positifs.")
    e = _etat(c)
    e.setdefault("origine", jour * JOUR)
    _, gens = _personnes(c, jour)
    p = gens[nom]
    if nutriment not in p.get("diagnostics", {}):
        raise Interdit("Cette carence doit d’abord être diagnostiquée.")
    p.setdefault("traitements", {})[nutriment] = {"debut": jour, "reste": jours, "doses": doses}


def arreter_traitement(c, nom, nutriment):
    p = _etat(c).get("gens", {}).get(nom)
    if not p or nutriment not in p.get("traitements", {}):
        raise Interdit("Aucun traitement de ce nutriment n’est en cours pour cette personne.")
    del p["traitements"][nutriment]


def _cloturer(c, jour, prendre_supplements=None):
    """Effets de la privation sur les personnes, une fois par jour du bord."""
    noms, gens = _personnes(c, jour)
    minute = (jour + 1) * JOUR
    e = _etat(c)
    apports = dict.fromkeys(noms, 0)
    rattrapages = e.get("rattrapages", {}).get(str(jour), [])
    for service in (*e.get("services", {}).values(), *rattrapages):
        for nom in (*service["servis"], *service.get("supplements", ())):
            if nom in apports:
                apports[nom] += RASSASIE
    _avancer_nutrition(c, jour, noms, gens, apports, prendre_supplements)
    for nom in noms:
        p = gens[nom]
        valeur = _faim(c, nom, p, minute)
        p.update(faim=valeur, minute=minute)
        pleine_journee = _besoin(c, nom)
        presence = max(0, min(JOUR, minute - p.get("arrivee", jour * JOUR)))
        deficit = pleine_journee * presence / JOUR - apports[nom]
        # Une absence d'appétit ponctuelle est absorbée par la réserve.
        # Le malus suit la part manquante sur la journée entière.
        p["dette"] = min(4 * pleine_journee, max(-RESERVE, p.get("dette", 0) + deficit))
        privation = max(0, deficit / pleine_journee) * min(1, max(0, (p["dette"] - RESERVE) / RESERVE))
        if SA.presente(c) and p["dette"] <= pleine_journee:
            SA.nourrir(c, nom, 1)      # l'appétit varie d'un jour à l'autre ; seule une vraie privation entame le corps
        elif SA.presente(c):
            SA.nourrir(c, nom, 1 - deficit / pleine_journee)
        for k, delai in (("fatigue", 5), ("irritabilite", 3)):
            actuel = p.get(k, 0)
            p[k] = actuel + (100 * privation - actuel) / delai
        if nom in c.equipage and privation:
            fiche = c.equipage[nom]
            fiche["confiance"] = max(0, fiche["confiance"] - round(4 * privation))
    e["hier"] = e.pop("services", {})
    e["hier_rattrapages"] = rattrapages
    e.get("rattrapages", {}).pop(str(jour), None)
    if not e.get("rattrapages"):
        e.pop("rattrapages", None)
    e["hier_traitements"] = e.pop("traitements_du_jour", [])
    e.get("activites", {}).pop(str(jour), None)
    if not e.get("activites"):
        e.pop("activites", None)


def avancer(c, debut, minutes, prendre_paquets, *, deposer_production=None, prendre_supplements=None):
    """Joue [debut, debut + minutes) en minutes absolues du bord.

    Les repas et les reprises sont calculés aux seules échéances de la journée.
    Le retrait appartient à l'appelant, qui peut servir moins de paquets ou de
    suppléments que demandé. Appeler séparément à chaque changement d'effectif,
    de navire ou d'escale. Les intervalles rejoués sont ignorés.
    """
    if minutes < 0:
        raise ValueError("La durée du pas doit être positive.")
    if not minutes:
        return []
    e = _etat(c)
    e.setdefault("origine", debut)
    fin = debut + minutes
    debut = max(debut, e.get("jusque", debut))
    if debut >= fin:
        return []
    services = []
    for jour in range(debut // JOUR, (fin - 1) // JOUR + 1):
        evenements = [(jour * JOUR + HORAIRES["matin"], 0, "recolte", jour)]
        evenements += [(jour * JOUR + h, 2, "service", nom) for nom, h in HORAIRES.items()]
        evenements += [(u["fin"], 1, "rattrapage", code) for code, u in e.get("urgences", {}).items()
                       if u["fin"] is not None and not u.get("rattrape") and u["fin"] // JOUR == jour]
        evenements.append(((jour + 1) * JOUR, 3, "cloture", jour))
        for instant, _, action, valeur in sorted(evenements):
            if instant < debut or instant > fin or instant == fin and action != "cloture":
                continue
            if action == "recolte":
                produites = c.vaisseau.somme("nourrit")
                stockees = _obtenir(produites, deposer_production) if deposer_production else 0
                e["recolte"] = {"jour": jour, "produites": produites, "stockees": stockees}
            elif action == "service":
                service = _servir(c, jour, valeur, instant, prendre_paquets)
                e.setdefault("services", {})[valeur] = service
                services.append(service)
            elif action == "rattrapage":
                service = _rattraper(c, valeur, instant, prendre_paquets)
                if service:
                    services.append(service)
            elif instant <= fin:
                _cloturer(c, jour, prendre_supplements)
    e["jusque"] = fin
    return services


def journee(c, jour, prendre_paquets, *, deposer_production=None, prendre_supplements=None):
    """Un jour entier, avec le même service que la vue en pause active."""
    return avancer(c, jour * JOUR, JOUR, prendre_paquets,
                   deposer_production=deposer_production, prendre_supplements=prendre_supplements)


def service_en_cours(c, minute):
    """Résultat du créneau en cours, si le moteur l'a traité."""
    jour, heure = divmod(minute, JOUR)
    for service in _lire(c).get("services", {}).values():
        if service["creneau"] not in HORAIRES:
            continue
        debut = HORAIRES[service["creneau"]]
        if service["jour"] == jour and debut <= heure < debut + DUREE_A_TABLE:
            return service
    return None


def resume(c, minute):
    """État observable, sans révéler une carence qui n'a pas été diagnostiquée."""
    e = _lire(c)
    courant = e.get("services") or {}
    services = list((courant or e.get("hier") or {}).values())
    if courant:
        jour = next(iter(courant.values()))["jour"]
        rattrapages = list(e.get("rattrapages", {}).get(str(jour), ()))
        doses = list(e.get("traitements_du_jour", ()))
    else:
        rattrapages = list(e.get("hier_rattrapages", ()))
        doses = list(e.get("hier_traitements", ()))
    tous = [*services, *rattrapages]
    return {
        "ouverts": list(creneaux(c)),
        "mode": e.get("mode", "collectif"),
        "attributions": dict(e.get("attributions", {})),
        "recolte": dict(e.get("recolte", {})),
        "rattrapages": len(rattrapages),
        "doses": doses,
        "urgences": [{"code": code, "nature": u["nature"], "personnes": list(u["personnes"])}
                     for code, u in e.get("urgences", {}).items()
                     if u["debut"] <= minute and (u["fin"] is None or minute < u["fin"])],
        **{k: sum(len(s.get(k, ())) for s in tous)
           for k in ("servis", "supplements", "sautes", "manques", "mobilises", "sautes_urgence")},
        "personnes": {
            n: {"faim": faim(c, n, minute), "fatigue": fatigue(c, n),
                "irritabilite": round(e["gens"][n].get("irritabilite", 0)),
                "carences": carences(c, n),
                "traitements": {k: dict(t) for k, t in e["gens"][n].get("traitements", {}).items()}}
            for n in _presents(c) if n in e.get("gens", {})
        },
    }


def commande(c, args, minute):
    """Commande proposée pour la console. L'état du bord se consulte sans le modifier."""
    if len(args) == 1 and args[0] in MODES:
        distribuer(c, args[0])
    elif len(args) >= 3 and args[0] == "attribuer":
        demande = " ".join(args[1:-1])
        nom = next((n for n in _presents(c) if n.casefold() == demande.casefold()), demande)
        try:
            rations = int(args[-1])
        except ValueError:
            raise Interdit("Indiquez un nombre entier de rations supplémentaires.") from None
        attribuer(c, nom, rations)
    elif args:
        if len(args) != 2 or args[1] not in ("oui", "non"):
            raise Interdit("Indiquez le créneau puis oui ou non. Exemple : repas midi non.")
        regler(c, args[0], args[1] == "oui")
    b = resume(c, minute)
    horaires = " · ".join(f"{nom} {'ouvert' if nom in b['ouverts'] else 'fermé'}" for nom in CRENEAUX)
    lignes = [f"Distribution {b['mode']} · {horaires}",
              f"{b['servis']} portions ordinaires, {b['supplements']} supplémentaires, "
              f"{b['sautes']} repas sautés, {b['sautes_urgence']} pour urgence, "
              f"{b['manques']} portions manquantes, {b['rattrapages']} reprise(s)."]
    if b["recolte"]:
        lignes.append(f"Serre · {b['recolte']['stockees']} des {b['recolte']['produites']} rations produites sont entrées en stock.")
    lignes.extend(f"{nom} · {quantite} ration(s) supplémentaire(s) autorisée(s)"
                  for nom, quantite in sorted(b["attributions"].items()))
    for nom, p in b["personnes"].items():
        lignes.append(f"{nom} · faim {p['faim']}/100 · fatigue alimentaire {p['fatigue']}/100 · irritabilité {p['irritabilite']}/100")
        lignes.extend(f"  Carence diagnostiquée : {c['nom']}, gravité {c['gravite']}/100."
                      for c in p["carences"].values())
        lignes.extend(f"  Traitement : {NUTRIMENTS[k]['nom']}, {t['doses']} dose(s) par jour, {t['reste']} jour(s) restant(s)."
                      for k, t in p["traitements"].items())
    return "\n".join(lignes)


def _exposition_service(c,servis):
    """Associe le lot consommé à l'exposition alimentaire du service collectif.
    L’attribution individuelle du paquet reste agrégée, comme le service existant.
    """
    lots=_etat(c).pop("lots_sanitaires",[])
    if not servis or not lots or not SA.presente(c):
        return
    from . import hygiene as HY
    total=sum(l["nombre"] for l in lots)
    for nom in servis:
        for lot in lots:
            HY.aliment(c,nom,lot["case"],lot["nombre"]/max(1,total))
