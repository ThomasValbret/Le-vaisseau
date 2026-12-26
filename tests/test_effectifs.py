import json
import unittest
from unittest.mock import patch

from chantier import commandement as COM
from chantier import contenu as C
from chantier import effectifs as EF
from chantier import fautes as FA
from chantier import personnes as PE
from chantier import relations as R
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu


def partie(graine=3, influence=60):
    c = Carriere(graine)
    c.relations["ONU"], c.credits = influence, 9999
    for f in c.equipage.values():
        f.update(traits=[], idee="indifferent", contact=None)
    return c


def reprocher(c, nom, sorte="vol", **plus):
    m = {"nom": nom, "sorte": sorte, "texte": f"{nom} {sorte}", "jour": c.jour, **plus}
    PE.manquements(c).append(m)
    return m


def couchages(c, plus=30):
    c.vaisseau.somme = lambda k, f=type(c.vaisseau).somme, v=c.vaisseau: f(v, k) + plus * (k == "couchages")


def moyenne(c, *sauf):
    x = [f["confiance"] for n, f in c.equipage.items() if n not in sauf]
    return sum(x) / len(x)


def corsaire(c):
    c.allegeance.update(statut="corsaire", camp="Mars")
    return c


class Tableau(unittest.TestCase):
    def test_un_sous_effectif_empeche_de_partir_et_le_port_designe(self):
        c = partie()
        self.assertEqual(EF.empechements(c), [])
        for n in ("Jun", "Lin", "Nour", "Awa"):
            c._quitter(n)
        self.assertEqual(c.personnes(), 6)
        with self.assertRaisesRegex(Interdit, "au moins 7"):
            c.partir()
        avant = c.relations["ONU"]
        [nom] = EF.completer(c)
        self.assertLess(c.equipage[nom]["confiance"], 500)
        self.assertLess(c.relations["ONU"], avant)
        self.assertEqual(EF.empechements(c), [])
        with self.assertRaises(Interdit):
            EF.completer(c)

    def test_sans_drapeau_ni_plancher_ni_plafond(self):
        c = corsaire(partie())
        for n in ("Jun", "Lin", "Nour", "Awa"):
            c._quitter(n)
        self.assertIsNone(EF.maximum(c))
        self.assertEqual((EF.empechements(c), EF.surnombre(c)), ([], 0))

    def test_les_hommes_en_trop_se_cachent_jusqu_au_controle(self):
        c = partie()
        couchages(c)
        c.recruter("machines", 3)
        self.assertEqual(EF.surnombre(c), 3)
        self.assertEqual(EF.empechements(c), [])       # personne ne le sait : on peut partir
        with patch.object(EF, "risque", return_value=0):
            EF.escale(c)
        self.assertFalse(EF.etat(c)["decouvert"])
        avant = c.relations["ONU"]
        with patch.object(EF, "risque", return_value=100):
            EF.escale(c)
        self.assertLess(c.relations["ONU"], avant)
        self.assertTrue(EF.empechements(c))
        autre = Carriere.importer(c.exporter())
        EF.derogation(autre)
        self.assertEqual((EF.surnombre(autre), EF.empechements(autre)), (0, []))
        noms = EF.delester(c)                            # sans influence, il reste toujours une issue
        self.assertEqual((len(noms), EF.surnombre(c), EF.empechements(c)), (3, 0, []))

    def test_un_intendant_cache_mieux_et_la_derogation_expire(self):
        c = partie()
        c.recruter("machines", 3)
        seul = EF.risque(c)
        c.postes["intendance"] = "Pavel"
        c.equipage["Pavel"]["competence"] = 950
        self.assertLess(EF.risque(c), seul)
        EF.derogation(c)
        c.jour += 361
        self.assertEqual(EF.surnombre(c), 3)


class Departs(unittest.TestCase):
    def test_un_mecontent_part_au_port_et_pas_en_route(self):
        c = partie()
        c.equipage["Jun"].update(fin=c.jour + 60, confiance=100)
        EF.mois(c)
        self.assertEqual(EF.depart(c, "Jun")["raison"], "poste")
        c.jour += 70
        c.mission = {"contenu": {}}
        EF.jour(c)
        self.assertIn("Jun", c.equipage)
        c.mission = None
        EF.jour(c)
        self.assertNotIn("Jun", c.equipage)

    def test_un_homme_content_signe_et_un_ancien_se_retire(self):
        c = partie()
        c.equipage["Jun"].update(fin=c.jour + 60, confiance=950)
        c.equipage["Lin"].update(fin=c.jour + 60, confiance=950, naissance=c.equipage["Lin"]["naissance"] - 25)
        EF.mois(c)
        self.assertIsNone(EF.depart(c, "Jun"))
        self.assertGreater(c.equipage["Jun"]["fin"], EF.TERME)
        self.assertEqual(EF.depart(c, "Lin")["raison"], "retraite")

    def test_retenir_coute_de_l_argent_ou_de_la_confiance(self):
        for moyen in ("prime", "ordre"):
            c = partie()
            c.equipage["Jun"].update(fin=c.jour + 60, confiance=400)
            EF._annoncer(c, "Jun", "poste", c.jour + 60)
            argent, confiance, influence = c.credits, c.equipage["Jun"]["confiance"], c.relations["ONU"]
            self.assertTrue(EF.retenir(c, "Jun", moyen))
            self.assertIsNone(EF.depart(c, "Jun"))
            self.assertEqual(c.credits < argent, moyen == "prime")
            self.assertEqual((c.equipage["Jun"]["confiance"] < confiance, c.relations["ONU"] < influence), (moyen == "ordre",) * 2)

    def test_l_argent_ne_rachete_pas_la_confiance(self):
        c = partie()
        c.equipage["Jun"]["confiance"] = 200
        EF._annoncer(c, "Jun", "poste", c.jour + 60)
        self.assertFalse(EF.retenir(c, "Jun", "prime"))
        self.assertEqual(c.credits, 9999)
        with self.assertRaisesRegex(Interdit, "déjà répondu"):
            EF.retenir(c, "Jun", "prime")


class RendezVous(unittest.TestCase):
    def test_s_y_rendre_puis_engager_sans_prendre_une_place_du_port(self):
        c = partie()
        r = EF.demander(c, "medecine")
        self.assertEqual(c.relations["ONU"], 60 - EF.PRIX_DEMANDE)
        self.assertNotIn(r["nom"], json.dumps(EF.vue(c)))       # on ne sait pas encore qui
        with self.assertRaisesRegex(Interdit, "pour le jour"):
            EF.rencontrer(c, r["id"])
        c.jour = r["du"]
        with self.assertRaisesRegex(Interdit, "d'abord"):
            EF.signer(c, r["id"])
        EF.rencontrer(c, r["id"])
        places = c.places()
        self.assertIn(EF.signer(c, r["id"]), c.equipage)
        self.assertEqual((c.places(), EF.etat(c)["rendezvous"]), (places, []))

    def test_oublier_fait_perdre_la_personne(self):
        c = partie()
        r, avant = EF.demander(c, "medecine"), c.relations["ONU"]
        c.jour = r["au"] + 1
        EF.jour(c)
        self.assertEqual(EF.etat(c)["rendezvous"], [])
        self.assertEqual(c.relations["ONU"], avant - 1)
        self.assertIn("a signé ailleurs", c.journal[-1][1])

    def test_seul_un_officier_des_transmissions_rappelle(self):
        c = partie()
        r = EF.demander(c, "medecine")
        c.jour = r["du"]
        n = len(c.journal)
        EF.jour(c)
        self.assertEqual(len(c.journal), n)
        c.postes["transmissions"] = "Tomas"
        EF.jour(c)
        EF.jour(c)
        self.assertEqual(len(c.journal), n + 1)


class Ecarter(unittest.TestCase):
    def test_renvoyer_avec_un_motif_se_comprend(self):
        juste, c = partie(), partie()
        reprocher(juste, "Jun")
        juste.debarquer("Jun")
        c.debarquer("Jun")
        self.assertGreater(moyenne(juste), moyenne(c))

    def test_la_mutation_epargne_la_confiance_tant_que_le_secret_tient(self):
        c = partie()
        avant, influence = moyenne(c), c.relations["ONU"]
        EF.muter(c, "Jun")
        self.assertEqual(moyenne(c), avant)
        self.assertGreater(influence - c.relations["ONU"], COM.cout_renvoi(c, "Jun")["influence"])
        [f] = FA.secretes(c)
        self.assertNotIn("Jun", f["temoins"])
        ouvert = partie()
        ouvert.debarquer("Jun")
        FA.apprendre(c, f, "Nour")
        self.assertLess(moyenne(c, "Jun"), moyenne(ouvert))      # pire que de l'avoir assumé
        c.jour += 40
        EF.jour(c)
        self.assertNotIn("Jun", c.equipage)

    def test_personne_ne_mute_sans_drapeau(self):
        with self.assertRaises(Interdit):
            EF.muter(corsaire(partie()), "Jun")


class Tribunal(unittest.TestCase):
    def ouvrir(self, **plus):
        c = partie()
        reprocher(c, "Jun", **plus)
        p = EF.poursuivre(c, "Jun")
        c.jour = p["du"]
        return c, p

    def test_il_faut_un_motif_grave_et_un_drapeau(self):
        c = partie()
        reprocher(c, "Jun", "insolence")
        with self.assertRaisesRegex(Interdit, "assez grave"):
            EF.poursuivre(c, "Jun")
        with self.assertRaisesRegex(Interdit, "loi du bord"):
            EF.poursuivre(corsaire(c), "Jun")

    def test_condamne_ou_acquitte(self):
        c, p = self.ouvrir()
        with patch.object(EF, "chances", return_value=100):
            self.assertIn("condamne", EF.audience(c, "Jun"))
        self.assertNotIn("Jun", c.equipage)
        self.assertGreater(COM.discipline(c), 50)
        c, p = self.ouvrir()
        avant = c.equipage["Jun"]["confiance"]
        with patch.object(EF, "chances", return_value=0):
            self.assertIn("acquitte", EF.audience(c, "Jun"))
        self.assertLess(c.equipage["Jun"]["confiance"], avant)
        self.assertLess(COM.discipline(c), 50)

    def test_preuves_amis_et_appuis_pesent(self):
        c, p = self.ouvrir(preuve=20)
        base = EF.chances(c, p)
        self.assertGreater(EF.chances(c, {**p, "preuve": 90}), base)
        c.vie["liens"][V._cle("Jun", "Lin")] = 90
        self.assertLess(EF.chances(c, p), base)
        c.equipage["Jun"]["contact"] = 0
        self.assertLess(EF.chances(c, p), base - 20)

    def test_l_accuse_peut_vous_denoncer(self):
        c, p = self.ouvrir()
        c.equipage["Jun"]["confiance"] = 100
        f = FA.commettre(c, "contrebande", 30, "avoir passé des caisses", temoins=["Jun"])
        self.assertIn("parle de vous", EF.audience(c, "Jun"))
        self.assertEqual(f["par"], "Jun")

    def test_ne_pas_venir_classe_l_affaire(self):
        c, p = self.ouvrir()
        c.jour = p["au"] + 1
        EF.jour(c)
        self.assertEqual(EF.etat(c)["proces"], [])
        self.assertLess(COM.discipline(c), 50)
        self.assertIn("Jun", c.equipage)


class LoiDuBord(unittest.TestCase):
    def test_sous_les_drapeaux_c_est_une_faute_avec_des_temoins(self):
        c = partie()
        reprocher(c, "Jun")
        EF.juger(c, "Jun", "abandon")
        [f] = FA.secretes(c)
        self.assertEqual(f["sorte"], "justice")
        self.assertTrue(f["temoins"])
        c = corsaire(partie())
        reprocher(c, "Jun")
        EF.juger(c, "Jun", "abandon")
        self.assertEqual(FA.secretes(c), [])
        self.assertNotIn("Jun", c.equipage)

    def test_sans_motif_c_est_de_la_tyrannie(self):
        c, juste = corsaire(partie()), corsaire(partie())
        reprocher(juste, "Jun")
        EF.juger(juste, "Jun", "fers")
        EF.juger(c, "Jun", "fers")
        self.assertLess(moyenne(c, "Jun"), moyenne(juste, "Jun") - 50)
        self.assertGreater(c.equipage["Jun"]["repos"], c.jour)
        self.assertGreater(COM.discipline(c), 50)      # la peur obéit
        self.assertTrue(any(g["sorte"] == "tyrannie" for g in c.griefs))

    def test_le_vote_partage_la_faute_mais_vous_lie(self):
        c, seul = corsaire(partie()), corsaire(partie())
        for x in (c, seul):
            reprocher(x, "Jun", "mutinerie")
        with patch.object(EF, "_voix", return_value=True):
            EF.juger(c, "Jun", "mort", True)
        EF.juger(seul, "Jun", "mort")
        self.assertNotIn("Jun", {**c.equipage, **seul.equipage})
        self.assertGreater(moyenne(c), moyenne(seul))
        c = corsaire(partie())
        reprocher(c, "Jun")
        with patch.object(EF, "_voix", return_value=False):
            EF.juger(c, "Jun", "abandon", True)
        self.assertIn("Jun", c.equipage)
        self.assertEqual(PE.manquements(c), [])

    def test_la_discipline_change_les_ecarts(self):
        def ecarts(d):
            c, n = partie(), 0
            c.vie["discipline"] = d
            for f in c.equipage.values():
                f["traits"] = ["indiscipline", "colerique"]
            for _ in range(60):
                c.jour += 30
                avant = len(PE.manquements(c))
                PE.mois(c)
                n += len(c.vie["manquements"]) - avant
                c.vie["manquements"] = []
            return n
        self.assertGreater(ecarts(0), 1.5 * ecarts(100))


class Ecrans(unittest.TestCase):
    def test_commandes_et_sauvegarde(self):
        c = partie()
        reprocher(c, "Jun")
        for ligne in ("effectif", "demander medecine", "rendezvous", "muter Lin", "poursuivre Jun", "loi Nour fers", "audience Jun", "retenir Lin prime", "signer x", "loi", "completer", "delester", "derogation 2", "aide"):
            try:
                _, texte, _ = executer(c, ligne)
            except Interdit as e:
                texte = str(e)
            self.assertTrue(texte, ligne)
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())

    def test_la_page(self):
        j = Jeu()
        j.c.relations["ONU"] = 50
        e = j.agir({"type": "commander", "faire": "demander", "specialite": "medecine"})
        self.assertIsNone(e["refus"])
        [r] = e["passerelle"]["effectifs"]["rendezvous"]
        self.assertNotIn("nom", r)
        reprocher(j.c, "Jun")
        self.assertIsNone(j.agir({"type": "commander", "faire": "poursuivre", "nom": "Jun"})["refus"])
        self.assertIsNone(j.agir({"type": "commander", "faire": "muter", "nom": "Lin"})["refus"])
        for d in ({"faire": "juger", "nom": "Lin", "sentence": "fouet"}, {"faire": "signer", "id": 999}, {"faire": "demander"}, {"faire": "retenir", "nom": "Lin"}):
            self.assertTrue(j.agir({"type": "commander", **d})["refus"], d)

    def test_regarder_ne_change_rien(self):
        c = partie()
        avant = c.exporter()
        EF.vue(c), EF.personne(c, "Jun")
        self.assertEqual(c.exporter(), avant)


if __name__ == "__main__":
    unittest.main()
