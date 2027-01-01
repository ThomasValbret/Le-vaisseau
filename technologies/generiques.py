"""Les technologies génériques : de petits pourcentages, déclinés par matériau, par tuile, par moteur, par métier et par lieu.

Une série fournit les rangs qu'elle décrit. Chaque rang exige le précédent, plus un nœud que la partie
tire au sort parmi des voisins plausibles. Le pourcentage affiché ici est la moyenne ; la partie
tire de la moitié à une fois et demie. Les mécanismes d'un moteur (donnees/mecanismes.cfg) sont plus forts,
et chaque rang demande en plus une technologie liée.
"""
from pathlib import Path
import re

# matériau : (complément de nom, technologie qui l'ouvre). Les cinq premiers sont ceux de chantier/.
MATERIAUX = {
    "acier": ("de l'acier", "metallurgie"), "aluminium": ("de l'aluminium", "metallurgie"), "regolithe": ("du régolithe fritté", "frittage"),
    "titane": ("du titane", "titane"), "composite": ("du composite carbone", "composite"),
    "tungstene": ("du tungstène", "tungstene"), "ceramique": ("de la céramique", "ceramique"), "basalte": ("de la fibre de basalte", "basalte"),
    "polyethylene": ("du polyéthylène hydrogéné", "polyethylene"), "verre_metallique": ("du verre métallique", "verre_metallique"),
    "alliage_refractaire": ("de l'alliage réfractaire", "alliage_refractaire"), "graphene": ("du graphène", "graphene"),
    "aerogel": ("de l'aérogel", "aerogel"), "nanotubes": ("des nanotubes", "nanotubes"),
}
# champ d'un matériau : (« +2 % … », signe, noms des rangs)
CHAMPS_MATERIAU = {
    "resistance": ("de résistance", 1, ("Grain affiné", "Trempe contrôlée", "Couches alternées")),
    "densite": ("de densité", -1, ("Allègement", "Porosité réglée", "Structure en nid")),
    "conduction": ("de conduction", 1, ("Surface polie", "Joints thermiques", "Orientation des grains")),
}
# tuile de chantier/ : (complément, technologie d'ouverture, installation, {champ: (libellé, signe)})
TUILES = {
    "reacteur": ("du réacteur", "fusion", "reglage", {"energie": ("d'énergie", 1), "chaleur": ("de chaleur", -1)}),
    "moteur": ("du moteur", "moteur_fusion", "reglage", {"poussee": ("de poussée", 1), "chaleur": ("de chaleur", -1), "energie": ("de consommation", -1)}),
    "moteur_plasma": ("du moteur à plasma dense", "plasma", "reglage", {"poussee": ("de poussée", 1), "chaleur": ("de chaleur", -1)}),
    "reservoir": ("des réservoirs", "propergols", "reglage", {"poussee_jours": ("de jours de poussée", 1)}),
    "radiateur": ("des radiateurs", "radiateurs_rigides", "reglage", {"evacue": ("de chaleur évacuée", 1)}),
    "recycleur": ("des recycleurs", "filtration_air", "reglage", {"air": ("d'air", 1), "energie": ("de consommation", -1)}),
    "serre": ("de la serre", "serre", "reglage", {"nourrit": ("de récolte", 1), "energie": ("de consommation", -1)}),
    "soute": ("de la soute à vivres", "conservation", "reglage", {"rations": ("de rations", 1)}),
    "bouclier": ("du bouclier magnétique", "bouclier", "logiciel", {"energie": ("de consommation", -1), "chaleur": ("de chaleur", -1)}),
    "antimissile": ("des antimissiles", "antimissile", "logiciel", {"energie": ("de consommation", -1), "chaleur": ("de chaleur", -1)}),
    "capteur": ("des capteurs", "telescopes", "logiciel", {"energie": ("de consommation", -1)}),
    "transmissions": ("des transmissions", "radio_longue_portee", "logiciel", {"energie": ("de consommation", -1)}),
    "atelier": ("de l'atelier", "usinage", "reglage", {"heures": ("de temps de travail", -1), "energie": ("de consommation", -1)}),
    "coque": ("de la coque", "cloisonnement", "equipement", {"heures": ("de temps de pose", -1)}),
    "pilotage": ("du poste de pilotage", "calculateurs_embarques", "logiciel", {"energie": ("de consommation", -1)}),
    "medical": ("du lit médical", "chirurgie", "reglage", {"energie": ("de consommation", -1)}),
}
RANGS_TUILE = {1: ("Rendement amélioré", "Version durcie", "Nouvelle génération"), -1: ("Pertes réduites", "Réglage fin", "Conception sobre")}
# grandeur du vaisseau : (nom de la série, technologie d'ouverture, installation, signe)
VAISSEAU = {
    "securite": ("Procédures de sécurité", "controle_avaries", "equipage", 1), "moral": ("Confort de bord", "vie_collective", "reglage", 1),
    "fatigue": ("Organisation du repos", "quarts_adaptes", "equipage", -1), "soin": ("Supports de vie de l'infirmerie", "chirurgie", "equipement", 1),
    "eau": ("Supports de vie : eau", "recyclage_eau", "reglage", 1), "air": ("Supports de vie : air", "filtration_air", "reglage", 1),
    "radiation": ("Écrans antiradiation", "radioprotection", "reglage", 1), "entretien": ("Pièces d'usure", "tribologie", "reglage", -1),
    "fabrication": ("Gabarits d'atelier", "usinage", "logiciel", 1), "commerce": ("Tenue des comptes", "comptabilite", "logiciel", 1),
    "manoeuvre": ("Lois de pilotage", "calculateurs_embarques", "logiciel", 1), "discretion": ("Signature réduite", "silence_radio", "reglage", 1),
    "brouillage": ("Bibliothèque de brouillage", "brouillage_bruit", "logiciel", 1), "leurres": ("Lots de leurres", "leurres_thermiques", "equipement", 1),
    "piratage": ("Correctifs de sécurité", "commandes_manuelles", "logiciel", 1), "chiffrement": ("Renouvellement des clés", "chiffrement_symetrique", "logiciel", 1),
    "ia": ("Entraînement de l'IA", "apprentissage_statistique", "logiciel", 1), "tir": ("Tables de tir", "canon_rail", "logiciel", 1),
    "missiles": ("Lots de missiles", "missiles_chimiques", "equipement", 1), "energie_tir": ("Optiques de tir", "optique_puissance", "reglage", 1),
    "transmission": ("Protocoles radio", "traitement_signal", "logiciel", 1), "temoignage": ("Tenue des registres", "corroboration", "equipage", 1),
}
RANGS_VAISSEAU = (", première révision", ", deuxième révision", ", troisième révision")
# métier : (nom, technologie d'ouverture)
METIERS = {
    "mecanique": ("Mécanique", "usinage"), "reacteur": ("Conduite du réacteur", "plasmas_froids"), "pilotage": ("Pilotage", "mecanique_orbitale"),
    "radio": ("Écoute radio", "traitement_signal"), "medecine": ("Soins d'urgence", "chirurgie"), "hacker": ("Défense numérique", "intrusion"),
    "sortie": ("Travail dans le vide", "exercice_vide"), "abordage": ("Appontage", "appontage_manuel"),
    "culture": ("Culture à bord", "hydroponie"), "armes": ("Entretien des armes", "missiles_chimiques"), "commandement": ("Commandement", "institution_mandat"),
}
RANGS_METIER = (" : manuel de bord", " : exercices réguliers", " : école reconnue")
# lieu : (préposition, technologie d'ouverture) ; secteur : (nom, effet, signe, technologie d'ouverture)
LIEUX = {"terre": "sur Terre", "lune": "sur la Lune", "venus": "sur Vénus", "mars": "sur Mars", "ceinture": "dans la Ceinture"}
SECTEURS = {
    "vivres": ("Rendement agricole", "ressources", -1, "selection_assistee"), "logement": ("Construction de logements", "colonisation", 1, "domes_pressurises"),
    "hopitaux": ("Réseau de soins", "sante", 1, "microbiologie"), "industrie": ("Outillage industriel", "prosperite", 1, "automatismes"),
    "transport": ("Coût du fret", "couts", -1, "conteneurs"), "naissances": ("Soutien aux familles", "demographie", 1, "demographie_colonies"),
}
RANGS_LIEU = (", plan local", ", plan élargi", ", plan général")
PALIER_HORIZON = 5  # dernier palier de recherche, distinct du nombre de rangs d'une série
# caractéristique d'une propulsion ou d'un réservoir : (libellé, signe voulu)
CHAMPS_MOTEUR = {
    "poussee": ("de poussée", 1), "ejection": ("de vitesse d'éjection", 1), "duree": ("de durée de poussée", 1),
    "allumage": ("de temps d'allumage et de coupure", -1), "lateral": ("de poussée latérale", 1), "tonnes": ("de carburant contenu", 1),
    "angle": ("de débattement du jet", 1), "usure": ("d'usure en poussée", -1), "servants": ("de personnes nécessaires", -1), "rayonnement": ("de distance de sécurité", -1),
    "energie_moteurs": ("de courant pour les moteurs", 1),
    "procede": ("une autre version", 1),   # la même pièce, une autre façon de pousser : chantier/procedes.py
}
# ce qu'une technologie change à n'importe quelle tuile. « coque.masse-6 » : six pour cent de poids en moins, lus par Vaisseau.masse_tuile.
CHAMPS_PIECE = {**CHAMPS_MOTEUR, "masse": ("de masse", -1), "resistance": ("de résistance", 1), "energie": ("d'énergie", 1), "chaleur": ("de chaleur", -1), "evacue": ("de chaleur évacuée", 1)}
PIECES = {
    "coque": "de la coque", "pont": "des ponts", "cloison": "des cloisons", "porte": "des portes", "reacteur_fission": "du réacteur à fission", "radiateur": "des radiateurs",
    "couchette": "des couchettes", "dortoir": "des dortoirs", "alcove": "des alcôves", "cabine": "des cabines", "chambre_commandant": "de la chambre du commandant", "carre": "du carré", "salle_repos": "de la salle de repos",
    "capteur": "des capteurs", "transmissions": "des transmissions", "pilotage": "du poste de pilotage", "commandement": "du poste de commandement", "archive": "des archives", "atelier": "de l'atelier",
    "arme": "des canons", "lance_missiles": "des lance-missiles", "poste_tir": "des postes de tir", "poste_drones": "du poste des drones", "antimissile": "des antimissiles",
    "recycleur": "des recycleurs d'air", "recycleur_eau": "des recycleurs d'eau", "sanitaires": "des sanitaires", "vivres": "des vivres",
}
# ce qu'une avancée théorique autorise, lu par chantier/propulsions.py : « agencement.inversion » vaut 1 ou rien
AGENCEMENTS = {
    "relais_direct": "passer d'un moteur à l'autre sans délai", "inversion": "freiner sans se retourner", "orientable": "pousser de côté avec le moteur principal",
    "ensemble": "faire pousser ensemble deux propulsions différentes", "voile_vive": "déployer une voile magnétique à pleine vitesse", "appui": "freiner sur le milieu interstellaire, à très grande vitesse",
}
RANGS_MOTEUR = {"m": ("", " améliorés", " de troisième génération"), "f": ("", " améliorées", " de troisième génération")}


def _mecanismes():
    """{tuile: (complément, technologie d'ouverture, [(nom, genre, effets, technologies liées par rang)])}"""
    moteurs, lignes = {}, None
    for ligne in (Path(__file__).parent / "donnees" / "mecanismes.cfg").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("["):
            tuile, complement, ouverture = (x.strip() for x in ligne.strip("[]").split("|"))
            lignes = []
            moteurs[tuile] = complement, ouverture, lignes
        elif ligne and not ligne.startswith("#"):
            nom, genre, effets, *liees = (x.strip() for x in ligne.split("|"))
            effets = {champ: int(v) for champ, v in re.findall(r"([a-z_]+)([+-]\d+)", effets)}
            lignes.append((nom, genre, effets, [tuple(x.split("/")) for x in liees]))
    return moteurs


MOTEURS = _mecanismes()


def _champ(cle):
    """(libellé, signe voulu) de l'effet générique « objet.champ »."""
    objet, champ = cle.split(".")
    if objet == "agencement":
        return AGENCEMENTS[champ], 1
    if objet == "metier":
        return f"d'efficacité en « {METIERS[champ][0].lower()} »", 1
    if objet in MATERIAUX and champ in CHAMPS_MATERIAU:
        libelle, signe, _ = CHAMPS_MATERIAU[champ]
        return f"{libelle} {MATERIAUX[objet][0]}", signe
    if objet in TUILES and champ in TUILES[objet][3]:
        complement, champs = TUILES[objet][0], TUILES[objet][3]
    else:
        complement, champs = MOTEURS[objet][0] if objet in MOTEURS else PIECES[objet], CHAMPS_PIECE
    return f"{champs[champ][0]} {complement}", champs[champ][1]


def libelle_cible(cle):
    return _champ(cle)[0]


def signe_voulu(cle):
    return _champ(cle)[1]


def _series(specifiques):
    """[(clé, domaine, ouverture, installation, cible, noms des rangs, effets vaisseau, effets monde, phrases)]"""
    for m, (de, ouverture) in MATERIAUX.items():
        for champ, (libelle, signe, rangs) in CHAMPS_MATERIAU.items():
            if m == "aerogel" and champ != "resistance":
                continue
            yield f"{m}_{champ}", "materiaux", ouverture, "equipement", "coque", [f"{r} {de}" for r in rangs], {f"{m}.{champ}": 2 * signe}, {"prosperite": 1}, "Se pose avec les prochaines pièces.", "Une norme industrielle de plus."
    for t, (de, ouverture, installation, champs) in TUILES.items():
        for champ, (libelle, signe) in champs.items():
            precision = f" ({libelle.split(' ', 1)[-1] if ' ' in libelle else libelle[2:]})"
            noms = [f"{r} {de}{precision}" for r in RANGS_TUILE[signe]]
            yield f"{t}_{champ}", specifiques[ouverture].domaine, ouverture, installation, t, noms, {f"{t}.{champ}": 2 * signe}, {"couts": -1}, "Un réglage tuile par tuile.", "Les mêmes pièces, un peu moins chères partout."
    for g, (nom, ouverture, installation, signe) in VAISSEAU.items():
        yield g, specifiques[ouverture].domaine, ouverture, installation, None, [nom + r for r in RANGS_VAISSEAU], {g: 2 * signe}, {"prosperite": 1}, "Un petit progrès, qui demande quand même qu'on l'installe.", "Une pratique qui se répand."
    for m, (nom, ouverture) in METIERS.items():
        yield f"metier_{m}", "equipage", ouverture, "equipage", None, [nom + r for r in RANGS_METIER], {f"metier.{m}": 2}, {"prosperite": 1}, "On apprend mieux ce que l'on fait déjà.", "Un métier un peu mieux enseigné."
    for l, ou in LIEUX.items():
        for s, (nom, effet, signe, ouverture) in SECTEURS.items():
            yield f"{l}_{s}", "colonies", ouverture, "monde", None, [f"{nom} {ou}{r}" for r in RANGS_LIEU], {}, {effet: signe}, "Rien à bord ; les prix et l'accueil du port changent.", f"Un progrès discret {ou}."


def _ameliorations(specifiques, Techno):
    """Les mécanismes propres à chaque moteur. Un rang exige le précédent et une technologie liée, souvent d'une autre branche."""
    for tuile, (_, ouverture, lignes) in MOTEURS.items():
        for n, (nom, genre, effets, liees) in enumerate(lignes, 1):
            champ, precedent, palier = next(iter(effets)), ouverture, specifiques[ouverture].palier
            for rang, liee in enumerate(liees):
                id_ = f"gen_meca_{tuile}_{n}_{rang + 1}"
                palier = max(min(rang + 1, PALIER_HORIZON), palier, *(specifiques[x].palier for x in liee))
                suffixes = RANGS_MOTEUR[genre]
                suffixe = suffixes[rang] if rang < len(suffixes) else f" de rang {rang + 1}"
                yield Techno(id_, nom + suffixe, "propulsion", palier, ((precedent,), liee), (), False, True, {f"{tuile}.{k}": v for k, v in effets.items()},
                             {"couts": -1} if rang == len(liees) - 1 else {}, "Une pièce du moteur, changée au port." if champ != "allumage" else "Un réglage, que l'on peut faire en voyage.",
                             "Les autres vaisseaux finissent par l'avoir aussi.", "reglage" if champ == "allumage" else "equipement", "reservoir" if tuile.startswith("reservoir") else "moteur")
                precedent = id_


def generer(specifiques, Techno):
    """Les mécanismes de moteur et tous les rangs déclarés des autres séries."""
    series, technos = list(_series(specifiques)), {}

    def ajouter(t):
        if t.id in technos or t.id in specifiques:
            raise ValueError(f"identifiant en double : {t.id}")
        technos[t.id] = t

    for t in _ameliorations(specifiques, Techno):
        ajouter(t)
    for rang in range(max((len(serie[5]) for serie in series), default=0)):
        for cle, domaine, ouverture, installation, cible, noms, vaisseau, monde, tv, tm in series:
            if rang >= len(noms):
                continue
            requis = ((f"gen_{cle}_{rang}",),) if rang else ((ouverture,),)
            palier = max(min(rang + 1, PALIER_HORIZON), specifiques[ouverture].palier)
            id_ = f"gen_{cle}_{rang + 1}"
            ajouter(Techno(id_, noms[rang], domaine, palier, requis, (), False, True, vaisseau, monde, tv, tm, installation, cible))
    return technos
