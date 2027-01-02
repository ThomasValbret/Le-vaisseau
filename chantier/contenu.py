"""Contenu du jeu : c'est ici qu'on ajoute matériaux, tuiles, technologies et lieux.

Une tuile couvre 2 m sur 2 m. Masses en tonnes, énergie et chaleur en unités de
jeu, états et compétences de 0 à 1000. Les valeurs sont des conventions de jeu ;
seules les densités des métaux sont réelles. Un crédit vaut à peu près mille
euros d'aujourd'hui.
"""

# densite : t/m3 ; resistance : part d'un choc absorbée ; conduction : rendement
# d'un radiateur ; prix : crédits par tonne ; niveau : chantier minimal.
from technologies.calendrier import DEPART
from technologies.catalogue import TECHNOS

from . import modeles_moteurs as MM

MATERIAUX = {
    "acier": {"nom": "Acier", "densite": 7.85, "resistance": 500, "conduction": 0.6, "prix": 10, "niveau": 1, "techno": None},
    "aluminium": {"nom": "Aluminium", "densite": 2.7, "resistance": 250, "conduction": 1.0, "prix": 30, "niveau": 1, "techno": None},
    "regolithe": {"nom": "Régolithe fritté", "densite": 2.4, "resistance": 300, "conduction": 0.2, "prix": 10, "niveau": 2, "techno": None},
    "titane": {"nom": "Titane", "densite": 4.5, "resistance": 700, "conduction": 0.5, "prix": 80, "niveau": 2, "techno": "titane"},
    "composite": {"nom": "Composite carbone", "densite": 1.6, "resistance": 600, "conduction": 1.3, "prix": 140, "niveau": 3, "techno": "composite"},
    # les bottes y tiennent mieux que sur l'acier ; à découvrir
    "magnetique": {"nom": "Alliage magnétique", "densite": 7.9, "resistance": 450, "conduction": 0.6, "prix": 40, "niveau": 1,
                   "techno": "sols_magnetiques" if "sols_magnetiques" in TECHNOS else "bottes_magnetiques"},
}
PRIX_COMPOSANT = 100

METAUX = ("acier", "aluminium", "titane")
PAROIS = ("acier", "aluminium", "regolithe", "titane", "composite", "magnetique")

# couche : « structure » (le sol et les parois) ou « equipement » (posé dessus).
# lieu : « interieur » (sur un pont) ou « exterieur » (contre la coque).
# vide : l'équipement marche aussi sans air, sur un châssis automatisé.
# volume : matériau nécessaire en m3 ; heures : travail d'une personne parfaite.
TUILES = {
    "coque": {"symbole": "#", "nom": "Coque", "couche": "structure", "volume": 1.0, "heures": 10, "niveau": 1, "materiaux": PAROIS, "etanche": True},
    "cloison": {"symbole": "%", "nom": "Cloison", "couche": "structure", "volume": 0.4, "heures": 5, "niveau": 1, "materiaux": PAROIS, "etanche": True},
    "porte": {"symbole": "+", "nom": "Porte étanche", "couche": "structure", "volume": 0.4, "composants": 1, "heures": 8, "niveau": 1, "materiaux": METAUX, "etanche": True, "passage": True},
    "echelle": {"symbole": "h", "nom": "Échelle et trappe", "couche": "structure", "volume": 0.4, "composants": 1, "heures": 10, "niveau": 1, "materiaux": METAUX, "etanche": True, "passage": True, "monte": True},
    "sas": {"symbole": "S", "nom": "Sas", "couche": "structure", "volume": 1.0, "composants": 3, "heures": 20, "niveau": 2, "materiaux": METAUX, "etanche": True, "passage": True},
    "pont": {"symbole": ".", "nom": "Pont", "couche": "structure", "volume": 0.3, "heures": 3, "niveau": 1, "materiaux": PAROIS, "passage": True},

    "chassis": {"symbole": ",", "nom": "Châssis sans air", "couche": "structure", "volume": 0.15, "heures": 2, "niveau": 1, "materiaux": PAROIS},

    "pilotage": {"symbole": "P", "nom": "Poste de pilotage", "volume": 0.2, "composants": 4, "heures": 20, "niveau": 2, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "commandement": {"symbole": "g", "nom": "Poste du commandant", "volume": 0.2, "composants": 3, "heures": 16, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "poste_tir": {"symbole": "p", "nom": "Poste de tir", "volume": 0.2, "composants": 4, "heures": 18, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    # Sans son poste, une arme ou un drone se commande de la passerelle, moins bien : voir munitions.py.
    "poste_drones": {"symbole": "z", "nom": "Poste des drones", "volume": 0.2, "composants": 4, "heures": 18, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "transmissions": {"symbole": "T", "nom": "Transmissions", "volume": 0.2, "composants": 4, "heures": 16, "niveau": 2, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "archive": {"symbole": "G", "nom": "Archive scellée", "volume": 0.4, "composants": 5, "heures": 30, "niveau": 3, "energie": -5, "chaleur": 2, "materiaux": METAUX},
    "couchette": {"symbole": "C", "nom": "Couchettes (2)", "volume": 0.1, "composants": 0, "heures": 6, "niveau": 1, "couchages": 2, "materiaux": PAROIS},
    "dortoir": {"symbole": "D", "nom": "Dortoir (6)", "volume": 0.2, "heures": 10, "niveau": 1, "couchages": 6, "energie": -1, "chaleur": 1, "materiaux": PAROIS},
    "cabine": {"symbole": "X", "nom": "Cabine de passager", "volume": 0.2, "composants": 1, "heures": 12, "niveau": 1, "passagers": 1, "energie": -2, "chaleur": 1, "materiaux": PAROIS},
    "chambre_commandant": {"symbole": "s", "nom": "Chambre du commandant", "volume": 0.2, "composants": 1, "heures": 12, "niveau": 1, "couchages": 1, "intimite": 1, "energie": -1, "chaleur": 1, "materiaux": PAROIS},
    "cuisine": {"symbole": "Z", "nom": "Cuisine", "volume": 0.2, "composants": 1, "heures": 10, "niveau": 1, "energie": -5, "chaleur": 3, "materiaux": METAUX},
    "sanitaires": {"symbole": "w", "nom": "Toilettes et douches", "volume": 0.2, "composants": 2, "heures": 12, "niveau": 1, "energie": -2, "chaleur": 1, "hygiene": 12, "materiaux": METAUX},
    "carre": {"symbole": "c", "nom": "Carré commun", "volume": 0.1, "heures": 8, "niveau": 1, "energie": -1, "chaleur": 1, "reunit": 20, "materiaux": PAROIS},
    # « loisir » : personnes que la salle occupe à leur tour ; les mois pèsent moins.
    "salle_repos": {"symbole": "j", "nom": "Salle de repos", "volume": 0.1, "composants": 1, "heures": 8, "niveau": 1, "energie": -1, "chaleur": 1, "loisir": 5, "materiaux": PAROIS},
    "alcove": {"symbole": "i", "nom": "Alcôve fermée", "volume": 0.2, "heures": 8, "niveau": 1, "energie": -1, "chaleur": 0, "intimite": 8, "materiaux": PAROIS},
    "medical": {"symbole": "L", "nom": "Lit médical", "volume": 0.1, "composants": 3, "heures": 12, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "cuve_g": {"symbole": "U", "nom": "Cuves d'immersion (4)", "volume": 0.3, "composants": 6, "heures": 24, "niveau": 2, "energie": -3, "chaleur": 1, "immersion": 4, "techno": "endurance_g", "materiaux": METAUX},
    "recycleur": {"symbole": "V", "nom": "Recycleur d'air", "volume": 0.4, "composants": 4, "heures": 24, "niveau": 2, "energie": -10, "chaleur": 5, "air": 12, "materiaux": METAUX},
    # Voir eau.py et conduites.py. « eau » : litres gardés ; « debit_eau » : litres rendus potables par jour ; « oxygene » : kg en bouteilles.
    "reserve_eau": {"vide": True, "symbole": "u", "nom": "Réserve d'eau", "volume": 0.3, "composants": 1, "heures": 12, "niveau": 1, "eau": 6000, "materiaux": METAUX},
    "recycleur_eau": {"symbole": "d", "nom": "Recycleur d'eau", "volume": 0.4, "composants": 4, "heures": 24, "niveau": 2, "energie": -6, "chaleur": 3, "debit_eau": 200, "materiaux": METAUX},
    "reserve_oxygene": {"vide": True, "symbole": "n", "nom": "Bouteilles d'oxygène", "volume": 0.4, "composants": 1, "heures": 12, "niveau": 1, "oxygene": 200, "materiaux": METAUX},
    "vestiaire": {"symbole": "l", "nom": "Vestiaire des scaphandres", "volume": 0.1, "composants": 1, "heures": 8, "niveau": 1, "energie": -1, "chaleur": 0, "materiaux": METAUX},
    "soute": {"vide": True, "symbole": "K", "nom": "Soute à vivres", "volume": 0.1, "heures": 4, "niveau": 1, "rations": 160, "materiaux": PAROIS},
    "congelateur": {"symbole": "F", "nom": "Congélateur", "volume": 0.2, "composants": 2, "heures": 12, "niveau": 2, "energie": -1, "chaleur": 1, "techno": "echangeurs_compacts", "materiaux": METAUX},
    "armoire_froide_medicale": {"symbole": "f", "nom": "Armoire froide médicale", "volume": 0.2, "composants": 2, "heures": 12, "niveau": 2, "energie": -1, "chaleur": 1, "techno": "echangeurs_compacts", "materiaux": METAUX},
    "vivarium": {"symbole": "v", "nom": "Vivarium arrimé", "volume": 0.3, "composants": 2, "heures": 16, "niveau": 2, "energie": -1, "chaleur": 1, "techno": "hydroponie", "materiaux": PAROIS},
    "cuve_cryogenique": {"symbole": "y", "nom": "Cuve cryogénique", "volume": 0.3, "composants": 4, "heures": 20, "niveau": 3, "energie": -1, "chaleur": 1, "techno": "cryogenie_embarquee", "materiaux": METAUX},
    "coffre_blinde": {"symbole": "k", "nom": "Coffre blindé", "volume": 0.4, "composants": 3, "heures": 18, "niveau": 3, "techno": "radioprotection", "materiaux": METAUX},
    "ratelier_reprise": {"symbole": "ρ", "nom": "Râtelier de reprise", "volume": 0.04, "heures": 12, "niveau": 2, "techno": "conditionnement_reprise", "materiaux": METAUX},
    "benne_chutes": {"symbole": "κ", "nom": "Benne à chutes verrouillée", "volume": 0.03, "heures": 6, "niveau": 2, "techno": "conditionnement_reprise", "materiaux": METAUX},
    "atelier": {"symbole": "A", "nom": "Atelier", "volume": 0.5, "composants": 3, "heures": 20, "niveau": 2, "energie": -8, "chaleur": 4, "materiaux": METAUX},
    "reservoir": {"vide": True, "symbole": "E", "nom": "Réservoir de deutérium", "volume": 0.5, "composants": 1, "heures": 14, "niveau": 2, "carburant": "fusion", "tonnes": 30, "materiaux": METAUX},
    "reservoir_liquide": {"vide": True, "symbole": "{", "nom": "Réservoir de méthane et d'oxygène", "volume": 0.5, "composants": 1, "heures": 14, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "propergols", "carburant": "liquide", "tonnes": 60, "materiaux": METAUX, "entretien": 0.1},
    "reservoir_hydrogene": {"vide": True, "symbole": "}", "nom": "Réservoir d'hydrogène", "volume": 0.5, "composants": 1, "heures": 14, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "cryogenie_embarquee", "carburant": "hydrogene", "tonnes": 20, "materiaux": METAUX},
    "reservoir_gaz": {"vide": True, "symbole": "[", "nom": "Réservoir de gaz rares", "volume": 0.5, "composants": 1, "heures": 14, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "propulseurs_gaz_froid", "carburant": "gaz", "tonnes": 25, "materiaux": METAUX, "entretien": 0.05},
    "soute_charges": {"vide": True, "symbole": "-", "nom": "Soute à charges", "volume": 0.8, "composants": 3, "heures": 20, "niveau": 3, "energie": 0, "chaleur": 0, "techno": "impulsion_externe", "carburant": "plateau_impulsion", "tonnes": 60, "materiaux": ("acier", "titane")},
    "reacteur": {"vide": True, "symbole": "R", "nom": "Réacteur à fusion", "volume": 2.0, "composants": 12, "heures": 80, "niveau": 3, "energie": 100, "chaleur": 60, "materiaux": ("acier", "titane")},
    # Moins fort et plus chaud que la fusion, plus lourd de son blindage, mais tout chantier spatial sait en faire. Le même courant sert au bord et aux moteurs.
    "reacteur_fission": {"vide": True, "symbole": "x", "nom": "Réacteur à fission", "volume": 2.5, "composants": 10, "heures": 70, "niveau": 3, "energie": 120, "chaleur": 70, "materiaux": ("acier", "titane"), "entretien": 0.2},
    # Sources réservées aux moteurs. « energie_moteurs » ne sert qu'à pousser. Voir machines.py.
    "centrale": {"vide": True, "symbole": "e", "nom": "Centrale de propulsion", "volume": 1.6, "composants": 12, "heures": 70, "niveau": 3, "energie_moteurs": 150, "chaleur": 50, "techno": "fission_compacte", "materiaux": ("acier", "titane")},
    # « accumule », dans pieces.txt : ce qu'elles gardent quand il reste du courant, et rendent quand il en manque.
    "batteries": {"vide": True, "symbole": "]", "nom": "Batteries", "volume": 0.4, "composants": 4, "heures": 16, "niveau": 1, "energie": 0, "chaleur": 0, "materiaux": METAUX},
    "condensateurs": {"vide": True, "symbole": "b", "nom": "Banc de condensateurs", "volume": 0.6, "composants": 10, "heures": 30, "niveau": 3, "energie": -5, "chaleur": 4, "techno": "supercondensateurs", "materiaux": METAUX},
    "coeur_antimatiere": {"symbole": "q", "nom": "Cœur à antimatière", "volume": 1.2, "composants": 40, "heures": 140, "niveau": 3, "energie": -20, "chaleur": 30, "techno": "piegeage_antimatiere", "materiaux": ("titane",)},
    "automate": {"vide": True, "symbole": "I", "nom": "Automate de zone", "volume": 0.1, "composants": 6, "heures": 16, "niveau": 2, "energie": -4, "chaleur": 1, "pilote": 8, "materiaux": METAUX},
    "hangar": {"rang": 1, "vide": True, "symbole": "Y", "nom": "Hangar à drones (2)", "volume": 0.6, "composants": 10, "heures": 40, "niveau": 3, "energie": -8, "chaleur": 4, "drones": 2, "materiaux": METAUX},
    "navette": {"rang": 1, "vide": True, "symbole": "N", "nom": "Baie de navette", "volume": 0.8, "composants": 12, "heures": 50, "niveau": 3, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "armurerie": {"symbole": "J", "nom": "Armurerie (4 robots)", "volume": 0.4, "composants": 8, "heures": 30, "niveau": 2, "energie": -3, "chaleur": 1, "materiaux": METAUX},
    "magasin_munitions": {"symbole": "0", "nom": "Soute à munitions", "volume": 0.4, "composants": 1, "heures": 14, "niveau": 2, "missiles": 12, "antimissiles": 12, "leurres": 4, "materiaux": METAUX},
    "baie_intrusion": {"rang": 2, "symbole": "Q", "nom": "Baie d'intrusion", "volume": 0.3, "composants": 14, "heures": 40, "niveau": 3, "energie": -12, "chaleur": 8, "materiaux": METAUX},
    "serre": {"symbole": "H", "nom": "Serre", "volume": 0.3, "composants": 3, "heures": 24, "niveau": 2, "energie": -12, "chaleur": 4, "nourrit": 1, "techno": "serre", "materiaux": PAROIS},
    "bouclier": {"vide": True, "symbole": "B", "nom": "Bouclier magnétique", "volume": 0.8, "composants": 10, "heures": 60, "niveau": 3, "energie": -40, "chaleur": 20, "techno": "bouclier", "bouclier": 1, "materiaux": ("aluminium", "titane")},

    "capteur": {"symbole": "o", "nom": "Capteurs", "lieu": "exterieur", "volume": 0.2, "composants": 4, "heures": 16, "niveau": 2, "energie": -5, "chaleur": 0, "detection": 1, "materiaux": METAUX},
    "radiateur": {"symbole": "r", "nom": "Radiateur", "lieu": "exterieur", "volume": 0.4, "heures": 10, "niveau": 1, "evacue": 50, "materiaux": ("acier", "aluminium", "composite")},
    "moteur": {"symbole": "M", "nom": "Moteur à fusion", "lieu": "exterieur", "volume": 1.2, "composants": 8, "heures": 60, "niveau": 3, "energie": -15, "chaleur": 10, "carburant": "fusion", "regime": 30, "materiaux": ("acier", "titane")},
    "moteur_plasma": {"symbole": "W", "nom": "Moteur à plasma dense", "lieu": "exterieur", "volume": 1.2, "composants": 14, "heures": 90, "niveau": 3, "energie": -25, "chaleur": 25, "techno": "plasma", "carburant": "fusion", "regime": 30, "materiaux": ("titane",)},
    # « jet » : poussée en kN des autres propulsions, qui ne s'ajoute pas à celle de la fusion. Poussée, éjection, durée et allumage sont calculés plus bas.
    "moteur_chimique": {"symbole": "^", "nom": "Moteur chimique", "lieu": "exterieur", "volume": 0.8, "composants": 4, "heures": 30, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "propergols", "carburant": "liquide", "materiaux": ("acier", "titane")},
    "moteur_nucleaire": {"symbole": "&", "nom": "Moteur nucléaire thermique", "lieu": "exterieur", "volume": 1.0, "composants": 10, "heures": 50, "niveau": 3, "energie": 0, "chaleur": 5, "techno": "nucleaire_thermique", "carburant": "hydrogene", "materiaux": ("acier", "titane")},
    "moteur_ionique": {"symbole": "~", "nom": "Moteurs ioniques", "lieu": "exterieur", "volume": 0.4, "composants": 8, "heures": 30, "niveau": 2, "energie": -20, "chaleur": 4, "techno": "propulsion_ionique", "carburant": "gaz", "materiaux": METAUX, "entretien": 0.04},
    "moteur_hall": {"symbole": "9", "nom": "Moteurs à effet Hall", "lieu": "exterieur", "volume": 0.3, "composants": 6, "heures": 24, "niveau": 2, "energie": -18, "chaleur": 4, "techno": "propulsion_hall", "carburant": "gaz", "materiaux": METAUX},
    "moteur_magnetoplasma": {"symbole": "|", "nom": "Moteur à magnétoplasma", "lieu": "exterieur", "volume": 0.6, "composants": 14, "heures": 50, "niveau": 3, "energie": -90, "chaleur": 20, "techno": "magnetoplasma", "carburant": "gaz", "materiaux": METAUX, "entretien": 0.055},
    "propulseur_solide": {"symbole": "!", "nom": "Propulseurs à poudre", "lieu": "exterieur", "volume": 0.6, "composants": 2, "heures": 16, "niveau": 1, "energie": 0, "chaleur": 0, "techno": "propergol_solide", "carburant": "propulseur_solide", "tonnes": 14, "materiaux": METAUX},
    # « lateral » : poussée en kN pour glisser de côté, tourner et accoster.
    "tuyeres_froides": {"symbole": "<", "nom": "Tuyères à gaz froid", "lieu": "exterieur", "volume": 0.1, "composants": 1, "heures": 8, "niveau": 1, "energie": 0, "chaleur": 0, "techno": "propulseurs_gaz_froid", "lateral": 40, "materiaux": METAUX},
    "tuyeres_liquides": {"symbole": ">", "nom": "Tuyères de translation liquides", "lieu": "exterieur", "volume": 0.2, "composants": 3, "heures": 14, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "tuyeres_liquides", "lateral": 110, "materiaux": METAUX},
    "tuyeres_electriques": {"symbole": "/", "nom": "Tuyères de translation électriques", "lieu": "exterieur", "volume": 0.1, "composants": 4, "heures": 12, "niveau": 2, "energie": -8, "chaleur": 1, "techno": "electronebulisation", "lateral": 15, "materiaux": METAUX},
    "moteur_fragments": {"symbole": "=", "nom": "Moteur à fragments de fission", "lieu": "exterieur", "volume": 1.4, "composants": 18, "heures": 90, "niveau": 3, "energie": 0, "chaleur": 15, "techno": "moteur_plasma_poussiereux", "carburant": "moteur_fragments", "tonnes": 2, "materiaux": ("titane",)},
    "voile_solaire": {"symbole": "(", "nom": "Voile solaire", "lieu": "exterieur", "volume": 0.2, "composants": 4, "heures": 40, "niveau": 2, "energie": 0, "chaleur": 0, "techno": "voile_solaire", "materiaux": METAUX},
    "voile_laser": {"symbole": ")", "nom": "Voile laser", "lieu": "exterieur", "volume": 0.2, "composants": 8, "heures": 50, "niveau": 3, "energie": -2, "chaleur": 0, "techno": "voile_laser", "materiaux": METAUX},
    "voile_magnetique": {"symbole": "*", "nom": "Voile magnétique", "lieu": "exterieur", "volume": 0.3, "composants": 10, "heures": 50, "niveau": 3, "energie": -10, "chaleur": 4, "techno": "voile_magnetique", "materiaux": METAUX},
    "moteur_pulse": {"symbole": "$", "nom": "Moteur à fusion pulsée", "lieu": "exterieur", "volume": 1.6, "composants": 24, "heures": 120, "niveau": 3, "energie": -20, "chaleur": 40, "techno": "fusion_pulsee", "carburant": "fusion", "materiaux": ("titane",)},
    "moteur_antimatiere": {"symbole": "@", "nom": "Moteur à antimatière", "lieu": "exterieur", "volume": 1.6, "composants": 40, "heures": 160, "niveau": 3, "energie": -25, "chaleur": 50, "techno": "propulsion_antimatiere", "carburant": "fusion", "materiaux": ("titane",)},
    "moteur_sel": {"symbole": "1", "nom": "Moteur à eau salée nucléaire", "lieu": "exterieur", "volume": 1.4, "composants": 16, "heures": 80, "niveau": 3, "energie": 0, "chaleur": 20, "techno": "fusee_sel_nucleaire", "carburant": "moteur_sel", "tonnes": 30, "materiaux": ("titane",)},
    "plateau_impulsion": {"symbole": "2", "nom": "Plateau à explosions", "lieu": "exterieur", "volume": 3.0, "composants": 20, "heures": 120, "niveau": 3, "energie": 0, "chaleur": 10, "techno": "impulsion_externe", "carburant": "plateau_impulsion", "tonnes": 40, "materiaux": ("acier", "titane")},
    "voile_fragments": {"symbole": "3", "nom": "Voile à fragments de fission", "lieu": "exterieur", "volume": 0.2, "composants": 16, "heures": 60, "niveau": 3, "energie": -2, "chaleur": 2, "techno": "voile_fragments", "carburant": "voile_fragments", "tonnes": 1, "materiaux": METAUX},
    "miroir_photons": {"symbole": "4", "nom": "Miroir à photons recyclés", "lieu": "exterieur", "volume": 0.3, "composants": 20, "heures": 70, "niveau": 3, "energie": -4, "chaleur": 4, "techno": "photons_recycles", "materiaux": METAUX},
    "magnetovoile": {"symbole": "5", "nom": "Voile magnétique poussée", "lieu": "exterieur", "volume": 0.4, "composants": 18, "heures": 70, "niveau": 3, "energie": -12, "chaleur": 5, "techno": "magnetovoile_poussee", "materiaux": METAUX},
    "anneau_projectiles": {"symbole": "6", "nom": "Anneau à projectiles", "lieu": "exterieur", "volume": 0.8, "composants": 18, "heures": 80, "niveau": 3, "energie": -15, "chaleur": 10, "techno": "poussee_projectiles", "materiaux": ("titane",)},
    "ramasseur": {"symbole": "7", "nom": "Ramasseur d'ergols", "lieu": "exterieur", "volume": 0.8, "composants": 16, "heures": 70, "niveau": 3, "energie": -10, "chaleur": 10, "techno": "piste_ergols", "materiaux": ("titane",)},
    "miroir_annihilation": {"symbole": "8", "nom": "Miroir d'annihilation", "lieu": "exterieur", "volume": 1.6, "composants": 60, "heures": 200, "niveau": 3, "energie": -25, "chaleur": 50, "techno": "fusee_photonique", "carburant": "miroir_annihilation", "tonnes": 0.5, "materiaux": ("titane",)},
    "arme": {"symbole": "t", "nom": "Tourelle", "lieu": "exterieur", "volume": 0.6, "composants": 8, "heures": 36, "niveau": 3, "energie": -8, "chaleur": 4, "techno": "tir_rapproche", "arme": 1, "materiaux": METAUX},
    "lance_missiles": {"entretien": 0.4, "rang": 1, "symbole": "m", "nom": "Tubes lance-missiles (3 tubes, 12 missiles)", "lieu": "exterieur", "volume": 0.8, "composants": 10, "heures": 40, "niveau": 3, "energie": -4, "chaleur": 2, "missiles": 12, "materiaux": METAUX},
    "affut_missiles": {"entretien": 0.5, "rang": 1, "symbole": ":", "nom": "Lanceur orientable (2 tubes, 4 missiles)", "lieu": "exterieur", "volume": 0.8, "composants": 14, "heures": 52, "niveau": 3, "energie": -6, "chaleur": 2, "techno": "monture_tourelle", "missiles": 4, "materiaux": METAUX},
    "antimissile": {"symbole": "a", "nom": "Antimissiles", "lieu": "exterieur", "volume": 0.5, "composants": 6, "heures": 30, "niveau": 3, "energie": -6, "chaleur": 3, "techno": "antimissile", "antimissile": 1, "antimissiles": 8, "materiaux": METAUX},
    "lance_leurres": {"symbole": ";", "nom": "Lance-leurres (4)", "lieu": "exterieur", "volume": 0.3, "composants": 3, "heures": 16, "niveau": 2, "energie": -1, "chaleur": 0, "leurres": 4, "materiaux": METAUX},
}
TUILES.update({
    "hygrometre_medical":{"symbole":"η","nom":"Hygromètre de compartiment","volume":0.01,"composants":1,"heures":4,"niveau":1,"energie":-0.05,"chaleur":0.01,"materiaux":METAUX},
    "dosimetre_medical":{"symbole":"δ","nom":"Dosimètre de compartiment","volume":0.02,"composants":2,"heures":8,"niveau":2,"energie":-0.1,"chaleur":0.05,"materiaux":METAUX},
    "analyse_medicale": {"symbole": "α", "nom": "Analyseur biologique", "volume": 0.08, "composants": 3, "heures": 12, "niveau": 2, "energie": -1, "chaleur": 0.5, "materiaux": METAUX},
    "imagerie_medicale": {"symbole": "β", "nom": "Imagerie multimodale", "volume": 0.3, "composants": 8, "heures": 24, "niveau": 2, "energie": -5, "chaleur": 3, "materiaux": METAUX},
    "bloc_medical": {"symbole": "χ", "nom": "Bloc opératoire compact", "volume": 0.25, "composants": 8, "heures": 24, "niveau": 2, "energie": -4, "chaleur": 2, "materiaux": METAUX},
    "ventilation_medicale": {"symbole": "ψ", "nom": "Ventilateur médical", "volume": 0.08, "composants": 3, "heures": 12, "niveau": 2, "energie": -1, "chaleur": 0.5, "materiaux": METAUX},
    "reeducation_medicale": {"symbole": "ω", "nom": "Station de rééducation instrumentée", "volume": 0.18, "composants": 5, "heures": 16, "niveau": 2, "energie": -2, "chaleur": 1, "materiaux": METAUX},
})
for _t in TUILES.values():
    _t.setdefault("couche", "equipement")
    _t.setdefault("lieu", "interieur")
    _t.setdefault("composants", 0)


def masse_de_serie(type_):
    """Tonnes d'une pièce en titane, sans rien d'autre : la taille que lisent les modèles de moteurs."""
    return TUILES[type_]["volume"] * MATERIAUX["titane"]["densite"] + TUILES[type_]["composants"] * 0.5


# Aucun moteur n'a sa poussée écrite ici : elle sort de son procédé et de sa masse. Voir modeles_moteurs.py.
for _k in MM.PROCEDES:
    _r, _kn = MM.fiche(_k, masse_de_serie(_k))
    TUILES[_k].update({"poussee" if _k in ("moteur", "moteur_plasma") else "jet": float(f"{_kn:.4g}"), "duree": _r.duree, "allumage": _r.allumage},
                      **({"ejection": float(f"{_r.ejection:.6g}")} if _r.ejection else {}))

# États d'une technologie, comme dans docs/evolution.md.
INCONNU, UTILISE, COMPRIS, MAITRISE = range(4)
ETATS_TECHNO = ("inconnue", "utilisée", "comprise", "maîtrisée")
POSES_POUR_MAITRISER = 4

# Rien n'arrive seul à bord. Un contrat peut toutefois comprendre des mises à jour
# informatiques dans certains domaines, livrées en accostant. prime : crédits par mois.
CONTRATS = {
    "service_onu": {"nom": "Contrat de garant (ONU)", "prime": 0, "domaines": ("transmissions", "cryptographie", "temoignage")},
    "assurance_coque": {"nom": "Assurance de coque", "prime": 150, "domaines": ("structure", "materiaux", "defense", "eva"), "reparations": 0.7},
    "maintenance_moteurs": {"nom": "Contrat de maintenance des moteurs", "prime": 200, "domaines": ("energie", "propulsion", "chaleur")},
    "suivi_medical": {"nom": "Suivi médical à distance", "prime": 120, "domaines": ("medecine", "survie", "genetique")},
    "licence_calcul": {"nom": "Licence de calcul", "prime": 250, "domaines": ("calcul", "ia", "capteurs", "geologie")},
}
DELAI_CHAMP = 75       # jours au moins entre deux champs révélés par ce que l'on vit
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

# influence : crédits relationnels qui l'achètent, auprès de celui que l'on sert ; eclats : missions d'éclat qui le donnent ; solde : paie personnelle du capitaine, par mois ;
# budget : ce que l'ONU verse chaque mois à la caisse du vaisseau ; refonte : versé une fois, à la promotion ;
# dotation : tonnes d'acier qu'un crédit relationnel obtient de l'ONU ;
# effectif : personnes payées par l'ONU, et plafond de principe (voir effectifs) ; cale : place pour bâtir.
GRADES = (
    {"nom": "Lieutenant", "solde": 40, "budget": 300, "refonte": 0, "dotation": 20, "effectif": 10, "cale": (34, 18), "etages": 6},
    {"nom": "Capitaine", "solde": 55, "budget": 500, "refonte": 4000, "dotation": 25, "effectif": 30, "cale": (48, 24), "etages": 7},
    {"nom": "Colonel", "solde": 75, "budget": 900, "refonte": 12000, "dotation": 30, "effectif": 80, "cale": (72, 34), "etages": 8},
    {"nom": "Amiral une étoile", "solde": 110, "budget": 1500, "refonte": 30000, "dotation": 40, "effectif": 200, "cale": (110, 50), "etages": 16},
)
# Les huit grades d'une carrière à l'ONU. rang : ligne de GRADES dont ils dépendent. influence ou eclats : le prix de la promotion.
# On n'est sous-lieutenant que le temps d'une mission.
CARRIERE = (
    {"nom": "Sous-lieutenant", "rang": 0, "influence": 0, "eclats": 0, "solde": 32},
    {"nom": "Lieutenant", "rang": 0, "influence": 0, "eclats": 1, "solde": 40},
    {"nom": "Capitaine", "rang": 1, "influence": 30, "eclats": 4, "solde": 55},
    {"nom": "Commandant", "rang": 1, "influence": 40, "eclats": 3, "solde": 65},
    {"nom": "Colonel", "rang": 2, "influence": 55, "eclats": 4, "solde": 80},
    {"nom": "Amiral une étoile", "rang": 3, "influence": 180, "eclats": 8, "solde": 110},
    {"nom": "Amiral deux étoiles", "rang": 3, "influence": 260, "eclats": 10, "solde": 140},
    {"nom": "Amiral trois étoiles", "rang": 3, "influence": 350, "eclats": 12, "solde": 180},
)
CHANTIER = 4           # à partir de colonel, l'ONU ouvre son chantier spatial
INFLUENCE_PIECE = {"structure": 0.1, "equipement": 0.5}  # par tuile posée, en plus des crédits ; un équipement avancé en demande davantage

# --- Équipage ---------------------------------------------------------------------
SPECIALITES = ("machines", "navigation", "transmissions", "medecine", "securite", "intendance", "armement", "science", "piratage", "combat", "negociation")
MATELOT, SOUS_OFFICIER, OFFICIER = "matelot", "sous-officier", "officier"
RANGS_COMBAT = {MATELOT: "soldat", SOUS_OFFICIER: "sergent", OFFICIER: "lieutenant"}  # les mêmes grades, dits par les combattants

# Équipage de départ : neuf personnes et le capitaine. competence : dans sa
# spécialité ; technique : sur un chantier. Les missions citent certains noms.
EQUIPAGE = {
    "Maud": {"specialite": "machines", "competence": 850, "technique": 850, "grade": MATELOT},
    "Idriss": {"specialite": "machines", "competence": 750, "technique": 700, "grade": MATELOT},
    "Solène": {"specialite": "navigation", "competence": 850, "technique": 250, "grade": MATELOT},
    "Tomas": {"specialite": "transmissions", "competence": 850, "technique": 350, "grade": MATELOT},
    "Awa": {"specialite": "medecine", "competence": 850, "technique": 150, "grade": MATELOT},
    "Jun": {"specialite": "machines", "competence": 400, "technique": 400, "grade": MATELOT},
    "Pavel": {"specialite": "intendance", "competence": 600, "technique": 200, "grade": SOUS_OFFICIER},
    "Nour": {"specialite": "securite", "competence": 650, "technique": 200, "grade": MATELOT},
    "Lin": {"specialite": "machines", "competence": 500, "technique": 500, "grade": MATELOT},
}
POSTES_DEPART = {}  # aucun officier au départ ; Pavel, sous-officier, tient le mess

# Postes d'officier. effectif : taille du bord, capitaine compris, qui ouvre le poste ; echelon : grade du capitaine à l'ONU, dans CARRIERE.
# libre : ouvert à tous, sans grade ni compétence, et se cumule avec un autre poste.
POSTES = {
    "second": {"nom": "Second", "specialite": None, "echelon": 3, "effectif": 10, "effet": "encadre 10 personnes de plus"},
    "machines": {"nom": "Chef mécanicien", "specialite": "machines", "echelon": 2, "effectif": 1, "effet": "chantier jusqu'à 20 % plus rapide"},
    "navigation": {"nom": "Chef navigateur", "specialite": "navigation", "echelon": 1, "effectif": 1, "effet": "trajets jusqu'à 10 % plus courts"},
    "medecin": {"nom": "Médecin de bord", "specialite": "medecine", "echelon": 3, "effectif": 1, "effet": "rend possibles certains soins"},
    "transmissions": {"nom": "Officier des transmissions", "specialite": "transmissions", "echelon": 2, "effectif": 10, "effet": "l'ONU patiente 10 jours de plus"},
    "intendance": {"nom": "Intendant", "specialite": "intendance", "echelon": 4, "effectif": 20, "effet": "vivres : 15 % d'autonomie en plus"},
    "securite": {"nom": "Chef de la sécurité", "specialite": "securite", "echelon": 3, "effectif": 30, "effet": "une brèche coûte un jour de moins"},
    "hacker": {"nom": "Hacker de bord", "specialite": "piratage", "echelon": 4, "effectif": 12, "effet": "repousse les intrusions sans perdre de temps"},
    "equipe_rouge": {"nom": "Chef de l'équipe rouge", "specialite": "piratage", "echelon": 5, "effectif": 40, "effet": "remonte à l'auteur d'une intrusion, avec une baie d'intrusion"},
    "science": {"nom": "Officier scientifique", "specialite": "science", "echelon": 5, "effectif": 40, "effet": "études jusqu'à 50 % plus rapides"},
    "armement": {"nom": "Officier d'armement", "specialite": "armement", "echelon": 4, "effectif": 50, "effet": "impacts réduits de 15 %"},
    "renseignement": {"nom": "Officier de renseignement", "specialite": None, "echelon": 5, "effectif": 60, "effet": "annonce l'effet probable des choix sur les factions, et relit les notes pour y trouver les faux"},
    "abordage": {"nom": "Responsable d'abordage", "specialite": None, "effectif": 1, "libre": True, "effet": "mène les équipes dans un abordage ou un assaut"},
    "section": {"nom": "Lieutenant de section", "specialite": "combat", "echelon": 3, "effectif": 20, "effet": "commande les combattants du bord"},
    "negociateur": {"nom": "Négociateur", "specialite": "negociation", "echelon": 3, "effectif": 10, "effet": "parle en votre nom avant un assaut"},
}
COMPETENCE_OFFICIER, COMPETENCE_SOUS_OFFICIER = 600, 450
# Personnes que chacun peut encadrer. Au-delà, le bord travaille moins bien.
ENCADREMENT = {OFFICIER: 10, SOUS_OFFICIER: 10}
PRIX_RECRUE = 30       # prime d'engagement
# Paie par mois, versée à chacun. Un salaire moyen sur Terre vaut 3 : on paie cher ceux qui vivent dans le vide.
SOLDES = {MATELOT: 10, SOUS_OFFICIER: 15, OFFICIER: 24}
PART_DE_PRISE = 0.3    # ce que l'équipage se partage d'un butin
RISQUE_BRECHE = 8      # chances sur cent qu'une brèche tue quelqu'un
RETRAITE = 67          # âge auquel on quitte le bord

# Pour qui l'on navigue. paie : part des soldes prise en charge, dans la limite de l'effectif du grade ;
# budget : part du budget mensuel ; pieces : prix payé au chantier ; indemnite : prix d'une mission ;
# ravitaille : vivres et ergols fournis ; camp : part du butin due au camp.
STATUTS = {
    "onu": {"paie": 1, "budget": 1, "pieces": 1, "indemnite": 1, "ravitaille": True, "camp": 0},
    "service": {"paie": 0.5, "budget": 0.5, "pieces": 1.1, "indemnite": 1.5, "ravitaille": True, "camp": 0},
    "libre": {"paie": 0, "budget": 0, "pieces": 1.2, "indemnite": 1.25, "ravitaille": False, "camp": 0},
    "corsaire": {"paie": 0, "budget": 0, "pieces": 1.1, "indemnite": 1, "ravitaille": False, "camp": 0.2},
    "pirate": {"paie": 0, "budget": 0, "pieces": 1.4, "indemnite": 1, "ravitaille": False, "camp": 0},
}
RECRUES_PAR_NIVEAU = (3, 5, 8, 10)  # candidats par niveau de port, selon ce que l'on vous confie : un petit commandement attire peu de monde

PRENOMS = ("Aïssa", "Bruno", "Chen", "Dalia", "Emeka", "Farah", "Goran", "Hana", "Ilse", "Joao", "Kenji", "Leïla", "Mateo", "Nils", "Oumar",
           "Priya", "Quang", "Rosa", "Samir", "Tala", "Ugo", "Vera", "Wanda", "Yann", "Zoé")
NOMS = ("Abadi", "Berg", "Costa", "Diallo", "Eriksen", "Ferri", "Gupta", "Haddad", "Ito", "Jansen", "Keita", "Lopez", "Moreau", "Novak", "Okafor",
        "Petit", "Rahimi", "Silva", "Tanaka", "Weber")

NOM_VAISSEAU = "La Parole"
PROLOGUE = f"""\
2151. Un ordre d'évacuation parvient à la station Pallas. La voix, l'image et la
signature sont celles du commandant. Tout est faux. 1 312 personnes ouvrent les
sas sur le vide. C'est l'Incident.

Depuis, l'ONU ne confie plus certaines nouvelles à un signal. Elle les scelle, les
charge à bord d'un vaisseau, et un équipage humain vient les dire en personne.
{DEPART[0]}. Vous prenez le commandement de l'un de ces vaisseaux garants : La Parole.
Il porte des nouvelles, et ceux dont la vie en dépend."""

# Plan imposé du premier vaisseau. Proue à gauche, moteurs à droite.
def _declarer_regimes():
    """Chaque famille de propulseurs déclare ses régimes. Le facteur 30 n'est qu'une migration de la fusion."""
    for fiche in TUILES.values():
        if not any(k in fiche for k in ("poussee", "jet", "lateral")):
            continue
        route = {
            "facteur": 1.0,
            "duree": float(fiche.get("duree") or 0.0),
            "chaleur": float(fiche.get("chaleur") or 0.0),
            "energie": float(fiche.get("energie") or fiche.get("energie_moteurs") or 0.0),
            "consommation": 1.0,
            "usure": 1.0,
        }
        regimes = {"route": route}
        if fiche.get("regime"):
            facteur = float(fiche["regime"])
            regimes["combat"] = {**route, "facteur": facteur, "consommation": facteur, "usure": facteur}
        fiche["regimes"] = regimes


_declarer_regimes()

ACIER_DEPART = ("moteur_magnetoplasma",)  # ce qui pousse et ce qui chauffe reste en acier
# Les composants livrés par le chantier. Le plus simple des générateurs à fusion qui mène à Mars, et l'arc dont le gaz passe d'abord sur les électrodes.
VERSIONS_DEPART = {"reacteur": {"combustible": "helium3", "conversion": "directe", "aimants": "haute_temperature"}, "moteur_magnetoplasma": {"recuperation": "gaz"}}
PLAN_DEPART = (
    """\
.....................
.....................
.....................
....|..|..|..|..|....
.....|..|...|..|.....
....|..........|.....
....|.....^....|.....
.....................
.....|..|...|..|.....
....|..|..|..|..|....
.....................
.....................
""", """\
.....................
....<...........<....
...##############....
..r#[[[%AA.{%[[[#r...
..r#[[[%....%[[[#r...
..r#[[[%%%+%%[[[#r...
...#...+...h+...#....
..r#[[[%%%%+%[[[#r...
..r#KK[%RRR.%[KK#r...
..r#KKK%RRR.%KKK#r...
...##############....
....<...........<....
""", """\
.....................
.....................
...##############....
..r#KKKKKK%VVnuu#r...
...#KKKKKK%dd..u#....
...#KKKK..%%%+%%#....
...#......+h....#....
...#%+%%%+%%%+%%#....
...#JJ.%KK%ll...S....
...#0..%..%.....#....
...##########+###....
...........#Y..#.....
...........#...#.....
...........#####.....
""", """\
.....................
....<...m.......<....
...##############....
...#CCC%Z.cc%jj.#....
...#...%....%.ji#....
...#%+%%%+%%%+%%#....
...#...........h#....
...#%+%%+%%+%%+%#....
...#CC%w.%L.%X..#....
...#..%w.%L.%...#....
...##############....
....<...m.......<....
""", """\
.....................
.........t...........
......###########....
.....o#Pg.%pp%s.#....
......#T..%.z%..#o...
......#%+%%+%%+%#....
......#iG.......#....
......###########....
.........;.;.........
.....................
.....................
.....................
""")
