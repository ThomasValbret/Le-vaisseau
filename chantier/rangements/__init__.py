"""Vérification d'un emplacement de stockage avant toute modification du stock."""

from dataclasses import dataclass
from math import isfinite

from chantier.vaisseau import SEUIL_MARCHE

CATEGORIES = {
    "vivres": "vivres", "eau": "eau", "medicament": "médicaments",
    "vetement": "vêtements", "outil": "outils", "arme": "armes", "explosif": "explosifs",
    "ergol": "ergols", "piece": "pièces détachées", "electronique": "électronique",
    "materiau": "matériaux", "vivant": "vivant", "document": "documents",
    "souvenir": "souvenirs", "machine": "machines", "dechet": "déchets",
}

SOUTE = "tuile:soute"
MEDICAL = frozenset({"medicament"})
MAINTENANCE = frozenset({"outil", "piece", "electronique", "materiau", "machine"})
NOURRITURE = frozenset({"vivres", "eau"})
PERSONNEL = frozenset({"vetement", "souvenir"})

# Identifiants du catalogue. Les préfixes « tuile: » désignent l'existant.
# Une catégorie peut être admise dans plusieurs locaux.
PIECES = {
    SOUTE: CATEGORIES.keys() - {"explosif"},
    "tuile:medical": MEDICAL,
    "bloc_operatoire": MEDICAL,
    "poste_triage": MEDICAL,
    "pharmacie_bord": MEDICAL,
    "tuile:atelier": MAINTENANCE,
    "magasin_maintenance": MAINTENANCE | {"ergol"},
    "atelier_drones": MAINTENANCE,
    "tuile:cuisine": NOURRITURE,
    "garde_manger": NOURRITURE,
    "tuile:serre": frozenset({"vivant", "eau"}),
    "grainetheque": frozenset({"vivant"}),
    "tuile:cabine": PERSONNEL,
    "tuile:couchette": PERSONNEL,
    "tuile:dortoir": PERSONNEL,
    "tuile:archive": frozenset({"document"}),
    "chambre_sceaux": frozenset({"document"}),
    "tuile:armurerie": frozenset({"arme"}),
    "local_volatils": frozenset({"materiau", "medicament", "piece", "machine"}),
    "magasin_explosifs": frozenset({"explosif"}),
}

CONSERVATION = {
    "ambiant": "température ambiante",
    "sec": "stockage sec",
    "froid": "réfrigération",
    "congele": "congélation",
    "cryogenique": "cryogénie",
    "vivant": "air, lumière et température contrôlés",
    "blinde": "protection radiologique",
}
DANGERS = {
    "toxique": ("local_volatils", "un local de confinement"),
    "explosif": ("magasin_explosifs", "un magasin dédié aux explosifs"),
    "radioactif": ("local_volatils", "un local équipé d’un coffre blindé"),
}
FIXATIONS = {
    "casier": "casier verrouillé avec calage",
    "sangle": "sangle sur rails",
    "berceau": "berceau verrouillé",
}


@dataclass(frozen=True)
class Support:
    """Capacité totale et mode de retenue d'une tuile de rangement."""

    fixation: str
    charge_kg: float
    volume_l: float
    conservation: frozenset[str] = frozenset({"ambiant"})
    dangers: frozenset[str] = frozenset()


SUPPORTS = {
    "casier_arrime": Support("casier", 50, 80),
    "casier_sec": Support("casier", 40, 60, frozenset({"ambiant", "sec"})),
    "rack_arrimage": Support("sangle", 500, 600, frozenset({"ambiant", "sec"})),
    "plateau_ebauches": Support("sangle", 160, 150),
    "tiroir_rechange": Support("casier", 150, 210, frozenset({"sec"})),
    "bac_chutes": Support("casier", 32, 32),
    "benne_chutes": Support("casier", 400, 450),
    "armoire_froide_medicale": Support("casier", 30, 50, frozenset({"froid"})),
    "armoire_froide_alimentaire": Support("casier", 60, 110, frozenset({"froid"})),
    "congelateur": Support("casier", 60, 110, frozenset({"congele"})),
    "vivarium": Support("casier", 40, 200, frozenset({"vivant"})),
    "cuve_cryogenique": Support("berceau", 120, 100, frozenset({"cryogenique"}), frozenset({"explosif"})),
    "coffre_blinde": Support("berceau", 500, 300, frozenset({"blinde"}), frozenset({"radioactif"})),
    "armoire_confinee": Support("berceau", 25, 30, dangers=frozenset({"toxique"})),
    "armoire_froide_confinee": Support("berceau", 20, 20, frozenset({"froid"}), frozenset({"toxique"})),
    "coffre_explosifs": Support("berceau", 40, 40, dangers=frozenset({"explosif"})),
}

# Un seul type de bien par compartiment. La catégorie « déchet » seule
# n'autorise ni les ordures de bord ni les déchets de soins dans ces bacs.
COMPARTIMENTS = {
    "ratelier_reprise": {"ferraille": "plateau_ebauches", "composants": "tiroir_rechange",
                         "chutes_triees": "bac_chutes"},
    "benne_chutes": {"chutes_triees": "benne_chutes"},
}
_BIEN_DU_SUPPORT = {support: bien for cases in COMPARTIMENTS.values() for bien, support in cases.items()}
_SUPPORTS_PAR_PIECE = {
    **{support: frozenset({"magasin_maintenance"}) for support in _BIEN_DU_SUPPORT},
    "armoire_froide_medicale": frozenset({"tuile:medical", "pharmacie_bord", "bloc_operatoire"}),
    "armoire_froide_alimentaire": frozenset({"tuile:cuisine", "garde_manger"}),
    "congelateur": frozenset({"garde_manger"}),
    "vivarium": frozenset({"tuile:serre"}),
    "cuve_cryogenique": frozenset({"magasin_maintenance"}),
    "coffre_blinde": frozenset({"local_volatils"}),
    "armoire_confinee": frozenset({"local_volatils"}),
    "armoire_froide_confinee": frozenset({"local_volatils"}),
    "coffre_explosifs": frozenset({"magasin_explosifs"}),
}
_CATEGORIES_SPECIFIQUES = {
    "vivarium": frozenset({"vivant"}),
    "cuve_cryogenique": frozenset({"ergol"}),
    "armoire_confinee": frozenset({"materiau", "medicament"}),
    "armoire_froide_confinee": frozenset({"materiau", "medicament"}),
}

# Rangement d'essai sur une tuile existante, tant que les nouveaux supports ne
# sont pas posables. Les capacités ici ne sont pas celles du chantier à vivres.
_SUPPORTS_EXISTANTS = {
    "soute": "rack_arrimage", "medical": "casier_arrime", "atelier": "casier_arrime",
    "cuisine": "casier_arrime", "cabine": "casier_arrime", "couchette": "casier_arrime",
    "dortoir": "casier_arrime", "archive": "casier_arrime", "serre": "casier_arrime",
}


@dataclass(frozen=True)
class Emplacement:
    """État connu du rangement sur une case, fourni par l'inventaire à bord."""

    piece: str
    support: str
    masse_occupee_kg: float = 0
    volume_occupe_l: float = 0
    fixe: bool = True
    disponible: bool = True
    conditions_perdues: frozenset[str] = frozenset()


def _sur_tuile(donnees, objet):
    tuile = donnees.get("equipement")
    if tuile and tuile["type"] in COMPARTIMENTS:
        support = COMPARTIMENTS[tuile["type"]].get((objet or {}).get("id"))
        return Emplacement("magasin_maintenance", support) if support else None
    if tuile and tuile["type"] in _SUPPORTS_EXISTANTS:
        return Emplacement(
            "tuile:" + tuile["type"], _SUPPORTS_EXISTANTS[tuile["type"]],
            disponible=tuile["etat"] >= SEUIL_MARCHE,
        )
    return None


def peut_ranger(vaisseau, objet, case, *, emplacement=None):
    """None si le rangement est possible, sinon la cause du refus en français.

    `objet` est le dictionnaire de physique(id), pour une unité ou avec la masse
    et les litres du lot. L'emplacement explicite
    permet d'utiliser la fonction avant que ces tuiles existent dans le chantier.
    Sans lui, seuls les points de rangement des équipements existants sont lus.
    """
    donnees = vaisseau.cases.get(case, {})
    sol = donnees.get("structure")
    if not sol or sol["type"] != "pont" or sol["etat"] < SEUIL_MARCHE:
        return "Il faut un pont utilisable pour fixer le rangement."
    if emplacement is None:
        emplacement = _sur_tuile(donnees, objet)
    if emplacement is None or emplacement.support not in SUPPORTS:
        return "Aucun support de rangement sur cette case."
    equipement = donnees.get("equipement")
    if not emplacement.disponible or equipement and equipement["etat"] < SEUIL_MARCHE:
        return "Le rangement est hors service."
    if not any(case in zone and etanche for zone, etanche in vaisseau.compartiments()):
        return "Le rangement doit se trouver dans un compartiment pressurisé."

    if not objet:
        return "Aucune propriété de stockage déclarée pour cet objet."
    categorie = objet.get("categorie")
    conservation = objet.get("conservation")
    danger = "explosif" if categorie == "explosif" else objet.get("danger")
    if categorie not in CATEGORIES:
        return "Catégorie de l’objet inconnue."
    if conservation not in CONSERVATION:
        return "Condition de conservation inconnue."
    # Une bouteille d'ergol cryogénique peut aller dans une cuve dédiée.
    # Les autres objets classés explosifs gardent leur magasin.
    ergol_en_cuve = (
        danger == "explosif" and categorie == "ergol" and conservation == "cryogenique"
        and emplacement.support == "cuve_cryogenique" and emplacement.piece == "magasin_maintenance"
    )
    if danger in DANGERS and emplacement.piece != DANGERS[danger][0] and not ergol_en_cuve:
        if danger == "explosif" and categorie == "ergol" and conservation == "cryogenique":
            return "Cet ergol exige une cuve cryogénique dédiée en local technique."
        return f"Cet objet exige {DANGERS[danger][1]}."
    if emplacement.piece == SOUTE and (conservation not in ("ambiant", "sec") or danger):
        return "Cet objet exige un local de conservation. La soute ordinaire est exclue."
    bien = _BIEN_DU_SUPPORT.get(emplacement.support)
    if bien and objet.get("id") != bien:
        return "Ce compartiment est réservé à un autre produit."
    # Seuls les deux flux métalliques explicitement identifiés dérogent
    # aux catégories habituelles du magasin de maintenance.
    metal = categorie == "dechet" and bien in ("ferraille", "chutes_triees")
    if not metal and categorie not in PIECES.get(emplacement.piece, ()):
        return f"Ce local n’accepte pas les objets de la catégorie « {CATEGORIES[categorie]} »."
    if emplacement.support in _SUPPORTS_PAR_PIECE and emplacement.piece not in _SUPPORTS_PAR_PIECE[emplacement.support]:
        return "Ce support exige un autre type de local."
    if emplacement.support in _CATEGORIES_SPECIFIQUES and categorie not in _CATEGORIES_SPECIFIQUES[emplacement.support]:
        return f"Ce support n’accepte pas les objets de la catégorie « {CATEGORIES[categorie]} »."

    support = SUPPORTS[emplacement.support]
    if danger and (danger not in support.dangers or danger in emplacement.conditions_perdues):
        return f"Ce support ne protège pas contre le danger « {danger} »."
    if conservation not in support.conservation - emplacement.conditions_perdues:
        return f"Conservation insuffisante. Condition requise ici — {CONSERVATION[conservation]}."
    if not emplacement.fixe:
        return "Le support doit être fixé à la structure."
    fixations = objet.get("fixations", FIXATIONS)
    if support.fixation not in fixations:
        return f"L’objet ne peut pas être retenu avec ce support ({FIXATIONS[support.fixation]})."

    masse, litres = objet.get("masse"), objet.get("litres")
    mesures = (masse, litres, emplacement.masse_occupee_kg, emplacement.volume_occupe_l)
    if any(not isinstance(n, (int, float)) or not isfinite(n) or n < 0 for n in mesures):
        return "Les masses et volumes doivent être finis et positifs ou nuls."
    if masse + emplacement.masse_occupee_kg > support.charge_kg:
        return "La charge admissible du support serait dépassée."
    if litres + emplacement.volume_occupe_l > support.volume_l:
        return "Le volume libre du support est insuffisant."
    return None


def rangements_possibles(vaisseau, objet, emplacements):
    """Cases admissibles, du local adapté vers la soute.

    À priorité égale, un rangement ordinaire passe avant un support spécialisé.
    L'ordre fourni départage les autres cas et peut refléter la distance de marche.
    """
    valides = [(case, e) for case, e in emplacements.items()
               if peut_ranger(vaisseau, objet, case, emplacement=e) is None]
    valides.sort(key=lambda choix: (
        choix[1].piece == SOUTE,
        bool(SUPPORTS[choix[1].support].dangers)
        or bool(SUPPORTS[choix[1].support].conservation - {"ambiant", objet["conservation"]}),
    ))
    return [case for case, _ in valides]
