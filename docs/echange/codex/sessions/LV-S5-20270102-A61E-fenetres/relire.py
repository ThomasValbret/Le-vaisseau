"""Relecture indépendante des deux fichiers de recette après les clics."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from vaisseau.jeu import Jeu


def relire(origine, dossier):
    ancien = origine / "quarantaine.json"
    assert ancien.read_bytes() == (dossier / ancien.name).read_bytes()
    fichier = dossier / "temoin.json"
    avant = json.loads((origine / fichier.name).read_bytes())
    donnees = fichier.read_bytes()
    sauve = json.loads(donnees)
    assert sauve["journal"][:-1] == avant["journal"]
    assert sauve["journal"][-1][1] == "Choix : Continuer à marcher, sans se retourner."
    jeu = Jeu(fichier)
    etat = jeu.etat()
    assert [list(ligne) for ligne in jeu.c.journal] == sauve["journal"]
    assert etat["instant"] == 1123200 and etat["mission"]["titre"] == "Témoin à faire sortir"
    assert not etat.get("decision")
    assert fichier.read_bytes() == donnees
    print("Reprise confirmée", etat["instant"], len(jeu.c.journal), sha256(donnees).hexdigest())


if __name__ == "__main__":
    relire(*map(Path, sys.argv[1:]))
