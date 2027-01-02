"""Un ordre d'accostage ne solde ni les travaux ni une décision en attente."""
from copy import deepcopy
import unittest

from chantier import bord3d as B3, detours as DT, horloge as H, quarts as Q
from chantier.missions import MISSIONS
from chantier.vaisseau import Interdit
from tests.test_escale_lunaire import approche
from tests.test_stabilisation_quai import reprendre
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def facade(c):
    return PartieHybride(c, jeu=Jeu(carriere=c))


def bilan(c):
    return (H.instant(c), c.service, c.credits, deepcopy(c.mission),
            deepcopy(c.vie["quarts"]["voyage"]), deepcopy(c.vie["solaire"]))


class Accoster(unittest.TestCase):
    def test_travaux_en_cours_intacts(self):
        c = approche(0, 0)
        Q.avancer_secondes(c, 60)
        for copie in (c, reprendre(c)):
            with self.subTest(reprise=copie is not c):
                p = facade(copie)
                avant = bilan(copie)
                self.assertTrue(DT.amarre(copie))
                p.accoster()
                self.assertEqual(bilan(copie), avant)
                self.assertEqual(DT.port_amarrage(copie), "Lune")

    def test_declencher_les_travaux_une_fois(self):
        c = approche(0, 0)
        p = facade(c)
        avant = H.instant(c), c.service, c.credits
        p.accoster()
        self.assertEqual((H.instant(c), c.service, c.credits), avant)
        self.assertEqual(DT.port_amarrage(c), "Lune")
        s = c.vie["solaire"]
        self.assertEqual(s["escale"] - s["secondes"], 7 * H.JOUR)
        self.assertNotIn("quai", s)
        avant = bilan(c)
        p.accoster()
        self.assertEqual(bilan(c), avant)

    def test_attendre_le_choix(self):
        c = approche(0, 0)
        c.mission["contenu"]["etapes"] = list(MISSIONS[0]["etapes"])
        c.vie["quarts"]["voyage"]["fini"] = False
        c._parvenir()
        for copie in (c, reprendre(c)):
            with self.subTest(reprise=copie is not c):
                p = facade(copie)
                self.assertTrue(B3.au_port(copie))
                self.assertIsNotNone(copie.etape())
                avant = bilan(copie)
                with self.assertRaises(Interdit):
                    p.accoster()
                self.assertEqual(bilan(copie), avant)
                self.assertIsNone(DT.port_amarrage(copie))

    def test_hors_enveloppe(self):
        for distance, vitesse in ((1001, 0), (0, 2.1)):
            with self.subTest(distance=distance, vitesse=vitesse):
                c = approche(distance, vitesse)
                p = facade(c)
                avant = bilan(c)
                with self.assertRaises(ValueError):
                    p.accoster()
                self.assertEqual(bilan(c), avant)

    def test_sans_travaux_reglement_unique(self):
        c = approche(0, 0)
        c.vie["solaire"].pop("quai")
        p = facade(c)
        temps, credits = H.instant(c), c.credits
        p.accoster()
        self.assertIsNone(c.mission)
        self.assertEqual(DT.port_amarrage(c), "Lune")
        self.assertEqual((H.instant(c), c.credits), (temps, credits + 600))
        avant = bilan(c)
        p.accoster()
        self.assertEqual(bilan(c), avant)
