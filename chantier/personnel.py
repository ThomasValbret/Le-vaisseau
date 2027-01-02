"""La vie personnelle : matériel, implants, logement et études, payés sur l'épargne de chacun.

Tout tient dans la fiche de la personne, sous la clé « perso ». Quand un membre d'équipage
devient capitaine, il garde donc son corps, ses diplômes, sa maison et ses objets.
c.perso ne garde que ce qui n'appartient à personne à bord : les absents, les postes à
pourvoir, le testament et le coffre.
"""

from copy import deepcopy

from technologies.bord import COMPRISE
from technologies.catalogue import TECHNOS

from . import contenu as C
from . import infirmerie as INF
from . import personnes as PE
from . import savoir as S
from .histoire import tirage
from .vaisseau import Interdit

# Prix en crédits d'épargne, un crédit valant environ 1 000 euros d'aujourd'hui.
#
# Effets d'une personne. En % : travail (heures utiles), etude (vitesse), soin (repos plus
# court), sortie (moins de blessures dehors). En points : parole (valeur du témoignage),
# quart (heures du capitaine), encadre (personnes), moral (tout le bord, tous les dix jours),
# humeur (soi-même, tous les dix jours), indemnite (% sur les missions), soin_bord (% pour tous).

# place : on ne porte qu'un objet par place. lieux : là où il se vend. techno : ce que le port doit maîtriser.
OBJETS = {
    "trousse_outils": {"nom": "Trousse d'outils personnelle", "place": "main", "prix": 3, "effets": {"travail": 5}},
    "outil_precision": {"nom": "Outil de précision lunaire", "place": "main", "prix": 18, "effets": {"travail": 10}, "lieux": ("Lune", "Vénus")},
    "scaphandre_ajuste": {"nom": "Scaphandre ajusté", "place": "corps", "prix": 25, "effets": {"sortie": 30}, "lieux": ("Terre", "Lune", "Ceinture")},
    "scaphandre_mineur": {"nom": "Scaphandre de mineur", "place": "corps", "prix": 60, "effets": {"sortie": 55, "travail": -3}, "lieux": ("Ceinture",)},
    "exosquelette": {"nom": "Exosquelette de travail", "place": "corps", "prix": 45, "effets": {"travail": 15}, "techno": "exosquelettes"},
    "combinaison_g": {"nom": "Combinaison anti-g", "place": "corps", "prix": 30, "effets": {"conscience_g": 40, "endurance_g": 5}, "lieux": ("Terre", "Lune", "Mars")},
    "trousse_secours": {"nom": "Trousse de secours", "place": "poche", "prix": 4, "effets": {"soin": 20}},
    "carnet": {"nom": "Carnet de papier numéroté", "place": "poche", "prix": 5, "effets": {"parole": 10}, "lieux": ("Terre", "Mars")},
    "montre": {"nom": "Montre mécanique", "place": "poche", "prix": 15, "effets": {"quart": 1}, "lieux": ("Terre", "Vénus")},
    "liseuse": {"nom": "Bibliothèque d'étude", "place": "cabine", "prix": 6, "effets": {"etude": 20}},
    "couchette_silence": {"nom": "Couchette silencieuse", "place": "cabine", "prix": 20, "effets": {"travail": 6, "quart": 1}, "lieux": ("Terre", "Lune", "Mars")},
    "instrument": {"nom": "Instrument de musique", "place": "cabine", "prix": 9, "effets": {"moral": 2}, "lieux": ("Terre", "Mars", "Vénus")},
    "jardin": {"nom": "Jardin sous cloche", "place": "cabine", "prix": 7, "effets": {"moral": 1, "humeur": 2}, "lieux": ("Terre", "Mars")},
}
PLACES = ("corps", "main", "poche", "cabine")

# Un implant est une technologie du champ « Corps modifiés » : une clinique ne pose que ce que son port maîtrise.
# parole : ce que le témoignage y perd. entretien : crédits par mois. repos : jours de convalescence.
IMPLANTS = {
    "protheses": {"prix": 30, "entretien": 0, "parole": 0, "repos": 15, "effets": {}, "membre": True},
    "prothese_sensible": {"prix": 90, "entretien": 1, "parole": 3, "repos": 20, "effets": {"travail": 10}, "membre": True},
    "interfaces_peau": {"prix": 8, "entretien": 0, "parole": 0, "repos": 1, "effets": {"soin": 10}},
    "interface_nerveuse": {"prix": 45, "entretien": 1, "parole": 4, "repos": 8, "effets": {"travail": 8}},
    "neuromodulation": {"prix": 40, "entretien": 1, "parole": 8, "repos": 5, "effets": {"sortie": 15, "humeur": 4}},
    "endurance_g": {"prix": 70, "entretien": 1, "parole": 0, "repos": 15, "effets": {"soin": 15, "sortie": 15, "endurance_g": 40}},
    "langage_silencieux": {"prix": 50, "entretien": 1, "parole": 6, "repos": 6, "effets": {"sortie": 25}},
    "sens_magnetique": {"prix": 65, "entretien": 1, "parole": 8, "repos": 8, "effets": {"travail": 12, "humeur": -1}},
    "sommeil_reduit": {"prix": 90, "entretien": 1, "parole": 2, "repos": 10, "effets": {"travail": 20, "quart": 3, "humeur": -5}},
    "retine_artificielle": {"prix": 80, "entretien": 1, "parole": 20, "repos": 8, "effets": {"travail": 6, "sortie": 25}},
    "implant_cortical": {"prix": 160, "entretien": 2, "parole": 20, "repos": 20, "effets": {"etude": 30, "travail": 8}},
    "memoire_assistee": {"prix": 280, "entretien": 3, "parole": 45, "repos": 15, "effets": {"etude": 60, "encadre": 3}, "apres": "implant_cortical"},
    "lien_ia": {"prix": 420, "entretien": 4, "parole": 35, "repos": 25, "effets": {"travail": 25, "quart": 4}, "apres": "implant_cortical"},
    "sang_oxygene": {"prix": 200, "entretien": 2, "parole": 0, "repos": 12, "effets": {"sortie": 40, "soin": 15}},
    "peau_blindee": {"prix": 240, "entretien": 1, "parole": 0, "repos": 25, "effets": {"soin": 35, "humeur": -3}},
}
RETRAIT = "retour_corps"
# Ce qu'une faction pense d'un capitaine dont l'esprit passe par une machine.
JUGEMENTS = {"ONU": -3, "Lune": -1, "Vénus": 2, "Mars": -1, "Ceinture": 2}

# charge : par mois. accueil : personnes que le capitaine y reçoit à chaque escale.
LOGEMENTS = {
    "chambre": {"nom": "Chambre louée", "prix": 0, "charge": 2, "accueil": 2},
    "appartement": {"nom": "Appartement", "prix": 300, "charge": 1, "accueil": 5},
    "maison": {"nom": "Maison", "prix": 900, "charge": 2, "accueil": 12},
    "domaine": {"nom": "Domaine avec jardin", "prix": 3000, "charge": 6, "accueil": 30},
}
LOYERS = {"Terre": 1.0, "Lune": 1.6, "Vénus": 1.3, "Mars": 0.8, "Ceinture": 0.6}
IMPAYES = 3   # mois avant de perdre son logement

# distance : peut se suivre depuis le vaisseau. gain : (compétence visée, part de ce qui manque, en %).
FORMATIONS = {
    "brevet": {"nom": "Brevet supérieur de spécialité", "lieux": ("Terre", "Lune", "Mars"), "jours": 180, "prix": 20, "distance": True, "gain": ("competence", 40)},
    "chantier_naval": {"nom": "Pratique du chantier naval", "lieux": ("Lune", "Ceinture"), "jours": 120, "prix": 12, "distance": False, "gain": ("technique", 45)},
    "commandement": {"nom": "École de commandement", "lieux": ("Terre",), "jours": 240, "prix": 45, "distance": True, "effets": {"encadre": 5}},
    "secourisme": {"nom": "Secours en espace clos", "lieux": ("Terre", "Lune", "Mars", "Ceinture"), "jours": 60, "prix": 6, "distance": False, "effets": {"soin_bord": 20}},
    "droit": {"nom": "Droit de l'espace", "lieux": ("Terre", "Vénus"), "jours": 200, "prix": 30, "distance": True, "effets": {"indemnite": 8}},
    "temoin": {"nom": "École du témoin", "lieux": ("Terre", "Lune"), "jours": 120, "prix": 25, "distance": False, "effets": {"parole": 15}, "techno": "memoire_entrainee"},
}
A_DISTANCE = 0.5      # un jour à bord vaut une demi-journée d'école
ATTENTE = 360         # jours pendant lesquels un diplômé attend le vaisseau
TEMOIN = 80           # valeur de la parole au-delà de laquelle personne ne la discute
PROJETS = ("brevet", "implant", "logement", "objet", "famille")
SEQUELLE = 15         # % de travail perdu tant qu'une blessure grave n'a pas de prothèse


def nouveau():
    return {"absents": {}, "a_pourvoir": [], "testament": None, "coffre": []}


# --- Lecture --------------------------------------------------------------------------
def vie(fiche):
    """La vie personnelle d'une fiche, créée au premier besoin."""
    return fiche.setdefault("perso", {"objets": {}, "implants": {}, "foyer": None, "etude": None, "diplomes": [], "sequelle": False, "traces": 0, "projets": 0})


def trouver(c, nom=""):
    """(nom, fiche). Sans nom, ou avec le nom du capitaine, c'est lui."""
    if not nom or nom.lower() in ("moi", c.capitaine["nom"].lower()):
        return c.capitaine["nom"], c.capitaine
    nom = c._personne(nom)
    return nom, c.equipage[nom]


def effet(fiche, cle):
    """Somme de ce qu'apportent objets, diplômes et implants entretenus."""
    p = fiche.get("perso")
    if not p:
        return 0
    n = sum(OBJETS[o["id"]]["effets"].get(cle, 0) for o in p["objets"].values())
    n += sum(IMPLANTS[k]["effets"].get(cle, 0) for k, i in p["implants"].items() if i["actif"])
    n += sum(FORMATIONS[k].get("effets", {}).get(cle, 0) for k in p["diplomes"])
    if cle == "travail":
        n -= SEQUELLE * p["sequelle"] + 20 * bool(p["etude"])
    return n


def rendement(fiche):
    return max(0.3, 1 + effet(fiche, "travail") / 100)


def _bord(c):
    return [c.capitaine, *c.equipage.values()]


def encadre(c):
    return sum(effet(f, "encadre") for f in _bord(c))


def indemnite(c):
    """Le meilleur juriste du bord négocie pour tous."""
    return 1 + max(effet(f, "indemnite") for f in _bord(c)) / 100 + 0.1 * max(0, PE.aptitude(c, "negociation") - 0.5)


def quart(c):
    """Heures que le capitaine donne à la tâche qu'il partage."""
    return max(1, 6 + effet(c.capitaine, "quart") - 2 * bool(vie(c.capitaine)["etude"]))


def repos(c, nom, jours):
    """Jours de repos après une blessure ou une maladie."""
    aide = effet(c.equipage[nom], "soin") + max(effet(f, "soin_bord") for f in _bord(c))
    return max(1, round(jours * max(0.3, 1 - aide / 100) * PE.convalescence(c, nom)))


def aptitude(c, competence, qui=None):
    """De 0 à 1 : ce que vaut une personne, ou la meilleure du bord. Attributs et compétences de personnes.py, « piratage », « droit »."""
    return PE.aptitude(c, competence, qui)


def risque(c, noms):
    """Facteur sur le risque de blessure pendant une sortie."""
    return max(0.2, 1 - sum(effet(c.equipage[n], "sortie") for n in noms) / len(noms) / 100)


def parole(c, fiche):
    """Ce que vaut un témoignage, de 0 à 100. Papier, école et sceaux ne rattrapent que la moitié de ce qu'une machine a touché."""
    p = vie(fiche)
    perte = p["traces"] + sum(IMPLANTS[k]["parole"] for k in p["implants"])
    aide = effet(fiche, "parole") + max(0, c.effet("temoignage") * 100) / 4
    return max(0, round(100 - perte + min(perte / 2, aide)))


# --- Argent ---------------------------------------------------------------------------
def _payer(fiche, prix, qui="vous"):
    if fiche["epargne"] < prix:
        sujet = "vous en avez" if qui == "vous" else f"{qui} en a"
        raise Interdit(f"Il faut {prix} crédits d'épargne, {sujet} {fiche['epargne']}.")
    fiche["epargne"] -= prix


def _confiance(c, nom, delta):
    if nom in c.equipage:
        c.equipage[nom]["confiance"] = min(1000, max(0, c.equipage[nom]["confiance"] + delta))


def _choisir(table, id_, quoi):
    if id_ not in table:
        raise Interdit(f"{quoi} : {', '.join(table)}.")
    return table[id_]


# --- Matériel -------------------------------------------------------------------------
def en_boutique(c, id_):
    o = OBJETS[id_]
    return c.lieu in o.get("lieux", C.LIEUX) and (not o.get("techno") or S.en_vente(c.bord, o["techno"], c.lieu))


def acheter(c, id_, nom=""):
    """Le capitaine paie. Pour quelqu'un d'autre, c'est un cadeau."""
    c._a_quai()
    o = _choisir(OBJETS, id_, "Objets")
    nom, fiche = trouver(c, nom)
    if not en_boutique(c, id_):
        raise Interdit(f"{o['nom']} : introuvable ici. Voir : " + ", ".join(o.get("lieux", ("un autre port",))) + ".")
    _payer(c.capitaine, o["prix"])
    _equiper(c, fiche, {"id": id_, "histoire": [f"acheté : {c.lieu}, jour {c.jour}"]})
    if fiche is not c.capitaine:
        _remercier(c, nom, 20 + 2 * o["prix"])
    return nom


def _equiper(c, fiche, objet):
    """Ce que l'on portait à cette place va au coffre du bord."""
    place, objets = OBJETS[objet["id"]]["place"], vie(fiche)["objets"]
    if place in objets:
        c.perso["coffre"].append(objets[place])
    objets[place] = objet


def _remercier(c, nom, points):
    """Un cadeau touche, une pluie de cadeaux n'achète personne : un effet tous les 90 jours au plus."""
    p = vie(c.equipage[nom])
    if c.jour - p.get("cadeau", -90) >= 90:
        p["cadeau"] = c.jour
        _confiance(c, nom, min(100, points))


def prendre(c, id_, nom=""):
    """Sort un objet du coffre du bord."""
    objet = next((o for o in c.perso["coffre"] if o["id"] == id_), None)
    if not objet:
        raise Interdit("Cet objet n'est pas dans le coffre du bord.")
    nom, fiche = trouver(c, nom)
    c.perso["coffre"].remove(objet)
    _equiper(c, fiche, objet)
    return nom


# --- Implants -------------------------------------------------------------------------
def avis(c, nom):
    """Ce que chacun pense des corps modifiés : -1 rejette, 0 s'en moque, 1 admire."""
    return tirage(c.graine, "corps", nom) % 3 - 1


def _clinique(c, id_):
    """Prix ici, ou None. À bord, il faut comprendre la technique, un lit médical et un médecin en poste."""
    if c.technos[id_] >= COMPRISE and c.postes.get("medecin") and c.vaisseau.nombre("medical"):
        return round(IMPLANTS[id_]["prix"] * 0.6) if id_ in IMPLANTS else 0
    if not c.mission and S.en_vente(c.bord, id_, c.lieu):
        return IMPLANTS[id_]["prix"] if id_ in IMPLANTS else 0
    return None


def _obstacle(fiche, id_):
    i, p = IMPLANTS[id_], vie(fiche)
    if id_ in p["implants"]:
        return "déjà en place"
    if i.get("membre") and not p["sequelle"]:
        return "aucun membre à remplacer"
    if i.get("apres") and i["apres"] not in p["implants"]:
        return f"il faut d'abord : {TECHNOS[i['apres']].nom.lower()}"
    return None


def implanter(c, id_, nom=""):
    """Personne n'est modifié sans son accord. Le capitaine paie ce qu'il propose."""
    _choisir(IMPLANTS, id_, "Implants")
    nom, fiche = trouver(c, nom)
    prix, obstacle = _clinique(c, id_), _obstacle(fiche, id_)
    if prix is None:
        raise Interdit(f"{TECHNOS[id_].nom} : aucune clinique ne la pose ici aujourd'hui.")
    if obstacle:
        raise Interdit(f"Impossible : {obstacle}.")
    if fiche is not c.capitaine and not IMPLANTS[id_].get("membre") and fiche["confiance"] < (400, 600, 1001)[1 - avis(c, nom)]:
        raise Interdit(f"{nom} refuse. " + ("« Mon corps n'est pas une pièce du bord. »" if avis(c, nom) < 0 else "« Pas avec vous, pas maintenant. »"))
    _payer(c.capitaine, prix)
    _poser_implant(c, nom, fiche, id_)
    if fiche is not c.capitaine:
        _remercier(c, nom, 60)
    return nom, prix


def _poser_implant(c, nom, fiche, id_):
    i, p = IMPLANTS[id_], vie(fiche)
    if i.get("membre"):
        p["sequelle"] = False
    p["implants"][id_] = {"lieu": c.lieu, "jour": c.jour, "actif": True}
    if fiche is not c.capitaine:
        INF.marquer(c, nom, repos(c, nom, i["repos"]))
    c.noter(f"{nom} se fait poser : {TECHNOS[id_].nom.lower()}.")
    if i["parole"] < 5:
        return
    # On en parle à table : chacun réagit selon ses valeurs, plus fort si c'est le capitaine.
    force = 15 if fiche is c.capitaine else 3
    for n in c.equipage:
        if n != nom:
            _confiance(c, n, avis(c, n) * force)
    if fiche is c.capitaine and i["parole"] >= 20:
        for f, n in JUGEMENTS.items():
            c.relations[f] += n


def retirer(c, id_, nom=""):
    """La machine s'en va, le doute reste : un quart de la parole perdue ne revient pas."""
    nom, fiche = trouver(c, nom)
    p = vie(fiche)
    if id_ not in p["implants"]:
        raise Interdit("Cet implant n'est pas en place.")
    if IMPLANTS[id_].get("membre"):
        raise Interdit("Une prothèse remplace un membre : on peut l'améliorer, pas revenir en arrière.")
    if any(IMPLANTS[k].get("apres") == id_ for k in p["implants"]):
        raise Interdit("Un autre implant en dépend.")
    if _clinique(c, RETRAIT) is None:
        raise Interdit(f"{TECHNOS[RETRAIT].nom} : aucune clinique ne la pratique ici aujourd'hui.")
    prix = round(IMPLANTS[id_]["prix"] / 3)
    _payer(c.capitaine, prix)
    del p["implants"][id_]
    p["traces"] += IMPLANTS[id_]["parole"] // 4
    c.noter(f"{nom} se fait retirer : {TECHNOS[id_].nom.lower()}.")
    return nom, prix


def blessure(c, nom):
    """Sans chirurgien, plus d'une blessure sur trois laisse une séquelle, jusqu'à ce qu'une prothèse remplace le membre."""
    p = vie(c.equipage[nom])
    from . import psyche as PSY  # il a besoin de ce fichier
    PSY.choc(c, [nom], 14, "blessure")
    if not p["sequelle"] and tirage(c.graine, "sequelle", c.jour, nom) % 1000 < 370 - 250 * PE.aptitude(c, "chirurgie"):
        p["sequelle"] = True
        c.noter(f"{nom} perd l'usage d'une main. Une prothèse le lui rendrait.")


def temoignage(c):
    """À l'arrivée : (part de l'indemnité versée, ligne du journal ou None). Hors de l'ONU, personne ne paie pour vous croire."""
    if not c.onu or parole(c, c.capitaine) >= TEMOIN:
        return 1, None
    temoins = sorted((-parole(c, f), n) for n, f in c.equipage.items())
    if temoins and -temoins[0][0] >= TEMOIN:
        nom = temoins[0][1]
        _confiance(c, nom, 15)
        return 1, f"On ne vous croit plus sur parole : une machine a touché votre mémoire. {nom} témoigne à votre place."
    return max(0.4, parole(c, c.capitaine) / 100), "Personne à bord ne peut plus témoigner sans qu'on soupçonne une machine. On paie moins une nouvelle dont on doute."


# --- Logement -------------------------------------------------------------------------
def prix_logement(c, type_, lieu=None):
    """Un embargo fait chuter la valeur des murs."""
    lieu = lieu or c.lieu
    crise = 0.6 if C.LIEUX[lieu]["faction"] in c.monde["embargos"] else 1
    return round(LOGEMENTS[type_]["prix"] * LOYERS[lieu] * crise)


def loger(c, type_):
    c._a_quai()
    _choisir(LOGEMENTS, type_, "Logements")
    if vie(c.capitaine)["foyer"]:
        raise Interdit("Vous avez déjà un logement. Rendez-le d'abord : rendre.")
    return _loger(c, c.capitaine, type_)


def _loger(c, fiche, type_):
    from . import biographies
    prix = prix_logement(c, type_)
    _payer(fiche, prix)
    vie(fiche)["foyer"] = {"type": type_, "lieu": c.lieu, "impayes": 0, "depuis": c.jour}
    biographies.logement(c, fiche, vie(fiche)["foyer"])
    return prix


def rendre(c):
    """Rend une location, ou vend à 90 % du prix du jour. Cela se fait à distance."""
    foyer = vie(c.capitaine)["foyer"]
    if not foyer:
        raise Interdit("Vous n'avez pas de logement.")
    somme = round(prix_logement(c, foyer["type"], foyer["lieu"]) * 0.9)
    c.capitaine["epargne"] += somme
    vie(c.capitaine)["foyer"] = None
    return somme


def _rentrer(c):
    """À l'escale, on dort chez soi, et le capitaine reçoit ceux qui vont le moins bien."""
    for n, f in c.equipage.items():
        foyer = f.get("perso") and f["perso"]["foyer"]
        if foyer and foyer["lieu"] == c.lieu:
            _confiance(c, n, 20)
    foyer = vie(c.capitaine)["foyer"]
    if not foyer or foyer["lieu"] != c.lieu:
        return
    invites = sorted(c.equipage, key=lambda n: (c.equipage[n]["confiance"], n))[:LOGEMENTS[foyer["type"]]["accueil"]]
    for n in invites:
        _confiance(c, n, 25)
    if LOGEMENTS[foyer["type"]]["prix"]:
        c.relations[C.LIEUX[c.lieu]["faction"]] += 1
    if invites:
        c.noter(f"Vous rentrez chez vous ({c.lieu}) et vous gardez une place à table pour {invites[0]}" + (f" et {len(invites) - 1} autre(s)." if len(invites) > 1 else "."))


# --- Études ---------------------------------------------------------------------------
def _a_l_affiche(c, id_):
    f = FORMATIONS[id_]
    return c.lieu in f["lieux"] and (not f.get("techno") or S.en_vente(c.bord, f["techno"], c.lieu))


def _peut_apprendre(fiche, id_):
    p = vie(fiche)
    if p["etude"]:
        raise Interdit("Une formation est déjà en cours.")
    if id_ in p["diplomes"]:
        raise Interdit("Ce diplôme est déjà obtenu.")


def _inscription(c, id_, mode):
    from . import biographies
    cours = {"mode": mode, "lieu": c.lieu}
    if cas := biographies.programme(c, id_):
        cours["programme"] = cas
    return cours


def former(c, id_, mode, nom=""):
    """mode : « distance » (depuis le vaisseau) ou « place » (à terre, et le poste devient vacant)."""
    c._a_quai()
    f = _choisir(FORMATIONS, id_, "Formations")
    if mode not in ("distance", "place"):
        raise Interdit("Exemple : former brevet distance Maud, ou former brevet place Maud")
    nom, fiche = trouver(c, nom)
    _peut_apprendre(fiche, id_)
    if not _a_l_affiche(c, id_):
        raise Interdit(f"{f['nom']} s'enseigne ailleurs : {', '.join(f['lieux'])}.")
    if mode == "distance" and not f["distance"]:
        raise Interdit(f"{f['nom']} : cela s'apprend avec les mains, sur place.")
    # Chacun paie ses études ; s'il ne peut pas, le capitaine offre.
    offert = fiche is not c.capitaine and fiche["epargne"] < f["prix"]
    _payer(c.capitaine if offert else fiche, f["prix"])
    if offert:
        _remercier(c, nom, 60)
    if fiche is c.capitaine or mode == "distance":
        vie(fiche)["etude"] = {"id": id_, "faits": 0, **_inscription(c, id_, mode)}
    else:
        _partir(c, nom, id_)
    return nom, offert


def _partir(c, nom, id_):
    """Quitte le bord pour étudier : le poste est vacant et il faut recruter."""
    fiche = c.equipage[nom]
    poste = next((k for k, n in c.postes.items() if n == nom and not C.POSTES[k].get("libre")), None)
    savoirs = sorted(k for k, qui in c.bord.detenteurs.items() if nom in qui)
    copie = deepcopy(fiche)
    c._quitter(nom)
    c.perso["absents"][nom] = {"fiche": copie, "etude": id_, **_inscription(c, id_, "place"),
                               "retour": c.jour + FORMATIONS[id_]["jours"], "savoirs": savoirs, "fini": False}
    c.perso["a_pourvoir"].append({"nom": nom, "specialite": copie["specialite"], "poste": poste})
    c.noter(f"{nom} part étudier : {FORMATIONS[id_]['nom'].lower()}, {c.lieu}, {FORMATIONS[id_]['jours']} jours.")


def empechements(c):
    return [f"Place à pourvoir : {x['specialite']} ({x['nom']} étudie à terre). Recrutez quelqu'un." for x in c.perso["a_pourvoir"]]


def recrue(c, specialite, nombre=1):
    """Une personne engagée remplace un absent de sa spécialité."""
    for _ in range(nombre):
        x = next((x for x in c.perso["a_pourvoir"] if x["specialite"] == specialite), None)
        if x:
            c.perso["a_pourvoir"].remove(x)


def _diplomer(c, nom, fiche, id_):
    from . import biographies
    p, f = vie(fiche), FORMATIONS[id_]
    cours = p["etude"] or c.perso["absents"].get(nom)
    p["etude"] = None
    p["diplomes"].append(id_)
    if cours:
        biographies.diplome(c, fiche, id_, f["nom"], cours)
    if "gain" in f:
        cle, part = f["gain"]
        fiche[cle] += int((1000 - fiche[cle]) * part / 100)
    c.noter(f"{nom} obtient son diplôme : {f['nom'].lower()}.")


def rappeler(c, nom):
    """Reprend à bord un absent, là où il étudie. Avant la fin, les études sont perdues."""
    c._a_quai()
    absents = c.perso["absents"]
    nom = next((n for n in absents if nom and n.lower().startswith(nom.lower())), None)
    if not nom:
        raise Interdit("Personne de ce nom n'étudie à terre.")
    a = absents[nom]
    if a["lieu"] != c.lieu:
        raise Interdit(f"{nom} est ailleurs : {a['lieu']}.")
    if c.vaisseau.somme("couchages") < c.personnes() + 1:
        raise Interdit("Il manque un couchage.")
    c.equipage[nom] = a["fiche"]
    for k in a["savoirs"]:  # ce que cette personne savait revient avec elle
        c.bord.detenteurs.setdefault(k, set()).add(nom)
        c.bord.etats[k] = max(c.bord.etats.get(k, 0), COMPRISE)
    c._actualiser()
    if c.equipage[nom]["grade"] == C.OFFICIER:
        c.equipage[nom]["grade"] = C.SOUS_OFFICIER  # le poste est à un autre : à vous de trancher
    if a["fini"]:
        _confiance(c, nom, 60)
    else:
        _confiance(c, nom, -80)
    del absents[nom]
    c.perso["a_pourvoir"] = [x for x in c.perso["a_pourvoir"] if x["nom"] != nom]
    c.noter(f"{nom} remonte à bord" + ("." if a["fini"] else ", sans son diplôme."))
    return nom


# --- Le temps qui passe -----------------------------------------------------------------
def journee(c):
    """Chaque jour, à quai comme en route."""
    liaison = c.vaisseau.nombre("transmissions")
    for nom, f in [(c.capitaine["nom"], c.capitaine), *c.equipage.items()]:
        e = f.get("perso") and f["perso"]["etude"]
        if not e:
            continue
        sur_place = not c.mission and c.lieu in FORMATIONS[e["id"]]["lieux"]
        if sur_place and f is c.capitaine:
            pas = 1       # le vaisseau attend : le capitaine va en cours
        elif FORMATIONS[e["id"]]["distance"] and (liaison or sur_place):
            pas = A_DISTANCE
        else:
            pas = 0
        foyer = f["perso"]["foyer"]
        chez_soi = 25 if foyer and foyer["lieu"] == c.lieu and not c.mission else 0
        e["faits"] = round(e["faits"] + pas * (1 + (effet(f, "etude") + chez_soi) / 100), 2)
        if e["faits"] >= FORMATIONS[e["id"]]["jours"]:
            _diplomer(c, nom, f, e["id"])
    for nom, a in list(c.perso["absents"].items()):
        if not a["fini"] and c.jour >= a["retour"]:
            a["fini"] = True
            _diplomer(c, nom, a["fiche"], a["etude"])
            c.noter(f"{nom} vous attend : {a['lieu']}.")
        elif c.jour >= a["retour"] + ATTENTE:
            del c.perso["absents"][nom]
            c.noter(f"{nom} n'attend plus et s'engage sur un autre vaisseau.")
    if c.jour % 10 == 0:
        moral = min(5, sum(effet(f, "moral") for f in _bord(c)))
        for nom, f in c.equipage.items():
            _confiance(c, nom, moral + effet(f, "humeur"))


def mois(c):
    """Loyers et entretien. Un implant que l'on n'entretient plus s'arrête ; il reste dans la tête."""
    for nom, f in [(c.capitaine["nom"], c.capitaine), *c.equipage.items(), *((n, a["fiche"]) for n, a in c.perso["absents"].items())]:
        p = f.get("perso")
        if not p:
            continue
        for k, i in p["implants"].items():
            du = IMPLANTS[k]["entretien"]
            actif = f["epargne"] >= du
            if actif:
                f["epargne"] -= du
            elif i["actif"]:
                c.noter(f"{nom} ne peut plus payer l'entretien : {TECHNOS[k].nom.lower()}. L'implant s'arrête.")
            i["actif"] = actif
        foyer = p["foyer"]
        if foyer:
            du = LOGEMENTS[foyer["type"]]["charge"]
            if f["epargne"] >= du:
                f["epargne"] -= du
                foyer["impayes"] = 0
            else:
                foyer["impayes"] += 1
                if foyer["impayes"] >= IMPAYES:
                    f["epargne"] += round(prix_logement(c, foyer["type"], foyer["lieu"]) * 0.6)
                    p["foyer"] = None
                    c.noter(f"{nom} perd son logement ({foyer['lieu']}) : trois mois impayés.")


def escale(c):
    """À l'arrivée dans un port : on rentre chez soi, ceux qui l'ont obtenu partent étudier, et la vie continue."""
    _rentrer(c)
    for nom, f in list(c.equipage.items()):
        id_ = f.get("perso") and f["perso"].get("depart")
        if id_ and _a_l_affiche(c, id_) and f["epargne"] >= FORMATIONS[id_]["prix"]:
            f["epargne"] -= FORMATIONS[id_]["prix"]
            del f["perso"]["depart"]
            _partir(c, nom, id_)
    for i in range(1 + len(c.equipage) // 40):
        _projet(c, i)


def _projet(c, i):
    """Quelqu'un dépense sa paie selon son projet du moment. Pour partir étudier, il faut votre accord."""
    if not c.equipage:
        return
    noms = sorted(c.equipage)
    nom = noms[tirage(c.graine, "projet", c.jour, i) % len(noms)]
    f = c.equipage[nom]
    p, n = vie(f), tirage(c.graine, "envie", nom, vie(f)["projets"])
    projet, epargne = PROJETS[n % len(PROJETS)], f["epargne"]
    if p["sequelle"]:
        projet = "implant"
    if projet == "brevet":
        if "brevet" in p["diplomes"] or p["etude"] or p.get("depart") or epargne < FORMATIONS["brevet"]["prix"]:
            p["projets"] += "brevet" in p["diplomes"]
            return
        c.vie["affaires"].append({"type": "etudes", "noms": [nom], "formation": "brevet"})
    elif projet == "implant":
        possibles = [k for k in IMPLANTS if not _obstacle(f, k) and (IMPLANTS[k].get("membre") or avis(c, nom) > 0) and (_clinique(c, k) or 10**9) <= epargne]
        if not possibles:
            p["projets"] += not p["sequelle"] and avis(c, nom) < 1
            return
        id_ = possibles[-1] if p["sequelle"] else possibles[n // 7 % len(possibles)]
        f["epargne"] -= _clinique(c, id_)
        _poser_implant(c, nom, f, id_)
        _confiance(c, nom, 30)
    elif projet == "logement":
        abordables = [k for k in LOGEMENTS if LOGEMENTS[k]["prix"] and prix_logement(c, k) <= epargne]
        if p["foyer"]:
            p["projets"] += 1
            return
        if not abordables:
            return
        _loger(c, f, abordables[-1])
        _confiance(c, nom, 60)
        c.noter(f"{nom} achète enfin un toit ({c.lieu}) et montre les clés à tout le monde.")
    elif projet == "objet":
        possibles = [k for k in OBJETS if en_boutique(c, k) and OBJETS[k]["prix"] <= epargne and OBJETS[k]["place"] not in p["objets"]]
        if not possibles:
            return
        id_ = possibles[n // 7 % len(possibles)]
        f["epargne"] -= OBJETS[id_]["prix"]
        _equiper(c, f, {"id": id_, "histoire": [f"acheté par {nom} : {c.lieu}, jour {c.jour}"]})
        c.noter(f"{nom} revient du port avec : {OBJETS[id_]['nom'].lower()}.")
    else:
        if epargne < 20:
            return
        f["epargne"] -= epargne // 2
        _confiance(c, nom, 20)
        c.noter(f"{nom} envoie {epargne // 2} crédits aux siens.")
    p["projets"] += 1


def affaire(c, a):
    """Une demande d'études devient un choix du capitaine, pendant le voyage."""
    nom, f = a["noms"][0], FORMATIONS[a["formation"]]
    return {"moment": "route", "texte": f"{nom} a mis de l'argent de côté et veut étudier : {f['nom'].lower()}, {f['jours']} jours à terre. « Je reviendrai meilleur que je ne pars. »",
            "choix": [{"texte": "Accorder un congé : le poste sera vacant", "effets": {"perso": ["place", nom, a["formation"]], "confiance": [nom, 100]},
                       "suite": f"{nom} partira au prochain port qui l'enseigne ({', '.join(f['lieux'])}). Il faudra recruter."},
                      {"texte": "Proposer des études à distance", "effets": {"perso": ["distance", nom, a["formation"]], "confiance": [nom, 20]},
                       "suite": f"{nom} étudiera après son quart. Deux fois plus long, et un peu moins de bras."},
                      {"texte": "Refuser : le bord a besoin de vous", "effets": {"confiance": [nom, -100], "service": 1}, "suite": f"{nom} range ses papiers sans un mot."}]}


def appliquer(c, effets):
    """La part d'un choix qui touche la vie personnelle."""
    if "perso" not in effets:
        return
    mode, nom, id_ = effets["perso"]
    if nom not in c.equipage:
        return
    f = c.equipage[nom]
    p = vie(f)
    if mode == "place":
        p["depart"] = id_
    elif not p["etude"] and f["epargne"] >= FORMATIONS[id_]["prix"]:
        f["epargne"] -= FORMATIONS[id_]["prix"]
        p["etude"] = {"id": id_, "faits": 0, **_inscription(c, id_, "distance")}


# --- Succession et deuil -------------------------------------------------------------------------
def tester(c, nom):
    """Désigne un héritier à bord ; sans nom, tout ira à la famille."""
    c.perso["testament"] = c._personne(nom) if nom else None
    return c.perso["testament"]


def deuil(c, nom):
    """Avant qu'un mort quitte le bord : ce qu'il portait va au coffre."""
    _au_coffre(c, nom, c.equipage[nom])


def _au_coffre(c, nom, fiche):
    for o in vie(fiche)["objets"].values():
        o["histoire"].append(f"a appartenu à {nom}, jusqu'au jour {c.jour}")
        c.perso["coffre"].append(o)


def succession(c, ancien):
    """À appeler une fois le nouveau capitaine en place. Les objets restent à bord ; l'argent et les murs vont à l'héritier,
    moins trois dixièmes de droits, ou à la famille à terre s'il n'y a pas de testament."""
    p, heritier = vie(ancien), c.perso["testament"]
    c.perso["testament"] = None
    _au_coffre(c, ancien["nom"], ancien)
    fiche = c.capitaine if heritier == c.capitaine["nom"] else c.equipage.get(heritier)
    if not fiche:
        c.noter(f"{ancien['nom']} ne laisse pas de testament à bord : son épargne et ses murs vont à sa famille. Ses objets restent au coffre.")
        return None
    somme, foyer = ancien["epargne"], p["foyer"]
    if foyer and vie(fiche)["foyer"]:
        somme += round(prix_logement(c, foyer["type"], foyer["lieu"]) * 0.9)
        foyer = None
    elif foyer:
        vie(fiche)["foyer"] = foyer
    somme = round(somme * 0.7)
    fiche["epargne"] += somme
    c.noter(f"Le testament est lu à voix haute. {heritier} hérite de {somme} crédits" + (f" et du logement ({foyer['lieu']})." if foyer else "."))
    for n in c.equipage:  # un officier que l'on n'a pas nommé s'en souvient
        if n != heritier and c.equipage[n]["grade"] == C.OFFICIER:
            _confiance(c, n, -20)
    return heritier


# --- Écrans et commandes ------------------------------------------------------------------
AIDE = """\
PERSONNEL perso | perso NOM                   épargne, matériel, corps, logement, études
          boutique | acheter OBJET [NOM]      pour vous, ou un cadeau
          coffre | prendre OBJET [NOM]        les objets que les anciens ont laissés
          clinique | implanter ID [NOM]       avec l'accord de la personne ; retirer_implant ID [NOM]
          logements | loger TYPE | rendre     un toit dans ce port
          formations | former ID distance|place [NOM]
          absents | rappeler NOM              ceux qui étudient à terre
          testament NOM | testament           votre héritier, ou aucun"""

LIBELLES = {"travail": "travail {:+} %", "etude": "études {:+} %", "soin": "guérison {:+} %", "sortie": "sécurité dehors {:+} %", "parole": "parole {:+}",
            "quart": "quart du capitaine {:+} h", "encadre": "encadre {:+} personnes", "moral": "moral du bord {:+}", "humeur": "humeur {:+}",
            "indemnite": "indemnités {:+} %", "soin_bord": "guérison du bord {:+} %", "endurance_g": "accélération supportée {:+} %", "conscience_g": "conscience sous accélération {:+} %", "souffle_g": "souffle sous accélération {:+} %", "vaisseaux_g": "protection contre les embolies {:+} %", "mobilite_g": "mouvements sous accélération {:+} %"}


def libelle(effets):
    return ", ".join(LIBELLES[k].format(n) for k, n in effets.items() if n)


def ecran_perso(c, nom=""):
    nom, f = trouver(c, nom)
    p = vie(f)
    lignes = [f"{nom} : {f['epargne']} crédits d'épargne. Sa parole vaut {parole(c, f)} sur 100."]
    for place in PLACES:
        o = p["objets"].get(place)
        lignes.append(f"  {place:8} " + (f"{OBJETS[o['id']]['nom']} ({libelle(OBJETS[o['id']]['effets'])}) ; {' ; '.join(o['histoire'])}" if o else "-"))
    lignes += [f"  implant  {TECHNOS[k].nom}" + ("" if i["actif"] else " [arrêté, entretien impayé]") for k, i in p["implants"].items()]
    lignes += [f"  diplôme  {FORMATIONS[k]['nom']}" for k in p["diplomes"]]
    if p["sequelle"]:
        lignes.append("  séquelle : une main perdue, en attente de prothèse")
    if p["etude"]:
        e = p["etude"]
        lignes.append(f"  études   {FORMATIONS[e['id']]['nom']} : {e['faits']:.0f}/{FORMATIONS[e['id']]['jours']} jours")
    if p["foyer"]:
        lignes.append(f"  logement {LOGEMENTS[p['foyer']['type']]['nom']}, {p['foyer']['lieu']}, {LOGEMENTS[p['foyer']['type']]['charge']} cr. par mois")
    if f is c.capitaine:
        lignes.append(f"  héritier {c.perso['testament'] or 'aucun : testament NOM'}")
    return "\n".join(lignes)


def ecran_boutique(c):
    return "\n".join([f"{c.lieu} : matériel personnel, payé sur votre épargne ({c.capitaine['epargne']} crédits).",
                      *(f"  {k:18} {o['nom']:30} {o['prix']:4} cr.  {o['place']:7} {libelle(o['effets'])}" for k, o in OBJETS.items() if en_boutique(c, k))])


def ecran_clinique(c):
    lignes = [f"Implants possibles ici. Votre épargne : {c.capitaine['epargne']} crédits. Ce qui passe par une machine ne prouve plus rien : la parole baisse."]
    for k, i in IMPLANTS.items():
        prix = _clinique(c, k)
        if prix is not None:
            note = _obstacle(c.capitaine, k)
            lignes.append(f"  {k:20} {TECHNOS[k].nom:34} {prix:4} cr. + {i['entretien']} par mois  parole {-i['parole']:<4}{libelle(i['effets'])}" + (f"  [{note}]" if note else ""))
    lignes.append("  Retrait d'un implant : " + ("possible ici." if _clinique(c, RETRAIT) is not None else "pas ici."))
    return "\n".join(lignes)


def ecran_logements(c):
    return "\n".join([f"Se loger : {c.lieu}. Votre épargne : {c.capitaine['epargne']} crédits.",
                      *(f"  {k:12} {x['nom']:22} {prix_logement(c, k):5} cr. + {x['charge']} par mois   on y reçoit {x['accueil']} personnes" for k, x in LOGEMENTS.items())])


def ecran_formations(c):
    lignes = [f"Formations, vues de : {c.lieu}."]
    for k, f in FORMATIONS.items():
        ici = "ici" if _a_l_affiche(c, k) else "ailleurs : " + ", ".join(f["lieux"])
        apport = libelle(f.get("effets", {})) or {"competence": "compétence", "technique": "chantier"}[f["gain"][0]] + f" : {f['gain'][1]} % de ce qui manque"
        lignes.append(f"  {k:15} {f['nom']:32} {f['jours']:4} j {f['prix']:3} cr.  {'à distance possible' if f['distance'] else 'sur place seulement':20} {apport}  [{ici}]")
    return "\n".join(lignes)


def ecran_absents(c):
    lignes = [f"  {n:18} {FORMATIONS[a['etude']]['nom']}, {a['lieu']}, " + ("diplômé, vous attend" if a["fini"] else f"encore {a['retour'] - c.jour} jours") for n, a in c.perso["absents"].items()]
    return "\n".join(lignes + ["  " + x for x in empechements(c)]) or "Personne n'étudie à terre."


def ecran_coffre(c):
    return "\n".join(f"  {o['id']:18} {OBJETS[o['id']]['nom']} ; {' ; '.join(o['histoire'])}" for o in c.perso["coffre"]) or "Le coffre est vide."


def commande(c, cmd, args):
    """Texte à afficher, ou None si la commande n'est pas d'ici."""
    ecrans = {"boutique": ecran_boutique, "clinique": ecran_clinique, "logements": ecran_logements, "formations": ecran_formations, "absents": ecran_absents, "coffre": ecran_coffre}
    if cmd in ecrans:
        if cmd in ("boutique", "logements", "formations"):
            c._a_quai()
        return ecrans[cmd](c)
    if cmd == "perso":
        return ecran_perso(c, " ".join(args))
    if cmd == "testament":
        nom = tester(c, " ".join(args))
        return f"Votre héritier : {nom}." if nom else "Sans testament, votre épargne ira à votre famille."
    if cmd == "rendre":
        return f"Logement rendu. {rendre(c)} crédits reviennent à votre épargne."
    if cmd not in ("acheter", "prendre", "implanter", "retirer_implant", "loger", "former", "rappeler"):
        return None
    if not args:
        raise Interdit("Il manque un mot après la commande. Tapez aide.")
    nom = " ".join(args[1:])
    if cmd == "acheter":
        return f"{OBJETS[args[0]]['nom']} : {acheter(c, args[0], nom)}." if args[0] in OBJETS else acheter(c, args[0], nom)
    if cmd == "prendre":
        qui = prendre(c, args[0], nom)
        return f"{OBJETS[args[0]]['nom']} : {qui}."
    if cmd == "implanter":
        qui, prix = implanter(c, args[0], nom)
        return f"{qui} : {TECHNOS[args[0]].nom.lower()}, {prix} crédits. Sa parole vaut maintenant {parole(c, trouver(c, qui)[1])} sur 100."
    if cmd == "retirer_implant":
        qui, prix = retirer(c, args[0], nom)
        return f"{qui} : implant retiré, {prix} crédits. Sa parole remonte à {parole(c, trouver(c, qui)[1])} sur 100."
    if cmd == "loger":
        return f"{LOGEMENTS[args[0]]['nom'] if args[0] in LOGEMENTS else ''} : {loger(c, args[0])} crédits."
    if cmd == "former":
        qui, offert = former(c, args[0], args[1] if len(args) > 1 else "", " ".join(args[2:]))
        return f"{qui} commence : {FORMATIONS[args[0]]['nom'].lower()}." + (" Vous payez ses études." if offert else "")
    return f"{rappeler(c, ' '.join(args))} remonte à bord."
