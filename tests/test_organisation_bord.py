"""Travail du bord, messages, horloge et désignations d'alerte."""
import json
import unittest
from unittest.mock import patch

from chantier import branle_bas as BR, horloge as H, infirmerie as INF
from chantier import organisation as ORG, quarts as Q, sante
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit


class Organisation(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("parole")
        Q.activer(self.c)
        self.gens = self.c.vie["quarts"]["gens"]

    def inscrire(self, debut, duree, *noms, tache="menage", **options):
        ORG.planifier(self.c, dict(noms=list(noms), tache=tache, minute=debut, duree=duree, **options))

    def test_deux_quarts_meme_geste_et_meme_titulaire_retrait_partiel(self):
        c = self.c
        self.assertFalse(ORG.connus(c))
        self.inscrire(360, 480, "Maud", tache="reacteur")
        self.inscrire(840, 480, "Maud", tache="reacteur")
        c = Carriere.importer(c.exporter())
        avant, apres = ORG.connus(c)
        self.assertEqual([avant["minute"], apres["minute"]], [360, 840])
        self.assertTrue(all(x["etat"] == "Reçu" for x in (avant, apres)))
        self.assertEqual(c.vie["quarts"]["faits"], {})
        ORG.retirer(c, "Maud", avant["id"])
        self.assertEqual(ORG.connus(c), [apres])
        self.assertEqual([x["id"] for x in c.vie["quarts"]["gens"]["Maud"]["planning"]], [apres["id"]])

    def test_nuit_minuit_et_conflit_de_groupe_sans_envoi_partiel(self):
        self.inscrire(1320, 480, "Lin")
        avant = json.dumps(self.c.exporter())
        with self.assertRaises(Interdit):
            self.inscrire(15, 20, "Maud", "Lin", jour=self.c.jour + 1)
        self.assertEqual(json.dumps(self.c.exporter()), avant)
        self.assertTrue(ORG.actif(ORG.connus(self.c)[0], self.c.jour * 1440 + 359))
        self.inscrire(360, 20, "Maud", "Lin", jour=self.c.jour + 1)

    def test_message_en_route_et_reprise_ne_valent_pas_reception(self):
        with patch.object(Q, "verifier_canal", return_value=("messager", 5)):
            self.inscrire(365, 30, "Lin")
        c = Carriere.importer(self.c.exporter())
        self.assertEqual(ORG.connus(c)[0]["etat"], "Envoyé")
        self.assertFalse(c.vie["quarts"]["gens"]["Lin"].get("planning"))
        Q.avancer(c, 4)
        self.assertFalse(c.vie["quarts"]["gens"]["Lin"].get("planning"))
        Q.avancer(c, 1)
        self.assertTrue(ORG.courant(c, c.vie["quarts"]["gens"]["Lin"]))
        self.assertEqual(ORG.connus(c)[0]["etat"], "Reçu")

    def test_aptitude_au_geste_recontrolee_sans_modification_du_recu(self):
        c = self.c
        self.inscrire(360, 20, "Solène", tache="trajectoire", jour=c.jour)
        g, plan = self.gens["Solène"], Q.Plan(c)
        x = ORG.courant(c, g)
        g["case"] = list(next(iter(Q._destination_travail(c, plan, "Solène", x["tache"], x["id"]))))
        cerveau = sante.corps(c, "Solène")["cerveau"]["regions"]
        avant, recu = cerveau["prefrontal"], ORG.connus(c)
        cerveau["prefrontal"] = 600
        self.assertGreater(Q.allure(c, "Solène", "pilotage"), 0)
        for _ in range(2):
            ORG.effectuer(c, plan, "Solène", g, x)
            self.assertNotIn("trajectoire", c.vie["quarts"]["faits"])
            self.assertEqual(ORG.connus(c), recu)
        cerveau["prefrontal"] = avant
        ORG.effectuer(c, plan, "Solène", g, x)
        self.assertAlmostEqual(c.vie["quarts"]["faits"]["trajectoire"], Q.allure(c, "Solène", "trajectoire") / 60)

    def test_seance_de_groupe_et_absence_de_local(self):
        c = self.c
        self.inscrire(360, 30, "Maud", "Tomas", tache="exercice", jour=c.jour)
        plan = Q.Plan(c)
        lieux = []
        for n in ("Maud", "Tomas"):
            g = self.gens[n]
            x = ORG.courant(c, g)
            lieux.append(Q._destination_travail(c, plan, n, "exercice", x["id"]))
        self.assertTrue(lieux[0])
        self.assertEqual(lieux[0], lieux[1])
        for type_ in Q.LIEUX["exercice"]:
            for _, objet in plan.tuiles.get(type_, ()):
                objet["etat"] = 0
        ORG.effectuer(c, plan, "Tomas", g, x)
        self.assertNotIn("exercice", c.vie["quarts"]["faits"])

    def test_mess_ne_deplace_pas_le_lever(self):
        g = self.gens["Maud"]
        g["quart"] = "nuit"
        self.inscrire(720, 60, "Maud", tache="cuisine")
        self.assertEqual(g["quart"], "nuit")
        self.assertEqual(ORG.connus(self.c)[0]["minute"], 720)

    def test_succession_et_vie_privee(self):
        self.inscrire(500, 60, "Maud", "Lin", tache="exercice", jour=self.c.jour)
        avant = ORG.vue(self.c)
        sante.corps(self.c, "Lin")["o2_cellulaire"] = 0
        self.assertEqual(ORG.vue(self.c), avant)
        self.c.capitaine["personne_id"] = "successeur"
        self.assertFalse(ORG.connus(self.c))
        self.assertEqual(len(self.gens["Lin"]["planning"]), 1)

    def test_une_corvee_ne_detourne_pas_un_ordre(self):
        self.inscrire(360, 30, "Tomas", jour=self.c.jour)
        Q.ordonner(self.c, "Tomas", {"quoi": "repos"})
        Q.avancer(self.c)
        self.assertEqual(self.gens["Tomas"]["ordre"]["quoi"], "repos")
        self.assertNotIn("menage", self.c.vie["quarts"]["faits"])

    def test_creneau_court_a_quai_meme_realisation_en_accelere(self):
        self.inscrire(362, 3, "Maud", jour=self.c.jour)
        self.gens["Maud"]["case"] = list(next(iter(Q._destination_travail(
            self.c, Q.Plan(self.c), "Maud", "menage", self.gens["Maud"]["planning"][0]["id"]))))
        mesures = []
        for pas in (1, 30):
            c = Carriere.importer(self.c.exporter())
            Q.avancer(c, 6, pas)
            mesures.append((H.instant(c), c.vie["quarts"]["faits"].get("menage", 0)))
            self.assertFalse(ORG.courant(c, c.vie["quarts"]["gens"]["Maud"]))
        self.assertGreater(mesures[0][1], 0)
        self.assertEqual(mesures[0][0], mesures[1][0])
        self.assertAlmostEqual(mesures[0][1], mesures[1][1], places=5)

    def test_rendez_vous_medical_exige_les_deux_presences(self):
        c = self.c
        self.inscrire(360, 40, "Lin", tache="visites", jour=c.jour, medecin="Awa")
        plan = Q.Plan(c)
        plan.marcheur = "Awa"
        plan.dt = 1
        g = self.gens["Awa"]
        x = ORG.courant(c, g)
        g["case"] = list(plan.postes(("medical",))[0])
        self.gens["Lin"]["ordre"] = {"quoi": "repos"}
        with patch.object(INF, "examiner", wraps=INF.examiner) as examen:
            for _ in range(12):
                ORG.effectuer(c, plan, "Awa", g, x)
            examen.assert_not_called()
            self.gens["Lin"].update(case=list(g["case"]), ordre=None)
            plan.trajets_visite = {"Lin"}
            ORG.effectuer(c, plan, "Awa", g, x)
            plan.trajets_visite.clear()
            for _ in range(9):
                ORG.effectuer(c, plan, "Awa", g, x)
            examen.assert_not_called()
            for _ in range(3):
                ORG.effectuer(c, plan, "Awa", g, x)
            examen.assert_called_once_with(c, "Awa", "Lin", communique=False)

    def test_trajet_non_compte_comme_travail_meme_en_temps_fractionne(self):
        c = self.c
        self.inscrire(360, 20, "Maud", jour=c.jour)
        g, plan = self.gens["Maud"], Q.Plan(c)
        x = ORG.courant(c, g)
        but, = Q._destination_travail(c, plan, "Maud", "menage", x["id"])
        g["case"] = list(next(k for k in sorted(plan.ilot(but)) if Q.ecart(k, but) == 1))
        origine = c.exporter()
        for pas in ((60,), (30, 30)):
            with self.subTest(pas=pas):
                reprise = Carriere.importer(origine)
                for s in pas:
                    Q.avancer_secondes(reprise, s)
                q = reprise.vie["quarts"]
                self.assertEqual(tuple(q["gens"]["Maud"]["case"]), but)
                self.assertFalse(q["faits"].get("menage"))
                Q.avancer_secondes(reprise, 60)
                self.assertGreater(q["faits"]["menage"], 0)

    def test_permanence_jusqua_alerte_sans_presence_fictive(self):
        c = self.c
        avant = BR.occupants(c)
        ORG.designation(c, dict(nom="Maud", poste="tir", periode="permanent"))
        self.assertEqual(BR.occupants(c), avant)
        with self.assertRaises(Interdit):
            ORG.designation(c, dict(nom="Maud", poste="machines", periode="nuit"))
        c = Carriere.importer(c.exporter())
        q = c.vie["quarts"]
        q["minute"] = 1330
        BR.sonner(c)
        self.assertEqual(BR.affectations(c)["Maud"][0], "tir")
        self.assertNotEqual(BR.occupants(c).get("tir"), "Maud")
        with self.assertRaises(Interdit):
            ORG.designation(c, dict(nom=None, poste="tir", periode="permanent"))
        q["minute"] = 361
        self.assertTrue(BR.protege(c, "Maud"))
        self.assertEqual(BR.affectations(c)["Maud"][0], "tir")

    def test_seconde_sauvegarde_et_trajet_reel(self):
        c = self.c
        g = self.gens["Tomas"]
        ici = tuple(g["case"])
        plan = Q.Plan(c)
        but = max(plan.ilot(ici), key=lambda k: (Q.ecart(ici, k), k))
        Q.ordonner(c, "Tomas", {"quoi":"aller", "case":but})
        origine = c.exporter()
        Q.avancer_secondes(c, 12)
        self.assertNotIn(tuple(g["case"]), (ici, but))
        self.assertEqual(H.seconde(c), 12)
        autre = Carriere.importer(c.exporter())
        Q.avancer_secondes(autre, 48)
        entier = Carriere.importer(origine)
        Q.avancer_secondes(entier, 60)
        self.assertEqual(H.instant(autre), H.instant(entier))
        for cle in ("case", "chemin", "ordre"):
            self.assertEqual(autre.vie["quarts"]["gens"]["Tomas"][cle],
                             entier.vie["quarts"]["gens"]["Tomas"][cle])

    def test_departs_individuels_rejouables(self):
        def relever(c):
            departs = {}
            for m in range(360, 368):
                c.vie["quarts"]["minute"] = m
                for n in self.gens:
                    if Q._depart_repas(c, n):
                        departs.setdefault(n, m)
            return departs
        autre = Carriere.importer(self.c.exporter())
        heures = relever(self.c)
        self.assertGreater(len(set(heures.values())), 1)
        self.assertEqual(heures, relever(autre))
