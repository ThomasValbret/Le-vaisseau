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

    def test_preparer_sommeil_ne_prend_pas_travail(self):
        from chantier import sommeil as SOM
        self.assertTrue(SOM.preparer_coucher(55,10,lambda t:"libre" if t<60 else "dormir"))
        self.assertFalse(SOM.preparer_coucher(55,10,lambda t:"travailler" if t<60 else "dormir"))
    def test_transfusion_stock_et_phase(self):
        from tests.test_sante_procedures import bord
        from chantier import hematologie as H, objets_bord as OB
        c=bord();p=S.corps(c,"A");p["groupe_sanguin"]="A+"
        p["sang_ml"]*=.65
        p["suivi_medical"]={"groupe_confirme":{"groupe":"A+","minute":0}}
        OB.poser(c,"sang_b_pos",1,(0,0))
        OB.poser(c,"sang_a_pos",1,(0,0))
        self.assertFalse(H.compatible("B+","A+"))
        self.assertFalse(H.compatible("A+","A-"))
        self.assertTrue(H.compatible("O-","A+"))
        self.assertEqual(MB.choix_stock(c,"A"),"sang_a_pos")
        avant=p["sang_ml"]
        self.assertTrue(MB.debut_transfusion(c,"A","M",MB.Doses(c,True),800))
        self.assertEqual(OB.nombre(c,"sang_a_pos"),0)
        self.assertEqual(OB.nombre(c,"sang_b_pos"),1)
        p["minute"]=10;MB.actualiser(c)
        self.assertEqual(p["sang_ml"],avant)
        p["minute"]=40;MB.actualiser(c)
        self.assertGreater(p["sang_ml"],avant)
        self.assertEqual(len([j for j in p["journal"] if j["type"]=="transfusion"]),1)
        p["minute"]=55;MB.actualiser(c)
        self.assertIsNone(MB.en_cours(c,"M"))
    def test_poche_inconnue_ne_peut_pas_remplacer_sang(self):
        from tests.test_sante_procedures import bord
        from chantier import objets_bord as OB
        c=bord();p=S.corps(c,"A")
        p["groupe_sanguin"]="O-";p["sang_ml"]*=.65
        OB.poser(c,"medicaments",1,(0,0))
        OB.poser(c,"sang",1,(0,0))
        self.assertFalse(MB.debut_transfusion(c,"A","M",MB.Doses(c,True),800))
        self.assertEqual(OB.nombre(c,"sang"),1)
    def test_groupage_attend_machine(self):
        from tests.test_sante_procedures import bord
        c=bord();p=S.corps(c,"A")
        p["groupe_sanguin"]="O-";p["sang_ml"]*=.65
        self.assertIsNone(MB.demander_groupage(c,"A"))
        c.vaisseau.tuiles=lambda:[((0,0),{"type":"analyse_medicale","etat":1000})]
        self.assertTrue(MB.demander_groupage(c,"A"))
        self.assertNotIn("groupe_confirme",p.get("suivi_medical",{}))
        p["minute"]=15;MB.actualiser(c)
        self.assertEqual(p["suivi_medical"]["groupe_confirme"]["groupe"],"O-")

    def test_vaccin_reel_delai_et_refus(self):
        from tests.test_sante_procedures import bord
        from chantier import objets_bord as OB
        c=bord();p=S.corps(c,"A")
        c.equipage={"M":{"specialite":"medecine"}}
        p["suivi_medical"]={"observation":{"etat":"conscient"}}
        OB.poser(c,"vaccin_hepatite_a",1,(0,0))
        self.assertIn("vaccin_hepatite_a",MB.indications(c,"A"))
        p["vaccins_refuses"]=["vaccin_hepatite_a"]
        self.assertNotIn("vaccin_hepatite_a",MB.indications(c,"A"))
        p["vaccins_refuses"]=[]
        self.assertIn("vaccin_hepatite_a",MB.traiter(c,"A",800,True,True,soignant="M"))
        self.assertEqual(OB.nombre(c,"vaccin_hepatite_a"),0)
        self.assertEqual(IM.protection(p,"hepatite_a",S.AGENTS,0),0)
        self.assertGreater(IM.protection(p,"hepatite_a",S.AGENTS,14*1440),0)
        self.assertEqual(IM.protection(p,"hepatite_b",S.AGENTS,14*1440),0)
        self.assertEqual(IM.protection(p,"hepatite_a",S.AGENTS,365*1440),0)
    def test_stock_sanguin_degrade_ignore(self):
        from tests.test_sante_procedures import bord
        from chantier import objets_bord as OB
        c=bord();p=S.corps(c,"A");p["groupe_sanguin"]="A+"
        p["sang_ml"]*=.65
        p["suivi_medical"]={"groupe_confirme":{"groupe":"A+","minute":0}}
        OB.poser(c,"sang_a_pos",1,(0,0),etat_=600)
        self.assertIsNone(MB.choix_stock(c,"A"))
        self.assertFalse(MB.Doses(c,True).disponible("sang_a_pos"))
    def test_prevention_organes_non_satures(self):
        _,p=self.bord()
        d=None
        for n in range(12):
            d=PK.administrer(p,d,"analgesie",n*180,180,800)
            self.assertLess(d["concentration"],1.2)
            for _ in range(180):PK.avancer(d,1.,1.)
    def test_isolement_necessite_cabine_et_acces(self):
        from tests.test_sante_procedures import bord
        from chantier import infirmerie as INF
        c=bord();p=S.corps(c,"A")
        p["suivi_medical"]={"plan_soins":{"precautions_contact":True}}
        c.vie["quarts"]["gens"]["A"]["case"]=[0,0]
        c.vie["quarts"]["gens"]["M"]["case"]=[1,0]
        plan=SimpleNamespace(tuiles={"cabine":[((2,0),{"etat":1000})]},
              air={(2,0)},piece={(0,0):0,(1,0):1,(2,0):2},
              chemin=lambda *a:[(2,0)])
        # Le seul couchage attribué appartient à A ; M ne partage pas la pièce.
        self.assertEqual(INF.cabine_precautions(c,plan,"A"),(2,0))
        plan.piece[(1,0)]=2
        self.assertIsNone(INF.cabine_precautions(c,plan,"A"))
        plan.piece[(1,0)]=1;plan.chemin=lambda *a:None
        self.assertIsNone(INF.cabine_precautions(c,plan,"A"))
