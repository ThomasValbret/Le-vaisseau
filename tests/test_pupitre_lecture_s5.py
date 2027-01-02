"""Projection de la lecture de Première parole dans l'état commun des clients."""
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from chantier import horloge as H, interface as I, lecture_pallas as LEC
from tests.test_lecture_pallas import rendez_vous
from vaisseau.jeu import Jeu


class PupitreLecture(unittest.TestCase):
    def test_consulter_reprendre_et_finir(self):
        j = Jeu(carriere=rendez_vous())
        t, credits = H.instant(j.c), j.c.credits
        vue = j.etat()
        self.assertNotIn("lecture_restante", vue["mission"])
        self.assertNotIn("lecture des noms en cours", I.ecran_etat(j.c))
        debut = j.agir({"type": "ligne", "ligne": "1"})
        self.assertIsNone(debut["refus"])
        self.assertEqual(debut["mission"]["lecture_restante"], LEC.DUREE)
        self.assertNotIn("lecture_pallas", debut["mission"])
        self.assertIn("Lecture des noms en cours.", debut["console"][-1])
        self.assertNotIn("En route.", debut["console"][-1])
        self.assertIn("lecture des noms en cours", I.ecran_etat(j.c))
        journal = deepcopy(j.c.vie.get("journal_recu"))
        for _ in range(2):
            vue = j.etat()
            self.assertEqual(vue["instant"], t)
            self.assertEqual(vue["mission"]["lecture_restante"], LEC.reste(j.c))
            self.assertIsNone(vue.get("decision"))
            self.assertIsNone(vue.get("port"))
        self.assertEqual(j.c.vie.get("journal_recu"), journal)
        avant = j.avancer_secondes(LEC.DUREE - 1)
        self.assertEqual(avant["mission"]["lecture_restante"], 1)
        self.assertEqual(j.c.credits, credits)
        with tempfile.TemporaryDirectory() as d:
            fichier = Path(d) / "lecture.json"
            self.assertIsNone(j.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
            j = Jeu(fichier)
            self.assertEqual(j.etat()["mission"]["lecture_restante"], 1)
            fin = j.avancer_secondes(1)
            self.assertEqual(fin["instant"], t + LEC.DUREE)
            self.assertIsNone(fin.get("mission"))
            self.assertEqual(j.c.credits, credits + 600)
            j.avancer_secondes(1)
            self.assertEqual(j.c.credits, credits + 600)
            self.assertEqual(j.c.drapeaux.count("parole_tenue"), 1)

    def test_releve_avant_actualisation(self):
        j = Jeu(carriere=rendez_vous())
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "1"})["refus"])
        ancien = j.c.capitaine["nom"]
        j.c.succeder(j.c.successeur(), "Relève de recette")
        self.assertTrue(j.commandement_disponible)
        self.assertIsNotNone(LEC.reste(j.c))
        avant = deepcopy(j.c.vie["quarts"]["gens"])
        self.assertIn(ancien, avant)
        vue = j.etat()
        self.assertNotIn("lecture_restante", vue["mission"])
        self.assertNotIn(ancien, [g["nom"] for g in vue["gens"]])
        self.assertIn(vue["capitaine"], [g["nom"] for g in vue["gens"]])
        self.assertEqual(avant, j.c.vie["quarts"]["gens"])
        self.assertNotIn("lecture des noms en cours", I.ecran_etat(j.c))
        self.assertNotIn("lecture_restante", j.avancer_secondes(1)["mission"])
        self.assertNotIn("parole_tenue", j.c.drapeaux)
