"""Connaissances, intentions et clients : mêmes autorités, aucune omniscience.
Les trajets/canaux mockés sont des entrées contrôlées, pas des playtests.
"""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import cameras as CAM, quarts as Q, bord3d as B3, objets_bord as OB
from chantier import horloge as H, vie as V
from chantier import receptions_evenements as REC
from chantier import temoignages as TEM
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from societe import reseau
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class Informations(unittest.TestCase):
    def setUp(self):
        self.j = Jeu(graine="parole")
        self.c = self.j.c

    def test_journal_reel_ne_devient_pas_un_rapport(self):
        self.c.noter("SECRET NON TRANSMIS")
        self.assertNotIn("SECRET NON TRANSMIS", json.dumps(self.j.etat(),ensure_ascii=False))
        self.j.agir({"type":"ligne","ligne":"journal"})
        self.assertNotIn("SECRET NON TRANSMIS",str(self.j.console))
        CAM.recevoir_notice(self.c,"Témoignage reçu","Maud","de vive voix")
        self.assertIn("Témoignage reçu",str(self.j.etat()["journal"]))

    def test_consultation_differee_des_versions_recues(self):
        c = self.c
        societe, monde = c.societe, c.monde
        source = sorted(reseau.au(societe, "Mars"))[0]
        nouvelle = reseau._publier(societe, monde, "Témoignage de recette.", (source,),
                                   None, "catastrophe", lieu="Mars")
        for nouvelle_recue, _ in reseau._a_bord(societe, monde, "Mars"):
            if nouvelle_recue is nouvelle:
                REC.attester_reception(c, nouvelle_recue, "Mars")
        date = H.instant(c)
        reference = {"nouvelle": nouvelle["id"], "fait": None, "lieu": "Mars", "reception": date}
        TEM.recevoir_document_prive(c, REC.FOURNISSEUR, reference, REC.NATURE,
                                   "Document du seul titulaire.", "Maud", "entretien")
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        jeu = Jeu(carriere=c)
        jeu.avancer_secondes(7)
        journal = deepcopy(c.vie.get("journal_recu", []))
        contenu = f"{date} s · {source} (à quai) · Version rapportée · Témoignage de recette."
        for commande in ("evenements Mars", "journal", "archives journal"):
            with self.subTest(commande=commande):
                etat = jeu.agir({"type": "ligne", "ligne": commande})
                console = "\n".join(etat["console"])
                self.assertIn(contenu, console)
                self.assertIn("Document du seul titulaire.", console)
                self.assertEqual(etat["journal"].count(contenu), 1)
                self.assertEqual(c.vie.get("journal_recu", []), journal)
                self.assertEqual(H.instant(c), date + 7)
        etat = jeu.agir({"type": "ligne", "ligne": "evenements Terre"})
        self.assertNotIn(contenu, "\n".join(etat["console"]))
        c.succeder("Solène", "relève de recette")
        jeu = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        etat = jeu.agir({"type": "ligne", "ligne": "evenements Mars"})
        self.assertIn(contenu, etat["console"])
        self.assertNotIn("Document du seul titulaire.", "\n".join(etat["console"] + etat["journal"]))

    def test_rapports_navigation_intendance_inconnus_sans_interlocuteur(self):
        p=PartieHybride(self.c)
        for service in ("navigation","intendance"):
            self.assertEqual(p.rapports_services()[service]["statut"],"inconnu")
        p.sim.vol._vitesse((12345,0,0));self.c.stock["acier"]=123456
        self.assertNotIn("123456",str(p.rapports_services()))
        self.assertNotIn("12.35",str(p.rapports_services()))

    def test_nav_mesure_au_poste_et_rapport_fige(self):
        c=self.c;nom="Solène";g=c.vie["quarts"]["gens"][nom]
        plan=Q.Plan(c);case=plan.tuiles["pilotage"][0][0]
        g["case"]=list(plan.pres(case)[0]);c.bord3d.vol._vitesse((10000,0,0))
        CAM.observer_bord(c,nom)
        self.assertAlmostEqual(c.vie["mesures_bord"][nom]["navigation"]["vitesse_kms"],10)
        g["case"]=list(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        CAM.transmettre_rapport(c,nom,"navigation")
        avant=deepcopy(CAM.rapport_bord(c,"navigation"));c.bord3d.vol._vitesse((50000,0,0))
        self.assertEqual(CAM.rapport_bord(c,"navigation"),avant)

    def test_inventaire_pas_compte_sur_simple_affectation(self):
        c=self.c;g=c.vie["quarts"]["gens"]["Pavel"]
        g.update(fait="va travailler : inventaire",ordre={"quoi":"tache","tache":"inventaire"})
        CAM.observer_bord(c,"Pavel")
        self.assertNotIn("intendance",c.vie.get("mesures_bord",{}).get("Pavel",{}))
        g["fait"]="inventaire"
        CAM.observer_bord(c,"Pavel")
        self.assertIn("intendance",c.vie["mesures_bord"]["Pavel"])

    def test_pile_hors_de_vue_reste_une_copie(self):
        c=self.c;plan=Q.Plan(c);pile=OB.etat(c)["piles"][0];case=tuple(pile["case"])
        CAM._memoriser_piles(c,plan,{"cases":[case]})
        avant=CAM.piles_connues(c)
        pile["nombre"]+=1000
        CAM._memoriser_piles(c,plan,{"cases":[]})
        self.assertEqual(CAM.piles_connues(c),avant)
        sauvegarde=deepcopy(c.exporter());CAM.piles_connues(c)
        self.assertEqual(c.exporter(),sauvegarde)

    def test_ancien_inventaire_ne_fait_pas_reapparaitre_une_pile(self):
        c=self.c;plan=Q.Plan(c);p=OB.vue(c,plan)["piles"][0];uid=p["id"];case=tuple(p["case"])
        from chantier import flotte as F
        coque = F.assurer_coque(c)
        c.vie["rapports_bord"]={"intendance":{"coque":coque,"capitaine":c.capitaine["nom"],"capitaine_id":c.capitaine["personne_id"],
                                            "date":H.instant(c),"auteur":"Pavel","mesures":{"coque":coque,"date":H.instant(c),"piles":[deepcopy(p)]}}}
        CAM._memoriser_piles(c,plan,{"cases":[]})
        OB.etat(c)["piles"][:]=[p for p in OB.etat(c)["piles"] if p["id"]!=uid]
        for _ in range(2):CAM._memoriser_piles(c,plan,{"cases":[case]})
        self.assertNotIn(uid,[p["id"] for p in CAM.piles_connues(c)])

    def test_feu_cache_pas_d_alarme_ni_pause_sans_preuve(self):
        c=self.c;case=next(iter(Q.Plan(c).sol));OB.etat(c)["feux"]=[[*case,500]]
        with patch.object(CAM,"regard",return_value=(set(),set(),[])):
            self.assertEqual(CAM.suivre(c)["alarmes"],[])
            self.assertEqual(CAM.evenements_connus(c,[{"type":"feu","case":list(case),"qui":None,"texte":"Secret","pause":True}]),[])
        with patch.object(CAM,"regard",return_value=({case},set(),[])):
            e=CAM.evenements_connus(c,[{"type":"feu","case":list(case),"qui":None,"texte":"Feu visible","pause":True}])
            self.assertEqual(e[0]["canal"],"vue");self.assertTrue(e[0]["pause"])

    def test_plan_inconnu_ne_distingue_pas_une_avarie(self):
        c=self.c
        with patch.object(CAM,"regard",return_value=(set(),set(),[])):
            avant=CAM.plan_connu(c,c.vaisseau.exporter())
            for _,t in c.vaisseau.tuiles():t["etat"]=100
            apres=CAM.plan_connu(c,c.vaisseau.exporter())
        # Les états des tuiles ne sont pas un oracle. La géométrie de construction reste connue.
        self.assertEqual([t["etat"] for t in avant["tuiles"]],[t["etat"] for t in apres["tuiles"]])
        self.assertTrue(all(t["etat"] is None for t in apres["tuiles"]))

    def test_echeance_physique_ne_transmet_pas_le_journal_lointain(self):
        from chantier import tirs as TI
        def inconnu(c, date):
            c.noter("IMPACT LOINTAIN NON OBSERVE")
        with patch.object(TI, "echeances", side_effect=inconnu):
            ev = Q.avancer_secondes(self.c, 1, physique=lambda dt: None)
        self.assertNotIn("IMPACT LOINTAIN NON OBSERVE", str(ev))
        self.assertNotIn("IMPACT LOINTAIN NON OBSERVE", str(CAM.journal_recu(self.c)))
        self.assertIn("IMPACT LOINTAIN NON OBSERVE", str(self.c.journal))

    def test_notification_instrumentale_explicite_est_recue_une_fois(self):
        self.c.vie["alarme_salve"] = "Contact suivi par la veille"
        self.c.vie["preuve_alarme_salve"] = {"source": "Veille instrumentale", "canal": "capteurs"}
        ev = Q.avancer_secondes(self.c, 1, physique=lambda dt: None)
        self.assertEqual(len(ev), 1)
        self.assertTrue(ev[0]["pause"])
        self.assertEqual(ev[0]["source"], "Veille instrumentale")
        self.assertEqual(Q.avancer_secondes(self.c, 1, physique=lambda dt: None), [])

    def test_un_temoin_inconscient_ne_releve_pas_les_instruments(self):
        from chantier import sante as SA
        g = self.c.vie["quarts"]["gens"]["Solène"]
        plan = Q.Plan(self.c)
        g["case"] = list(plan.pres(plan.tuiles["pilotage"][0][0])[0])
        avant = deepcopy(self.c.vie.get("mesures_bord", {}))
        with patch.object(SA, "capacites", return_value={"conscience": 0, "cognition": 1000}):
            CAM.observer_bord(self.c, "Solène")
        self.assertEqual(self.c.vie.get("mesures_bord", {}), avant)

    def test_ouvrir_la_flotte_ne_revele_pas_l_etat_cache_du_bord(self):
        self.j.vitrine = "flotte"
        with patch.object(CAM, "regard", return_value=(set(), set(), [])):
            e = self.j.etat()
        self.assertTrue(all(t["etat"] is None for t in e["plan"]["tuiles"]))

    def test_successeur_ne_recoit_pas_les_notices_privees(self):
        CAM.recevoir_notice(self.c,"AVIS PRIVE","Maud","entretien")
        self.c.succeder("Maud","retraite")
        self.assertNotIn("AVIS PRIVE",str(CAM.journal_recu(self.c)))


class Intentions(unittest.TestCase):
    def setUp(self):
        self.j=Jeu(graine="parole");self.c=self.j.c;self.nom="Maud"
        self.g=self.c.vie["quarts"]["gens"][self.nom]

    def test_affectation_differee_ne_modifie_pas_le_travail(self):
        avant=list(self.g["taches"])
        with patch.object(Q,"verifier_canal",return_value=("messager",5)):
            Q.affecter(self.c,self.nom,["inventaire"])
        self.assertEqual(self.g["taches"],avant)
        m=self.g["messages"].pop()
        Q._recevoir(self.c,self.nom,m["ordre"],False)
        self.assertEqual(self.g["taches"],["inventaire"])

    def test_horaire_injoignable_ne_change_rien(self):
        avant=deepcopy(self.g)
        with patch.object(Q,"verifier_canal",side_effect=Interdit("injoignable")):
            with self.assertRaises(Interdit):Q.horaire(self.c,self.nom,"nuit")
        self.assertEqual(self.g,avant)

    def test_horaire_differe_et_reprise(self):
        avant=self.g["quart"]
        with patch.object(Q,"verifier_canal",return_value=("messager",5)):
            Q.horaire(self.c,self.nom,"nuit")
        self.assertEqual(self.g["quart"],avant)
        c=Carriere.importer(self.c.exporter());g=c.vie["quarts"]["gens"][self.nom]
        Q._recevoir(c,self.nom,g["messages"].pop()["ordre"],False)
        self.assertEqual(g["quart"],"nuit")

    def test_annulation_perimee_ne_supprime_pas_un_nouvel_ordre(self):
        self.g["ordre"]={"quoi":"aller","case":list(self.g["case"]),"reste":30}
        with patch.object(Q,"verifier_canal",return_value=("messager",5)):
            Q.annuler(self.c,self.nom)
        message=self.g["messages"].pop()["ordre"]
        self.g["ordre"]={"quoi":"reparer","case":[1,2],"reste":60}
        with self.assertRaises(Interdit):Q._recevoir(self.c,self.nom,message,False)
        self.assertEqual(self.g["ordre"]["quoi"],"reparer")

    def test_navigation_attend_le_geste_au_poste(self):
        c=self.c
        c.vie["navigation"]={"delegation":"prudent"}  # préférence indépendante d'une trajectoire
        avant=deepcopy(c.vie["navigation"])
        Q.naviguer(c,None)
        self.assertEqual(c.vie["navigation"],avant)
        nom=c.postes.get("navigation") or "Solène";g=c.vie["quarts"]["gens"][nom]
        self.assertEqual(g["ordre"]["quoi"],"navigation")
        g["case"]=list(g["ordre"]["case"])
        ev=[];self.assertTrue(Q._executer(c,Q.Plan(c),nom,g,ev))
        self.assertIsNone(B3.delegation_navigation(c))

    def test_purge_est_un_travail_pas_un_clic(self):
        c=self.c;plan=Q.Plan(c);nom=c.capitaine["nom"];g=c.vie["quarts"]["gens"][nom]
        occupees={plan.piece.get(tuple(x["case"])) for x in c.vie["quarts"]["gens"].values()}
        case=next(k for k,n in plan.piece.items() if n not in occupees)
        gaz=deepcopy(c.bord3d.gaz)
        Q.purger(c,case)
        self.assertEqual(c.bord3d.gaz,gaz)
        self.assertEqual(g["ordre"]["quoi"],"purger")
        g["case"]=list(g["ordre"]["poste_purge"])
        ev=[];self.assertTrue(Q._executer(c,plan,nom,g,ev))
        self.assertTrue(any(gaz[k] != c.bord3d.gaz[k] for k in gaz))
        self.assertTrue(all(isinstance(x,tuple) for x in c.bord3d.gaz.values()))

    def test_repartition_refusee_avant_envoi_si_un_destinataire_est_incapable(self):
        from chantier import operateurs as OP
        avant = deepcopy(self.c.vie["quarts"])
        with patch.object(Q, "proposer", return_value={"Maud": ["inventaire"], "Solène": ["pilotage"]}), \
             patch.object(OP, "capacite", side_effect=lambda c, n: 0 if n == "Solène" else 1000):
            with self.assertRaises(Interdit):
                Q.accepter(self.c)
        self.assertEqual(self.c.vie["quarts"], avant)

    def test_detacher_passe_par_une_personne_et_un_geste(self):
        personne = self.c.bord3d.plan.gens[self.nom]
        personne.protection = "fauteuil"
        Q.ordonner(self.c, self.nom, {"quoi": "equipement", "action": "attacher", "protection": ""})
        self.assertEqual(personne.protection, "fauteuil")
        self.assertTrue(Q._executer(self.c, Q.Plan(self.c), self.nom, self.g, []))
        self.assertEqual(personne.protection, "")

    def test_mettre_des_bottes_absentes_n_en_cree_pas(self):
        personne = self.c.bord3d.plan.gens[self.nom]
        self.assertFalse(personne.bottes)
        Q.ordonner(self.c, self.nom, {"quoi": "equipement", "action": "bottes", "porter": True})
        ev = []
        self.assertTrue(Q._executer(self.c, Q.Plan(self.c), self.nom, self.g, ev))
        self.assertFalse(personne.bottes)
        self.assertTrue(any(x["type"] == "bloque" for x in ev))

    def test_refus_interface_sans_effet_secondaire(self):
        avant=deepcopy(self.c.exporter());e=self.j.agir({})
        self.assertIsNotNone(e["refus"]);self.assertEqual(self.c.exporter(),avant)


class Clients(unittest.TestCase):
    def test_une_passerelle_deux_modes_d_affichage(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from importlib.util import find_spec
        from vaisseau.__main__ import arguments
        for client in ("web", "bureau"):
            o = arguments().parse_args(["--client", client, "--partie", "partie.json"])
            self.assertEqual((o.client, o.partie), (client, "partie.json"))
        for ancien in ("qt", "qt2d", "qt3d", "texte"):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                arguments().parse_args(["--client", ancien])
        for nom in ("desktop", "desktop_3d", "terminal", "texte"):
            self.assertIsNone(find_spec("vaisseau." + nom))

if __name__=="__main__":unittest.main()
