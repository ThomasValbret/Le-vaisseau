"""K0 — les confidences appartiennent à celui qui les a entendues."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import personnes as PE, commandement as COM, service as SE
from chantier import temoignages as TEM, quarts as Q
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu


class Confidences(unittest.TestCase):
    def test_decouverte_privee_et_succession(self):
        c = Carriere("parole")
        nom, suivant = list(c.equipage)[:2]
        texte = PE.decouvrir(c, nom, "religion")
        self.assertTrue(texte)
        self.assertIn(texte, str(c.dossier(nom)["decouvert"]))
        self.assertIn(texte, COM.commande(c, "confidences", []))
        docs = TEM.documents_prives(c, "confidences")
        avant = deepcopy(c.vie)
        c.dossier(nom)
        COM.commande(c, "confidences", [])
        self.assertEqual(c.vie, avant)
        repris = Carriere.importer(c.exporter())
        self.assertEqual(TEM.documents_prives(repris, "confidences"), docs)
        repris.succeder(suivant, "retraite")
        self.assertNotIn(texte, str(repris.dossier(nom)["decouvert"]))
        self.assertEqual(TEM.documents_prives(repris, "confidences"), [])
        self.assertEqual(PE.decouvrir(repris, nom, "religion"), texte)

    def test_plainte_confiee_est_archivee_au_moment_de_l_entretien(self):
        c = Carriere("parole")
        a, v = list(c.equipage)[:2]
        c.equipage[v]["confiance"] = 1000
        SE.etat(c)["tus"].append({"nom": a, "victime": v, "jour": c.jour})
        self.assertEqual(TEM.documents_prives(c, "confidences"), [])
        texte = PE.convoquer(c, v)
        docs = TEM.documents_prives(c, "confidences")
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["donnees"]["texte"], texte)
        self.assertEqual(docs[0]["donnees"]["source"], v)
        self.assertEqual(SE.etat(c)["tus"], [])

    def test_convoquer_avec_quarts_demande_un_entretien_sans_acquisition(self):
        c = Jeu(graine="parole").c
        nom = next(iter(c.equipage))
        with patch.object(Q, "ordonner", return_value=(nom, "messager", 5)) as ordre:
            texte = COM.commande(c, "convoquer", [nom])
        self.assertIn("reste à tenir", texte)
        ordre.assert_called_once_with(c, nom, {"quoi": "parler", "cible": c.capitaine["nom"]})
        self.assertEqual(TEM.documents_prives(c, "confidences"), [])


    def test_terminal_consulte_seulement_les_documents_recus(self):
        j = Jeu(graine="parole")
        c = j.c
        nom = next(iter(c.equipage))
        texte = PE.decouvrir(c, nom, "religion")
        TEM.fait(c, "depeches", "d-test", "secret", {"texte": "NE PAS MONTRER"})
        avant = deepcopy(c.vie)
        j._ligne({"ligne": "archives confidences 1"})
        self.assertIn(texte, str(j.console))
        j._ligne({"ligne": "archives depeches"})
        self.assertNotIn("NE PAS MONTRER", str(j.console))
        self.assertEqual(c.vie, avant)


if __name__ == "__main__":
    unittest.main()
