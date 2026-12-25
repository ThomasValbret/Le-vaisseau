"""Faim individuelle et service des repas, au même rythme avec ou sans les quarts."""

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


def _presents(c):
    noms = [c.capitaine["nom"], *sorted(c.equipage)]
    mission = c.mission.get("contenu", {}) if c.mission else {}
    return noms + [f"passager/{i + 1}" for i in range(mission.get("passagers", 0))]


def _personnes(c, jour):
    """Ajoute les arrivants, retire les absents, sans limite de taille d'équipage."""
    e = _etat(c)
    gens = e.setdefault("gens", {})
    noms = _presents(c)
    for nom in set(gens).difference(noms):
        reste = gens.pop(nom).get("portions_ouvertes", 0)
        if reste:
            e["portions_ouvertes"] = e.get("portions_ouvertes", 0) + reste
    for nom in set(e.get("attributions", ())).difference(noms):
        del e["attributions"][nom]
    for nom in noms:
        if nom not in gens:
            debut = max(jour * JOUR, e["origine"])
            gens[nom] = {"faim": 0, "minute": debut, "arrivee": debut}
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
    if nom_creneau not in creneaux(c):
        return {"jour": jour, "creneau": nom_creneau, "ferme": True,
                "servis": [], "supplements": [], "sautes": [], "manques": []}
    noms, gens = _personnes(c, jour)
    demandes, sautes, valeurs = [], [], {}
    for nom in noms:
        valeurs[nom] = _faim(c, nom, gens[nom], minute)
        seuil = 20 + tirage(c.graine, "envie_de_manger", nom, jour, nom_creneau) % 18
        (demandes if valeurs[nom] >= seuil else sautes).append(nom)
    # En cas de pénurie, les plus affamés passent d'abord. Le départage est
    # stable et varie à chaque repas, indépendamment de l'ordre des personnages.
    demandes.sort(key=lambda nom: (-valeurs[nom], tirage(c.graine, "service_repas", jour, nom_creneau, nom), nom))
    e = _etat(c)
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

    en_plus = set(supplements)
    for nom in servis:
        gens[nom].update(faim=max(0, valeurs[nom] - RASSASIE * (2 if nom in en_plus else 1)), minute=minute)
    evenement = {"jour": jour, "creneau": nom_creneau, "ferme": False,
                 "servis": servis, "supplements": supplements, "sautes": sautes, "manques": manques}
    return evenement


def fatigue(c, nom):
    return round(_lire(c).get("gens", {}).get(nom, {}).get("fatigue", 0))


def rendement(c, nom):
    return 1 - fatigue(c, nom) / 250


def _cloturer(c, jour):
    """Effets de la privation sur les personnes, une fois par jour du bord."""
    noms, gens = _personnes(c, jour)
    minute = (jour + 1) * JOUR
    e = _etat(c)
    apports = dict.fromkeys(noms, 0)
    for service in e.get("services", {}).values():
        for nom in (*service["servis"], *service.get("supplements", ())):
            if nom in apports:
                apports[nom] += RASSASIE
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
        for k, delai in (("fatigue", 5), ("irritabilite", 3)):
            actuel = p.get(k, 0)
            p[k] = actuel + (100 * privation - actuel) / delai
        if nom in c.equipage and privation:
            fiche = c.equipage[nom]
            fiche["confiance"] = max(0, fiche["confiance"] - round(4 * privation))
    e["hier"] = e.pop("services", {})


def avancer(c, debut, minutes, prendre_paquets, *, deposer_production=None):
    """Joue [debut, debut + minutes) en minutes absolues du bord.

    Les repas sont calculés aux seules échéances de la journée. Le retrait
    appartient à l'appelant, qui peut servir moins de paquets que demandé.
    Appeler séparément à chaque changement d'effectif, de navire ou d'escale.
    Retourne les résultats des créneaux traités. Les intervalles rejoués sont
    ignorés, y compris à la reprise d'une sauvegarde.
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
        if debut <= jour * JOUR + HORAIRES["matin"] < fin:
            produites = c.vaisseau.somme("nourrit")
            stockees = _obtenir(produites, deposer_production) if deposer_production else 0
            e["recolte"] = {"jour": jour, "produites": produites, "stockees": stockees}
        for nom, heure in HORAIRES.items():
            instant = jour * JOUR + heure
            if debut <= instant < fin:
                service = _servir(c, jour, nom, instant, prendre_paquets)
                e.setdefault("services", {})[nom] = service
                services.append(service)
        if (jour + 1) * JOUR <= fin:
            _cloturer(c, jour)
    e["jusque"] = fin
    return services


def journee(c, jour, prendre_paquets, *, deposer_production=None):
    """Un jour entier, avec le même service que la vue en pause active."""
    return avancer(c, jour * JOUR, JOUR, prendre_paquets, deposer_production=deposer_production)


def service_en_cours(c, minute):
    """Résultat du créneau en cours, si le moteur l'a traité."""
    jour, heure = divmod(minute, JOUR)
    for service in _lire(c).get("services", {}).values():
        debut = HORAIRES[service["creneau"]]
        if service["jour"] == jour and debut <= heure < debut + DUREE_A_TABLE:
            return service
    return None


def resume(c, minute):
    """Sépare la faim et les portions servies de la qualité collective des repas."""
    e = _lire(c)
    services = (e.get("services") or e.get("hier") or {}).values()
    return {
        "ouverts": list(creneaux(c)),
        "mode": e.get("mode", "collectif"),
        "attributions": dict(e.get("attributions", {})),
        "recolte": dict(e.get("recolte", {})),
        **{k: sum(len(s.get(k, ())) for s in services) for k in ("servis", "supplements", "sautes", "manques")},
        "personnes": {
            n: {"faim": faim(c, n, minute), "fatigue": fatigue(c, n),
                "irritabilite": round(e["gens"][n].get("irritabilite", 0))}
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
              f"{b['sautes']} repas sautés, {b['manques']} portions manquantes."]
    if b["recolte"]:
        lignes.append(f"Serre · {b['recolte']['stockees']} des {b['recolte']['produites']} rations produites sont entrées en stock.")
    lignes.extend(f"{nom} · {quantite} ration(s) supplémentaire(s) autorisée(s)"
                  for nom, quantite in sorted(b["attributions"].items()))
    lignes.extend(f"{nom} · faim {p['faim']}/100 · fatigue alimentaire {p['fatigue']}/100 · irritabilité {p['irritabilite']}/100"
                  for nom, p in b["personnes"].items())
    return "\n".join(lignes)
