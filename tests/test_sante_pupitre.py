import unittest
from copy import deepcopy
from math import nextafter
from chantier import medecine_bord as MB
from chantier import objets_bord as OB
from chantier import communications as CO, detours as DT, identifiants as IDS, temoignages as TEM
from chantier.carriere import Carriere
from chantier.interface import executer
from vaisseau.jeu import Jeu
from .aide import ancien_vaisseau
class Pupitre(unittest.TestCase):
    def test_vue_medicale_et_lecture_sans_mutation(self):
        ancien_vaisseau(self)
        j=Jeu(accueil=False)
        avant=deepcopy(j.c.vie)
        d=MB.vue_bord(j.c)
        self.assertIn("stocks",d)
        self.assertEqual(j.c.vie,avant)
        self.assertTrue(all("patient" not in m for m in d["appareils"]))
        self.assertIn("medical",j.etat())
    def test_achat_invalide_sans_debit(self):
        ancien_vaisseau(self)
        j=Jeu(accueil=False)
        avant=j.c.credits
        e=j.agir({"type":"medical","action":"acheter","objet":"antalgiques","nombre":True})
        self.assertIsNotNone(e["refus"])
        self.assertEqual(j.c.credits,avant)

    def test_achat_depose_une_unite_au_stock(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        jeu.c.allegeance["statut"] = "libre"
        objet = "antalgiques"
        stock = OB.nombre(jeu.c, objet)
        credits = jeu.c.credits

        etat = jeu.agir({"type": "medical", "action": "acheter", "objet": objet, "nombre": 1})

        self.assertIsNone(etat["refus"])
        self.assertEqual(OB.nombre(jeu.c, objet), stock + 1)
        self.assertEqual(jeu.c.credits, credits - OB.PRIX[objet])

    def test_terminal_achete_au_quai_de_depart(self):
        ancien_vaisseau(self)
        carriere = Carriere("parole")
        carriere.allegeance["statut"] = "libre"
        sauvegarde = carriere.exporter()
        for avec_contrat in (False, True):
            with self.subTest(contrat=avec_contrat):
                reprise = Carriere.importer(sauvegarde)
                if avec_contrat:
                    reprise.mission = {"contenu": {}, "etape": -1, "duree": 1, "jours": 0}

                _, texte, _ = executer(reprise, "pharmacie antalgiques 1")

                self.assertIn("1 unité", texte)
                self.assertEqual(OB.nombre(reprise, "antalgiques"), 1)
                self.assertEqual(reprise.credits, carriere.credits - OB.PRIX["antalgiques"])
                recu, = TEM.documents(reprise, "pharmacie", IDS.personne(reprise))
                self.assertEqual(recu["donnees"]["nombre"], 1)
                site = f"{recu['donnees']['source']}@{reprise.lieu}"
                self.assertIn(site, reprise.societe["vendeurs"]["médicaments"])

    def test_commande_debite_et_trace_la_reserve_regionale(self):
        ancien_vaisseau(self)
        carriere = Carriere("parole")
        carriere.allegeance["statut"] = "libre"
        carriere.societe["vendeurs"]["médicaments"] = {}
        stock = carriere.societe["stocks"][carriere.lieu]
        objet = "lait_infantile"
        masse = OB.fiche(objet).masse
        points = masse / (1000 * CO.TONNES_PAR_POINT_STOCK)
        stock["médicaments"] = 1.5 * points
        credits = carriere.credits

        _, premiere, _ = executer(carriere, f"pharmacie {objet} 2")
        _, seconde, _ = executer(carriere, f"pharmacie {objet} 1")

        self.assertIn("1 unité", premiere)
        self.assertIn("0 unité", seconde)
        self.assertEqual(OB.nombre(carriere, objet), 1)
        self.assertAlmostEqual(stock["médicaments"], 0.5 * points, places=12)
        self.assertEqual(carriere.credits, credits - OB.PRIX[objet])
        recu, = TEM.documents(carriere, "pharmacie", IDS.personne(carriere))
        self.assertEqual(recu["donnees"]["source"], carriere.lieu)
        self.assertEqual(recu["donnees"]["masse_kg"], masse)
        self.assertEqual(recu["donnees"]["credits"], OB.PRIX[objet])

    def test_commande_complete_la_reserve_aupres_du_producteur(self):
        ancien_vaisseau(self)
        carriere = Carriere("parole")
        carriere.allegeance["statut"] = "libre"
        objet = "lait_infantile"
        masse = OB.fiche(objet).masse
        points = masse / (1000 * CO.TONNES_PAR_POINT_STOCK)
        prix = OB.PRIX[objet]
        for unites_en_reserve in (0, 0.5, 1.5):
            with self.subTest(unites_en_reserve=unites_en_reserve):
                reprise = Carriere.importer(carriere.exporter())
                stock = reprise.societe["stocks"][reprise.lieu]
                stock["médicaments"] = unites_en_reserve * points

                _, texte, _ = executer(reprise, f"pharmacie {objet} 2")

                self.assertIn("2 unité", texte)
                self.assertEqual(OB.nombre(reprise, objet), 2)
                self.assertEqual(reprise.credits, carriere.credits - 2 * prix)
                de_la_reserve = int(unites_en_reserve)
                recus = [doc["donnees"] for doc in TEM.documents(reprise, "pharmacie", IDS.personne(reprise))]
                self.assertAlmostEqual(stock["médicaments"], (unites_en_reserve - de_la_reserve) * points)
                self.assertEqual(len(recus), 1 + de_la_reserve)
                fournisseur = recus[-1]
                self.assertEqual(fournisseur["nombre"], 2 - de_la_reserve)
                self.assertIn(f"{fournisseur['source']}@{reprise.lieu}", reprise.societe["vendeurs"]["médicaments"])
                if de_la_reserve:
                    self.assertEqual(recus[0]["source"], reprise.lieu)
                    self.assertEqual(recus[0]["nombre"], 1)

    def test_commande_respecte_la_frontiere_de_la_reserve(self):
        ancien_vaisseau(self)
        carriere = Carriere("parole")
        carriere.allegeance["statut"] = "libre"
        carriere.societe["vendeurs"]["médicaments"] = {}
        objet = "lait_infantile"
        points = OB.fiche(objet).masse / (1000 * CO.TONNES_PAR_POINT_STOCK)
        seuil = 43 * points
        cas = ((seuil, 43, "service pharmaceutique"), (nextafter(seuil, 0.), 42, "0 unité"))
        for reserve, attendu, refus in cas:
            with self.subTest(reserve=reserve):
                reprise = Carriere.importer(carriere.exporter())
                stock = reprise.societe["stocks"][reprise.lieu]
                stock["médicaments"] = reserve

                _, texte, _ = executer(reprise, f"pharmacie {objet} 43")
                _, suivante, _ = executer(reprise, f"pharmacie {objet} 1")

                self.assertIn(f"{attendu} unité", texte)
                self.assertIn(refus, suivante)
                self.assertEqual(OB.nombre(reprise, objet), attendu)
                self.assertEqual(reprise.credits, carriere.credits - attendu * OB.PRIX[objet])
                self.assertEqual(stock["médicaments"], reserve - attendu * points)

    def test_terminal_achete_apres_reprise_ancienne_sans_ancrage(self):
        ancien_vaisseau(self)
        sauvegarde = Carriere("parole").exporter()
        sauvegarde["vie"].pop("solaire")
        reprise = Carriere.importer(sauvegarde)
        self.assertEqual(reprise.exporter(), sauvegarde)
        self.assertNotIn("solaire", reprise.vie)

        _, texte, _ = executer(reprise, "pharmacie antalgiques 1")

        self.assertIn("1 unité", texte)
        self.assertEqual(OB.nombre(reprise, "antalgiques"), 1)
        self.assertEqual(DT.port_amarrage(reprise), reprise.lieu)
        self.assertIsNone(getattr(reprise, "bord3d", None))

    def test_achat_refuse_en_vol_avec_ou_sans_contrat(self):
        jeu = Jeu(graine="parole")
        self.assertIsNone(jeu.agir({"type": "ligne", "ligne": "partir"})["refus"])
        self.assertIsNone(jeu.avancer_secondes(120)["refus"])
        sauvegarde = jeu.c.exporter()

        for avec_contrat in (True, False):
            with self.subTest(contrat=avec_contrat):
                reprise = Jeu(carriere=Carriere.importer(sauvegarde))
                if not avec_contrat:
                    reprise.c.mission = None
                objet = "lait_infantile"
                stock, credits = OB.nombre(reprise.c, objet), reprise.c.credits
                solaire = deepcopy(reprise.c.vie["solaire"])

                _, refus_terminal, _ = executer(reprise.c, f"pharmacie {objet} 1")
                etat = reprise.agir({"type": "medical", "action": "acheter", "objet": objet, "nombre": 1})

                self.assertEqual(refus_terminal, etat["refus"])
                self.assertIn("pharmaceutique", etat["refus"])
                self.assertEqual(OB.nombre(reprise.c, objet), stock)
                self.assertEqual(reprise.c.credits, credits)
                self.assertEqual(reprise.c.vie["solaire"], solaire)

    def test_quai_sans_offre_locale(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        jeu.c.societe["vendeurs"]["médicaments"] = {}
        jeu.c.societe["stocks"][jeu.c.lieu].pop("médicaments", None)
        avant = deepcopy(OB.etat(jeu.c))

        etat = jeu.agir({"type": "medical", "action": "acheter", "objet": "antalgiques", "nombre": 1})

        self.assertIn("pharmaceutique", etat["refus"])
        self.assertEqual(MB.vue_bord(jeu.c)["offre"], [])
        self.assertEqual(OB.etat(jeu.c), avant)
