"""Contrôle isolé avec le lecteur S3. Les deux fichiers sont des parties de test neuves."""
from pathlib import Path
import json
import sys

from chantier import dossiers, horloge, personnes, temoignages
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu


def preuve(sortie):
    sortie.mkdir(exist_ok=True, parents=True)
    jeu = Jeu(carriere=Carriere(10))
    c = jeu.c
    avant = horloge.instant(c)
    assert not temoignages.documents_prives(c, "confidences")
    texte = personnes.decouvrir(c, "Lin", "parcours")
    assert texte and texte in [x["texte"] for x in dossiers.lisible(c, "Lin")["decouvert"]]
    docs = temoignages.documents_prives(c, "confidences")
    assert len(docs) == 1 and docs[0]["date"] == avant
    jeu._sauver({"fichier": sortie / "titulaire.json"})
    assert temoignages.documents_prives(c, "confidences") == docs
    c.succeder("Tomas", "retraite")
    jeu._sauver({"fichier": sortie / "releve.json"})
    for nom, titulaire in (("titulaire", True), ("releve", False)):
        j = Jeu(sortie / (nom + ".json"))
        decouvertes = dossiers.lisible(j.c, "Lin")["decouvert"]
        assert (texte in [x["texte"] for x in decouvertes]) == titulaire
        assert bool(temoignages.documents_prives(j.c, "confidences")) == titulaire
        j._archives({"capitaine":j.c.capitaine["nom"], "service":"confidences"})
        assert j._archives_vue["total"] == int(titulaire)
        assert not any(cle in json.dumps(decouvertes) for cle in ('"personnalite"', '"contextes"', '"influences"'))
        print(nom, horloge.instant(j.c), j._archives_vue["total"])


if __name__ == "__main__":
    preuve(Path(sys.argv[1]))
