"""Un même moteur qui sait brûler un autre ergol que celui de sa fiche : de l'hydrogène soufflé dans les éclats de fission."""

import unittest
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import interface as UI
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier.carriere import Carriere
from tests.aide import officiers


def navire(jour=60, procede="hydrogene"):
    """La Parole, des moteurs à fragments à la place des ioniques et de l'hydrogène à la place du gaz."""
    c, gaz = officiers(Carriere("a")), 2
    c.jour = jour
    c.vaisseau.procedes["moteur_fragments"] = procede
    for (x, *_), t in list(c.vaisseau.tuiles()):
        if t["type"] == "moteur_magnetoplasma":   # une colonne sur deux, des deux côtés de l'axe : il faut évacuer leur chaleur
            t["type"] = "radiateur" if min(x, 19 - x) % 2 else "moteur_fragments"
        elif t["type"] == "reservoir_gaz":
            if gaz:
                gaz -= 1   # pour les tuyères à gaz froid
            else:
                t["type"] = "reservoir_hydrogene"
    return c


def vers(c, de, a):
    return {**c.mission_suivante(), "de": de, "vers": a, "etapes": []}


class Plans(unittest.TestCase):
    def fragments(self, c, a="Mars"):
        return {p["allure"]: p for p in PR.plans(c, vers(c, "Lune", a)) if p["moteur"] == "fragments"}

    def test_l_hydrogene_ouvre_la_route(self):
        """Les éclats seuls poussent mille fois trop peu ; avec l'hydrogène du bord, Mars est à portée."""
        p = self.fragments(navire())["continue"]
        self.assertIsNone(p["refus"])
        self.assertEqual(set(p["tonnes"]), {"hydrogene"})
        self.assertGreater(p["debit"], 50)
        self.assertLess(p["jet"], 0.1)
        self.assertIn("hydrogène", UI._vol(p))

    def test_un_procede_a_un_seul_ergol_ne_change_pas(self):
        for p in self.fragments(navire(procede="poussiere")).values():
            self.assertNotIn("usage", p)

    def test_un_seul_plan_par_allure(self):
        c = navire()
        cles = [(p["moteur"], p["allure"]) for p in PR.plans(c, vers(c, "Lune", "Mars"))]
        self.assertEqual(len(cles), len(set(cles)))


class Vol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = navire()
        Q.activer(c)
        mi = vers(c, "Terre", "Lune")
        with patch.object(type(c), "mission_suivante", lambda _: mi):
            c.voler("fragments", "continue")
            c.partir()
        B3.ouvrir(c)
        cls.pleins = dict(c.bord3d.vol.ergols)
        cls.plan = c.mission["plan"]
        B3.avancer(c, 360)
        cls.partie = c.exporter()

    def setUp(self):
        self.c = Carriere.importer(self.partie)
        B3.ouvrir(self.c)

    def test_seul_l_hydrogene_brule(self):
        ergols = self.c.bord3d.vol.ergols
        self.assertLess(ergols["hydrogene"], self.pleins["hydrogene"])
        self.assertEqual(ergols["moteur_fragments"], self.pleins["moteur_fragments"])

    def test_le_bord_pousse_comme_le_plan_le_dit(self):
        B3._garder_appoint(self.c)   # au retour d'une sauvegarde, le moteur chimique n'est pas encore mis de côté
        self.assertAlmostEqual(B3.acceleration_disponible(self.c), self.plan["acceleration"], delta=0.12 * self.plan["acceleration"])

    def test_la_suite_du_voyage_garde_l_ergol(self):
        p = next(p for p in PR.suites(self.c) if p["moteur"] == "fragments" and not p["refus"])
        self.assertEqual(set(p["tonnes"]), {"hydrogene"})
        self.assertEqual(PR.usage_du_vol(self.c, self.c.mission["plan"])["carburant"], "hydrogene")

    def test_on_arrive(self):
        for _ in range(24 * 4):
            B3.avancer(self.c, 60)
            if B3.au_port(self.c):
                break
        self.assertTrue(B3.au_port(self.c))
        brule = (self.pleins["hydrogene"] - self.c.bord3d.vol.ergols["hydrogene"]) / 1000
        self.assertAlmostEqual(brule, self.plan["tonnes"]["hydrogene"], delta=0.35 * self.plan["tonnes"]["hydrogene"])


if __name__ == "__main__":
    unittest.main()
