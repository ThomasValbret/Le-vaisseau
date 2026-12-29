"""Premiers raccords P1 : indices du jeu, pas de validation clinique."""
import unittest
from types import SimpleNamespace
from chantier import sante as S, immunologie as IM, pharmacologie as PK, metabolisme as M, medecine_bord as MB

class P1(unittest.TestCase):
    def bord(self):
        c=SimpleNamespace(graine="p1",vie={},jour=1)
        return c,S.initialiser(c,"A")
    def test_infections_localisees(self):
        for a in ("salmonella","campylobacter","shigella"):
            c,p=self.bord()
            i=S.infecter(c,"A",a,250,0)
            S.avancer(c,1440)
            self.assertFalse(p["decede"])
            self.assertLess(S._inflammation(p),1000)
            self.assertGreater(i["reponse_adaptative"],0)
            S.avancer(c,9*1440)
            self.assertFalse(p["decede"])
            self.assertTrue(i["resolue"],a)
    def test_indication_non_automatique(self):
        c,p=self.bord()
        i=S.infecter(c,"A","salmonella",250,0)
        self.assertFalse(IM.indication_antimicrobienne(p,i,S.AGENTS[i["agent"]]))
        p["soif"]=2.5
        self.assertTrue(IM.indication_antimicrobienne(p,i,S.AGENTS[i["agent"]]))
    def test_memoire_specifique(self):
        c,p=self.bord()
        p["infections"].append(dict(agent="norovirus",resolue=True,minute_resolution=0))
        self.assertEqual(IM.protection(p,"norovirus",S.AGENTS,1440),1.)
        self.assertEqual(IM.protection(p,"salmonella",S.AGENTS,1440),0.)
        self.assertEqual(IM.protection(p,"norovirus",S.AGENTS,30*1440),0.)
    def test_clairance_medicamenteuse(self):
        c,p=self.bord()
        a=PK.administrer(p,None,"analgesie",0,180,800);b=dict(a)
        for _ in range(600):
            PK.avancer(a,1.,1.)
            PK.avancer(b,.2,.2)
        self.assertGreater(b["concentration"],a["concentration"])
        self.assertGreater(PK.administrer(p,b,"analgesie",600,180,800)["concentration"],b["concentration"])
    def test_lesion_renale_modifie_clairance(self):
        c,p=self.bord()
        avant=S._effets_contexte(p)["clairance_renale"]
        S.traumatisme(c,"A","rein_gauche","contondant",500,"organe",0)
        self.assertLess(S._effets_contexte(p)["clairance_renale"],avant)
    def test_sang_et_globules_distincts(self):
        c,p=self.bord()
        M.perte_sang(p,p["sang_total_ml"]*.2)
        p["sang_ml"]*=.8
        self.assertAlmostEqual(M.transport(p),1.)
        p["sang_ml"]=p["sang_total_ml"]
        self.assertAlmostEqual(M.transport(p),.8)
        M.avancer(p,1.,1.)
        self.assertGreater(M.transport(p),.8)
        self.assertLess(M.transport(p),1.)
    def test_orientation_sans_diagnostic_cache(self):
        a=MB.orientation_clinique({"etat":"conscient","symptomes":["diarrhee"]})
        self.assertTrue(a["precautions_contact"])
        self.assertIn("syndrome_digestif",a["hypotheses"])
        self.assertNotIn("norovirus",str(a))
