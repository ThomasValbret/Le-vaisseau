"""Voies agrégées, sources et isolation ; aucun agent fictif créé par la pénurie seule."""
import unittest
from types import SimpleNamespace
from chantier import hygiene as HY, sante as SA

def bord():
    c=SimpleNamespace(vie={},graine=11,jour=1)
    for n in ("A","B"):
        SA.initialiser(c,n)
    return c

class Voies(unittest.TestCase):
    def test_aliment_agent_compatible(self):
        c=bord()
        HY.etat(c)["locaux"]["0,0"]={"charge":20.,"agents":{"norovirus":200.,"virus":100.}}
        HY.aliment(c,"B",(0,0))
        v=HY.etat(c)["doses_voies"]["B"]
        self.assertIn("aliment",v["norovirus"])
        self.assertNotIn("virus",v)
    def test_instrument_et_sterilisation(self):
        c=bord()
        SA.infecter(c,"A","hepatite_b",300,0)
        HY.instrument(c,"bloc","A")
        HY.instrument(c,"bloc","B")
        v=HY.etat(c)["doses_voies"]["B"]["hepatite_b"]["instrument"]
        self.assertGreater(v,0)
        HY.instrument(c,"bloc","B",sterile=True)
        self.assertEqual(HY.etat(c)["doses_voies"]["B"]["hepatite_b"]["instrument"],v)
    def test_eau_source_reelle_et_traitement(self):
        c=bord()
        HY.eau_journee(c,{},100,10,10,100,0)
        self.assertFalse(HY.etat(c)["eau"]["propre"])
        SA.infecter(c,"A","salmonella",200,0)
        HY.eau_journee(c,{},100,10,10,100,0)
        self.assertGreater(HY.etat(c)["eau"]["propre"]["salmonella"],0)
        HY.eau_journee(c,{},100,10,10,100,0)
        self.assertGreater(HY.etat(c)["doses_voies"]["B"]["salmonella"]["eau"],0)
    def test_air_partage_sans_contact(self):
        c=bord()
        SA.infecter(c,"A","virus",300,0)
        c.bord3d=SimpleNamespace(plan=SimpleNamespace(gens={"A":SimpleNamespace(case=(0,0,0)),"B":SimpleNamespace(case=(1,0,0))}),zones=[[(0,0,0),(1,0,0)]],zone_case={(0,0,0):0,(1,0,0):0},machines={},fuites={},en_tenue=set())
        HY.pas(c,{"A":{"case":(0,0,0)},"B":{"case":(1,0,0)}},10)
        self.assertGreater(HY.etat(c)["doses_voies"]["B"]["virus"]["air"],0)
