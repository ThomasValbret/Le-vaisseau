"""Équipements réels, assistance et environnement : essais isolés."""
import unittest
from types import SimpleNamespace
from chantier import medecine_bord as MB, physiologie as PH, sante as SA
from chantier.spatial3d import Plan3D, Cellule

def bord():
    c = SimpleNamespace(vie={}, graine=13, jour=1,
                        vaisseau=SimpleNamespace(tuiles=lambda: [((1,2), {"type":"ventilation_medicale","etat":1000})]))
    for n in ("A","B"):
        SA.initialiser(c,n)
    return c

class Equipements(unittest.TestCase):
    def test_un_ventilateur_un_patient(self):
        c = bord()
        self.assertIsNotNone(MB.reserver(c,"ventilation_medicale","A",60,mode="respiratoire",effet=900))
        self.assertFalse(MB.disponible(c,"ventilation_medicale","B"))
        self.assertIsNone(MB.reserver(c,"ventilation_medicale","B",60,mode="respiratoire",effet=900))
        self.assertTrue(MB.disponible(c,"ventilation_medicale","A"))

    def test_panne_arrete_assistance(self):
        c = bord()
        SA.neurologique(c,"A","ischemie",0,region="tronc_cerebral",gravite=900)
        MB.reserver(c,"ventilation_medicale","A",60,mode="respiratoire",effet=900)
        SA.assistance(c,"A","respiratoire",0,effet=900)
        c.vaisseau.tuiles = lambda: []
        MB.actualiser(c)
        self.assertEqual(c.vie["medical_appareils"],{})
        self.assertFalse(SA._actif(SA.corps(c,"A")["supports"]["respiratoire"],0))

    def test_occupation_relache_si_guéri(self):
        c = bord()
        MB.reserver(c,"ventilation_medicale","A",60,mode="respiratoire",effet=900)
        MB.actualiser(c)
        self.assertTrue(MB.disponible(c,"ventilation_medicale","B"))

class Environnement(unittest.TestCase):
    def test_blindage_reel(self):
        plan = Plan3D()
        plan.cases[(0,0,0)] = Cellule()
        plan.cases[(1,0,0)] = Cellule(blindage_kg=400.)
        m = PH.blindage_directionnel(plan,(0,0,0))
        self.assertEqual(len(m),6)
        self.assertGreater(max(m),0)
        self.assertEqual(min(m),0)

    def test_azote_tissulaire_reagit_a_exposition(self):
        c = bord()
        p = SA.corps(c,"A")
        PH.pression(c,"A",p,101325,azote_pa=80000)
        PH.pression(c,"A",p,50000,minutes=60,azote_pa=35000)
        self.assertLess(p["azote_tissulaire_pa"],80000)
        self.assertGreater(p["charge_decompression"],0)

    def test_chaleur_effort_et_soif(self):
        a,b = {},{"soif":2.}
        PH.temperature(a,36.,120)
        PH.temperature(b,36.,120,effort=1.)
        self.assertGreater(b["temperature_centrale"],a["temperature_centrale"])
