"""L'effort entamé sur un pas ne finance pas une autre marche."""
from unittest import TestCase

from chantier import quarts as Q
from tests.test_stabilisation_quai import amarrer, reprendre


class ReliquatMarche(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = amarrer()

    def test_ancien_chemin_vide_ne_paie_pas_le_suivant(self):
        c = reprendre(self.source)
        g = c.vie["quarts"]["gens"]["Maud"]
        plan = Q.Plan(c)
        plan.marcheur = "Maud"
        ici = tuple(g["case"])
        but = max(plan.ilot(ici), key=lambda k: (Q.ecart(ici, k), k))
        self.assertNotEqual(ici, but)
        g.update(chemin=[], trace=[], reste_marche=335.2)
        for bord in (c, reprendre(c)):
            p = Q.Plan(bord)
            p.marcheur = "Maud"
            personne = bord.vie["quarts"]["gens"]["Maud"]
            self.assertFalse(Q._aller(p, personne, {but}, secondes=1))
            self.assertEqual(tuple(personne["case"]), ici)
            self.assertEqual(personne["trace"], [])
            self.assertGreater(personne["reste_marche"], 0)
            self.assertLess(personne["reste_marche"], 1)

    def test_pas_entame_conserve_apres_reprise(self):
        c = reprendre(self.source)
        plan = Q.Plan(c)
        plan.marcheur = "Maud"
        g = c.vie["quarts"]["gens"]["Maud"]
        premiere = next(iter(plan.voisines(tuple(g["case"]))))
        g.update(chemin=[], trace=[], reste_marche=0)
        self.assertFalse(Q._aller(plan, g, {premiere}, secondes=1))
        acquis = g["reste_marche"]
        self.assertGreater(acquis, 0)
        c = reprendre(c)
        plan = Q.Plan(c)
        plan.marcheur = "Maud"
        g = c.vie["quarts"]["gens"]["Maud"]
        Q._aller(plan, g, {premiere}, secondes=1)
        self.assertAlmostEqual(g["reste_marche"], 2 * acquis)
        self.assertTrue(Q._aller(plan, g, {premiere}, secondes=60))
        self.assertEqual(g["reste_marche"], 0)
