"""Fin du trajet dans l'enveloppe du port, sans seconde de commande ajoutée."""
import unittest

from chantier import bord3d as B3, detours as DT, horloge as H, quarts as Q
from chantier.carriere import Carriere
from tests.test_stabilisation_quai import reprendre


def positionner(c, distance=0., vitesse=0.):
    s = c.vie["solaire"]
    p, v = B3._port(c, "Lune", s["jour0"] + s["secondes"] / H.JOUR)
    p[0] += distance
    v[0] += vitesse
    s.update(position=p, vitesse=v)
    c.bord3d.vol.position = tuple(p)
    c.bord3d.vol._vitesse(tuple(v))


class AmarrageReglement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        # Préparer le rendez-vous final sans jouer les neuf jours du trajet.
        positionner(c)
        assert B3.au_port(c)
        Q._arriver(c)
        assert c.etape()["moment"] == "arrivee"
        cls.source = c

    def test_sans_reponse_pas_de_reglement(self):
        c = reprendre(self.source)
        avant = c.service, c.credits
        Q.avancer_secondes(c, 1, attendre_decision=False)
        self.assertIsNotNone(c.etape())
        self.assertEqual((c.service, c.credits), avant)
        self.assertIsNone(DT.port_amarrage(c))

    def test_meme_instant_apres_reglement_et_reprise(self):
        for numero in (2, 3):
            with self.subTest(choix=numero):
                c = reprendre(self.source)
                debut = H.instant(c)
                c.choisir(numero)
                self.assertIsNone(c.mission)
                regle = c.service, c.credits
                for bord in (c, reprendre(c)):
                    self.assertEqual(H.instant(bord), debut)
                    self.assertEqual(DT.port_amarrage(bord), "Lune")
                    self.assertFalse(bord.vie["solaire"].get("vol_solaire"))
                    self.assertEqual(tuple(bord.vie["solaire"]["position"]), bord.bord3d.vol.position)
                    Q.avancer_secondes(bord, 1)
                    self.assertEqual((bord.service, bord.credits), regle)
                    self.assertEqual(DT.port_amarrage(bord), "Lune")

    def test_rendez_vous_perdu_avant_reglement(self):
        for distance, vitesse in ((0., 2.1), (B3.RAYON_PORT + 1, 0.)):
            with self.subTest(distance=distance, vitesse=vitesse):
                c = reprendre(self.source)
                positionner(c, distance, vitesse)
                self.assertFalse(B3.au_port(c))
                avant = c.credits
                c.choisir(2)
                self.assertIsNone(DT.port_amarrage(c))
                self.assertIsNotNone(c.mission)
                self.assertTrue(c.vie["quarts"]["voyage"])
                self.assertEqual(c.credits, avant)
