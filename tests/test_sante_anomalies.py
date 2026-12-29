"""Reproductions des anomalies observées en playtest, sans changer les anciens essais."""
import unittest
from types import SimpleNamespace
from chantier import sante as S,hygiene as H,sommeil as SOM
from chantier import personnes as PE

class Anomalies(unittest.TestCase):
    def bord(self):
        c=SimpleNamespace(graine="audit-regression",vie={},jour=1)
        S.initialiser(c,"A")
        return c
    def test_coupure_cicatrisee(self):
        c=self.bord();p=S.corps(c,"A")
        l=S.traumatisme(c,"A","main_gauche","tranchant",5,"derme",0)
        S.avancer(c,1440)
        self.assertTrue(l["ferme"])
        self.assertEqual(l["contamination"],0)
        self.assertEqual(S.debit_sanguin(c,"A"),{"externe":0.,"interne":0.})
        avant=p["sang_ml"]
        S.avancer(c,1440)
        self.assertGreaterEqual(p["sang_ml"],avant)
    def test_mort_sans_capacites(self):
        c=self.bord();S.declarer_deces(c,"A","essai")
        self.assertTrue(all(v==0 for v in S.capacites(c,"A").values()))
    def test_salete_sans_agent(self):
        c=self.bord();H.exposition(c,"A",1e9)
        H.journee(c,1)
        self.assertFalse(S.corps(c,"A")["infections"])
    def test_norovirus_non_septique(self):
        c=self.bord();p=S.corps(c,"A")
        i=S.infecter(c,"A","norovirus",300,0)
        S.avancer(c,1440)
        self.assertFalse(p["decede"])
        self.assertGreater(p.get("soif",0),0)
        S.avancer(c,3*1440)
        self.assertFalse(p["decede"])
        self.assertTrue(i["resolue"])
    def test_sommeil_individuel(self):
        p={"profil_sommeil":{"besoin_heures":9.}}
        for d in range(14):
            SOM.rattraper(p,360+d*1440,360+(d+1)*1440,heures=SOM.duree_planifiee(p,8.,libre=True))
        self.assertLess(p["sommeil"]["dette"],2.)
    def test_contagiosite_distincte_de_gravite(self):
        doses={"contact":500.}
        self.assertGreater(H.risque_exposition("norovirus",doses,1.,1000),H.risque_exposition("bacterie",doses,1.,1000))
        self.assertEqual(H.risque_exposition("norovirus",{},1.,1000),0.)
        self.assertLess(S.AGENTS["norovirus"]["inflammation_systemique"],1.)
    def test_selection_initiale(self):
        c=SimpleNamespace(graine="audit-selection")
        n=2000
        malades=sum(bool(PE._naitre(c,"Recrue "+str(i),{"specialite":"navigation","competence":500})["sante"]) for i in range(n))
        self.assertLess(malades,n*.01)

    def test_journee_jouee_sans_rencontre(self):
        from unittest.mock import patch
        from chantier.carriere import Carriere
        from chantier import familles as F, besoins as B
        c=Carriere("rencontres-test")
        a,b=sorted(c.equipage)[:2]
        c.vie["quarts"]={"jour_rencontres":c.jour-1,"rencontres":{}}
        with patch.object(B,"_lire",return_value={"couples":[[a,b]]}), patch.object(F,"accord") as accord:
            F.intimite(c)
            accord.assert_not_called()

    def test_sommeil_fraction_minute_sans_dette(self):
        p={"profil_sommeil":{"besoin_heures":8.317}}
        for d in range(90):
            SOM.rattraper(p,d*1440,(d+1)*1440,phase_cible=0,heures=SOM.duree_planifiee(p,8.))
        self.assertLess(p["sommeil"]["dette"],.02)

    def test_pas_de_reinfection_immediate_meme_episode(self):
        c=self.bord();p=S.corps(c,"A")
        i=S.infecter(c,"A","norovirus",300,0)
        S.avancer(c,4*1440)
        self.assertTrue(i["resolue"])
        self.assertTrue(H.infection_deja_couverte(p,"norovirus"))
        self.assertFalse(H.infection_deja_couverte(p,"salmonella"))
        p["minute"]=i["minute_resolution"]+30*1440
        self.assertFalse(H.infection_deja_couverte(p,"norovirus"))
