import json
import unittest

from chantier.vaisseau import Vaisseau
from vaisseau.jeu import Jeu

from .aide import chantier_libre


def ouvrir(quoi="chantier"):
    j = Jeu()
    j.c.credits = 5000
    return j, j.agir({"type": "quai", "faire": "montrer", "quoi": quoi})


class Chantier(unittest.TestCase):
    def setUp(self):
        chantier_libre(self)

    def test_un_rectangle_se_pose_se_voit_et_se_defait(self):
        j, e = ouvrir()
        credits, plan = e["credits"], len(e["plan"]["tuiles"])
        e = j.agir({"type": "quai", "faire": "poser", "tuile": "coque", "materiau": "acier", "de": [11, 12], "vers": [5, 8]})
        self.assertIsNone(e["refus"])
        self.assertGreater(len(e["plan"]["tuiles"]), plan)
        self.assertEqual(e["chantier"]["nombre"], 28)       # la coque déjà en place ne se paie pas deux fois
        self.assertTrue(next(b for b in e["chantier"]["bilan"] if b["nom"] == "Masse")["apres"] > next(b for b in e["chantier"]["bilan"] if b["nom"] == "Masse")["avant"])
        e = j.agir({"type": "quai", "faire": "poser", "tuile": "pont", "materiau": "acier", "de": [6, 9], "vers": [10, 11]})
        self.assertTrue(e["chantier"]["problemes"])
        e = j.agir({"type": "quai", "faire": "defaire"})
        self.assertEqual(e["chantier"]["nombre"], 28)
        e = j.agir({"type": "quai", "faire": "annuler"})
        self.assertEqual((e["chantier"]["nombre"], len(e["plan"]["tuiles"])), (0, plan))
        self.assertLessEqual(e["credits"], credits)
        json.dumps(e)

    def test_ce_qui_est_impossible_ne_change_rien(self):
        j, _ = ouvrir()
        avant = json.dumps(j.c.exporter(), sort_keys=True)
        for d in ({"faire": "poser", "tuile": "pont", "de": [0, 0], "vers": [99, 0]}, {"faire": "poser", "tuile": "couchette", "de": [0, 0], "vers": [0, 0]}, {"faire": "poser", "tuile": "rien", "de": [5, 5], "vers": [5, 5]},
                  {"faire": "poser", "tuile": "pont", "de": [True, 0], "vers": [0, 0]}, {"faire": "retirer", "de": [0, 0], "vers": [0, 0]}, {"faire": "defaire"}, {"faire": "danser", "de": [5, 5], "vers": [5, 5]}, {"faire": "montrer", "quoi": "xyz"}):
            self.assertTrue(j.agir({"type": "quai", **d})["refus"], d)
        self.assertEqual(json.dumps(j.c.exporter(), sort_keys=True), avant)

    def test_le_plan_du_chantier_disparait_en_route(self):
        j, _ = ouvrir()
        j.agir({"type": "ligne", "ligne": "partir"})
        self.assertIsNone(j.etat()["vitrine"])
        self.assertTrue(j.agir({"type": "quai", "faire": "montrer", "quoi": "chantier"})["refus"])


class Flotte(unittest.TestCase):
    def test_on_regarde_le_plan_d_un_vaisseau_sans_quitter_le_sien(self):
        j, e = ouvrir("flotte")
        offre = e["flotte"]["offres"][0]
        self.assertTrue(offre["manque"])
        e = j.agir({"type": "quai", "faire": "montrer", "quoi": offre["cle"]})
        self.assertNotEqual(e["plan"], j.c.vaisseau.exporter())
        Vaisseau.importer(e["plan"])
        e = j.agir({"type": "quai", "faire": "montrer", "quoi": "flotte"})
        self.assertEqual(json.dumps(e["plan"]), json.dumps(j.c.vaisseau.exporter()))
