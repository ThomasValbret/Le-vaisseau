"""Une intervention nécessite du temps et un soignant auprès du patient."""
import unittest
from types import SimpleNamespace
from chantier import medecine_bord as MB, sante as SA

def bord():
    c=SimpleNamespace(graine=19,jour=1,vie={"quarts":{"gens":{"A":{"case":[0,0]},"M":{"case":[0,1],"ordre":{"quoi":"soigner","cible":"A"}}}}},vaisseau=SimpleNamespace(tuiles=lambda:[((0,0),{"type":"bloc_medical","etat":1000})]))
    for n in ("A","M"):
        SA.initialiser(c,n)
    return c

class Procedures(unittest.TestCase):
    def test_chirurgie_non_instantanee(self):
        c=bord()
        l=SA.traumatisme(c,"A","abdomen","tranchant",800,"organe",0)
        uid=MB.procedure(c,"bloc_medical","A","M","chirurgie",800,l["id"])
        self.assertIsNotNone(uid)
        self.assertFalse(l["chirurgie"])
        p=SA.corps(c,"A")
        p["minute"]=15
        MB.actualiser(c)
        self.assertFalse(l["chirurgie"])
        p["minute"]=75
        MB.actualiser(c)
        self.assertTrue(l["chirurgie"])
        self.assertEqual(MB.en_cours(c,"M"),uid)
        p["minute"]=105
        MB.actualiser(c)
        self.assertIsNone(MB.en_cours(c,"M"))
    def test_coupure_annule_acte_non_realise(self):
        c=bord()
        l=SA.traumatisme(c,"A","abdomen","tranchant",800,"organe",0)
        MB.procedure(c,"bloc_medical","A","M","chirurgie",800,l["id"])
        c.vaisseau.tuiles=lambda:[]
        MB.actualiser(c)
        self.assertFalse(l["chirurgie"])
        self.assertIsNone(MB.en_cours(c,"M"))
