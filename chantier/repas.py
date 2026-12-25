"""Faim individuelle et service des repas, au même rythme avec ou sans les quarts."""

from .histoire import tirage
from .vaisseau import Interdit

JOUR = 1440
HORAIRES = {"matin": 6 * 60, "midi": 12 * 60, "soir": 19 * 60}
CRENEAUX = tuple(HORAIRES)
PORTIONS_PAQUET = len(CRENEAUX)
RASSASIE = 42
DUREE_A_TABLE = 30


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
        del gens[nom]
    for nom in noms:
        if nom not in gens:
            gens[nom] = {"faim": 0, "minute": max(jour * JOUR, e["origine"])}
    return noms, gens


def _faim(c, nom, p, minute):
    taux = 100 + tirage(c.graine, "appetit", nom) % 42
    return min(100, p["faim"] + max(0, minute - p["minute"]) * taux / JOUR)


def faim(c, nom, minute):
    """Indicateur observable. Lire la faim ne fait pas avancer le temps."""
    p = _lire(c).get("gens", {}).get(nom)
    return round(_faim(c, nom, p, minute)) if p else 0


def portions_stock(c, paquets):
    return PORTIONS_PAQUET * paquets + _lire(c).get("portions_ouvertes", 0)


def _portions(c, demande, prendre_paquets):
    """Ouvre le minimum de paquets, même si le stock fournit moins que prévu."""
    if not demande:
        return 0
    e = _etat(c)
    disponibles = e.get("portions_ouvertes", 0)
    manque = max(0, demande - disponibles)
    demandes = (manque + PORTIONS_PAQUET - 1) // PORTIONS_PAQUET
    if demandes:
        obtenus = int(prendre_paquets(demandes))
        disponibles += PORTIONS_PAQUET * max(0, min(demandes, obtenus))
    servies = min(disponibles, demande)
    e["portions_ouvertes"] = disponibles - servies
    return servies


def _servir(c, jour, nom_creneau, minute, prendre_paquets):
    if nom_creneau not in creneaux(c):
        return {"jour": jour, "creneau": nom_creneau, "ferme": True, "servis": [], "sautes": [], "manques": []}
    noms, gens = _personnes(c, jour)
    demandes, sautes, valeurs = [], [], {}
    for nom in noms:
        valeurs[nom] = _faim(c, nom, gens[nom], minute)
        seuil = 20 + tirage(c.graine, "envie_de_manger", nom, jour, nom_creneau) % 18
        (demandes if valeurs[nom] >= seuil else sautes).append(nom)
    # En cas de pénurie, les plus affamés passent d'abord. Le départage est
    # stable et varie à chaque repas, indépendamment de l'ordre des personnages.
    demandes.sort(key=lambda nom: (-valeurs[nom], tirage(c.graine, "service_repas", jour, nom_creneau, nom), nom))
    if c.mission:
        frais = min(len(demandes), c.vaisseau.somme("nourrit"))
        nombre = frais + _portions(c, len(demandes) - frais, prendre_paquets)
    else:
        nombre = len(demandes)  # la station assure le ravitaillement des personnes

    servis, manques = demandes[:nombre], demandes[nombre:]
    for nom in servis:
        gens[nom].update(faim=max(0, valeurs[nom] - RASSASIE), minute=minute)
    evenement = {"jour": jour, "creneau": nom_creneau, "ferme": False,
                 "servis": servis, "sautes": sautes, "manques": manques}
    return evenement


def fatigue(c, nom):
    return round(_lire(c).get("gens", {}).get(nom, {}).get("fatigue", 0))


def rendement(c, nom):
    return 1 - fatigue(c, nom) / 250


def _cloturer(c, jour):
    """Effets de la privation sur les personnes, une fois par jour du bord."""
    noms, gens = _personnes(c, jour)
    minute = (jour + 1) * JOUR
    for nom in noms:
        p = gens[nom]
        valeur = _faim(c, nom, p, minute)
        p.update(faim=valeur, minute=minute)
        privation = max(0, (valeur - 72) / 28)
        p["fatigue"] = min(100, max(0, p.get("fatigue", 0) + 8 * privation - 2))
        p["irritabilite"] = min(100, max(0, p.get("irritabilite", 0) + 10 * privation - 3))
        if nom in c.equipage and privation:
            fiche = c.equipage[nom]
            fiche["confiance"] = max(0, fiche["confiance"] - round(4 * privation))
    e = _etat(c)
    e["hier"] = e.pop("services", {})


def avancer(c, debut, minutes, prendre_paquets):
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


def journee(c, jour, prendre_paquets):
    """Un jour entier, avec le même service que la vue en pause active."""
    return avancer(c, jour * JOUR, JOUR, prendre_paquets)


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
        **{k: sum(len(s[k]) for s in services) for k in ("servis", "sautes", "manques")},
        "personnes": {
            n: {"faim": faim(c, n, minute), "fatigue": fatigue(c, n),
                "irritabilite": round(e["gens"][n].get("irritabilite", 0))}
            for n in _presents(c) if n in e.get("gens", {})
        },
    }


def commande(c, args, minute):
    """Commande proposée pour la console. L'état du bord se consulte sans le modifier."""
    if args:
        if len(args) != 2 or args[1] not in ("oui", "non"):
            raise Interdit("Indiquez le créneau puis oui ou non. Exemple : repas midi non.")
        regler(c, args[0], args[1] == "oui")
    b = resume(c, minute)
    horaires = " · ".join(f"{nom} {'ouvert' if nom in b['ouverts'] else 'fermé'}" for nom in CRENEAUX)
    lignes = [horaires, f"{b['servis']} portions servies, {b['sautes']} repas sautés, {b['manques']} portions manquantes."]
    lignes.extend(f"{nom} · faim {p['faim']}/100 · fatigue alimentaire {p['fatigue']}/100 · irritabilité {p['irritabilite']}/100"
                  for nom, p in b["personnes"].items())
    return "\n".join(lignes)
