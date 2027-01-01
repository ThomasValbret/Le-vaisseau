"""Recette indépendante S4. Depuis la racine testée avec PYTHONPATH=$PWD."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from chantier import identifiants as IDS, interface, personnes, personnalites as PN
from chantier import quarts, sante, temoignages as TEM, horloge
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def lire(jeu):
    c = jeu.c
    return (interface.ecran_dossier(c, "Lin"),
            str(PartieHybride(c, jeu=jeu).dossier("Lin")), str(jeu.etat()))


def visible(jeu, document, admission):
    c = jeu.c
    avant = horloge.instant(c)
    donnees = document["donnees"]
    texte = donnees["texte"]
    vues = lire(jeu)
    assert "AVIS_ACTUEL_NON_DIVULGUE" not in str(vues)
    assert (texte in vues[0]) == admission and (texte in vues[1]) == admission
    assert TEM.documents_prives(c, "confidences") == ([document] if admission else [])
    if admission:
        etat = jeu.agir({"type": "archives", "service": "confidences",
                         "capitaine": c.capitaine["nom"], "a": 1})
        assert etat["refus"] is None and texte in str(etat["archives"]["contenu"])
        jeu._ligne({"ligne": "archives confidences 1"})
        assert texte in str(jeu.console)
    else:
        assert texte not in str(vues)
        assert not jeu.etat()["archives"] and texte not in str(jeu.console)
    assert horloge.instant(c) == avant


def sauvegarder(jeu, chemin):
    resultat = jeu.agir({"type": "sauver", "fichier": str(chemin)})
    assert resultat["refus"] is None and chemin.is_file()


def etape(d, phase):
    preuve = d / "temoin.json"
    if phase == "origine":
        c = Carriere(10)
        fiche = c.equipage["Lin"]
        _, episode = next(PN.souvenirs(fiche))
        assert episode["lecture"] not in interface.ecran_dossier(c, "Lin")
        assert not personnes.decouvrir(c, "Lin", "parcours", "Maud", observation_officier=True)
        assert not TEM.documents_prives(c, "confidences")
        texte = personnes.decouvrir(c, "Lin", "parcours")
        doc, = TEM.documents_prives(c, "confidences")
        assert texte and doc["date"] == horloge.instant(c)
        assert IDS.personne(c, "Lin") in doc["reference"]
        episode["lecture"] = "AVIS_ACTUEL_NON_DIVULGUE"
        preuve.write_text(json.dumps([doc, IDS.personne(c), IDS.personne(c, "Lin")]))
        jeu = Jeu(carriere=c)
        visible(jeu, doc, True)
        sauvegarder(jeu, d / "origine.json")
    else:
        doc, titulaire, auteur = json.loads(preuve.read_text())
        precedent = "origine" if phase in ("releve", "vacance") else phase.removeprefix("apres-")
        jeu = Jeu(fichier=d / (precedent + ".json"))
        c = jeu.c
        if phase in ("releve", "vacance"):
            assert IDS.personne(c) == titulaire and IDS.personne(c, "Lin") == auteur
            assert next(PN.souvenirs(c.equipage["Lin"]))[1]["lecture"] == "AVIS_ACTUEL_NON_DIVULGUE"
            if phase == "vacance":
                depart = jeu.agir({"type": "ligne", "ligne": "partir"})
                assert c.mission and depart["refus"] is None, depart["refus"]
            visible(jeu, doc, True)
            if phase == "releve":
                c.succeder("Tomas", "Relève de recette")
                quarts.accorder_effectif(c)
                assert c.capitaine["nom"] == "Tomas"
            else:
                for n in (c.capitaine["nom"], *c.equipage):
                    sante.declarer_deces(c, n, "Vacance de recette")
                quarts._constater_deces(c)
                quarts.accorder_effectif(c)
        if phase.endswith("releve"):
            assert IDS.personne(c) != titulaire and IDS.personne(c, "Lin") == auteur
            visible(jeu, doc, False)
        else:
            etat = jeu.etat()
            assert not etat["commandement_disponible"] and etat["archives"] is None
            assert doc["donnees"]["texte"] not in str(etat) and not jeu.console
            assert jeu.agir({"type": "archives", "service": "confidences",
                             "capitaine": c.capitaine["nom"], "a": 1})["refus"]
        assert TEM.documents(c, "confidences", doc["destinataire"]) == [doc]
        if phase in ("releve", "vacance"):
            sauvegarder(jeu, d / (phase + ".json"))
    print(phase, "OK", doc["reference"], doc["date"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Réactiver les assertions Python.")
    if len(sys.argv) > 1:
        etape(Path(sys.argv[1]), sys.argv[2])
    else:
        with tempfile.TemporaryDirectory() as dossier:
            for phase in ("origine", "releve", "apres-releve", "vacance", "apres-vacance"):
                subprocess.run([sys.executable, __file__, dossier, phase], check=True)
