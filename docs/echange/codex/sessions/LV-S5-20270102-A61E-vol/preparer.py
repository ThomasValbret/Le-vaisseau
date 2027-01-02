"""Créer un départ de recette dans un dossier vide."""
from pathlib import Path

from chantier import horloge as H
from vaisseau.jeu import Jeu

if Path("depart.json").exists():
    raise FileExistsError("Utiliser un dossier vierge.")
jeu = Jeu("depart.json")
r = jeu.agir({"type": "ligne", "ligne": "partir"})
assert not r["refus"] and r["mission"] and r["sauvegarde_disponible"]
assert r["mission"]["titre"] == "Première parole" and H.instant(jeu.c) == 21600
jeu._sauver({})
print(H.instant(jeu.c), r["mission"]["titre"], r["organisation"].get("arrivee"))
