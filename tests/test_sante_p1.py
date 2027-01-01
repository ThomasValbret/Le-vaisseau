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

    def test_antibiogramme_snapshot_et_panne(self):
        from tests.test_sante_procedures import bord
        c=bord();p=S.corps(c,"A")
        i=S.infecter(c,"A","bacterie",100,0)
        self.assertIsNone(MB.demander_antibiogramme(c,"A"))
        c.vaisseau.tuiles=lambda:[((0,0),{"type":"analyse_medicale","etat":1000})]
        self.assertIsNone(MB.demander_antibiogramme(c,"A"))
        S.diagnostiquer(c,"A",i["id"],0,competence=1000,materiel=1000)
        i["resistances"]["antibiotique"]=.9
        uid=MB.demander_antibiogramme(c,"A")
        self.assertIsNotNone(uid)
        self.assertFalse(MB.resultats_labo(p))
        i["resistances"]["antibiotique"]=.01
        p["minute"]=30
        self.assertEqual(MB.demander_antibiogramme(c,"A"),uid)
        self.assertIsNone(MB.reserver(c,"analyse_medicale","A",15))
        MB.actualiser(c)
        self.assertFalse(MB.resultats_labo(p))
        p["minute"]=60;MB.actualiser(c)
        mesure=p["suivi_medical"]["antibiogrammes"][i["id"]]
        self.assertEqual(mesure["categorie"],"résistant")
        self.assertEqual(mesure["prelevement"],0)
        self.assertFalse(IM.indication_antimicrobienne(p,i,S.AGENTS[i["agent"]]))
        # Le prochain prélèvement n'est pas magiquement terminé après une panne.
        p["suivi_medical"]["antibiogrammes"]={}
        self.assertIsNotNone(MB.demander_antibiogramme(c,"A"))
        c.vaisseau.tuiles=lambda:[]
        p["minute"]=120;MB.actualiser(c)
        self.assertFalse(p["suivi_medical"]["antibiogrammes"])

    def test_bilan_organes_mesure_differee_confidentielle(self):
        from tests.test_sante_procedures import bord
        from chantier import infirmerie as INF
        c=bord();p=S.corps(c,"A");c.capitaine={"nom":"M"}
        c.vaisseau.tuiles=lambda:[((0,0),{"type":"analyse_medicale","etat":1000})]
        self.assertIsNone(MB.demander_bilan_organes(c,"A",{"etat":"conscient"}))
        p["masse_erythrocytaire"]=.65
        self.assertIsNotNone(MB.demander_bilan_organes(c,"A",{"etat":"conscient","paleur":True}))
        self.assertFalse(MB.resultats_labo(p))
        p["masse_erythrocytaire"]=.9
        p["minute"]=30;MB.actualiser(c)
        self.assertEqual(p["suivi_medical"]["bilan_organes"]["indices"]["globules"],650)
        self.assertIsNone(INF.diagnostics(c,"A"))
        from unittest.mock import patch
        with patch.object(S,"_acces_diagnostics",return_value=True):
            self.assertIn("globules 650/1000",INF.diagnostics(c,"A")[0])

    def test_exposition_cumulee_et_neutralite(self):
        c,p=self.bord()
        self.assertTrue(all(v==1. for v in PK.effets(p).values()))
        i=S.infecter(c,"A","bacterie",100,0)
        i["traitement"]={"type":"antibiotique","concentration":1.}
        j=S.infecter(c,"A","champignon",100,0)
        j["traitement"]={"type":"antifongique","concentration":1.}
        self.assertEqual(PK.concentrations(p),{"antibiotique":1.,"antifongique":1.})
        self.assertLess(PK.effets(p)["digestion"],1.)
        self.assertLess(PK.effets(p)["clairance_renale"],1.)

    def test_urgence_hemorragie_avant_transfusion(self):
        from tests.test_sante_procedures import bord
        from chantier import objets_bord as OB
        c=bord();p=S.corps(c,"A")
        l=S.traumatisme(c,"A","abdomen","tranchant",800,"organe",0)
        S.diagnostiquer(c,"A",l["id"],0,competence=1000,materiel=1000)
        p["groupe_sanguin"]="A+";p["sang_ml"]*=.65
        p["suivi_medical"]={"groupe_confirme":{"groupe":"A+","minute":0}}
        OB.poser(c,"sang_a_pos",1,(0,0))
        actes=MB.traiter(c,"A",800,True,True,soignant="M")
        self.assertIn("chirurgie programmee",actes)
        self.assertEqual(OB.nombre(c,"sang_a_pos"),1)

    def test_metabolisme_sain_neutre(self):
        c,p=self.bord()
        S.avancer(c,30*1440)
        self.assertFalse(M.actif(p))
        self.assertFalse(M.symptomes(p))
        self.assertTrue(all(v==1. for v in M.facteurs(p).values()))
        self.assertFalse(p["decede"])

    def test_desequilibre_hydrique_et_reprise(self):
        c,p=self.bord();p["soif"]=2.
        S.avancer(c,1440)
        avant=p["charge_electrolytique"]
        self.assertGreater(avant,0.)
        S.abreuver(c,"A",1.)
        self.assertEqual(p["soif"],0.)
        S.avancer(c,1440)
        self.assertLess(p["charge_electrolytique"],avant)
        self.assertFalse(p["decede"])

    def test_desequilibre_glycemique_persistant_sans_horloge(self):
        c,p=self.bord();p["nutrition"]=200
        S.avancer(c,1440)
        avant=p["desequilibre_glycemique"]
        self.assertLess(avant,0.)
        # Rétablissement contrôlé des apports, puis intégration des mêmes minutes.
        p["nutrition"]=1000
        S.avancer(c,1440)
        self.assertGreater(p["desequilibre_glycemique"],avant)
        self.assertLess(p["desequilibre_glycemique"],0.)
        self.assertFalse(p["decede"])

    def test_diabete_ne_vaut_pas_hypoglycemie_de_jeune(self):
        c,p=self.bord()
        S.maladie(c,"A","diabete",800,0)
        S.avancer(c,1440)
        self.assertGreater(p["desequilibre_glycemique"],0.)
        self.assertLess(M.facteurs(p)["conscience"],1.)
        self.assertFalse(p["decede"])

    def test_anemie_paleur_apres_recuperation_volume(self):
        c,p=self.bord()
        p["masse_erythrocytaire"]=.65
        self.assertEqual(p["sang_ml"],p["sang_total_ml"])
        self.assertTrue(S.signes(c,"A")["paleur"])
        self.assertFalse(p["maladies"])

    def test_p1_reliquat_medicament_apres_guerison(self):
        c,p=self.bord()
        i=S.infecter(c,"A","bacterie",100,0)
        S.traiter(c,"A",i["id"],"antibiotique",0,duree=1440,effet=800)
        i["charge"]=.001
        S.avancer(c,1)
        self.assertTrue(i["resolue"])
        a=PK.concentrations(p)["antibiotique"]
        self.assertGreater(a,0)
        S.avancer(c,3*1440)
        self.assertLess(PK.concentrations(p).get("antibiotique",0),a)
        self.assertTrue(i["resolue"])

    def test_p1_microbiote_sans_pathogene_ni_horloge(self):
        c,p=self.bord()
        self.assertEqual(IM.facteur_digestif(p),1.)
        self.assertFalse(IM.microbiote_actif(p))
        i=S.infecter(c,"A","bacterie",100,0)
        S.traiter(c,"A",i["id"],"antibiotique",0,duree=1440,effet=800)
        i["charge"]=.001
        S.avancer(c,1440)
        self.assertGreater(p["desequilibre_microbiote"],0.)
        self.assertLess(IM.facteur_digestif(p),1.)
        self.assertEqual(len(p["infections"]),1)
        S.avancer(c,15*1440)
        a=p["desequilibre_microbiote"]
        S.avancer(c,30*1440)
        self.assertLess(p["desequilibre_microbiote"],a)
        self.assertEqual(len(p["infections"]),1)
        self.assertEqual(p["minute"],46*1440)

    def test_p1_transfusion_progressive_interrompue(self):
        from tests.test_sante_procedures import bord
        from chantier import objets_bord as OB
        c=bord();p=S.corps(c,"A");p["groupe_sanguin"]="A+";p["sang_ml"]*=.65
        p["suivi_medical"]={"groupe_confirme":{"groupe":"A+","minute":0}}
        OB.poser(c,"sang_a_pos",1,(0,0))
        v=p["sang_ml"]
        self.assertTrue(MB.debut_transfusion(c,"A","M",MB.Doses(c,True),800))
        p["minute"]=10;MB.actualiser(c)
        self.assertAlmostEqual(p["sang_ml"],v)
        p["minute"]=25;MB.actualiser(c)
        self.assertAlmostEqual(p["sang_ml"],v+125.)
        MB.actualiser(c)
        self.assertAlmostEqual(p["sang_ml"],v+125.)
        c.vaisseau.tuiles=lambda:[]
        p["minute"]=30;MB.actualiser(c)
        self.assertAlmostEqual(p["sang_ml"],v+125.)
        self.assertEqual(OB.nombre(c,"sang_a_pos"),0)
        self.assertEqual([j["volume_jeu_ml"] for j in p["journal"] if j["type"]=="transfusion"],[125.])

    def test_p1_transfusion_sauvee_interruption_et_horloge_commune(self):
        from chantier import horloge as H, objets_bord as OB, quarts as Q
        from chantier.carriere import Carriere

        c = Carriere("p1-transfusion-sauvee")
        Q.activer(c)
        case = Q.Plan(c).libres[0]
        c.vaisseau.placer(case, "bloc_medical", "acier")
        patient, soignante = "Lin", "Awa"
        gens = c.vie["quarts"]["gens"]
        gens[patient]["case"] = list(case)
        gens[soignante]["case"] = list(case)
        ordre = gens[soignante]["ordre"] = {"quoi": "soigner", "cible": patient, "reste": 1}
        corps = S.corps(c, patient)
        corps["groupe_sanguin"] = "A+"
        corps["sang_ml"] *= .65
        corps["suivi_medical"] = {"groupe_confirme": {"groupe": "A+", "minute": corps["minute"]}}
        OB.poser(c, "sang_a_pos", 1, case)
        self.assertTrue(MB.debut_transfusion(c, patient, soignante, MB.Doses(c, True), 800))
        uid = MB.en_cours(c, soignante)
        self.assertIsNotNone(uid)
        ordre["procedure"] = uid
        # Le patient reste au bloc pour vivre la première moitié de l'administration.
        date = H.instant(c)
        corps["minute"] += 25
        c.vie["quarts"]["minute"] += 25
        MB.actualiser(c)
        self.assertEqual(H.instant(c), date + 25 * 60)
        sauve = c.exporter()

        for rattrapage in (False, True):
            with self.subTest(rattrapage=rattrapage):
                reprise = Carriere.importer(sauve)
                corps = S.corps(reprise, patient)
                self.assertEqual(MB.en_cours(reprise, soignante), uid)
                self.assertEqual(OB.nombre(reprise, "sang_a_pos"), 0)
                if rattrapage:
                    S.avancer_jusqua_bord(reprise, corps["minute"] + 60)
                    ordre = reprise.vie["quarts"]["gens"][soignante]["ordre"]
                    self.assertEqual(ordre["issue_procedure"], "interrompue")
                else:
                    reprise.vaisseau.dessus(case)["etat"] = 0
                    depart = H.instant(reprise)
                    pas_physiques = []
                    evenements = Q.avancer_secondes(reprise, 3 * 60, pas=60,
                                                    physique=pas_physiques.append, attendre_decision=False)
                    self.assertEqual(H.instant(reprise), depart + 3 * 60)
                    self.assertEqual(sum(pas_physiques), 3 * 60)
                    self.assertTrue(any("s'est interrompue" in e["texte"] for e in evenements))
                MB.actualiser(reprise)
                self.assertIsNone(MB.en_cours(reprise, soignante))
                self.assertEqual(OB.nombre(reprise, "sang_a_pos"), 0)
                volumes = [j["volume_jeu_ml"] for j in corps["journal"] if j["type"] == "transfusion"]
                self.assertEqual(volumes, [125.])

    def test_p1_procedure_non_ecrasable(self):
        from tests.test_sante_procedures import bord
        c=bord();p=S.corps(c,"A")
        l=S.traumatisme(c,"A","abdomen","tranchant",800,"organe",0)
        uid=MB.procedure(c,"bloc_medical","A","M","chirurgie",800,l["id"])
        self.assertIsNotNone(uid)
        S.initialiser(c,"N")
        c.vie["quarts"]["gens"]["N"]={"case":[0,1],"ordre":{"quoi":"soigner","cible":"A"}}
        p["minute"]=10;MB.actualiser(c)
        self.assertIsNone(MB.procedure(c,"bloc_medical","A","N","chirurgie",800,l["id"]))
        proc=c.vie["medical_appareils"][uid]["procedure"]
        self.assertEqual(proc["soignant"],"M")
        self.assertEqual(proc["reste"],5)

    def test_p1_evacuation_selon_equipement_necessaire(self):
        from tests.test_sante_procedures import bord
        c=bord()
        # Un bloc ne remplace pas un respirateur.
        a=MB.plan_soins(c,"A",{"etat":"conscient","essoufflement":True})
        self.assertTrue(a["reevaluer_evacuation"])
        self.assertIn("ventilation_medicale",a["equipements_a_verifier"])
        c.vaisseau.tuiles=lambda:[((0,0),{"type":"ventilation_medicale","etat":1000})]
        a=MB.plan_soins(c,"A",{"etat":"conscient","essoufflement":True})
        self.assertFalse(a["reevaluer_evacuation"])
        self.assertIsNotNone(MB.reserver(c, "ventilation_medicale", "M", 60, mode="respiratoire"))
        a = MB.plan_soins(c, "A", {"etat": "conscient", "essoufflement": True})
        self.assertTrue(a["reevaluer_evacuation"])
        self.assertIn("ventilation_medicale", a["equipements_a_verifier"])
