import unittest
from copy import deepcopy

from vaisseau import scenario as S
from vaisseau.combat import ADVERSAIRES, CYBERS, IAS, MISSIONS, TECHNOS, Combat, executer_combat, rencontre, texte_combat
from vaisseau.moteur import OrdreInvalide, Partie


def combat(techno="fusion", ia="militaire", graine="test", adversaire="corsaire", cyber="aucun", drones=4):
    return Combat(Partie(graine, "vie", "debris", True), techno, ia, adversaire, cyber, drones)


def suivre_ia(c):
    while not c.fin:
        if c.ia_active():
            c.accepter_ia()
        c.jouer()
    return c


def tableau(c, cle):
    return next(t for t in c.tableaux() if t["cle"] == cle)


class Deroulement(unittest.TestCase):
    def test_toutes_les_combinaisons_vont_au_bout(self):
        for techno in TECHNOS:
            for ia in IAS:
                for n in range(6):
                    adversaire, cyber = list(ADVERSAIRES)[n % 2], list(CYBERS)[n % 3]
                    with self.subTest(techno=techno, ia=ia, adversaire=adversaire, cyber=cyber):
                        c = suivre_ia(combat(techno, ia, n, adversaire, cyber))
                        self.assertTrue(all(v >= 0 for v in c.stocks.values()))
                        self.assertTrue(c.retour())
                        self.assertTrue(texte_combat(c))

    def test_meme_combat_deux_fois(self):
        self.assertEqual(suivre_ia(combat()).journal, suivre_ia(combat()).journal)

    def test_le_combat_lit_et_ecrit_l_etat_du_vaisseau(self):
        bon, use = combat(), combat()
        for q in use.p.equipage.values():
            q["fatigue"] = 800
        use.p.modules["com"] = 200
        self.assertGreater(bon.chances()["missile"], use.chances()["missile"])
        avant = deepcopy(bon.p.modules)
        while not bon.fin:
            bon.jouer()
        self.assertNotEqual(bon.p.modules, avant)

    def test_la_surchauffe_verrouille_les_armes(self):
        c = combat()
        c.chaleur = 1000
        for cle, valeur in (("missiles", 1), ("laser", True)):
            with self.assertRaises(OrdreInvalide):
                c.ordonner(cle, valeur)

    def test_une_salve_maigre_ne_passe_pas(self):
        """Six missiles saturent la défense ; deux fois trois font bien moins."""
        def degats(salves):
            total = 0
            for g in range(60):
                c = combat(graine=g)
                for n in salves:
                    c.ordonner("missiles", n)
                    c.jouer()
                while c.pas < 6 and not c.fin:
                    c.jouer()
                total += 1000 - c.ennemi
            return total
        self.assertGreater(degats([6, 0]), 1.5 * degats([3, 3]))

    def test_les_salves_simultanees_partagent_la_defense(self):
        c = combat("reseau")
        c.vols = [{"id": i, "camp": "ennemi", "nb": 4, "faux": 1, "arrive": 1} for i in ("E1", "E2")]
        self.assertEqual(c.menace(), {"total": (10, 10), "reels": (8, 8), "arrive": 1})

    def test_negocier_et_se_rendre(self):
        c = combat()
        c.appeler()
        self.assertIsNone(c.fin)
        c.ennemi = 600
        c.appeler()
        self.assertEqual(c.fin, "treve")
        c = combat()
        pieces = c.p.pieces
        self.assertGreater(pieces, 0)
        c.rendre()
        self.assertEqual((c.fin, c.p.pieces), ("reddition", pieces))


def tenir(c, tours=12, **ordres):
    """Garde les mêmes ordres, sans l'IA, jusqu'à la fin."""
    for _ in range(tours):
        if c.fin:
            break
        for cle, valeur in ordres.items():
            if cle != "drones" or c.drones:
                c.ordonner(cle, valeur)
        c.jouer()
    return c


class DronesEtPiratage(unittest.TestCase):
    def test_l_equipe_rouge_retourne_un_vaisseau_sans_equipage_seulement(self):
        self.assertEqual(tenir(combat(adversaire="chasseur", cyber="equipe_rouge"), piratage="attaquer").fin, "retourne")
        c = tenir(combat(adversaire="corsaire", cyber="equipe_rouge"), piratage="attaquer")
        self.assertEqual((c.controle, c.fin), (500, "croisement"))
        self.assertTrue(any("manuel" in t for _, t in c.journal))

    def test_le_piratage_prend_drones_et_ia_mais_pas_les_commandes(self):
        c = combat()
        while not c.ia_muette:
            c.ordonner("drones", "eclairage")
            c.jouer()
        self.assertEqual((c.drones, c.ordres["drones"], c.conseil(), c.prevision()), (0, "bord", None, None))
        self.assertFalse(c.fin)
        for cle, valeur in (("missiles", 1), ("laser", True), ("flanc", "vie")):
            c.ordonner(cle, valeur)
        for mots in (["ia"], ["drones", "attaque"]):
            with self.assertRaises(OrdreInvalide):
                executer_combat(c, mots)
        c.jouer()
        self.assertIn("sans l'IA", c.calcul_equipage())

    def test_drones_a_bord_rien_a_pirater(self):
        c = tenir(combat(adversaire="chasseur"))
        self.assertEqual((c.intrusion, c.drones, c.ia_muette), (0, 4, False))

    def test_un_hacker_garde_les_drones_plus_longtemps(self):
        def restants(cyber, piratage):
            return sum(tenir(combat(graine=g, cyber=cyber), 6, drones="eclairage", piratage=piratage).drones for g in range(20))
        self.assertGreater(restants("hacker", "proteger"), restants("aucun", "rien") + 20)

    def test_les_missions_ont_l_effet_annonce(self):
        c = combat("optique", adversaire="chasseur")
        self.assertEqual(tableau(c, "vols")["lignes"][0][3], "?")
        avant = c.defense()
        c.ordonner("drones", "attaque")
        self.assertEqual(c.defense(), avant - 2)
        c.ordonner("drones", "eclairage")
        self.assertEqual(c.mesures()["niveau"], 1, "ils ne voient rien avant d'être partis")
        c.jouer()
        self.assertEqual(c.mesures()["niveau"], 2)

        def impacts(mission):
            return sum(t.startswith("Impact") for g in range(30) for _, t in tenir(combat(graine=g), 5, drones=mission).journal)
        self.assertLess(impacts("interception"), impacts("bord"))

    def test_un_chasseur_ne_negocie_pas(self):
        c = combat(adversaire="chasseur")
        c.ennemi = 100
        c.appeler()
        self.assertIsNone(c.fin)

    def test_sans_hacker_ni_drones(self):
        c = combat(drones=0)
        for cle, valeur in (("drones", "attaque"), ("piratage", "proteger"), ("drones", "lune")):
            with self.assertRaises(OrdreInvalide):
                c.ordonner(cle, valeur)
        suivre_ia(c)

    def test_les_combats_sont_rares_en_paix(self):
        def compte(conflits):
            tirages = [rencontre(t, conflits) for t in range(1000)]
            return 1000 - tirages.count(None), tirages.count("corsaire")
        self.assertEqual(compte(0), (20, 3))
        self.assertGreater(compte(100)[0], 300)
        self.assertLess(compte(100)[1], compte(100)[0] / 5)


class Technologies(unittest.TestCase):
    def test_chaque_effet_du_chantier_change_le_combat_dans_le_bon_sens(self):
        def avec(**effets):
            c = Combat(Partie("t", "vie", "debris", True), "optique", "militaire", "chasseur", effets=effets)
            c.ordonner("leurres", 2)
            c.ordonner("drones", "eclairage")
            return c
        nu = avec()
        for cle in ("tir", "leurres", "brouillage", "energie_tir", "chiffrement", "piratage", "discretion", "manoeuvre", "capteurs"):
            with self.subTest(cle=cle):
                def mesure(c):
                    bas, haut = c._intervalle(8000, "x")
                    p = c.chances()
                    return {"tir": p["missile"], "leurres": c.leurrage(), "brouillage": -p["impact"], "discretion": -p["impact"],
                            "manoeuvre": -p["impact"], "energie_tir": p["laser"], "chiffrement": -c.bilan_piratage()[1],
                            "piratage": -c.bilan_piratage()[1], "capteurs": bas - haut}[cle]
                self.assertLess(mesure(avec(**{cle: -60})), mesure(nu))
                self.assertLess(mesure(nu), mesure(avec(**{cle: 150})))
        extreme = avec(**dict.fromkeys(nu.ordres, 150), tir=150, energie_tir=150, manoeuvre=150)
        self.assertTrue(all(0 <= v <= 950 for v in extreme.chances().values()))

    def test_sans_bouclier_l_ordre_est_refuse_et_l_ia_le_sait(self):
        c = Combat(Partie("t"), bouclier=False)
        with self.assertRaises(OrdreInvalide):
            c.ordonner("bouclier", True)
        suivre_ia(c)

    def test_les_tourelles_arretent_des_missiles(self):
        def impacts(n):
            return sum(t.startswith("Impact") for g in range(30)
                       for _, t in tenir(Combat(Partie(g), tourelles=n), 5, laser=True).journal)
        self.assertLess(impacts(3), impacts(0))


class Ecran(unittest.TestCase):
    def test_la_technologie_remplit_les_cases(self):
        vrais = {t: tableau(combat(t), "vols")["lignes"][0][3] for t in TECHNOS}
        self.assertEqual(vrais["optique"], "?")
        self.assertTrue(vrais["reseau"].isdecimal())
        self.assertEqual(tableau(combat("optique"), "ordres")["lignes"][0][4], "?")

    def test_les_fourchettes_contiennent_la_verite(self):
        for graine in range(50):
            for techno in TECHNOS:
                c = combat(techno, graine=graine)
                v, m = c.vols[0], c._mesurer(c.vols[0])
                self.assertTrue(m["total"][0] <= v["nb"] + v["faux"] <= m["total"][1])
                if m["reels"]:
                    self.assertTrue(m["reels"][0] <= v["nb"] <= m["reels"][1])

    def test_sans_ia_ni_prevision_ni_conseil(self):
        c = combat("reseau", "aucune")
        self.assertIsNone(c.conseil())
        self.assertEqual(tableau(c, "previsions")["lignes"][1][2], "?")
        with self.assertRaises(OrdreInvalide):
            executer_combat(c, ["ia"])
        self.assertIn("sans l'IA", executer_combat(c, ["brut"]))

    def test_l_ia_de_faction_ment_avec_un_mobile_et_une_trace(self):
        c, honnete = combat(ia="faction"), combat(ia="militaire")
        for x in (c, honnete):
            x.ordonner("missiles", 3)
        self.assertGreater(c.prevision()["touches"], 2 * honnete.prevision()["touches"])
        self.assertIn("environ 0,", c.calcul_equipage(), "le calcul humain doit révéler l'écart")
        c.rendre()
        self.assertTrue({"Mobile", "Occasion", "Calcul"} <= {l.split(" :")[0] for l in c.retour()})

    def test_saisies_invalides(self):
        c = combat()
        avant = dict(c.ordres)
        for mots in (["missiles", "9"], ["missiles", "-1"], ["missiles", "²"], ["missiles"], ["leurres", "5"], ["laser", "peut-etre"],
                     ["flanc", "soute"], ["flanc", "rien"], ["reparer", "soute"], ["radiateurs", "casses"], ["drones", "3"], ["piratage", "attaquer"], ["danser", "1"]):
            with self.subTest(mots=mots), self.assertRaises(OrdreInvalide):
                executer_combat(c, mots)
        self.assertEqual(c.ordres, avant)

    def test_chaque_ordre_s_explique(self):
        c = combat()
        for cle, valeur in (("missiles", "6"), ("antimissiles", "4"), ("leurres", "1"), ("laser", "oui"), ("bouclier", "oui"),
                            ("radiateurs", "rentres"), ("flanc", "reacteur"), ("reparer", "survie"), ("reparer", "rien")):
            self.assertGreater(len(executer_combat(c, [cle, valeur])), 15)
        c = combat(cyber="hacker")
        for cle, valeur in [("drones", m) for m in MISSIONS] + [("piratage", x) for x in ("rien", "proteger", "attaquer")]:
            self.assertGreater(len(executer_combat(c, [cle, valeur])), 15)
        c.ordonner("flanc", "reacteur")
        self.assertEqual(c.ordres["reparer"], None)
        self.assertEqual(c.ordres["flanc"], "reacteur")
        self.assertIn("reacteur", S.MODULES)


if __name__ == "__main__":
    unittest.main()
