import json
import unittest

from chantier import bord3d as B3
from chantier import flotte as F
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.vaisseau import Vaisseau
from vaisseau.jeu import Jeu

from .aide import chantier_libre, module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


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

    def test_estimer_ne_change_pas_la_partie(self):
        j, _ = ouvrir()
        j.agir({"type": "quai", "faire": "poser", "tuile": "coque", "materiau": "acier", "de": [11, 12], "vers": [5, 8]})
        avant = json.dumps(j.c.exporter(), sort_keys=True)
        volume = (j.c.bord3d.vol.temps, dict(j.c.bord3d.vol.ergols), dict(j.c.bord3d.gaz), {n: g.case for n, g in j.c.bord3d.plan.gens.items()})
        jours = j.c.estimer()
        self.assertGreater(jours, 0)
        self.assertEqual(json.dumps(j.c.exporter(), sort_keys=True), avant)
        self.assertEqual((j.c.bord3d.vol.temps, dict(j.c.bord3d.vol.ergols), dict(j.c.bord3d.gaz), {n: g.case for n, g in j.c.bord3d.plan.gens.items()}), volume)

    def test_pose_retrait_reparation_et_delai(self):
        j, _ = ouvrir()
        j.c.credits = 10**5
        libre = next(k for k, d in j.c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"])
        couchette = next(k for k, d in j.c.vaisseau.cases.items() if d["equipement"] and d["equipement"]["type"] == "couchette")
        j.c.poser("couchette", [libre])
        j.c.retirer(libre)
        self.assertGreater(j.c.estimer(), 0)
        avant = json.dumps({k: j.c.exporter()[k] for k in ("vaisseau", "stock", "credits", "equipage")}, sort_keys=True)
        j.c.estimer()
        self.assertEqual(json.dumps({k: j.c.exporter()[k] for k in ("vaisseau", "stock", "credits", "equipage")}, sort_keys=True), avant)
        self.assertGreater(j.c.annuler(), 0)
        self.assertEqual(j.c.travaux, [])
        case = (3, 4)
        j.c.vaisseau.cases[case]["structure"]["etat"] = 400
        j.c.reparer()
        j.c.passer(j.c.estimer())
        self.assertEqual(j.c.vaisseau.cases[case]["structure"]["etat"], 1000)
        j.c.vaisseau.retirer(couchette)
        j.c.vie["perdues"] = [[*couchette, "couchette"]]
        j.c.poser("couchette", [couchette])
        j.c.passer(j.c.estimer())
        self.assertEqual(j.c.vaisseau.dessus(couchette)["type"], "couchette")

    def test_une_estimation_a_plusieurs_etages_ne_reconstruit_pas(self):
        c = Carriere()
        c.credits = 10**5
        c.vaisseau, c.modele = F.composer("aviso"), "aviso"
        c.vaisseau.etages = max(c.vaisseau.etages, c.vaisseau.niveaux())
        Q.activer(c)
        B3.ouvrir(c)
        libre = next(k for k, d in c.vaisseau.cases.items() if len(k) == 3 and d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"])
        c.poser("couchette", [libre])
        avant = json.dumps(c.exporter(), sort_keys=True)
        cases = set(c.bord3d.plan.cases)
        self.assertGreater(c.estimer(), 0)
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)
        self.assertEqual(set(c.bord3d.plan.cases), cases)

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
        from chantier import cameras as CAM
        brut = j.c.vaisseau.exporter()
        self.assertEqual(e["plan"], CAM.plan_connu(j.c, brut))
        # Même installation, mais pas de rendement révélé hors observation.
        self.assertEqual([(t["x"], t["y"], t.get("z"), t["type"]) for t in e["plan"]["tuiles"]],
                         [(t["x"], t["y"], t.get("z"), t["type"]) for t in brut["tuiles"]])
        self.assertTrue(any(t["etat"] is None for t in e["plan"]["tuiles"]))
        self.assertEqual(j.c.vaisseau.exporter(), brut)
