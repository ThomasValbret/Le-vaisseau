"""Ouvrir dans un autre processus la copie sauvegardée par liaison.cjs."""
import json
import sys
from pathlib import Path

from vaisseau.jeu import Jeu

fichier = Path(sys.argv[1])
avant = fichier.read_bytes()
partie = Jeu(fichier)
etat = partie.etat()
assert etat["instant"] == 21600 and etat["mission"]
gens = partie.c.vie["quarts"]["gens"]
demandes = []
for nom, g in gens.items():
    ordres = [g["ordre"], *g["file"], *(m["ordre"] for m in g["messages"])]
    for ordre in ordres:
        if ordre and ordre.get("rapport") == "machines":
            demandes.append((nom, ordre["quoi"], ordre["cible"], ordre["destinataire_id"]))
capitaine = partie.c.capitaine
assert demandes == [("Lin", "parler", capitaine["nom"], capitaine["personne_id"])]
assert json.loads(avant)["vie"]["quarts"]["gens"]["Lin"]["ordre"] == gens["Lin"]["ordre"]
assert fichier.read_bytes() == avant
print("Reprise à", etat["instant"], "s. Une seule demande aux machines, Lin vers le capitaine.")
