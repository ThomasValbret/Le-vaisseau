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

    def test_sommeil_dette_et_recuperation(self):
        from chantier import sommeil as SOM
        p = {}
        SOM.avancer(p, 0, 1440, False)
        veille = SOM.charge(p)
        SOM.avancer(p, 1440, 480, True)
        self.assertLess(SOM.charge(p), veille)

    def test_sommeil_blocs_identiques(self):
        from chantier import sommeil as SOM
        a, b = {}, {}
        SOM.avancer(a, 0, 480, True)
        for i in range(0, 480, 30):
            SOM.avancer(b, i, 30, True)
        self.assertEqual(a, b)

    def test_lavage_reduit_souillure(self):
        from chantier import hygiene as HY
        c = partie()
        p = SA.corps(c, "A")
        p["souillure"] = 500
        HY.contact(c, "A", (0,0), 10, lavage=True)
        self.assertLess(p["souillure"], 500)

    def test_temperature_dose_et_recuperation(self):
        c = partie()
        p = SA.corps(c, "A")
        PH.temperature(p, -10, 180)
        self.assertLess(p["temperature_centrale"], 35)
        self.assertLess(PH.facteurs(p)["conscience"], 1)
        PH.temperature(p, 22, 600)
        self.assertGreater(p["temperature_centrale"], 36)
        PH.irradier(p, 12)
        PH.irradier(p, 8)
        self.assertEqual(p["dose_cumulee_mgy"], 20)
        self.assertEqual(PH.facteurs(p)["immunite"], 1)

    def test_neurodegeneration_dans_registre(self):
        c = partie()
        p = SA.corps(c, "A")
        PH.initialiser(p, 70)
        SA.maladie(c, "A", "alzheimer", 500, 0)
        avant = SA.capacites(c, "A")["memoire"]
        SA.avancer(c, 1440)
        self.assertGreater(p["maladies"][0]["gravite"], 500)
        self.assertLessEqual(SA.capacites(c, "A")["memoire"], avant)

    def test_transmission_agregee_agent(self):
        from chantier import hygiene as HY
        c = partie()
        SA.infecter(c, "A", "norovirus", 300, 0)
        HY.contact(c, "A", (0,0), 60)
        self.assertGreater(HY.etat(c)["locaux"]["0,0"]["agents"]["norovirus"], 0)
        HY.contact(c, "A", (0,0), 60, nettoyage=True)
        self.assertLess(HY.etat(c)["locaux"]["0,0"]["agents"]["norovirus"], 48)

    def test_escale_et_recrue_sur_la_meme_horloge(self):
        from chantier.carriere import Carriere
        from chantier import quarts as Q, intendance as INT
        c = Carriere("transition-medicale")
        Q.activer(c)
        nom = next(iter(c.equipage))
        p = SA.corps(c, nom)
        avant = p["minute"]
        c.passer(1)
        self.assertEqual(p["minute"], avant+1440)
        self.assertEqual(p["sommeil"]["dernier"], INT.minute(c))
        fiche = dict(c.equipage[nom])
        c.embaucher("Recrue Test", fiche)
        self.assertEqual(SA.corps(c, "Recrue Test")["minute"], INT.minute(c))
        self.assertEqual(SA.corps(c, nom)["minute"], INT.minute(c))

    def test_succession_garde_corps_existant(self):
        from chantier.carriere import Carriere
        from chantier import quarts as Q
        c = Carriere("transition-succession")
        Q.activer(c)
        ancien = c.capitaine["nom"]
        nom = next(iter(c.equipage))
        corps = SA.corps(c, nom)
        c.succeder(nom, "transition test")
        self.assertEqual(c.capitaine["nom"], nom)
        self.assertIs(SA.corps(c, nom), corps)
        self.assertTrue(SA.corps(c, ancien)["hors_bord"])
