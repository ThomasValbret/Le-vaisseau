"""Régressions du lot 7 : objets, surveillance et réparation continue."""
import copy
import unittest
from chantier import infirmerie as INF, medecine_bord as MB, quarts as Q, sante as SA
from chantier import objets_bord as OB
from chantier.carriere import Carriere
from .aide import module_ancien_vaisseau
setUpModule = module_ancien_vaisseau

class Soins(unittest.TestCase):
    def setUp(self):
        self.c = Carriere()
        Q.activer(self.c)
        Q.accepter(self.c)
        self.medecin = next(n for n, f in self.c.equipage.items() if f["specialite"] == "medecine")
        self.patient = next(n for n in self.c.equipage if n != self.medecin)
        self.g = self.c.vie["quarts"]["gens"][self.medecin]
        self.p = SA.corps(self.c, self.patient)

    def infection(self):
        i = SA.infecter(self.c, self.patient, "bacterie", 100, self.p["minute"])
        SA.diagnostiquer(self.c, self.patient, i["id"], self.p["minute"], competence=1000, materiel=1000)
        return i

    def test_derniere_dose_portee_sans_stock(self):
        i = self.infection()
        OB.consommer(self.c, "medicaments", OB.nombre(self.c, "medicaments"))
        self.g["porte"] = {"objet":"medicaments", "nombre":1, "etat":1000}
        INF.soigner(self.c, self.medecin, self.patient, True, porteur=self.g)
        self.assertIsNotNone(i["traitement"])
        self.assertIsNone(self.g["porte"])
        self.assertEqual(OB.nombre(self.c, "medicaments"), 0)

    def test_traitement_actif_ne_consomme_pas_une_autre_dose(self):
        i = self.infection()
        stock = OB.nombre(self.c, "medicaments")
        self.g["porte"] = {"objet":"medicaments", "nombre":2, "etat":1000}
        INF.soigner(self.c, self.medecin, self.patient, True, porteur=self.g)
        premier = copy.deepcopy(i["traitement"])
        self.assertEqual(self.g["porte"]["nombre"], 1)
        INF.soigner(self.c, self.medecin, self.patient, True, porteur=self.g)
        self.assertEqual(self.g["porte"]["nombre"], 1)
        self.assertEqual(i["traitement"], premier)
        self.assertEqual(OB.nombre(self.c, "medicaments"), stock)

    def test_pas_de_dose_magique_dans_le_stock(self):
        i = self.infection()
        stock = OB.nombre(self.c, "medicaments")
        self.g["porte"] = None
        INF.soigner(self.c, self.medecin, self.patient, True, porteur=self.g)
        self.assertIsNone(i["traitement"])
        self.assertEqual(OB.nombre(self.c, "medicaments"), stock)

    def test_acte_refuse_ne_consomme_pas(self):
        i = self.infection()
        self.g["porte"] = {"objet":"medicaments", "nombre":1, "etat":1000}
        doses = MB.Doses(self.c, True, porteur=self.g)
        self.assertFalse(doses.administrer(self.patient, i["id"], "antifongique", self.p["minute"], effet=500))
        self.assertEqual(self.g["porte"]["nombre"], 1)
        self.assertIsNone(i["traitement"])

    def test_depistage_sans_alitement(self):
        maladie = SA.maladie(self.c, self.patient, "alzheimer", 1, self.p["minute"])
        self.assertFalse(INF.malade(self.c, self.patient))
        self.assertNotIn(self.patient, INF.a_soigner(self.c, self.medecin))
        self.p["minute"] = self.p["minute_arrivee"] + INF.DEPISTAGE
        self.assertIn(self.patient, INF.a_soigner(self.c, self.medecin))
        INF.soigner(self.c, self.medecin, self.patient, False, porteur=self.g)
        self.assertGreater(self.p["diagnostics"][maladie["id"]]["essais"], 0)
        self.assertNotIn(self.patient, INF.a_soigner(self.c, self.medecin))

    def test_aggravation_deja_vu_aujourdhui(self):
        INF.soigner(self.c, self.medecin, self.patient, False, porteur=self.g)
        SA.traumatisme(self.c, self.patient, "bras_gauche", "tranchant", 900, "muscle", self.p["minute"])
        self.assertEqual(INF.priorite(self.c, self.patient), 0)
        self.assertIn(self.patient, INF.a_soigner(self.c, self.medecin))
        self.g["ordre"] = {"quoi":"soigner", "cible":self.patient}
        self.assertNotIn(self.patient, INF.a_soigner(self.c))

    def test_cicatrisation_ne_saute_pas_les_degats(self):
        l = SA.traumatisme(self.c, self.patient, "bras_gauche", "contondant", 400, "muscle", self.p["minute"])
        avant = copy.deepcopy(l["tissus"])
        SA.assister_cicatrisation(self.c, self.patient, 50)
        self.assertEqual(l["tissus"], avant)
        SA.avancer(self.c, 60)
        self.assertLess(l["tissus"]["muscle"]["vivant"], avant["muscle"]["vivant"])
        self.assertEqual(l["tissus"]["muscle"]["necrose"], avant["muscle"]["necrose"])

    def test_lit_assigne_pas_encore_occupe(self):
        SA.blesser_jours(self.c, self.patient, 5)
        INF.placer(self.c, Q.Plan(self.c))
        patient = self.c.vie["quarts"]["gens"][self.patient]
        patient["soin"].update(ou="lit", case=[999,999])
        INF.regler_repos(self.c, self.patient, patient)
        self.assertLess(self.p["facteur_repos"], .9)
        patient["case"] = [999,999]
        INF.regler_repos(self.c, self.patient, patient)
        self.assertGreaterEqual(self.p["facteur_repos"], .95)
