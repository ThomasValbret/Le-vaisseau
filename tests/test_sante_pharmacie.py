"""Stocks réellement différenciés : ne pas consommer une autre famille."""
import unittest
from types import SimpleNamespace
from chantier import medecine_bord as MB, sante as SA, objets_bord as OB
from objets.physique import physique

class Pharmacie(unittest.TestCase):
    def setUp(self):
        self.c=SimpleNamespace(vie={"quarts":{}},graine=17,jour=1)
        SA.initialiser(self.c,"A")
    def test_stock_specifique_et_kit_ancien(self):
        i=SA.infecter(self.c,"A","bacterie",100,0)
        OB.poser(self.c,"antibiotiques",1,(0,0))
        OB.poser(self.c,"medicaments",1,(0,0))
        doses=MB.Doses(self.c,True)
        self.assertTrue(doses.administrer("A",i["id"],"antibiotique",0,effet=700))
        self.assertEqual(OB.nombre(self.c,"antibiotiques"),0)
        self.assertEqual(OB.nombre(self.c,"medicaments"),1)
    def test_mauvaise_famille_portee(self):
        i=SA.infecter(self.c,"A","bacterie",100,0)
        g={"porte":{"objet":"antiviraux","nombre":1,"etat":1000}}
        self.assertFalse(MB.Doses(self.c,True,porteur=g).administrer("A",i["id"],"antibiotique",0,effet=700))
        self.assertEqual(g["porte"]["nombre"],1)
    def test_catalogue_physique(self):
        for objet in MB.PHARMACIE.values():
            self.assertIsNotNone(physique(objet))
    def test_appareil_lointain_non_accessible(self):
        self.c.vaisseau=SimpleNamespace(tuiles=lambda:[((4,4),{"type":"ventilation_medicale","etat":1000})])
        self.c.vie["quarts"]["gens"]={"A":{"case":[0,0]}}
        self.assertFalse(MB.disponible(self.c,"ventilation_medicale","A"))
        self.c.vie["quarts"]["gens"]["A"]["case"]=[4,3]
        self.assertTrue(MB.disponible(self.c,"ventilation_medicale","A"))
