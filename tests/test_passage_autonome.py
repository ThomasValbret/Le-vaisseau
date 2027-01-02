"""Une porte fermée n'est ni un mur ni une ouverture permanente pour le feu."""
import unittest
from chantier import bord3d as B3, quarts as Q
from vaisseau.jeu import Jeu


class Passage(unittest.TestCase):
    def setUp(self):
        self.c = c = Jeu().c
        self.sim = s = c.bord3d
        self.plan = plan = Q.Plan(c)
        plan.marcheur = c.capitaine["nom"]
        self.g = c.vie["quarts"]["gens"][plan.marcheur]
        for porte, ouverte in s.portes.items():
            case = c.cases_chantier[porte]
            if ouverte and case in plan.sol and s.plan.cases[porte].type == "porte":
                voisins = [v for v in plan.voisines(case) if v in plan.sol and B3.case_volume(c, v) not in s.portes]
                if voisins:
                    self.porte, self.but, self.ici = porte, case, voisins[0]
                    self.g.update(case=list(self.ici), chemin=[], trace=[])
                    s.porte(porte, False)
                    break
        else:
            self.fail("Aucune porte de coursive accessible")

    def test_le_plan_ne_manipule_rien_le_marcheur_ouvre_sur_place(self):
        self.assertNotIn(self.but, B3.pas_volume(self.c, self.ici))
        self.assertEqual(self.plan.chemin(self.ici, [self.but]), [self.but])
        self.assertFalse(Q._aller(self.plan, self.g, {self.but}, secondes=1))
        self.assertFalse(self.sim.portes[self.porte])
        self.assertEqual(tuple(self.g["case"]), self.ici)
        self.assertTrue(Q._aller(self.plan, self.g, {self.but}, secondes=60))
        self.assertTrue(self.sim.portes[self.porte])
        self.assertEqual(self.g["trace"], [list(self.but)])
        self.assertIn(self.but, B3.pas_volume(self.c, self.ici))

    def test_meme_ouverture_en_pas_agrege(self):
        self.assertTrue(Q._aller(self.plan, self.g, {self.but}, secondes=3600))
        self.assertTrue(self.sim.portes[self.porte])
        self.assertEqual(tuple(self.g["case"]), self.but)

    def test_verrou_sur_le_trajet_memorise(self):
        self.g["chemin"] = [list(self.but)]
        self.sim.gaz[self.porte] = (0., 0., 0.)
        self.sim.en_tenue = frozenset([self.plan.marcheur])
        with self.assertRaises(ValueError):
            self.sim.porte(self.porte, True)
        self.assertFalse(Q._aller(self.plan, self.g, {self.but}, secondes=3600))
        self.assertFalse(self.sim.portes[self.porte])
        self.assertEqual(tuple(self.g["case"]), self.ici)
