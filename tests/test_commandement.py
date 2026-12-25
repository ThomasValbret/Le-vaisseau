"""La carrière à l'ONU, les gens du bord, et ceux qui relaient les ordres."""
import json
import re
import unittest
from unittest import mock

from chantier import acceleration as AC
from chantier import allegeance as A
from chantier import commandement as CO
from chantier import contenu as C
from chantier import personnel as P
from chantier import personnes as PE
from chantier import relations as R
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from vaisseau.section import Section

from .aide import officiers


class Gens(unittest.TestCase):
    def test_chacun_nait_entier_et_toujours_le_meme(self):
        c, d = Carriere(3), Carriere(3)
        self.assertEqual(c.equipage, d.equipage)
        for _, f in PE.toutes(c):
            self.assertEqual(set(f["competences"]), set(PE.COMPETENCES))
            self.assertTrue(all(25 <= f[a] <= 95 for a in PE.ATTRIBUTS))
            self.assertFalse(any(PE.OPPOSES[t] in f["traits"] for t in f["traits"]))
        self.assertNotEqual(c.equipage["Maud"]["competences"], Carriere(4).equipage["Maud"]["competences"])

    def test_chaque_competence_et_chaque_trait_servent(self):
        taches = [t for x in PE.COMPETENCES.values() for t in x["taches"]]
        self.assertEqual(len(taches), len(set(taches)))
        self.assertLessEqual(set(taches), set(V.TACHES))
        combat = {k for ks in PE.COMBAT.values() for k in ks}
        ailleurs = {"politique", "negociation", "medecine"}  # influence, indemnités, visite du mois
        self.assertEqual({k for k, x in PE.COMPETENCES.items() if not x["taches"]} - combat, ailleurs)
        self.assertTrue(all(set(x) & {"travail", "loyaute", "entente", "calme", "ecart"} for x in PE.TRAITS.values()))

    def test_le_dossier_ne_montre_que_les_formations_et_une_appreciation(self):
        c = Carriere(3)
        for cmd in ("vivier", "equipage", "dossier Pavel"):
            texte = executer(c, cmd)[1].lower()
            for mot in ("constitution", "charisme", "félon", "hétéro", "religion", "autonomiste", "diabète"):
                self.assertNotIn(mot, texte, cmd)
        self.assertNotIn("competence", json.dumps(CO.vivier(c)) + json.dumps(c.dossier("Pavel")))

    def test_on_decouvre_les_gens_en_leur_parlant(self):
        c = Carriere(3)
        for _ in range(200):
            c.jour += PE.CONVOCATION
            PE.convoquer(c, "Maud")
        f = c.equipage["Maud"]
        self.assertEqual(PE.reste_a_decouvrir(f), [])
        d = c.dossier("Maud")["decouvert"]
        self.assertEqual(len({x["texte"] for x in d}), len(d))
        self.assertIn("venons d'en parler", PE.convoquer(c, "Maud") and PE.convoquer(c, "Maud"))

    def test_le_second_observe_pour_vous(self):
        c = officiers(Carriere(3), second="Idriss")
        c.equipage["Idriss"]["confiance"] = 900
        c.jour = 40
        PE.mois(c)
        self.assertTrue(any(d["par"] == "Idriss" for f in c.equipage.values() for d in f["decouvert"]))

    def test_la_formation_au_vol_spatial_apporte_un_g(self):
        c = Carriere(3)
        n = next(n for n, f in c.equipage.items() if f["vol"] == "chasse" and AC.constitution(c, n, f) < 4.9 and AC.constitution(c, n, f) > 4)
        avant = AC.constitution(c, n, c.equipage[n])
        PE.entrainer(c, [n], "spatial")
        for _ in range(PE.JOURS_ENTRAINEMENT["spatial"]):
            PE.journee(c)
        self.assertAlmostEqual(AC.constitution(c, n, c.equipage[n]), avant + 1, delta=0.15)
        with self.assertRaisesRegex(Interdit, "déjà"):
            PE.entrainer(c, [n], "spatial")

    def test_un_entrainement_fait_progresser_surtout_avec_un_maitre(self):
        c = Carriere(3)
        avant = c.equipage["Jun"]["competences"]["mecanique"]
        PE.entrainer(c, ["Jun"], "mecanique")
        for _ in range(30):
            PE.journee(c)
        self.assertGreater(c.equipage["Jun"]["competences"]["mecanique"], avant)
        self.assertEqual(PE.en_formation(c), [])
        with self.assertRaisesRegex(Interdit, "Pas plus de"):
            PE.entrainer(c, list(c.equipage)[:8], "vol")

    def test_une_constitution_solide_guerit_plus_vite(self):
        c = Carriere(3)
        f = c.equipage["Jun"]
        f["sante"], f["constitution"] = [], 95
        solide = P.repos(c, "Jun", 30)
        f["constitution"] = 25
        self.assertGreater(P.repos(c, "Jun", 30), solide)

    def test_un_talent_cache_sert_au_combat(self):
        c = Carriere(3)
        f = c.equipage["Awa"]
        f["competences"].update(fusils=900)
        self.assertGreaterEqual(PE.au_combat(f, "tir", 100), 600)
        self.assertEqual(PE.au_combat({}, "tir", 100), 100)
        self.assertTrue(Section)


class Commander(unittest.TestCase):
    def test_au_depart_personne_ne_relaie_sauf_le_mess(self):
        c = Carriere(3)
        d = {x["cle"]: x for x in CO.domaines(c)}
        self.assertEqual({k: x["efficacite"] for k, x in d.items() if k != "intendance"}, {k: 1000 for k in d if k != "intendance"})
        self.assertEqual(d["intendance"]["sous_officier"], "Pavel")
        self.assertEqual(CO.ordre_par(c, "intendance"), "Pavel")
        self.assertIsNone(CO.ordre_par(c, "machines"))

    def test_un_officier_aide_un_sous_officier_encore_plus_un_mauvais_nuit(self):
        c = officiers(Carriere(3), machines="Maud")
        seul = CO.efficacite(c, "machines")
        self.assertGreater(seul, 1)
        c.equipage["Idriss"]["grade"] = C.SOUS_OFFICIER
        self.assertGreater(CO.efficacite(c, "machines"), seul)
        c.postes.clear()  # sans officier, le sous-officier ne mène plus
        self.assertEqual(CO.efficacite(c, "machines"), 1)
        c.postes["machines"] = "Jun"
        c.equipage["Jun"].update(competence=100, charisme=25)
        c.equipage["Jun"]["competences"]["gestion_equipage"] = 20
        c.equipage["Idriss"]["grade"] = C.MATELOT
        self.assertLess(CO.efficacite(c, "machines"), 1)
        self.assertIsNone(CO.ordre_par(c, "machines"))

    def test_les_postes_s_ouvrent_avec_le_grade(self):
        c = Carriere()
        ouverts = []
        for c.echelon in range(len(C.CARRIERE)):
            ouverts.append({k for k, p in C.POSTES.items() if p.get("echelon", 0) <= c.echelon})
        self.assertNotIn("navigation", ouverts[0])
        self.assertIn("navigation", ouverts[1])
        self.assertNotIn("transmissions", ouverts[1])
        self.assertLessEqual({"navigation", "transmissions"}, ouverts[2])
        self.assertEqual(ouverts[-1], set(C.POSTES))

    def test_punir_a_tort_coute_a_tout_le_bord(self):
        c = Carriere(3)
        c.vie["manquements"] = [{"nom": "Jun", "sorte": "bagarre", "texte": "x", "jour": c.jour}]
        juste = Carriere.importer(c.exporter())
        CO.punir(juste, "Jun", "blame")
        CO.punir(c, "Lin", "arrets")
        moyenne = lambda x, n: sum(f["confiance"] for m, f in x.equipage.items() if m != n)
        self.assertGreater(moyenne(juste, "Jun"), moyenne(c, "Lin"))
        self.assertEqual((len(c.vie["manquements"]), juste.vie["manquements"]), (1, []))
        self.assertGreater(CO.discipline(juste), CO.discipline(c))
        with self.assertRaises(Interdit):
            CO.punir(c, "Jun", "fouet")

    def test_l_imprevu_se_gere_mieux_avec_un_navigateur(self):
        def retard(c):
            c.mission, n = {"duree": 0}, 0
            with mock.patch.object(c, "_choc", lambda f: None):
                for c.jour in range(1, 6000):
                    CO.imprevus(c)
            return c.mission["duree"]
        seul, aide = retard(Carriere(3)), retard(officiers(Carriere(3)))
        self.assertGreater(seul, 2 * aide)
        self.assertGreater(aide, 0)


class Port(unittest.TestCase):
    def test_choisir_quelqu_un_dans_le_vivier(self):
        c = Carriere(3)
        self.assertEqual(CO.vivier(c), CO.vivier(Carriere(3)))
        x = CO.vivier(c)[0]
        self.assertEqual(CO.engager(c, x["id"]), x["nom"])
        self.assertIn(x["nom"], c.equipage)
        self.assertNotIn(x["id"], [y["id"] for y in CO.vivier(c)])
        with self.assertRaises(Interdit):
            CO.engager(c, x["id"])
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())

    def test_engager_un_officier_a_son_poste(self):
        c = Carriere(1)
        c.echelon, c.relations["ONU"] = 3, 50
        x = next(x for x in CO.vivier(c) if x["postes_possibles"])
        nom = CO.engager(c, x["id"], x["postes_possibles"][0])
        self.assertEqual(c.equipage[nom]["grade"], C.OFFICIER)
        self.assertLess(c.relations["ONU"], 50)

    def test_ceux_qui_ont_des_amis_coutent_cher(self):
        c = Carriere(3)
        c.equipage["Jun"]["contact"], c.equipage["Lin"]["contact"] = 0, None
        self.assertGreater(CO.cout_renvoi(c, "Jun")["influence"], CO.cout_renvoi(c, "Lin")["influence"])
        c.relations["ONU"] = 1
        with self.assertRaisesRegex(Interdit, "tient à cette personne"):
            c.debarquer("Jun")
        c.vie["liens"][V._cle("Lin", "Nour")] = 90
        c.vie["liens"][V._cle("Lin", "Awa")] = -90
        for f in c.equipage.values():
            f["traits"] = []
        c.debarquer("Lin")
        self.assertLess(c.equipage["Nour"]["confiance"], c.equipage["Awa"]["confiance"])
        self.assertEqual(c.relations["ONU"], 0)


class Relations(unittest.TestCase):
    def test_une_promotion_fait_un_jaloux(self):
        c = Carriere(3)
        for f in c.equipage.values():
            f["traits"] = []
        c.equipage["Lin"]["competence"], c.equipage["Idriss"]["competence"] = 500, 900
        c.promouvoir("Lin")
        self.assertLess(c.equipage["Idriss"]["confiance"], 500)
        self.assertGreater(c.equipage["Lin"]["confiance"], 500)
        self.assertLess(R.lien(c, "Lin", "Idriss"), 0)

    def test_un_choix_divise_le_bord(self):
        c = Carriere(3)
        for n, f in c.equipage.items():
            f.update(idee="indifferent", traits=[])
        c.equipage["Maud"]["idee"], c.equipage["Nour"]["idee"] = "pacifiste", "militariste"
        R.juger_choix(c, {"choc": 500})
        self.assertLess(c.equipage["Maud"]["confiance"], 500)
        self.assertGreater(c.equipage["Nour"]["confiance"], 500)

    def test_un_nom_pour_chaque_lien(self):
        c = Carriere(3)
        for n, attendu in ((-50, "ennemis"), (0, "collegues"), (60, "amis")):
            c.vie["liens"][V._cle("Awa", "Nour")] = n
            self.assertEqual(R.nature(c, "Awa", "Nour"), attendu)
        c.vie["liens"][V._cle("Maud", "Jun")] = 60
        self.assertEqual(R.nature(c, "Maud", "Jun"), "maitre")
        self.assertLessEqual({"couple", "rivaux", "chef"}, set(R.NATURES))

    def test_un_couple_respecte_les_personnes(self):
        c = Carriere(3)
        a, b = c.equipage["Maud"], c.equipage["Idriss"]
        a.update(genre="femme", attirance="homosexuelle")
        b.update(genre="homme", attirance="hétérosexuelle")
        self.assertFalse(PE.compatibles(c, "Maud", "Idriss"))
        a["attirance"] = "bisexuelle"
        self.assertTrue(PE.compatibles(c, "Maud", "Idriss"))


class Sanctions(unittest.TestCase):
    def test_de_l_influence_au_renvoi(self):
        c = Carriere(3)
        c.echelon, c.relations["ONU"] = 4, 100
        self.assertEqual(CO.sanctionner(c, 20, "retard"), "blame")
        self.assertEqual(CO.sanctionner(c, 45, "mensonge"), "influence")
        self.assertEqual((c.relations["ONU"], c.echelon), (78, 4))
        self.assertEqual(CO.sanctionner(c, 60, "vente"), "rang")
        self.assertEqual((c.echelon, c.eclats), (3, 0))
        self.assertIsNotNone(CO.droit(c, "chantier"))
        self.assertEqual(CO.sanctionner(c, 90, "trahison"), "renvoi")
        etape = A.etape(c)
        self.assertIn("trahison", etape["texte"])
        textes = " / ".join(x["texte"] for x in etape["choix"])
        self.assertIn("sans pavillon", textes)
        self.assertIn("pavillon noir", textes)

    def test_un_autre_homme_du_bord_reprend_lieutenant(self):
        c = Carriere(3)
        c.echelon, c.vie["renvoi"], c.quais = 5, "fraude", [{"modele": "cargo"}]
        choix = [x for x in A.etape(c)["choix"] if isinstance(x["effets"].get("renvoi"), str)]
        self.assertGreater(len(choix), 1)
        nom = choix[1]["effets"]["renvoi"]
        A.appliquer(c, choix[1]["effets"])
        self.assertEqual((c.capitaine["nom"], c.grade["nom"], c.quais), (nom, "Lieutenant", []))
        self.assertIsNotNone(CO.droit(c, "chantier"))
        self.assertIsNone(A.etape(c))

    def test_corsaire_en_secret(self):
        c = Carriere(3)
        c.echelon, c.lieu, c.relations["Mars"] = 1, "Mars", 5
        c.rallier("corsaire")
        self.assertTrue(c.allegeance["masque"])
        self.assertFalse(A.refuse(c, "Terre"))
        self.assertGreater(c.budget(), 0)
        c.allegeance["soupcon"] = 60
        self.assertIn("On vous croit", CO.pretexter(c, "avarie"))
        self.assertLess(c.allegeance["soupcon"], 60)
        with self.assertRaisesRegex(Interdit, "si vite"):
            CO.pretexter(c, "avarie")
        c.jour += 30
        self.assertIn("Encore", CO.pretexter(c, "avarie"))
        CO.demasquer(c)
        self.assertEqual((c.allegeance["statut"], c.allegeance["camp"], c.allegeance["masque"]), ("corsaire", "Mars", False))
        self.assertLess(c.relations["ONU"], 0)

    def test_chaque_statut_se_joue(self):
        for statut in C.STATUTS:
            with self.subTest(statut=statut):
                c = Carriere(2)
                camp = "Mars" if statut in ("service", "corsaire") else None
                if statut != "onu":
                    A.changer(c, statut, camp)
                self.assertTrue(A.nom(c) and c.titre())
                self.assertTrue(c.mission_suivante()["titre"])
                self.assertTrue(all(statut in x for x in PE.IDEES.values()))
                self.assertNotRegex(executer(c, "camp")[1], re.compile("None"))


class Batir(unittest.TestCase):
    def test_le_chantier_attend_un_colonel_et_coute_de_l_influence(self):
        c = Carriere()
        c.credits = 10**5
        with self.assertRaisesRegex(Interdit, "colonel"):
            c.poser("cloison", [(5, 5)])
        with self.assertRaisesRegex(Interdit, "colonel"):
            c.retirer((4, 3))
        c.echelon = C.CHANTIER
        r = c.poser("cloison", [(5, 5)])
        self.assertEqual((r["influence"], c.relations["ONU"]), (1, 9))

    def test_ce_qui_a_ete_arrache_se_remet_a_tout_grade(self):
        c = Carriere()
        case = next(k for k, d in c.vaisseau.cases.items() if d["equipement"] and d["equipement"]["type"] == "couchette")
        c.vaisseau.retirer(case)
        c.vie["perdues"] = [[*case, "couchette"]]
        r = c.poser("couchette", [case])
        self.assertEqual((r["influence"], c.vie["perdues"]), (0, []))


if __name__ == "__main__":
    unittest.main()
