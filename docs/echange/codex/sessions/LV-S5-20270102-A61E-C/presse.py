"""Préparer un dossier d'étude, avec les deux savoirs du test S6 de la fiche."""
from pathlib import Path
import sys

from chantier import amenagement
from technologies.bord import COMPRISE
from vaisseau.jeu import Jeu


def preparer(fichier):
    if fichier.exists():
        raise FileExistsError(fichier)
    jeu = Jeu(graine="parole")
    for savoir in ("tri_alliages", "matricage_froid"):
        jeu.c.bord._savoir(savoir, COMPRISE, ["Maud"])
    jeu._sauver({"fichier": fichier})
    relu = Jeu(fichier)
    assert "presse_reprise" in amenagement.catalogue(relu.c)
    choix = next(m for m in relu._amenagements()["choix"] if m["id"] == "presse_reprise")
    print(choix["nom"], choix["refus"], choix["technique"])


if __name__ == "__main__":
    preparer(Path(sys.argv[1]))
