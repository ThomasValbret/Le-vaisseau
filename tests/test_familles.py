import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import familles as F,sante as SA,personnes as PE
from chantier import eau as EAU, enfance as EN, objets_bord as OB, quarts as Q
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

    def test_journee_enfant_suit_stocks_et_soin_effectif_apres_reprise(self):
        g = self.grossesse()
        self.c.jour = g["terme"]
        F.gestation(self.c, g)
        self._atteindre_naissance(g)
        Q.activer(self.c)
        nom, enfant = next(iter(F.presents(self.c).items()))
        corps = SA.corps(self.c, nom)
        corps.update(nutrition=700, soif=1)
        SA.corps(self.c, self.a)["nutrition"] = 600
        sans_ressource = self.c.exporter()

        plan = Q.Plan(self.c)
        plan.dt = 30
        aidant = self.c.vie["quarts"]["gens"][self.b]
        aidant["case"] = list(enfant["case"])
        self.assertTrue(EN.occuper_aidant(self.c, plan, self.b, aidant, "libre"))
        self.assertEqual(enfant["soins_reels"][self.b], 30)
        OB.poser(self.c, "lait_infantile", 1, enfant["case"])
        avec_ressource = self.c.exporter()

        for sauvegarde, nourri, heures in ((sans_ressource, False, 0), (avec_ressource, True, 0.5)):
            for avec_contrat in (False, True):
                with self.subTest(nourri=nourri, contrat=avec_contrat):
                    reprise = Carriere.importer(sauvegarde)
                    if avec_contrat:
                        reprise.mission = {"contenu": {}, "etape": -1, "duree": 1, "jours": 0}
                    reprise.jour += 1
                    F.journee(reprise)

                    corps_repris = SA.corps(reprise, nom)
                    self.assertEqual(OB.nombre(reprise, "lait_infantile"), 0)
                    self.assertEqual(F.enfants(reprise)[nom]["heures_soins"], heures)
                    self.assertEqual(corps_repris["soif"], 1)
                    if nourri:
                        self.assertGreater(corps_repris["nutrition"], 700)
                    else:
                        self.assertLess(corps_repris["nutrition"], 700)

    def test_eau_des_enfants_issue_du_circuit_du_bord(self):
        g = self.grossesse()
        self.c.jour = g["terme"]
        F.gestation(self.c, g)
        self._atteindre_naissance(g)
        nom = next(iter(F.presents(self.c)))
        corps = SA.corps(self.c, nom)
        corps["soif"] = 1
        self.assertTrue(EAU.actif(self.c))
        reserve = EAU.etat(self.c, garder=True)
        reserve["propre"] = 0

        EAU.journee(self.c)
        self.assertGreater(corps["soif"], 1)

        reserve["propre"] = EAU.capacite(self.c)
        avant = reserve["propre"]
        EAU.journee(self.c)
        self.assertEqual(corps["soif"], 0)
        self.assertLess(reserve["propre"], avant)

    def test_allaitement_compte_le_cout_pour_laidante_sans_contrat(self):
        g = self.grossesse()
        self.c.jour = g["terme"]
        F.gestation(self.c, g)
        self._atteindre_naissance(g)
        nom, enfant = next(iter(F.presents(self.c).items()))
        mere = SA.corps(self.c, self.a)
        mere.update(nutrition=800, soif=0)
        enfant["aidants"] = [self.a]

        with patch.object(F, "_u", return_value=0):
            part = F.nourrir(self.c, nom, enfant, 0)

        self.assertEqual(part, 1)
        self.assertTrue(enfant["allaitement"])
        self.assertEqual(mere["nutrition"], 799)

    def test_refus_intimite(self):
        F.profil(self.c,self.a)["refus"]=True
        self.assertFalse(F.accord(self.c,self.a,self.b))

    def test_intimite_suit_la_rencontre_et_le_stock_proche(self):
        c = self.c
        Q.activer(c)
        c.jour = 2
        c.vie["besoins"] = {"couples": [[self.a, self.b]]}
        for nom in (self.a, self.b):
            F.profil(c, nom)["souhaite_enfant"] = False
        plan = Q.Plan(c)
        lieu, ailleurs = plan.libres[:2]
        c.vaisseau.placer(lieu, "alcove", "acier")
        cle = "|".join((self.a, self.b))
        q = c.vie["quarts"]
        q.update(jour_rencontres=c.jour - 1, rencontres={cle: 45},
                 lieux_rencontres={cle: list(lieu)})
        sauvegarde = c.exporter()
        for contrat in (None, {"contenu": {}, "jours": 0}):
            for case, duree, attendu in ((ailleurs, 45, 0), (lieu, 44, 0), (lieu, 45, 1)):
                with self.subTest(contrat=bool(contrat), case=case, duree=duree):
                    reprise = Carriere.importer(sauvegarde)
                    reprise.mission = contrat
                    reprise.vie["quarts"]["rencontres"][cle] = duree
                    OB.poser(reprise, "contraceptifs", 1, case)
                    with patch.object(F, "accord", return_value=True), patch.object(PE, "compatibles", return_value=True):
                        F.intimite(reprise)
                    self.assertEqual(OB.nombre(reprise, "contraceptifs"), 1 - attendu)
                    historique = F.lire(reprise)["historique"]
                    self.assertEqual(sum(r["type"] == "intimite" for r in historique), attendu)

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
