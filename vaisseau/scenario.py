"""Données du prototype : équipage, modules, messages et réglages.

Toutes les jauges internes vont de 0 à 1000 (affichées en pourcentage).
Les valeurs sont des conventions de jeu, pas des mesures réelles.
"""

QUARTS_MAX = 10          # la fenêtre de freinage se ferme à la fin de ce quart
FREINAGE_REQUIS = 1000   # freinage à accomplir pour se mettre en orbite de Cérès
QUART_MESSAGE = 2        # le message arrive au début de ce quart
QUART_LIMITE = 4         # sans décision à la fin de ce quart, il est ignoré
DELAI_REPONSE = 2        # aller-retour lumière et traitement, en quarts
PIECES = 3

MODULES = {
    "reacteur": "Réacteur",
    "vie": "Survie",
    "passerelle": "Passerelle",
    "com": "Transmissions",
    "infirmerie": "Infirmerie",
}

# L'attente d'un équipier est un engagement daté : (clé, quart limite, texte).
EQUIPAGE = {
    1: {"nom": "Maud", "role": "mécanicienne",
        "competences": {"technique": 850, "pilotage": 200, "signal": 250, "soin": 150},
        "fatigue": 300, "attente": ("repos", 4, "prendre un quart de repos")},
    2: {"nom": "Idriss", "role": "ingénieur réacteur",
        "competences": {"technique": 700, "pilotage": 350, "signal": 300, "soin": 100},
        "fatigue": 150, "attente": ("reacteur", 5, "travailler lui-même au réacteur")},
    3: {"nom": "Solène", "role": "pilote",
        "competences": {"technique": 250, "pilotage": 850, "signal": 450, "soin": 200},
        "fatigue": 150, "attente": ("pilotage", 5, "tenir la passerelle pendant deux quarts")},
    4: {"nom": "Tomas", "role": "opérateur radio",
        "competences": {"technique": 350, "pilotage": 300, "signal": 850, "soin": 150},
        "fatigue": 200, "attente": ("verification", 4, "qu'on vérifie le message avant d'en décider")},
    5: {"nom": "Awa", "role": "médecin",
        "competences": {"technique": 150, "pilotage": 150, "signal": 300, "soin": 850},
        "fatigue": 200, "attente": ("sante", 6, "que personne ne soit sous 60 % de santé à l'échéance")},
    6: {"nom": "Jun", "role": "apprenti",
        "competences": {"technique": 400, "pilotage": 350, "signal": 350, "soin": 300},
        "fatigue": 100, "attente": ("binome", 4, "apprendre en binôme, sur la même tâche qu'un autre")},
}

# Liens dirigés (de, vers) : valeur et raison. Tous les autres partent de 500.
LIENS = {
    (1, 2): (220, "Idriss a signé le contrôle de la machine qui a blessé son frère"),
    (2, 1): (450, "Maud le tient pour responsable, il trouve cela injuste"),
    (3, 4): (720, "ils ont survécu au même naufrage"),
    (4, 3): (760, "ils ont survécu au même naufrage"),
    (1, 6): (600, "elle l'a fait embaucher"),
    (6, 1): (680, "elle l'a fait embaucher"),
}

PANNES = {
    "vie": "Une conduite d'air se fissure au module de survie.",
    "reacteur": "Une boucle de refroidissement fuit au réacteur.",
    "com": "Un court-circuit ronge la baie de transmissions.",
}

# Effets : freinage (freinage supplémentaire exigé), air, modules, blessure,
# pieces, confiance (tout l'équipage), rescapes, morts_dehors.
# « suivre » est payé que le message soit vrai ou faux ; le reste en dépend.
MESSAGES = {
    "debris": {
        "de": "Contrôle de Cérès",
        "texte": "Champ de débris sur votre axe de freinage. Déviez immédiatement.",
        "mensonge": {"auteur": "l'Ostrava, un cargo concurrent",
                     "mobile": "sa prime tombe s'il arrive à quai après vous",
                     "occasion": "il écoute votre fréquence et connaît votre axe de freinage",
                     "calcul": "un faux avis coûte peu, votre retard lui rapporte la prime"},
        "action": "dévier", "suivre": {"freinage": 100}, "retard": 50,
        "suivre_vrai": {"confiance": 60},
        "suivre_faux": {"confiance": -60},
        "ignorer_vrai": {"modules": {"reacteur": -400, "vie": -500}, "blessure": 500, "confiance": -120},
        "ignorer_faux": {"confiance": 80},
        "recits": {
            "suivre_vrai": "Les débris passent au large, là où vous auriez été.",
            "suivre_faux": "L'axe était vide. Un concurrent voulait vous retarder.",
            "ignorer_vrai": "Les débris étaient réels : la coque est criblée.",
            "ignorer_faux": "L'axe est vide. Le message était un faux.",
        },
    },
    "pompe": {
        "de": "Chantier constructeur",
        "texte": "Défaut de série sur votre pompe primaire. Purgez-la avant rupture.",
        "mensonge": {"auteur": "un courtier en pièces de Cérès",
                     "mobile": "il est endetté et a un stock de pompes à écouler",
                     "occasion": "il a gardé une copie des anciens avis du constructeur",
                     "calcul": "une pompe purgée doit être remplacée, et il est le seul vendeur"},
        "action": "purger la pompe", "suivre": {"modules": {"reacteur": -200}}, "retard": 50,
        "suivre_vrai": {"confiance": 60},
        "suivre_faux": {"confiance": -60},
        "ignorer_vrai": {"modules": {"reacteur": -600}, "blessure": 500, "confiance": -120},
        "ignorer_faux": {"confiance": 80},
        "recits": {
            "suivre_vrai": "La pompe purgée est fendue sur toute sa longueur. Elle allait céder.",
            "suivre_faux": "La pompe purgée était intacte. On vous a fait perdre de la poussée.",
            "ignorer_vrai": "La pompe cède : un jet de vapeur traverse le compartiment.",
            "ignorer_faux": "La pompe tient. Le message était un faux.",
        },
    },
    "detresse": {
        "de": "Navette Aurore",
        "texte": "Trois personnes à bord, plus de propulsion. Nous dérivons. Aidez-nous.",
        "mensonge": {"auteur": "des pilleurs de la ceinture",
                     "mobile": "leur propre survie manque de pièces de rechange",
                     "occasion": "ils ont acheté les codes de la vraie navette Aurore",
                     "calcul": "un cargo qui freine ne peut ni fuir ni appeler à temps"},
        "action": "se dérouter", "suivre": {"freinage": 100, "air": -60}, "retard": 50,
        "suivre_vrai": {"rescapes": 3, "confiance": 150},
        "suivre_faux": {"modules": {"com": -300, "vie": -400}, "pieces": -2, "blessure": 450, "confiance": -80},
        "ignorer_vrai": {"morts_dehors": 3, "confiance": -200},
        "ignorer_faux": {"confiance": 80},
        "recits": {
            "suivre_vrai": "L'Aurore était bien là. Ses trois occupants montent à bord.",
            "suivre_faux": "Pas de navette : un drone pilleur vous attendait.",
            "ignorer_vrai": "La balise de l'Aurore s'éteint. Ils étaient trois.",
            "ignorer_faux": "La « navette » accélère et s'enfuit : c'était un leurre.",
        },
    },
}

# Deux vérifications rapides mais faillibles. Chacune a une lecture par sens.
CONTROLES = {
    "signature": ("la signature numérique",
                  {True: "elle correspond au registre", False: "elle a été recopiée d'un ancien envoi"}),
    "origine": ("le décalage Doppler",
                {True: "l'émetteur est là où il dit être", False: "l'émetteur n'est pas là où il dit être"}),
}

EFFORT = {"reparer": 170, "tenir": 100, "verifier": 90, "confirmer": 90, "soigner": 110}
