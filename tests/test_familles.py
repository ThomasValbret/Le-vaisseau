import unittest
from copy import deepcopy
from chantier import familles as F,sante as SA,personnes as PE
from chantier.carriere import Carriere
class Familles(unittest.TestCase):
    def setUp(self):
        self.c=Carriere("famille-test")
        self.a,self.b=sorted(self.c.equipage)[:2]
        for n,t in ((self.a,"ovocytaire"),(self.b,"spermatique")):
            f=PE.de(self.c,n);f["type_reproductif"]=t;f["naissance"]=self.c.annee()-25
            SA.initialiser(self.c,n,0)
    def grossesse(self):
        self.assertTrue(F.debut_grossesse(self.c,self.a,self.b))
        return F.etat(self.c)["grossesses"][self.a]
    def _atteindre_naissance(self,g):
        # Le scénario saute jusqu’au terme ; seul le calendrier de carrière
        # autorise ensuite la naissance, jamais une avance du corps seul.
        from chantier import intendance as INT
        self.c.vie["quarts"]={"minute":g["fin_travail"]%1440}
        self.c.jour=g["fin_travail"]//1440+1
        SA.corps(self.c,self.a)["minute"]=INT.minute(self.c)
        F.actualiser_travail(self.c)
        # Les scénarios historiques suivants restent en carrière abstraite.
        self.c.vie.pop("quarts")
    def test_heredite(self):
        a={"abo":["A","O"],"rh":["-","-"],"taille":[.95,1.05]}
        b={"abo":["B","O"],"rh":["+","-"],"taille":[1.,1.]}
        for i in range(20):
            for k,v in F.heriter(self.c,a,b,str(i)).items():
                self.assertIn(v[0],a[k]);self.assertIn(v[1],b[k])
    def test_fertilite_et_anatomie(self):
        self.assertGreater(F.fertilite(self.c,self.a),0)
        SA.amputer(self.c,self.a,"gonades",0,etiologie="traumatisme")
        self.assertEqual(F.fertilite(self.c,self.a),0)
        self.assertFalse(F.debut_grossesse(self.c,self.a,self.b))
    def test_adulte_uniquement(self):
        self.c.equipage[self.a]["naissance"]=self.c.annee()-17
        self.assertFalse(F.debut_grossesse(self.c,self.a,self.b))
    def test_naissance_et_croissance(self):
        g=self.grossesse();self.c.jour=g["terme"];F.gestation(self.c,g)
        self.assertEqual(len(F.presents(self.c)),0)
        self._atteindre_naissance(g)
        F.actualiser_travail(self.c)
        self.assertEqual(len(F.presents(self.c)),1)
        n,e=next(iter(F.presents(self.c).items()));p=SA.corps(self.c,n)
        self.assertEqual(p["age_biologique"],0)
        self.assertNotIn(n,self.c.equipage)
        self.assertEqual(SA.capacites(self.c,n)["reproduction"],0)
        self.assertEqual(self.c.personnes(),len(self.c.equipage)+2)
        m=p["masse_kg"];self.c.jour+=180;F.grandir(self.c,n,e)
        self.assertGreater(p["masse_kg"],m)
        self.assertGreater(e["apprentissage"]["langage"],0)
        self.assertNotIn(self.a,F.etat(self.c)["grossesses"])
        avant=deepcopy(self.c.vie);F.registre(self.c);self.assertEqual(self.c.vie,avant)
    def test_grossesse_privee_et_examen_date(self):
        self.grossesse();self.assertEqual(F.diagnostic(self.c,self.a),[])
        self.c.jour+=30;F.examiner(self.c,self.a,800);d=F.diagnostic(self.c,self.a)
        self.assertTrue(d);self.c.jour+=30;self.assertEqual(F.diagnostic(self.c,self.a),d)
    def test_sauvegarde(self):
        self.grossesse();c=Carriere.importer(self.c.exporter())
        self.assertEqual(c.vie["familles"],self.c.vie["familles"])

    def test_budget_unique(self):
        h=F.temps_libre(self.c,self.a)
        self.assertAlmostEqual(F.prendre_temps(self.c,self.a,h+1),h)
        self.assertEqual(F.prendre_temps(self.c,self.a,1),0)
    def test_refus_intimite(self):
        F.profil(self.c,self.a)["refus"]=True
        self.assertFalse(F.accord(self.c,self.a,self.b))
    def test_engagement_adulte(self):
        from chantier.vaisseau import Interdit
        g=self.grossesse();self.c.jour=g["terme"];F.gestation(self.c,g)
        self._atteindre_naissance(g)
        n,e=next(iter(F.presents(self.c).items()))
        p=SA.corps(self.c,n);genome=deepcopy(e["genome"])
        with self.assertRaises(Interdit):F.engager(self.c,n)
        self.c.jour+=19*366
        p["age_biologique"]=19;p["maturation"]={}
        e["candidature"]="machines";e["apprentissage"]["technique"]=500
        F.engager(self.c,n)
        self.assertIn(n,self.c.equipage)
        self.assertNotIn(n,F.presents(self.c))
        self.assertIs(SA.corps(self.c,n),p)
        self.assertEqual(F.profil(self.c,n)["genome"],genome)
