import unittest
from unittest.mock import patch
from chantier import enfance as E, familles as F, sante as S, quarts as Q, bord3d as B3
from chantier.carriere import Carriere
class Enfance(unittest.TestCase):
    def setUp(self):
        self.c=Carriere("enfance-spatiale")
        a,b=sorted(self.c.equipage)[:2]
        for n,t in ((a,"ovocytaire"),(b,"spermatique")):
            self.c.equipage[n].update(type_reproductif=t,naissance=self.c.annee()-25)
        Q.activer(self.c)
        with patch.object(F,"probabilites_multiples",return_value={"monozygotes":0,"dizygotes":0,"triples":0,"quadruples":0}):
            self.assertTrue(F.debut_grossesse(self.c,a,b))
        g=F.etat(self.c)["grossesses"][a]
        self.c.jour=g["terme"]
        self.n=F.naissance(self.c,g);self.e=F.enfants(self.c)[self.n]
        B3.ouvrir(self.c)
        B3.synchroniser(self.c)
    def test_projection_physique_et_masse(self):
        sim=self.c.bord3d
        self.assertIn(self.n,sim.plan.gens)
        self.assertNotIn(self.n,self.c.vie["quarts"]["gens"])
        self.assertEqual(sim.plan.masses_personnes[self.n],S.corps(self.c,self.n)["masse_kg"])
        self.assertLess(sim.dependants[self.n][1],1.)
    def test_nourrisson_ne_marche_pas(self):
        ancien=self.e["case"][:]
        E.pas(self.c,Q.Plan(self.c),600,alerte=True)
        self.assertEqual(self.e["case"],ancien)
        self.assertEqual(self.e["activite"],"attend un adulte")
    def test_maturation(self):
        self.assertLess(E.maturation(.5)["mobilite"],E.maturation(5)["mobilite"])
        self.assertEqual(E.profil_age(14),"adolescence")
        self.assertEqual(E.maturation(18),{})
    def test_sommeil_fractionne(self):
        self.assertTrue(E.sommeil(self.c,self.n,self.e,0))
        self.assertFalse(E.sommeil(self.c,self.n,self.e,160))
    def test_visibilite(self):
        self.assertNotIn(self.n,B3.vue(self.c,set(),set())["gens"])
        case=self.c.bord3d.plan.gens[self.n].case
        self.assertTrue(B3.vue(self.c,set(),{case})["gens"][self.n]["dependant"])
