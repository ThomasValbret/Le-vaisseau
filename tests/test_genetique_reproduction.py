import unittest
from unittest.mock import patch
from chantier import familles as F, genetique as G, endocrinologie as E, sante as S
from chantier.carriere import Carriere

class Reproduction(unittest.TestCase):
    def setUp(self):
        self.c=Carriere("reproduction-detail")
        self.a,self.b=sorted(self.c.equipage)[:2]
        for n,t in ((self.a,"ovocytaire"),(self.b,"spermatique")):
            self.c.equipage[n].update(type_reproductif=t,naissance=self.c.annee()-25)
            S.initialiser(self.c,n,0)
        self.r,self.s=F.profil(self.c,self.a),F.profil(self.c,self.b)
    def test_hormones(self):
        r=self.r;ov=r["cycle"]-14
        r["origine"]=self.c.jour
        h=E.calculer(self.c,self.a,r,None,25)
        self.c.jour+=ov
        milieu=E.calculer(self.c,self.a,r,None,25)
        self.assertGreater(milieu["lh"],h["lh"])
        self.assertEqual(E.calculer(self.c,self.a,r,None,55)["phase"],"menopause")
        self.assertTrue(F.debut_grossesse(self.c,self.a,self.b))
        self.c.jour+=50
        h=F.hormones(self.c,self.a,r)
        self.assertGreater(h["hcg"],0)
        self.assertLess(h["fsh"],.1)
    def test_monozygotes(self):
        with patch.object(F,"_u",return_value=.001):
            f=F.creer_foetus(self.c,"test",self.a,self.b,self.r,self.s)
        self.assertEqual(len(f),2)
        self.assertEqual(f[0]["genome"],f[1]["genome"])
        self.assertIsNot(f[0]["genome"],f[1]["genome"])
        self.assertEqual(f[0]["zygote"],f[1]["zygote"])
    def test_dizygotes(self):
        with patch.object(F,"probabilites_multiples",return_value={"monozygotes":.004,"dizygotes":.01,"triples":.0001,"quadruples":.000001}),patch.object(F,"_u",return_value=.008):
            f=F.creer_foetus(self.c,"test",self.a,self.b,self.r,self.s)
        self.assertEqual(len(f),2)
        self.assertNotEqual(f[0]["zygote"],f[1]["zygote"])
        self.assertNotEqual(f[0]["placenta"],f[1]["placenta"])
    def test_triples_naissance(self):
        with patch.object(F,"probabilites_multiples",return_value={"monozygotes":.004,"dizygotes":.0051,"triples":.0001,"quadruples":.000001}),patch.object(F,"_u",return_value=.00005):
            self.assertTrue(F.debut_grossesse(self.c,self.a,self.b))
        g=F.etat(self.c)["grossesses"][self.a]
        self.assertEqual(len(g["foetus"]),3)
        self.c.jour=g["terme"]
        F.naissance(self.c,g)
        self.assertEqual(len(F.presents(self.c)),3)
        self.assertEqual(len({n for n in F.presents(self.c)}),3)
    def test_alleles_et_mutations(self):
        a,b=self.r["genome"],self.s["genome"]
        a["variants"]["CFTR"]=[1,1];b["variants"]["CFTR"]=[1,1]
        a["variants"]["MT_ND"]=[1];b["variants"]["MT_ND"]=[0]
        g=G.transmettre(self.c,a,b,"zygote",25,25)
        self.assertTrue(G.expression(g,"CFTR"))
        self.assertEqual(g["variants"]["MT_ND"],[1])
        self.assertGreater(g["mutations"]["ponctuelles"],0)
        for k,ps in g["loci"].items():
            for i,v in enumerate(ps):
                self.assertIn(v[0],a["loci"][k][i]);self.assertIn(v[1],b["loci"][k][i])
        p=S.corps(self.c,self.a);p["genome"]=g
        G.manifestations(self.c,self.a,p,25);G.manifestations(self.c,self.a,p,25)
        self.assertEqual(sum(m["type"]=="mucoviscidose" for m in p["maladies"]),1)
    def test_calibration(self):
        p=F.probabilites_multiples(25,{"loci":{}})
        self.assertAlmostEqual(p["monozygotes"],.004)
        self.assertAlmostEqual(p["dizygotes"],.0051)
        self.assertLess(p["triples"],p["dizygotes"])
    def test_distribution_nominale(self):
        from random import Random
        rng=Random(123);n=200000
        p=F.probabilites_multiples(25,{"loci":{}})
        mz=dz=0
        for _ in range(n):
            z=F.tirer_zygotie(p,rng.random(),rng.random())
            mz+=z==[0,0];dz+=z==[0,1]
        self.assertLess(abs(mz/n-.004),.0008)
        self.assertLess(abs(dz/n-.0051),.0008)
    def test_perte_partielle(self):
        with patch.object(F,"_u",return_value=.001):
            self.assertTrue(F.debut_grossesse(self.c,self.a,self.b))
        g=F.etat(self.c)["grossesses"][self.a]
        self.assertEqual(len(g["foetus"]),2)
        g["foetus"][0]["vivant"]=False
        self.c.jour=g["terme"]
        F.naissance(self.c,g)
        self.assertEqual(len(F.presents(self.c)),1)
