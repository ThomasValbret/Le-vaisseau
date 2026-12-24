import unittest

from tests.strategies import jouer_auto
from vaisseau import scenario as S
from vaisseau.interface import ecran
from vaisseau.moteur import OrdreInvalide, Partie


def partie(vrai=True, message="debris", panne="vie", graine="test"):
    return Partie(graine, panne, message, vrai)


class Perimetre(unittest.TestCase):
    def test_six_personnes_cinq_modules_une_panne_un_message(self):
        p = partie()
        self.assertEqual((len(p.equipage), len(p.modules)), (6, 5))
        self.assertTrue(p.fuite)
        self.assertFalse(p.message_recu())
        p.jouer_quart()
        self.assertTrue(p.message_ouvert())

    def test_toutes_les_situations_vont_au_bout(self):
        for message in S.MESSAGES:
            for panne in S.PANNES:
                for vrai in (True, False):
                    for politique in ("suivre", "ignorer", "verifier", "confirmer", "passif"):
                        with self.subTest(message=message, panne=panne, vrai=vrai, politique=politique):
                            p = jouer_auto(partie(vrai, message, panne), politique)
                            self.assertEqual(p.fin == "arrivee", politique != "passif")
                            self.assertIsNotNone(p.autre_choix().fin)

    def test_meme_graine_meme_partie(self):
        a, b = (jouer_auto(Partie("double"), "verifier") for _ in range(2))
        self.assertEqual(vars(a), vars(b))


class Ordres(unittest.TestCase):
    def test_un_ordre_invalide_ne_change_rien(self):
        p = partie()
        avant = dict(p.ordres)
        for ordre in ((1, "reparer", "soute"), (5, "soigner", 5), (4, "verifier"), (9, "repos"),
                      (1, "danser"), (1, "tenir", "vie")):
            with self.subTest(ordre=ordre), self.assertRaises(OrdreInvalide):
                p.ordonner(*ordre)
        self.assertEqual(p.ordres, avant)

    def test_la_prevision_est_ce_qui_arrive(self):
        p = partie()
        p.ordonner(1, "reparer", "vie", True)
        p.ordonner(3, "tenir", "passerelle")
        annonce, futur = p.effet(1), p.prevoir()
        self.assertEqual(p.air, 560, "prévoir ne doit rien modifier")
        r = p.jouer_quart()
        self.assertEqual(r["equipage"][0]["apres"] - r["equipage"][0]["avant"], annonce["gain"])
        self.assertEqual((p.air, p.freinage, p.modules), (futur.air, futur.freinage, futur.modules))
        self.assertEqual(p.pieces, S.PIECES - 1)

    def test_un_refus_reste_distinct_de_l_ordre(self):
        p = partie()
        p.equipage[1]["fatigue"] = 900
        p.ordonner(1, "reparer", "vie", True)
        ligne = p.jouer_quart()["equipage"][0]
        self.assertEqual((ligne["demande"], ligne["fait"]), ("reparer", "repos"))
        self.assertTrue(ligne["refus"])
        self.assertEqual(p.pieces, S.PIECES, "un refus ne consomme pas la pièce")

    def test_pas_plus_de_pieces_que_le_stock(self):
        p = partie()
        for uid in (1, 2, 3):
            p.ordonner(uid, "reparer", "vie", True)
        with self.assertRaises(OrdreInvalide):
            p.ordonner(4, "reparer", "vie", True)

    def test_la_fatigue_et_la_defiance_reduisent_le_travail(self):
        p = partie()
        p.ordonner(1, "reparer", "vie")
        repose = p.effet(1)["gain"]
        p.equipage[1]["fatigue"] = 800
        fatigue = p.effet(1)["gain"]
        p.equipage[1]["confiance"] = 300
        self.assertTrue(repose > fatigue > p.effet(1)["gain"])

    def test_sans_air_on_meurt_en_un_quart(self):
        p = partie()
        p.air = p.modules["vie"] = 0
        p.jouer_quart()
        self.assertEqual(p.fin, "perdus")


class Message(unittest.TestCase):
    def test_l_ecran_ne_depend_pas_de_la_verite_cachee(self):
        vrai, faux = partie(True), partie(False)
        for p in (vrai, faux):
            p.jouer_quart()
            p.decider("suivre")
        self.assertEqual(ecran(vrai), ecran(faux))

    def test_pas_de_mensonge_sans_raison(self):
        for message in S.MESSAGES:
            p = partie(False, message)
            self.assertEqual(set(p._mensonge), {"auteur", "mobile", "occasion", "calcul"})
            self.assertTrue(all(p._mensonge.values()))
            self.assertIsNone(partie(True, message)._mensonge)

    def test_la_confirmation_est_sure_et_arrive_a_temps(self):
        for vrai in (True, False):
            p = partie(vrai)
            p.jouer_quart()
            p.ordonner(4, "confirmer")
            p.jouer_quart()
            self.assertEqual(p.rapports, [])
            p.jouer_quart()
            self.assertEqual(p.quart, S.QUART_LIMITE)
            self.assertTrue(p.message_ouvert())
            self.assertEqual(p.avis_du_bord() > 900, vrai)

    def test_un_controle_peut_se_tromper_mais_annonce_sa_fiabilite(self):
        justes = 0
        for i in range(400):
            p = partie(True, graine=i)
            p.jouer_quart()
            p.ordonner(4, "verifier")
            annonce = p.effet(4)["gain"]
            p.jouer_quart()
            self.assertEqual(p.rapports[0]["source"], "Tomas")
            justes += p.rapports[0]["authentique"]
        self.assertLess(justes, 400)
        self.assertAlmostEqual(justes / 400, annonce / 1000, delta=0.07)

    def test_attendre_coute_puis_vaut_refus(self):
        p = partie(True)
        p.jouer_quart()
        tot = p.bilan_choix("suivre", True)["freinage"]
        p.jouer_quart()
        self.assertGreater(p.bilan_choix("suivre", True)["freinage"], tot)
        p.jouer_quart()
        p.jouer_quart()
        self.assertEqual((p.decision["choix"], p.decision["subi"]), ("ignorer", True))

    def test_les_effets_annonces_sont_appliques(self):
        for message in S.MESSAGES:
            for vrai in (True, False):
                for choix in ("suivre", "ignorer"):
                    with self.subTest(message=message, vrai=vrai, choix=choix):
                        p = partie(vrai, message)
                        p.jouer_quart()
                        p.decider(choix)
                        annonce, futur, requis = p.bilan_choix(choix, vrai), p.prevoir(), p.requis
                        p.jouer_quart()
                        self.assertEqual(p.decision["effets"], annonce)
                        self.assertEqual(p.requis, requis + annonce.get("freinage", 0))
                        for cle, d in annonce.get("modules", {}).items():
                            self.assertEqual(p.modules[cle], max(0, futur.modules[cle] + d))
                        self.assertEqual(p.rescapes, annonce.get("rescapes", 0))

    def test_l_autre_choix_garde_la_meme_verite(self):
        p = jouer_auto(partie(True, "detresse"), "ignorer")
        autre = p.autre_choix()
        self.assertEqual((p.morts_dehors, p.rescapes), (3, 0))
        self.assertEqual((autre.morts_dehors, autre.rescapes), (0, 3))


class VieABord(unittest.TestCase):
    def test_une_querelle_gene_puis_se_vide(self):
        p = partie()
        p.ordonner(1, "reparer", "vie")
        seule = p.effet(1)["gain"]
        p.ordonner(2, "reparer", "vie")
        self.assertLess(p.effet(1)["gain"], seule)
        self.assertIn("dispute", p.effet(1)["ambiance"])
        self.assertTrue(any("frère" in t for t in p.jouer_quart()["liens"]))
        p.modules["vie"] = 300
        p.ordonner(1, "reparer", "vie")
        p.ordonner(2, "reparer", "vie")
        self.assertTrue(any("vidé leur querelle" in t for t in p.jouer_quart()["liens"]))
        self.assertGreaterEqual(p.lien(1, 2), 300)

    def test_un_proche_abandonne_son_poste_une_seule_fois(self):
        p = partie()
        p.equipage[4]["sante"] = 300
        p.ordonner(3, "tenir", "passerelle")
        ligne = p.jouer_quart()["equipage"][2]
        self.assertEqual((ligne["demande"], ligne["fait"], ligne["cible"]), ("tenir", "veiller", 4))
        self.assertLess(p.equipage[4]["sante"], 600)
        self.assertEqual(p.effet(3)["fait"], "tenir")

    def test_une_attente_tenue_ou_decue_change_la_confiance(self):
        p = partie()
        r = p.jouer_quart()
        self.assertEqual([(a["uid"], a["tenue"]) for a in r["attentes"]], [(1, True)])
        self.assertGreater(p.equipage[1]["confiance"], 550)
        p.jouer_quart()
        p.decider("suivre")
        p.jouer_quart()
        self.assertEqual(p.equipage[4]["attente_etat"], "déçue")


if __name__ == "__main__":
    unittest.main()
