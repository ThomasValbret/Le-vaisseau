"""Contenu du jeu : c'est ici qu'on ajoute matériaux, tuiles, technologies et lieux.

Une tuile couvre 2 m sur 2 m. Masses en tonnes, énergie et chaleur en unités de
jeu, états et compétences de 0 à 1000. Les valeurs sont des conventions de jeu ;
seules les densités des métaux sont réelles.
"""

# densite : t/m3 ; resistance : part d'un choc absorbée ; conduction : rendement
# d'un radiateur ; prix : crédits par tonne ; niveau : chantier minimal.
MATERIAUX = {
    "acier": {"nom": "Acier", "densite": 7.85, "resistance": 500, "conduction": 0.6, "prix": 1, "niveau": 1, "techno": None},
    "aluminium": {"nom": "Aluminium", "densite": 2.7, "resistance": 250, "conduction": 1.0, "prix": 3, "niveau": 1, "techno": None},
    "regolithe": {"nom": "Régolithe fritté", "densite": 2.4, "resistance": 300, "conduction": 0.2, "prix": 1, "niveau": 2, "techno": None},
    "titane": {"nom": "Titane", "densite": 4.5, "resistance": 700, "conduction": 0.5, "prix": 8, "niveau": 2, "techno": "titane"},
    "composite": {"nom": "Composite carbone", "densite": 1.6, "resistance": 600, "conduction": 1.3, "prix": 14, "niveau": 3, "techno": "composite"},
}
PRIX_COMPOSANT = 10

METAUX = ("acier", "aluminium", "titane")
PAROIS = ("acier", "aluminium", "regolithe", "titane", "composite")

# couche : « structure » (le sol et les parois) ou « equipement » (posé dessus).
# lieu : « interieur » (sur un pont) ou « exterieur » (contre la coque).
# vide : l'équipement marche aussi sans air, sur un châssis automatisé.
# volume : matériau nécessaire en m3 ; heures : travail d'une personne parfaite.
TUILES = {
    "coque": {"symbole": "#", "nom": "Coque", "couche": "structure", "volume": 1.0, "heures": 10, "niveau": 1, "materiaux": PAROIS, "etanche": True},
    "cloison": {"symbole": "%", "nom": "Cloison", "couche": "structure", "volume": 0.4, "heures": 5, "niveau": 1, "materiaux": PAROIS, "etanche": True},
    "porte": {"symbole": "+", "nom": "Porte étanche", "couche": "structure", "volume": 0.4, "composants": 1, "heures": 8, "niveau": 1, "materiaux": METAUX, "etanche": True, "passage": True},
    "sas": {"symbole": "S", "nom": "Sas", "couche": "structure", "volume": 1.0, "composants": 3, "heures": 20, "niveau": 2, "materiaux": METAUX, "etanche": True, "passage": True},
    "pont": {"symbole": ".", "nom": "Pont", "couche": "structure", "volume": 0.3, "heures": 3, "niveau": 1, "materiaux": PAROIS, "passage": True},

    "chassis": {"symbole": ",", "nom": "Châssis sans air", "couche": "structure", "volume": 0.15, "heures": 2, "niveau": 1, "materiaux": PAROIS},

    "pilotage": {"symbole": "P", "nom": "Poste de pilotage", "volume": 0.2, "composants": 4, "heures": 20, "niveau": 2, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "transmissions": {"symbole": "T", "nom": "Transmissions", "volume": 0.2, "composants": 4, "heures": 16, "niveau": 2, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "archive": {"symbole": "G", "nom": "Archive scellée", "volume": 0.4, "composants": 5, "heures": 30, "niveau": 3, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "couchette": {"symbole": "C", "nom": "Couchettes (2)", "volume": 0.1, "composants": 0, "heures": 6, "niveau": 1, "couchages": 2, "materiaux": PAROIS},
    "dortoir": {"symbole": "D", "nom": "Dortoir (6)", "volume": 0.2, "heures": 10, "niveau": 1, "couchages": 6, "energie": -1, "chaleur": 1, "materiaux": PAROIS},
    "cabine": {"symbole": "X", "nom": "Cabine de passager", "volume": 0.2, "composants": 1, "heures": 12, "niveau": 1, "passagers": 1, "energie": -2, "chaleur": 1, "materiaux": PAROIS},
    "cuisine": {"symbole": "Z", "nom": "Cuisine", "volume": 0.2, "composants": 1, "heures": 10, "niveau": 1, "energie": -5, "chaleur": 3, "materiaux": METAUX},
    "medical": {"symbole": "L", "nom": "Lit médical", "volume": 0.1, "composants": 3, "heures": 12, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "recycleur": {"symbole": "V", "nom": "Recycleur d'air", "volume": 0.4, "composants": 4, "heures": 24, "niveau": 2, "energie": -10, "chaleur": 5, "air": 12, "materiaux": METAUX},
    "soute": {"vide": True, "symbole": "K", "nom": "Soute à vivres", "volume": 0.1, "heures": 4, "niveau": 1, "rations": 160, "materiaux": PAROIS},
    "atelier": {"symbole": "A", "nom": "Atelier", "volume": 0.5, "composants": 3, "heures": 20, "niveau": 2, "energie": -8, "chaleur": 4, "materiaux": METAUX},
    "reservoir": {"vide": True, "symbole": "E", "nom": "Réservoir d'ergols", "volume": 0.5, "composants": 1, "heures": 14, "niveau": 2, "poussee_jours": 40, "materiaux": METAUX},
    "reacteur": {"vide": True, "symbole": "R", "nom": "Réacteur à fusion", "volume": 2.0, "composants": 12, "heures": 80, "niveau": 3, "energie": 100, "chaleur": 60, "materiaux": ("acier", "titane")},
    "automate": {"vide": True, "symbole": "I", "nom": "Automate de zone", "volume": 0.1, "composants": 6, "heures": 16, "niveau": 2, "energie": -4, "chaleur": 1, "pilote": 8, "materiaux": METAUX},
    "hangar": {"rang": 1, "vide": True, "symbole": "Y", "nom": "Hangar à drones (2)", "volume": 0.6, "composants": 10, "heures": 40, "niveau": 3, "energie": -8, "chaleur": 4, "drones": 2, "materiaux": METAUX},
    "navette": {"rang": 1, "vide": True, "symbole": "N", "nom": "Baie de navette", "volume": 0.8, "composants": 12, "heures": 50, "niveau": 3, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "baie_intrusion": {"rang": 2, "symbole": "Q", "nom": "Baie d'intrusion", "volume": 0.3, "composants": 14, "heures": 40, "niveau": 3, "energie": -12, "chaleur": 8, "materiaux": METAUX},
    "serre": {"symbole": "H", "nom": "Serre", "volume": 0.3, "composants": 3, "heures": 24, "niveau": 2, "energie": -12, "chaleur": 4, "nourrit": 1, "techno": "serre", "materiaux": PAROIS},
    "bouclier": {"vide": True, "symbole": "B", "nom": "Bouclier magnétique", "volume": 0.8, "composants": 10, "heures": 60, "niveau": 3, "energie": -40, "chaleur": 20, "techno": "bouclier", "materiaux": ("aluminium", "titane")},

    "capteur": {"symbole": "o", "nom": "Capteurs", "lieu": "exterieur", "volume": 0.2, "composants": 4, "heures": 16, "niveau": 2, "energie": -5, "chaleur": 0, "materiaux": METAUX},
    "radiateur": {"symbole": "r", "nom": "Radiateur", "lieu": "exterieur", "volume": 0.4, "heures": 10, "niveau": 1, "evacue": 50, "materiaux": ("acier", "aluminium", "composite")},
    "moteur": {"symbole": "M", "nom": "Moteur à fusion", "lieu": "exterieur", "volume": 1.2, "composants": 8, "heures": 60, "niveau": 3, "energie": -15, "chaleur": 10, "poussee": 20, "materiaux": ("acier", "titane")},
    "moteur_plasma": {"symbole": "W", "nom": "Moteur à plasma dense", "lieu": "exterieur", "volume": 1.2, "composants": 14, "heures": 90, "niveau": 3, "energie": -25, "chaleur": 25, "poussee": 34, "techno": "plasma", "materiaux": ("titane",)},
    "antimissile": {"symbole": "a", "nom": "Antimissiles", "lieu": "exterieur", "volume": 0.5, "composants": 6, "heures": 30, "niveau": 3, "energie": -6, "chaleur": 3, "techno": "antimissile", "materiaux": METAUX},
}
for _t in TUILES.values():
    _t.setdefault("couche", "equipement")
    _t.setdefault("lieu", "interieur")
    _t.setdefault("composants", 0)

# États d'une technologie, comme dans docs/evolution.md.
INCONNU, UTILISE, COMPRIS, MAITRISE = range(4)
ETATS_TECHNO = ("inconnue", "utilisée", "comprise", "maîtrisée")
POSES_POUR_MAITRISER = 4

# cout : crédits relationnels ; rang : grade minimal ; etude : heures d'équipage.
TECHNOLOGIES = {
    "titane": {"nom": "Soudure du titane", "cout": {"ONU": 8}, "rang": 0, "etude": 60},
    "serre": {"nom": "Serre embarquée", "cout": {"Mars": 8}, "rang": 0, "etude": 80},
    "antimissile": {"nom": "Antimissiles", "cout": {"ONU": 14}, "rang": 1, "etude": 100},
    "composite": {"nom": "Composites carbone", "cout": {"Lune": 10}, "rang": 1, "etude": 120},
    "bouclier": {"nom": "Bouclier magnétique", "cout": {"ONU": 20}, "rang": 2, "etude": 160},
    "plasma": {"nom": "Plasma dense", "cout": {"Ceinture": 12, "ONU": 10}, "rang": 2, "etude": 200},
    # Celles-ci améliorent ce qui existe, mais seulement une fois installées à bord.
    "ergols_optimises": {"nom": "Poussée optimisée", "cout": {"ONU": 5}, "rang": 0, "etude": 40,
                         "installation": {"type": "logiciel", "heures": 30, "cible": "reservoir", "champ": "poussee_jours", "facteur": 1.15}},
    "membranes_air": {"nom": "Membranes à air", "cout": {"Vénus": 5}, "rang": 0, "etude": 50,
                      "installation": {"type": "reglage", "heures": 10, "composants": 1, "cible": "recycleur", "champ": "air", "facteur": 1.25}},
    "sorties_entrainees": {"nom": "Entraînement aux sorties", "cout": {"Ceinture": 5}, "rang": 0, "etude": 40,
                           "installation": {"type": "equipage", "heures": 60, "cible": None, "champ": "sortie", "facteur": 1.5}},
    "fluide_caloporteur": {"nom": "Fluide caloporteur", "cout": {"Vénus": 8}, "rang": 1, "etude": 80,
                           "installation": {"type": "reseau", "heures": 8, "composants": 1, "cible": "radiateur", "champ": "evacue", "facteur": 1.3}},
    "coque_alveolee": {"nom": "Coque alvéolée", "cout": {"Lune": 10, "ONU": 6}, "rang": 1, "etude": 120,
                       "installation": {"type": "carlingue", "heures": 6, "composants": 0, "cible": "coque", "champ": "resistance", "facteur": 1.3}},
}

# type d'installation : (nom, faisable en voyage, niveau de chantier). Vocabulaire commun avec l'arbre des technologies.
# heures et composants se comptent par tuile visée.
INSTALLATIONS = {
    "logiciel": ("mise à jour informatique", True, 0), "reglage": ("réglage physique", True, 0), "equipage": ("formation de l'équipage", True, 0),
    "reseau": ("réseau du vaisseau", False, 2), "carlingue": ("refonte de la coque", False, 3),
}
HEURES_SORTIE = 6      # par personne et par sortie dans l'espace, à deux
REPOS_BLESSURE = 10    # jours ; moitié moins avec un médecin en poste

# niveau : ce que le chantier local sait construire ; prix : multiplicateur.
LIEUX = {
    "Terre": {"niveau": 4, "faction": "ONU", "prix": {"regolithe": 4}},
    "Lune": {"niveau": 3, "faction": "Lune", "prix": {"regolithe": 1, "aluminium": 0.7, "acier": 1.5}},
    "Vénus": {"niveau": 2, "faction": "Vénus", "prix": {"composite": 0.8, "acier": 3, "titane": 2}},
    "Mars": {"niveau": 3, "faction": "Mars", "prix": {"acier": 0.8, "composite": 1.5}},
    "Ceinture": {"niveau": 2, "faction": "Ceinture", "prix": {"acier": 0.5, "titane": 0.6, "composite": 2}},
}
FACTIONS = ("ONU", "Lune", "Vénus", "Mars", "Ceinture")

# Distances moyennes de jeu, en unités astronomiques.
DISTANCES = {
    ("Terre", "Lune"): 0.00257, ("Terre", "Vénus"): 1.1, ("Terre", "Mars"): 1.5, ("Terre", "Ceinture"): 2.7,
    ("Lune", "Vénus"): 1.1, ("Lune", "Mars"): 1.5, ("Lune", "Ceinture"): 2.7,
    ("Vénus", "Mars"): 1.6, ("Vénus", "Ceinture"): 2.8, ("Mars", "Ceinture"): 1.9,
}

# service : points de service nécessaires ; solde : crédits par jour ;
# dotation : tonnes d'acier qu'un crédit relationnel obtient de l'ONU ;
# effectif : personnes payées par l'ONU, sans être une limite ; cale : place pour bâtir.
GRADES = (
    {"nom": "Capitaine de liaison", "service": 0, "solde": 8, "dotation": 20, "effectif": 10, "cale": (34, 18)},
    {"nom": "Capitaine garant", "service": 20, "solde": 12, "dotation": 25, "effectif": 30, "cale": (48, 24)},
    {"nom": "Capitaine d'escorte", "service": 50, "solde": 18, "dotation": 30, "effectif": 80, "cale": (72, 34)},
    {"nom": "Commodore de la Parole", "service": 100, "solde": 28, "dotation": 40, "effectif": 200, "cale": (110, 50)},
)

# --- Équipage ---------------------------------------------------------------------
SPECIALITES = ("machines", "navigation", "transmissions", "medecine", "securite", "intendance", "armement", "science", "piratage")
MATELOT, SOUS_OFFICIER, OFFICIER = "matelot", "sous-officier", "officier"

# Équipage de départ : neuf personnes et le capitaine. competence : dans sa
# spécialité ; technique : sur un chantier. Les missions citent certains noms.
EQUIPAGE = {
    "Maud": {"specialite": "machines", "competence": 850, "technique": 850, "grade": OFFICIER},
    "Idriss": {"specialite": "machines", "competence": 750, "technique": 700, "grade": SOUS_OFFICIER},
    "Solène": {"specialite": "navigation", "competence": 850, "technique": 250, "grade": OFFICIER},
    "Tomas": {"specialite": "transmissions", "competence": 850, "technique": 350, "grade": MATELOT},
    "Awa": {"specialite": "medecine", "competence": 850, "technique": 150, "grade": OFFICIER},
    "Jun": {"specialite": "machines", "competence": 400, "technique": 400, "grade": MATELOT},
    "Pavel": {"specialite": "intendance", "competence": 600, "technique": 200, "grade": MATELOT},
    "Nour": {"specialite": "securite", "competence": 650, "technique": 200, "grade": MATELOT},
    "Lin": {"specialite": "machines", "competence": 500, "technique": 500, "grade": MATELOT},
}
POSTES_DEPART = {"machines": "Maud", "navigation": "Solène", "medecin": "Awa"}

# Postes d'officier. effectif : taille du bord, capitaine compris, qui ouvre le poste.
POSTES = {
    "second": {"nom": "Second", "specialite": None, "effectif": 10, "effet": "encadre 10 personnes de plus"},
    "machines": {"nom": "Chef mécanicien", "specialite": "machines", "effectif": 1, "effet": "chantier jusqu'à 20 % plus rapide"},
    "navigation": {"nom": "Chef navigateur", "specialite": "navigation", "effectif": 1, "effet": "trajets jusqu'à 10 % plus courts"},
    "medecin": {"nom": "Médecin de bord", "specialite": "medecine", "effectif": 1, "effet": "rend possibles certains soins"},
    "transmissions": {"nom": "Officier des transmissions", "specialite": "transmissions", "effectif": 10, "effet": "l'ONU patiente 10 jours de plus"},
    "intendance": {"nom": "Intendant", "specialite": "intendance", "effectif": 20, "effet": "vivres : 15 % d'autonomie en plus"},
    "securite": {"nom": "Chef de la sécurité", "specialite": "securite", "effectif": 30, "effet": "une brèche coûte un jour de moins"},
    "hacker": {"nom": "Hacker de bord", "specialite": "piratage", "effectif": 12, "effet": "repousse les intrusions sans perdre de temps"},
    "equipe_rouge": {"nom": "Chef de l'équipe rouge", "specialite": "piratage", "effectif": 40, "effet": "remonte à l'auteur d'une intrusion, avec une baie d'intrusion"},
    "science": {"nom": "Officier scientifique", "specialite": "science", "effectif": 40, "effet": "études jusqu'à 50 % plus rapides"},
    "armement": {"nom": "Officier d'armement", "specialite": "armement", "effectif": 50, "effet": "impacts réduits de 15 %"},
    "renseignement": {"nom": "Officier de renseignement", "specialite": None, "effectif": 60, "effet": "annonce l'effet probable des choix sur les factions"},
}
COMPETENCE_OFFICIER, COMPETENCE_SOUS_OFFICIER = 600, 450
# Personnes que chacun peut encadrer. Au-delà, le bord travaille moins bien.
ENCADREMENT = {OFFICIER: 5, SOUS_OFFICIER: 10}
PRIX_RECRUE = 5
SOLDE_RECRUE = 1       # par jour de mission, pour chaque personne au-delà de l'effectif payé par l'ONU
RECRUES_PAR_NIVEAU = 10

PRENOMS = ("Aïssa", "Bruno", "Chen", "Dalia", "Emeka", "Farah", "Goran", "Hana", "Ilse", "Joao", "Kenji", "Leïla", "Mateo", "Nils", "Oumar",
           "Priya", "Quang", "Rosa", "Samir", "Tala", "Ugo", "Vera", "Wanda", "Yann", "Zoé")
NOMS = ("Abadi", "Berg", "Costa", "Diallo", "Eriksen", "Ferri", "Gupta", "Haddad", "Ito", "Jansen", "Keita", "Lopez", "Moreau", "Novak", "Okafor",
        "Petit", "Rahimi", "Silva", "Tanaka", "Weber")

NOM_VAISSEAU = "La Parole"
PROLOGUE = """\
2151. Un ordre d'évacuation parvient à la station Pallas. La voix, l'image et la
signature sont celles du commandant. Tout est faux. 1 312 personnes ouvrent les
sas sur le vide. C'est l'Incident.

Depuis, l'ONU ne confie plus certaines nouvelles à un signal. Elle les scelle, les
charge à bord d'un vaisseau, et un équipage humain vient les dire en personne.
2155. Vous prenez le commandement de l'un de ces vaisseaux garants : La Parole.
Il porte des nouvelles, et ceux dont la vie en dépend."""

# Plan imposé du premier vaisseau. Proue à gauche, moteurs à droite.
PLAN_DEPART = """\
..........................
......o....rrrr...........
...####################...
...#P.T%C.CCC%V.K.%R.E#M..
...#P..+C....%..K.%R.E#M..
...#...%+%%%+%....+...#...
...#G..%.....+..K.%.A.#M..
...#...%L.X.Z%..K.%...#M..
...############S#######...
..........................
""".splitlines()
