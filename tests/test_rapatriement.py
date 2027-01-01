"""Réconciliation santé/Claude : vrais raccords, sans remplacer le vaisseau initial."""
import json
import unittest
from copy import deepcopy

from chantier import infirmerie as INF
from chantier import medecine_bord as MB
from chantier import quarts as Q
from chantier import sante as SA
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu


class Rapatriement(unittest.TestCase):
    def test_commandement_et_medical_gardent_leurs_actions(self):
        j = Jeu(accueil=False)
        e = j.etat()
        self.assertIn("postes", e)
        self.assertIsNone(e["medical"]["source"])
        self.assertEqual(e["infirmerie"]["patients"], [])
        e = j.agir({"type": "alentours", "ouvrir": True})
        self.assertIsNone(e["refus"])
        self.assertTrue(j.pres)
        e = j.agir({"type": "medical", "action": "rapport"})
        self.assertIsNone(e["refus"])
        self.assertTrue(e["medical"]["source"])
        self.assertIn("postes", e)
        self.assertTrue(j.pres)

    def test_exercice_medical_a_un_corps_un_examen_et_une_source(self):
        for graine in ("parole", "7", "suite"):
            with self.subTest(graine=graine):
                j = Jeu(accueil=True)
                e = j.agir({"type": "partie", "faire": "scenario", "scenario": "medical", "graine": graine})
                self.assertIsNone(e["refus"])
                r = e["medical"]
                self.assertEqual(j.c.equipage[r["source"]]["specialite"], "medecine")
                self.assertEqual(len(r["infirmerie"]["patients"]), 1)
                patient = r["infirmerie"]["patients"][0]["nom"]
                corps = SA.corps(j.c, patient)
                self.assertTrue(corps["lesions"])
                self.assertTrue(corps["diagnostics"])
                self.assertIn("rapport_patient", corps["suivi_medical"])
                self.assertTrue(SA._conf(j.c)["consentements"][patient]["commandement"])
                self.assertTrue(any("transmis" in texte and patient in texte for _, texte in j.c.journal))
                repris = Carriere.importer(json.loads(json.dumps(j.c.exporter())))
                self.assertEqual(MB.vue_bord(repris), r)

    def test_rapport_de_scenario_ne_s_actualise_pas_en_lisant(self):
        j = Jeu(accueil=True)
        e = j.agir({"type": "partie", "faire": "scenario", "scenario": "medical"})
        ancien = deepcopy(e["medical"])
        patient = ancien["infirmerie"]["patients"][0]["nom"]
        corps = SA.corps(j.c, patient)
        SA.traumatisme(j.c, patient, "jambe_gauche", "contondant", 500, "muscle", int(corps["minute"]))
        INF.placer(j.c, Q.Plan(j.c))
        INF.soigner(j.c, ancien["source"], patient, medicament=False)
        self.assertEqual(MB.vue_bord(j.c), ancien)
        self.assertEqual(j.etat()["medical"], ancien)

    def test_partie_ordinare_ne_recoit_pas_le_rapport_du_scenario(self):
        j = Jeu(accueil=True)
        j.agir({"type": "partie", "faire": "scenario", "scenario": "medical"})
        e = j.agir({"type": "partie", "faire": "nouvelle", "graine": "parole"})
        self.assertIsNone(e["medical"]["source"])
        self.assertEqual(e["infirmerie"]["patients"], [])
        self.assertEqual(e["medical"]["diagnostics"], {})
