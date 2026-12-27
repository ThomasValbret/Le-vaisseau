"""Régressions ciblées : mêmes corps, aptitudes et nutrition."""
import unittest
from types import SimpleNamespace
from chantier import sante as SA, aptitudes as AP, physiologie as PH

def partie():
    c = SimpleNamespace(vie={}, graine="sante-integration", jour=1,
                        capitaine={"nom": "C"}, equipage={"A": {}})
    SA.initialiser(c, "A")
    return c

class Integration(unittest.TestCase):
    def test_sequelle_stable_ne_condamne_pas_radio(self):
        c = partie()
        SA.amputer(c, "A", "jambe_gauche", 0)
        SA.amputer(c, "A", "jambe_droite", 0)
        self.assertGreater(AP.facteur(c, "A", "radio"), 0)
        self.assertEqual(AP.facteur(c, "A", "porter"), 0)
        self.assertFalse(AP.repos_necessaire(c, "A"))

    def test_carence_fer_affecte_transport_pas_lesion_fictive(self):
        c = partie()
        p = SA.corps(c, "A")
        PH.nutrition(p, {"fer": 80}, {})
        self.assertLess(PH.facteurs(p)["transport_o2"], 1)
        self.assertFalse(p["lesions"])

    def test_exces_et_reeducation(self):
        c = partie()
        p = SA.corps(c, "A")
        PH.nutrition(p, {}, {"calcium": 80})
        self.assertLess(PH.facteurs(p)["clairance_renale"], 1)
        p["atrophies"]["bras_gauche"] = 100
        PH.rehabiliter(p, "musculaire", 60, 1000)
        self.assertLess(p["atrophies"]["bras_gauche"], 100)

    def test_vieillissement_blocs(self):
        a, b = partie(), partie()
        for c in (a, b):
            PH.initialiser(SA.corps(c, "A"), 70)
        SA.avancer(a, 2880)
        for _ in range(2):
            SA.avancer(b, 1440)
        self.assertEqual(SA.corps(a, "A"), SA.corps(b, "A"))

    def test_absent_non_simule(self):
        c = partie()
        p = SA.corps(c, "A")
        p["hors_bord"] = True
        SA.avancer(c, 50)
        self.assertEqual(p["minute"], 0)

    def test_cle_evenement_par_personne(self):
        c = partie()
        for nom in ("A", "B"):
            SA.evenement(c, nom, "choc", "bras_gauche", "contondant", 100, "muscle", 0)
            SA.evenement(c, nom, "choc", "bras_gauche", "contondant", 100, "muscle", 0)
            self.assertEqual(len(SA.corps(c, nom)["lesions"]), 1)
