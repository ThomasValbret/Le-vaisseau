"""Préparer deux parties de recette privées dans un dossier vide, avec le modèle Garde."""
from pathlib import Path
from objets.catalogue import OBJETS
from objets.drones import MODELES
from vaisseau.jeu import Jeu

assert not any(Path(n).exists() for n in ("port.json", "vol.json"))
j = Jeu("port.json")
# Mêmes prérequis que test_dessiner_construire_et_engager_un_drone.
for cle in MODELES["garde"][1]:
    j.c.bord.etats.update(dict.fromkeys((g[0] for g in OBJETS[cle].requis), 2))
j.c.credits = 99999
j._atelier({"faire": "modele", "id": "garde"})
j._atelier({"faire": "nommer", "nom": "Dogue"})
j._atelier({"faire": "enregistrer"})
j._atelier({"faire": "construire"})
appareil, = j.c.vie["quarts"]["atelier"]["drones"]
appareil["pieces"][0]["etat"] = 350
j._sauver({})
j._ligne({"ligne": "partir"})
assert j.c.mission
j._sauver({"fichier": "vol.json"})
print("Sauvegardes de recette créées", appareil["id"], j.c.mission["contenu"]["titre"])
