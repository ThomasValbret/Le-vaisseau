"""De quoi un habitat est fait : ses pièces, et les équipements qu'elles contiennent.

Ce catalogue est propre aux habitats. Un vaisseau se quitte après quelques mois ; ici on travaille l'astre, on élève
des enfants, on vieillit et on meurt. Un équipement sert donc soit au travail du lieu, soit au long séjour.
Un habitat garde {pièce: nombre} et {équipement: état}, sans plan.
"""

from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class Piece:
    nom: str
    usage: str
    pour: int             # habitants servis par une pièce ; 0 : une seule par habitat
    risques: tuple = ()
    vitale: bool = False  # sans elle, on meurt
    acces: str = "libre"  # scaphandre ; trappe : une personne y rampe pour réparer ; machines : aucun humain n'y tient


PIECES = {
    # Tenir en vie
    "poumon": Piece("poumon de quartier", "fabriquer et filtrer l'air de tout un quartier", 5000, ("asphyxie",), True),
    "citerne": Piece("citerne et recyclerie d'eau", "fondre, boire, recycler", 6000, ("eau empoisonnée",), True),
    "ferme": Piece("ferme étagée", "nourrir sans attendre de cargo", 2000, ("maladie des plantes",), True),
    "ecluse_air": Piece("écluse de quartier", "isoler un quartier des autres et du dehors", 4000, ("dépressurisation",), True),
    "pile": Piece("pile atomique enterrée", "énergie, là où le soleil est trop faible", 40000, ("fuite radioactive",), True),
    "miroirs": Piece("champ de miroirs", "énergie du soleil", 10000, ("panne de courant",), True),
    # Tenir contre l'astre
    "manteau": Piece("manteau de régolithe", "arrêter les rayons sous des mètres de sol", 5000, ("fissure du manteau",), True),
    "chaufferie": Piece("chaufferie urbaine", "tenir contre le froid", 12000, ("gel d'un quartier",), True),
    "pilotis": Piece("pilotis réfrigérés", "empêcher la ville de faire fondre son propre sol", 8000, ("affaissement",), True),
    "verriere": Piece("verrière de dôme", "tenir la pression en laissant le jour", 5000, ("éclatement d'une verrière",), True),
    "voute": Piece("voûte étayée", "tenir la roche au-dessus des toits", 6000, ("effondrement",), True),
    "flotteur": Piece("flotteur", "porter la ville", 4000, ("perte d'un flotteur",), True),
    "peau": Piece("peau antiacide", "résister aux nuages d'acide sulfurique", 5000, ("corrosion",), True),
    "couronne": Piece("arc de couronne tournante", "rendre leur poids aux gens", 5000, ("arrêt de la rotation",), True),
    "lavoir": Piece("lavoir à poussière", "laisser dehors un sol qui coupe et empoisonne", 5000, ("maladie des poumons",)),
    # Vivre longtemps
    "ilot": Piece("îlot familial", "habiter des dizaines d'années, à plusieurs générations", 300, ("incendie",), True),
    "soins": Piece("maison de soins et maternité", "naître, guérir, être suivi toute une vie", 8000, ("épidémie",), True),
    "ecole": Piece("école", "élever des enfants qui n'ont jamais vu la Terre", 3000),
    "gymnase": Piece("gymnase lesté", "garder ses os et ses muscles", 2500, ("accident de centrifugeuse",)),
    "place": Piece("place sous lumière", "se voir, manger, avoir des saisons", 6000),
    "anciens": Piece("maison des anciens", "vieillir ici plutôt que repartir", 12000),
    "adieux": Piece("jardin des adieux", "rendre les morts au sol de la ville", 30000),
    # Travailler l'astre
    "vestiaire": Piece("vestiaire des équipes de sortie", "s'équiper, sortir, revenir", 8000, ("scaphandre percé",)),
    "gare": Piece("gare de fret", "recevoir et charger les cargaisons", 40000, ("collision au port",)),
    "fabrique": Piece("fabrique de quartier", "refaire sur place ce que la Terre n'enverra pas", 6000, ("incendie",)),
    "carreau": Piece("carreau de mine", "tirer le métal de la roche", 25000, ("éboulement",)),
    "glaciere": Piece("glacière", "tailler et fondre la glace", 25000, ("rupture de conduite",)),
    "distillerie": Piece("distillerie d'azote", "séparer l'azote des glaces ou de l'air", 25000, ("fuite d'ammoniac",)),
    "puits": Piece("puits à carburant", "pomper, liquéfier, stocker", 25000, ("explosion",)),
    "terrain": Piece("laboratoire de terrain", "étudier l'astre sans l'abîmer", 30000, ("contamination",)),
    "plongee": Piece("puits de plongée", "descendre dans l'océan sous la glace", 0, ("contamination de l'océan",)),
    # Selon ceux qui y vivent
    "assemblee": Piece("salle d'assemblée", "décider ensemble", 0), "poste": Piece("poste de contrôle", "surveiller et filtrer", 8000, ("émeute",)),
    "clinique": Piece("clinique des corps", "s'adapter à l'astre plutôt que l'inverse", 15000, ("rejet de greffes",)), "temoins": Piece("salle des témoins", "garder ce que des humains ont vu", 0),
    "sauvage": Piece("jardin sauvage", "laisser pousser sans rien récolter", 12000), "comptoir": Piece("comptoir", "acheter, vendre, parier", 15000), "cale": Piece("cale de départ", "préparer la prochaine colonie", 0),
    # Selon ce que l'on est venu y faire
    "arsenal": Piece("arsenal", "garder et entretenir les défenses", 0, ("explosion de l'arsenal",)), "caserne": Piece("caserne", "loger la garnison à part", 10000, ("mutinerie",)),
    "halle": Piece("halle franche", "vendre sans poser de questions", 20000, ("incendie",)), "quai_cache": Piece("quai dérobé", "accoster sans figurer sur aucun registre", 0, ("collision au port",)),
    "dortoirs": Piece("dortoirs d'accueil", "un lit le premier soir, avant tout papier", 1500, ("épidémie",)), "cloitre": Piece("cloître", "se taire ensemble", 5000), "atelier": Piece("grand atelier", "fabriquer pour vendre ailleurs", 15000, ("incendie",)),
}
DU_BUT = {"garder": ("arsenal", "caserne", "poste"), "commercer": ("halle", "comptoir"), "cacher": ("quai_cache", "arsenal"), "accueillir": ("dortoirs",), "prier": ("cloitre",), "produire": ("atelier",), "partir": ("cale",), "etudier": ("terrain",)}

# Là où les machines travaillent seules, il y a des pièces aussi, mais elles ne sont pas faites pour nous.
FERMEES = {"pile": "machines", "manteau": "trappe", "miroirs": "scaphandre", "pilotis": "trappe", "flotteur": "trappe", "peau": "scaphandre", "verriere": "scaphandre", "couronne": "trappe",
           "carreau": "scaphandre", "glaciere": "scaphandre", "distillerie": "scaphandre", "puits": "scaphandre"}
MACHINES = {
    "nid": Piece("nid de drones", "recharger et trier les machines", 0, ("essaim égaré",), False, "machines"),
    "gaines": Piece("gaines de service", "faire passer câbles, fluides et robots", 0, ("feu de gaine",), False, "trappe"),
    "cerveau": Piece("salle des calculateurs", "décider sans demander", 0, ("ordres absurdes",), False, "trappe"),
    "front": Piece("front de taille", "creuser jour et nuit, sans air ni lumière", 0, ("éboulement",), False, "machines"),
    "chaine": Piece("chaîne sans allée", "fabriquer, bras contre bras", 0, ("bourrage de la chaîne",), False, "machines"),
    "rayonnages": Piece("cultures en rayonnages", "faire pousser à l'étroit, sous gaz carbonique", 0, ("moisissure",), False, "machines"),
    "coeur": Piece("cœur de la centrale", "produire", 0, ("fuite radioactive",), False, "machines"),
    "trieur": Piece("trieur de fret", "ranger et charger les conteneurs", 0, ("collision",), False, "machines"),
    "banc": Piece("banc d'essai scellé", "expérimenter sans contaminer", 0, ("fuite",), False, "machines"),
    "refuge": Piece("refuge de passage", "deux couchettes et de l'air pour trois jours", 0, (), False, "scaphandre"),
    "releve": Piece("quartier de relève", "loger l'équipe qui surveille les machines", 0),
    "conduite": Piece("poste de conduite", "garder une main humaine sur l'arrêt", 0),
}
INSTALLATION = {"mine": "front", "usine": "chaine", "serre": "rayonnages", "centrale": "coeur", "laboratoire": "banc", "port": "trieur", "chantier_naval": "chaine"}

METIER_DU_LIEU = {"mine": "carreau", "usine": "fabrique", "serre": "ferme", "centrale": "pile", "laboratoire": "terrain", "port": "gare", "chantier_naval": "cale", "hopital": "soins"}  # la même chose, faite par des gens


def acces(piece):
    return FERMEES.get(piece) or (PIECES.get(piece) or MACHINES[piece]).acces


def pieces_d_installation(type_, auto):
    """Les pièces d'une installation, selon ce qu'elle confie aux machines, de 0 à 100."""
    liste = [INSTALLATION[type_]] if type_ in INSTALLATION and auto >= 30 else []
    liste += ["nid", "gaines", "cerveau"] if auto >= 60 else ["gaines"] if auto >= 30 else []
    if auto >= 95:
        return liste + ["refuge"]
    if auto < 60 or type_ not in INSTALLATION:  # au-delà, les machines ont pris le travail lui-même
        liste += [METIER_DU_LIEU[type_]] if type_ in METIER_DU_LIEU else []
    return liste + ["conduite", "releve"] + (["vestiaire"] if auto < 30 else [])


ACTIVITES = {"métaux": "la mine", "eau": "la glace", "azote": "l'azote", "carburant": "le carburant", "recherche": "la recherche", "sorties": "les sorties", "fabrication": "la fabrication"}
CARREAUX = {"métaux": "carreau", "eau": "glaciere", "azote": "distillerie", "carburant": "puits", "recherche": "terrain"}
# Ce qu'un long séjour use chez quelqu'un, et ce que l'on en dit quand rien ne le compense.
USURES = {
    "os": ("os et muscles", "les os s'amincissent"), "rayons": ("radiations", "les cancers se multiplient"), "lumiere": ("jour et sommeil", "plus personne ne dort"),
    "solitude": ("isolement", "les gens cessent de se parler"), "enfance": ("enfance", "les enfants grandissent mal"), "age": ("vieillesse", "les anciens demandent à rentrer mourir ailleurs"),
}


@dataclass(frozen=True)
class Equipement:
    nom: str
    piece: str
    sert: str        # une clé d'ACTIVITES (travail du lieu) ou d'USURES (long séjour)
    usage: str
    quand: str = ""  # condition de plus, voir _conditions


EQUIPEMENTS = {
    # Travail sur place
    "haveuse": Equipement("haveuse à faible pesanteur", "carreau", "métaux", "creuse ancrée, sans se repousser elle-même"),
    "four_solaire": Equipement("four à arc sous vide", "carreau", "métaux", "fond le minerai sans air"),
    "trieuse": Equipement("trieuse magnétique", "carreau", "métaux", "ne remonte que ce qui vaut la peine"),
    "fondeuse": Equipement("sonde de fonte", "glaciere", "eau", "descend dans la glace en la fondant"),
    "dessaleur": Equipement("dessaleur à perchlorates", "glaciere", "eau", "retire les sels qui empoisonnent"),
    "colonne": Equipement("colonne de distillation froide", "distillerie", "azote", "sépare l'azote à basse température"),
    "cuves": Equipement("cuves doubles", "distillerie", "azote", "gardent un gaz liquide des mois"),
    "pompe": Equipement("pompe à hydrocarbures froids", "puits", "carburant", "aspire un liquide à -180 degrés", "brume"),
    "electrolyseur": Equipement("grand électrolyseur", "puits", "carburant", "tire du carburant de la glace ou de la roche"),
    "torchere": Equipement("détecteurs de fuite", "puits", "carburant", "préviennent avant l'étincelle"),
    "carottier": Equipement("carottier stérile", "terrain", "recherche", "remonte le sol sans y laisser nos microbes"),
    "microscope": Equipement("banc d'analyse", "terrain", "recherche", "lit une roche en une heure"),
    "submersible": Equipement("submersible stérile", "plongee", "recherche", "explore l'océan sous la glace"),
    "scaphandres": Equipement("scaphandres de travail", "vestiaire", "sorties", "tiennent huit heures dehors", "dehors"),
    "rampants": Equipement("véhicules pressurisés", "vestiaire", "sorties", "emmènent une équipe pour deux semaines", "sol"),
    "filins": Equipement("filins et ancres", "vestiaire", "sorties", "retiennent ceux qu'un saut enverrait dans l'espace", "flotte"),
    "nacelles": Equipement("nacelles de carène", "vestiaire", "sorties", "permettent d'inspecter la ville par-dessous", "porte"),
    "imprimante": Equipement("imprimante à régolithe", "fabrique", "fabrication", "bâtit avec le sol du lieu", "sol"),
    "tour": Equipement("tour et presse", "fabrique", "fabrication", "refont les pièces usées"),
    "tissage": Equipement("métiers à tisser", "fabrique", "fabrication", "font des vêtements avec les fibres des fermes"),
    # Long séjour
    "bras": Equipement("grande centrifugeuse", "gymnase", "os", "deux heures par jour sous un vrai poids", "leger"),
    "lests": Equipement("vêtements lestés", "gymnase", "os", "font travailler le corps toute la journée"),
    "densite": Equipement("scanner des os", "soins", "os", "voit la fragilité avant la fracture"),
    "greffe_os": Equipement("cuve à greffes osseuses", "clinique", "os", "change l'os plutôt que l'astre", "corps"),
    "dosimetres": Equipement("registre des doses", "soins", "rayons", "suit la dose reçue par chacun toute sa vie"),
    "oncologie": Equipement("salle de thérapie des cancers", "soins", "rayons", "soigne ce que les rayons provoquent"),
    "refuge": Equipement("refuge à tempête solaire", "ilot", "rayons", "protège tout l'îlot pendant trois jours"),
    "ciel": Equipement("ciel lumineux", "place", "lumiere", "rejoue l'aube, le soir et les saisons"),
    "horloge": Equipement("éclairage réglé sur le sommeil", "ilot", "lumiere", "tient un jour de vingt-quatre heures"),
    "cloisons": Equipement("cloisons sourdes", "ilot", "solitude", "donnent à chacun une porte à fermer"),
    "correspondance": Equipement("cabine de correspondance", "place", "solitude", "échange des lettres filmées avec les autres mondes"),
    "cuisine": Equipement("cuisines partagées", "place", "solitude", "font manger ensemble au moins une fois par jour"),
    "ruches": Equipement("ruches et petits animaux", "sauvage", "solitude", "donnent autre chose que des humains à regarder"),
    "couveuses": Equipement("couveuses à pesanteur", "soins", "enfance", "mènent une grossesse à terme malgré l'astre", "leger"),
    "maternite": Equipement("salles de naissance", "soins", "enfance", "évitent de repartir pour accoucher"),
    "atelier_ecole": Equipement("serre d'école", "ecole", "enfance", "montre aux enfants d'où vient ce qu'ils respirent"),
    "metiers": Equipement("établis d'apprentissage", "ecole", "enfance", "transmettent les métiers du lieu"),
    "suivi": Equipement("lits de longue garde", "anciens", "age", "soignent les maladies lentes"),
    "recit": Equipement("cabine à récits", "anciens", "age", "enregistre la voix de ceux qui ont tout commencé"),
    "terreau": Equipement("terreau des morts", "adieux", "age", "rend un corps à la terre de la ville"),
}
TRAVAIL = {k for k, e in EQUIPEMENTS.items() if e.sert in ACTIVITES}
DEDANS = ("nuages", "orbitale", "marine", "arcologie")  # aucun sol à parcourir


def programme(corps, nature, valeurs, population, activites=(), auto=0, objectif=None):
    """{pièce: nombre} qu'il faudrait à cet endroit. population est en milliers d'habitants."""
    gens, ailleurs = max(50, population * 1000), corps.id != "terre"
    liste = ["ilot", "soins", "ecole", "place", "anciens", "adieux", "fabrique"]
    if ailleurs:
        liste += ["gare", "vestiaire", "poumon", "citerne", "ferme", "ecluse_air", "miroirs" if corps.ua < 3 and nature != "sous_glace" else "pile"]
        if corps.radiation > 10 and nature not in ("tunnel", "sous_glace", "roche_creuse", "nuages"):
            liste.append("manteau")
        if corps.t < -50 and nature not in ("orbitale", "anneau"):
            liste.append("chaufferie")
        if corps.g < 0.5 and nature not in ("anneau", "orbitale"):
            liste.append("gymnase")
        if corps.id in ("lune", "mars") and nature != "orbitale":
            liste.append("lavoir")
        if nature == "sous_glace" and "vivant" in corps.traits:
            liste.append("plongee")
        liste += [CARREAUX[a] for a in CARREAUX if a in activites]
    liste += {"domes": ["verriere"], "nuages": ["flotteur", "peau"], "marine": ["flotteur"], "anneau": ["couronne"], "orbitale": ["couronne"], "abri": ["poumon", "voute"], "sous_glace": ["pilotis"],
              "brume": ["pilotis"], "tunnel": ["voute"], "roche_creuse": ["voute"]}.get(nature, [])
    for piece, cle, sens in (("assemblee", "liberte", 1), ("poste", "liberte", -1), ("clinique", "corps", 1), ("temoins", "verite", 1), ("sauvage", "ecologie", 1), ("comptoir", "partage", -1), ("cale", "essor", 1)):
        if sens * valeurs[cle] > 25:
            liste.append(piece)
    liste += [p for p in DU_BUT.get(objectif, ()) if p not in liste]
    besoin = {p: ceil(gens / PIECES[p].pour) if PIECES[p].pour else 1 for p in liste}
    # Une ville qui confie son entretien aux machines leur laisse aussi de la place.
    return besoin | {p: ceil(gens / 20000) for p in (("gaines", "nid", "cerveau") if auto >= 60 else ("gaines",) if auto >= 30 else ())}


def couverture(pieces, besoin):
    """De 0 à 1 : la pièce vitale qui manque le plus décide, et son nom."""
    vitales = {p: min(1, pieces.get(p, 0) / n) for p, n in besoin.items() if p in PIECES and PIECES[p].vitale}
    pire = min(vitales, key=vitales.get)
    return vitales[pire], pire


def usures(corps, nature):
    """{usure: force de 0 à 1} : ce que ce lieu fait à qui y reste."""
    tourne = nature in ("anneau", "orbitale")
    leger = 0.1 if tourne else max(0, 1 - corps.g / 0.9)
    couvert = 0.4 if nature in ("tunnel", "sous_glace", "roche_creuse", "nuages") else 1
    nuit = {"domes": 0.2, "nuages": 0.2, "marine": 0, "arcologie": 0.1}.get(nature, 0.7) + 0.05 * min(6, corps.ua)
    return {u: round(min(1, x), 2) for u, x in {"os": leger, "rayons": couvert * corps.radiation / 40, "lumiere": nuit, "solitude": 0.05 + 0.13 * corps.ua ** 0.8, "enfance": 0.2 + 0.6 * leger, "age": 0.35}.items() if x >= 0.1}


def _conditions(corps, nature):
    """Les conditions du lieu dont dépendent certains équipements."""
    dehors, sol = corps.id != "terre", nature not in DEDANS and corps.g >= 0.01
    return {"": True, "dehors": dehors, "sol": sol, "flotte": corps.g < 0.01, "porte": nature in ("nuages", "marine"), "brume": corps.pression > 0.5 and corps.t < 0, "leger": corps.g < 0.5 and nature not in ("anneau", "orbitale"), "corps": True}


def equipements_voulus(corps, nature, pieces, activites):
    """Les équipements qui ont une pièce, une raison et les bonnes conditions."""
    vaut, ici = _conditions(corps, nature), {*usures(corps, nature), "sorties", "fabrication", *activites}
    return [k for k, e in EQUIPEMENTS.items() if e.piece in pieces and e.sert in ici and vaut[e.quand]]


def service(equipements, voulus, sert):
    """De 0 à 1 : l'état moyen de ce qui devrait servir à cela. 1 si rien n'est nécessaire."""
    siens = [k for k in voulus if EQUIPEMENTS[k].sert == sert]
    return sum(equipements.get(k, 0) for k in siens) / len(siens) / 100 if siens else 1


def sejour(equipements, voulus, corps, nature):
    """(santé vers laquelle vont ceux qui restent, de 0 à 100, et ce qui les use le plus)."""
    perdu = {u: force * (1 - service(equipements, voulus, u) * 0.85) for u, force in usures(corps, nature).items()}
    pire = max(perdu, key=perdu.get)
    return round(max(0, 100 - 45 * perdu[pire] - 55 * sum(perdu.values()) / len(perdu)), 1), pire


assert all(e.piece in PIECES and (e.sert in ACTIVITES or e.sert in USURES) for e in EQUIPEMENTS.values())
