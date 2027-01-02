"""Une fin de commande ne date ni l'amarrage ni la disponibilité du quai."""
import unittest

from chantier import bord3d as B3, detours as DT, horloge as H, quarts as Q
from chantier.carriere import Carriere
from tests.test_trajets import partir


def approche(distance=1006.5, vitesse=0.1):
    """Derniers mètres sur l'erre dans le repère du port, sans propulsion."""
    c = partir()
    s = c.vie["solaire"]
    for phase in ("evasion", "spirale", "plongee"):
        s.pop(phase, None)
    p, v = B3._port(c, "Lune", s["jour0"])
    p[0] += distance
    v[0] -= vitesse
    s.update(entraine=True, coupe=3600, position=p, vitesse=v, quai=7)
    c.bord3d.vol.position = tuple(p)
    c.bord3d.vol._vitesse(tuple(v))
    return c


class EscaleLunaire(unittest.TestCase):
    def test_premiere_minute_de_rendez_vous_et_reprise(self):
        c = approche()
        debut = H.instant(c)
        source = c.exporter()
        Q.avancer(c, 1)
        self.assertFalse(B3.au_port(c))
        self.assertFalse(DT.amarre(c))
        self.assertEqual(c.vie["solaire"]["quai"], 7)
        Q.avancer(c, 1)
        self.assertTrue(B3.au_port(c))
        self.assertTrue(DT.amarre(c))
        fin = debut + 120 + 7 * H.JOUR
        for pas, durees in ((1, (601,)), (10, (600, 1)), (Q.PAS_MAX, (599, 2)), (Q.PAS_MAX, (601,))):
            with self.subTest(pas=pas, durees=durees):
                c = Carriere.importer(source)
                for n in durees:
                    Q.avancer_secondes(c, n, pas)
                    c = Carriere.importer(c.exporter())
                s = c.vie["solaire"]
                self.assertEqual(H.instant(c), debut + 601)
                self.assertTrue(B3.au_port(c))
                self.assertEqual(DT.port_amarrage(c), "Lune")
                self.assertNotIn("quai", s)
                self.assertEqual(H.instant(c) + s["escale"] - s["secondes"], fin)
                DT.retarder(c, 1)
                self.assertEqual(H.instant(c) + s["escale"] - s["secondes"], fin + H.JOUR)

    def test_passage_trop_rapide_ne_commence_pas_les_travaux(self):
        c = approche(500, 3)
        Q.avancer(c, 2, Q.PAS_MAX)
        distance, vitesse, _ = B3._rendez_vous(c)
        self.assertLess(distance, 1000)
        self.assertGreater(vitesse, 2)
        self.assertFalse(DT.amarre(c))
        self.assertEqual(c.vie["solaire"]["quai"], 7)

    def test_derniere_minute_des_travaux_interrompt_la_demande(self):
        c = approche(0, 0)
        s = c.vie["solaire"]
        s.pop("quai")
        s["escale"] = 120
        place, vitesse = B3._port(c, "Lune", s["jour0"] + 120 / H.JOUR)
        debut = H.instant(c)
        source = c.exporter()
        for reprise in (False, True):
            with self.subTest(reprise=reprise):
                c = Carriere.importer(source)
                if reprise:
                    Q.avancer_secondes(c, 119, Q.PAS_MAX)
                    c = Carriere.importer(c.exporter())
                    self.assertTrue(DT.amarre(c))
                    self.assertIsNotNone(c.mission)
                Q.avancer_secondes(c, 600, Q.PAS_MAX)
                self.assertEqual(H.instant(c), debut + 120)
                self.assertFalse(DT.amarre(c))
                self.assertIsNone(c.mission)
                self.assertEqual(c.lieu, "Lune")
                self.assertEqual(c.bord3d.vol.position, tuple(place))
                for mesure, cible in zip(c.bord3d.vol.vitesse, vitesse):
                    self.assertAlmostEqual(mesure, cible)
