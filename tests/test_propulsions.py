import unittest
from math import exp, inf, sqrt
from unittest.mock import patch

from chantier import contenu as C
from chantier import personnel as P
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from technologies.catalogue import TECHNOS

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises

MARS = {"de": "Terre", "vers": "Mars"}


def equiper(c, *types):
    for i, t in enumerate(types):
        c.vaisseau.placer((50 + 2 * i, 50), t, "titane")
    return c


def par(c, mission=MARS):
    return {(p["moteur"], p["allure"]): p for p in PR.plans(c, mission)}


class Vols(unittest.TestCase):
    def test_chaque_moteur_a_ses_ameliorations_nommees(self):
        connus = {(t, champ.split(".")[1]) for x in TECHNOS.values() for champ in x.vaisseau if "." in champ for t in [champ.split(".")[0]]}
        for cle, p in PR.PROPULSIONS.items():
            champs = {champ for t, champ in connus if t in p["tuiles"]}
            self.assertGreaterEqual(len(champs & {"poussee", "ejection", "duree", "allumage"}), 2, cle)
        c = Carriere()
        c.vaisseau.placer(next(p for p, t in c.vaisseau.tuiles() if t["type"] == "moteur"), "moteur_ionique", "acier")
        avant = PR.caracteristiques(c, "ionique")
        for champ, x in (("ejection", 8), ("duree", 12), ("allumage", -10), ("poussee", 8)):
            c.vaisseau.effets = {f"moteur_ionique.{champ}": x}
            self.assertAlmostEqual(PR.caracteristiques(c, "ionique")[champ], avant[champ] * (1 + x / 100), places=6)

    def test_la_mecanique(self):
        d, a, jet = 1.5 * PR.UA, 0.1, 1e7
        plein = PR.voler(d, a, "continue", jet, 1000)
        self.assertAlmostEqual(plein["jours"], 2 * sqrt(d / a) / PR.JOUR, delta=0.01)
        self.assertAlmostEqual(plein["carburant"], 1000 * (1 - exp(-2 * sqrt(d * a) / jet)), delta=0.1)  # l'équation des fusées
        demi, longue = PR.voler(d, a, "derive", jet, 1000), PR.voler(d, a, "longue_derive", jet, 1000)
        self.assertAlmostEqual(demi["jours"] / plein["jours"], 1.155, delta=0.01)
        self.assertAlmostEqual(demi["dv"] / plein["dv"], 0.577, delta=0.01)
        self.assertGreater(longue["jours"], demi["jours"])
        self.assertLess(longue["carburant"], demi["carburant"])
        self.assertAlmostEqual(PR.voler(d, a, "continue", 2 * jet, 1000)["carburant"] / plein["carburant"], 0.5, delta=0.02)
        self.assertEqual(PR.voler(d, a, "continue")["carburant"], 0)

    def test_les_reserves_reglent_la_derive(self):
        d, avant = 1.5 * PR.UA, inf
        for tonnes in (2, 5, 10, 15):
            v = PR.voler(d, 0.1, "reserves", 1e7, 1000, tonnes)
            self.assertAlmostEqual(v["carburant"], tonnes, delta=0.05)
            self.assertLess(v["jours"], avant)
            avant = v["jours"]
        self.assertEqual(PR.voler(d, 0.1, "reserves", 1e7, 1000, 500)["derive"], 0)
        self.assertIsNone(PR.voler(d, 0.1, "reserves", 1e7, 1000, 0))
        court = PR.voler(d, 5, "reserves", 1e7, 1000, 500, None, (0, 0), 2)  # un moteur qui ne tient que deux heures
        self.assertAlmostEqual(court["poussee"], 2, delta=0.01)
        self.assertGreater(court["derive"], 0.5)

    def test_rien_ne_depasse_la_lumiere(self):
        d = 4.25 * 365.25 * PR.JOUR * PR.LUMIERE  # Proxima
        v = PR.voler(d, PR.G, "continue")
        self.assertAlmostEqual(v["jours"] / 365.25, 5.87, delta=0.1)     # valeurs connues d'un voyage à un g
        self.assertAlmostEqual(v["jours_bord"] / 365.25, 3.54, delta=0.1)
        self.assertAlmostEqual(v["vitesse"], 0.95, delta=0.01)
        for allure in ("derive", "longue_derive", "survol"):
            for a in (0.1, 10, 250):
                v = PR.voler(d, a, allure)
                self.assertLess(v["vitesse"], 1)
                self.assertGreater(v["jours"], 4.25 * 365.25)
                self.assertLess(v["jours_bord"], v["jours"])
        relais = PR.voler(d, 5, "relais", frein=(5, 1e7))
        self.assertAlmostEqual(relais["jours"], PR.voler(d, 5, "continue")["jours"], delta=1)

    def test_les_phases_se_suivent(self):
        p = PR.voler(PR.UA, 0.1, "derive") | {"allure": "derive"}
        self.assertEqual([PR.phase(p, f)[0] for f in (0, 0.24, 0.5, 0.76, 1)], ["accélération", "accélération", "dérive", "freinage", "freinage"])
        self.assertEqual(PR.phase(p, 0.5)[1], 0)
        p = PR.voler(PR.UA, 0.1, "continue") | {"allure": "continue"}
        self.assertNotIn("dérive", [PR.phase(p, f / 10)[0] for f in range(11)])


class Corps(unittest.TestCase):
    def test_on_supporte_moins_longtemps_que_fort(self):
        heures = (0.01, 1, 24, 240, 5000)
        g = [PR.endurance(h) for h in heures]
        self.assertEqual(g, sorted(g, reverse=True))
        self.assertLessEqual(g[0], 6)
        self.assertLess(g[-1], 1.2)

    def test_l_equipement_releve_la_limite(self):
        c = Carriere(3)
        nom, _ = PR.fragile(c)
        base = PR.limite(c)(1)
        for f in (c.capitaine, *c.equipage.values()):
            P.vie(f)["implants"]["endurance_g"] = {"actif": True}
        self.assertAlmostEqual(PR.limite(c)(1) / base, 1.4, delta=0.01)
        avec = PR.limite(c)(1)
        equiper(c, "cuve_g", "cuve_g", "cuve_g")
        self.assertGreater(PR.limite(c)(1), avec * 1.3)
        avant = PR.fragile(c)[1]
        c.equipage[nom]["repos"] = c.jour + 9
        self.assertLess(PR.fragile(c)[1], avant)

    def test_sans_equipage_seule_la_structure_compte(self):
        d, a = 0.00257 * PR.UA, 200
        habite = PR.voler(d, a, "continue", tolere=PR.limite(Carriere(3)))
        vide = PR.voler(d, a, "continue")
        self.assertEqual(vide["acceleration"], 200)
        self.assertLess(habite["acceleration"], 30)
        self.assertLess(vide["jours"], habite["jours"])
        self.assertIsNone(PR.voler(d, a, "survol", tolere=PR.limite(Carriere(3))))
        self.assertLess(PR.voler(d, a, "survol")["jours"], vide["jours"])
        c = Carriere(3)
        with patch.object(PR, "caracteristiques", return_value={"poussee": 1e6, "ejection": 1e5, "duree": 1e4, "allumage": 5, "carburant": "fusion", "tonnes": 60}):
            self.assertEqual(PR.utile(c, 1, False)[0], PR.STRUCTURE)
            self.assertEqual(PR.utile(c, 1)[0], PR.limite(c)(1))
            self.assertEqual(PR.utile(c, 1, True, 4), (0.0, None))


class Voyages(unittest.TestCase):
    def test_chaque_propulsion_se_monte(self):
        for k, x in PR.PROPULSIONS.items():
            for t in x["tuiles"]:
                self.assertTrue(C.TUILES[t].get("poussee") or C.TUILES[t].get("jet"), t)
                self.assertIn(C.TUILES[t].get("techno", "moteur_fusion"), TECHNOS)
                self.assertIn(k, PR.moteurs(equiper(Carriere(3), t).vaisseau))
            self.assertLessEqual(set(x["allures"]), set(PR.ALLURES))

    def test_chacune_a_ses_limites(self):
        v = par(equiper(Carriere(3), "moteur_chimique", "voile_solaire", "voile_laser", "moteur_ionique", "moteur_pulse"))
        self.assertIsNone(v["fusion", "continue"]["refus"])
        self.assertIsNone(v["fusion", "derive"]["refus"])
        self.assertIn("ergols", v["chimique", "continue"]["refus"])
        self.assertIn("d'affilée", v["chimique", "continue"]["refus"])
        self.assertIn("vivres", v["voile_solaire", "continue"]["refus"])
        self.assertEqual(v["voile_laser", "continue"]["tonnes"], {})
        self.assertIsNone(v["voile_laser", "relais"]["refus"])
        self.assertIn("voile magnétique", v["voile_laser", "voile_frein"]["refus"])
        self.assertFalse(any(allure == "survol" for _, allure in v))
        for k, (techno, a, allures, _) in PR.SANS_PORT.items():
            self.assertIn(techno, TECHNOS)
            for allure in allures:
                self.assertTrue(PR.voler(PR.UA, a, allure), k)
        v = par(equiper(Carriere(3), "plateau_impulsion", "ramasseur", "magnetovoile", "anneau_projectiles"), {"de": "Terre", "vers": "Vénus"})
        self.assertIn("titre", v["explosions", "continue"]["refus"])
        self.assertIn("piste", v["piste", "derive"]["refus"])
        self.assertIsNone(v["faisceau", "relais"]["refus"])
        self.assertNotIn("voile magnétique", v["faisceau", "voile_frein"]["refus"] or "")  # elle se freine elle-même
        self.assertIn("émetteur au départ", v["projectiles", "relais"]["refus"])
        loin = par(equiper(Carriere(3), "voile_laser"), {"de": "Terre", "vers": "Ceinture"})
        self.assertIn("deux bouts", loin["voile_laser", "continue"]["refus"])
        self.assertNotIn("émetteur", loin["voile_laser", "relais"]["refus"] or "")

    def test_le_capitaine_choisit_et_le_pilote_rattrape(self):
        c = Carriere(3)
        long = c.plan(MARS)
        self.assertEqual(long["allure"], "longue_derive")  # la plus économe que les vivres permettent
        self.assertLess(long["jours_bord"], c.autonomie(MARS))
        self.assertEqual(c.plan(c.mission_suivante())["allure"], "longue_derive")  # vers la Lune, elle passe
        c.modele = "cargo"
        self.assertEqual(c.plan(MARS)["allure"], "continue")
        c.voler("fusion", "derive")
        self.assertEqual(c.plan(MARS)["allure"], "derive")
        c = Carriere.importer(c.exporter())
        self.assertEqual(c.plan(MARS)["allure"], "derive")
        c.voler("fusion", "longue_derive")  # trop long pour les vivres
        self.assertIsNone(c.plan(MARS)["refus"])
        c.partir()
        self.assertEqual(c.mission["duree"], c.mission["plan"]["jours"])
        self.assertIn("En ce moment", executer(c, "vol")[1])
        for faux in (("antimatiere", "continue"), ("fusion", "survol"), ("fusion", "x")):
            with self.assertRaises(Interdit):
                Carriere(3).voler(*faux)

    def test_chaque_caracteristique_vient_des_tuiles_et_des_technologies(self):
        champs = {"poussee": "poussee", "ejection": "ejection", "duree": "duree", "allumage": "allumage"}
        for k, x in PR.PROPULSIONS.items():
            c = equiper(Carriere(3), x["tuiles"][-1])
            for champ in champs:
                avant = PR.caracteristiques(c, k)[champ]
                for t in x["tuiles"]:
                    c.vaisseau.effets[f"{t}.{champ}"] = 10
                self.assertAlmostEqual(PR.caracteristiques(c, k)[champ], avant * 1.1, delta=avant * 0.001 + 1e-9, msg=(k, champ))
        c = Carriere(3)
        c.vaisseau.effets["reservoir.tonnes"] = 10
        self.assertAlmostEqual(c.vaisseau.carburants()["fusion"], 66)

    def test_le_carburant_pese(self):
        c = Carriere(3)
        avant = c.plan(MARS)
        m = PR.masse(c)
        equiper(c, *["reservoir_liquide"] * 4)
        self.assertGreater(PR.masse(c), m + 240)
        apres = c.plan(MARS)
        self.assertGreaterEqual(apres["jours"], avant["jours"])
        self.assertGreater(apres["tonnes"]["fusion"], avant["tonnes"]["fusion"])

    def test_un_appoint_lance_le_vaisseau(self):
        lune = {"de": "Terre", "vers": "Lune"}
        c = equiper(Carriere(3), "propulseur_solide", "plateau_impulsion")
        self.assertEqual(PR.appoints(c), ["solide"])  # sans titre, pas de charges
        c.voler("fusion", "derive")
        seul = c.plan(MARS)
        c.voler("fusion", "derive", "solide")
        self.assertEqual(c.plan(MARS)["appoint"], "solide")
        self.assertEqual(c.plan(lune)["tonnes"]["propulseur_solide"], 14)
        with patch.object(PR, "elan", return_value=(80000, 5)):
            p = c.plan(MARS)
        self.assertLess(p["jours"], seul["jours"])
        self.assertLess(p["tonnes"]["fusion"], seul["tonnes"]["fusion"])
        self.assertIn("lancée par", executer(c, "vol")[1])
        with self.assertRaises(Interdit):
            c.voler("fusion", "derive", "chimique")

    def test_regler_un_moteur(self):
        c = Carriere(3)
        avant, jour = PR.caracteristiques(c, "fusion"), c.jour
        executer(c, "regler fusion economie")
        apres = PR.caracteristiques(c, "fusion")
        self.assertEqual(c.jour, jour + 2)
        self.assertGreater(apres["ejection"], avant["ejection"])
        self.assertLess(apres["poussee"], avant["poussee"])
        self.assertEqual(Carriere.importer(c.exporter()).reglages, {"fusion": "economie"})
        for faux in (("fusion", "x"), ("hall", "economie")):
            with self.assertRaises(Interdit):
                c.regler(*faux)
        for p in c.equipage.values():
            p["technique"] = 100
        with self.assertRaises(Interdit):
            c.regler("fusion", "standard")
        self.assertIn("economie", executer(c, "moteurs")[1])

    def test_glisser_de_cote_evite_des_chocs(self):
        c = Carriere(3)
        self.assertEqual(PR.esquive(c), 0)
        equiper(c, "tuyeres_liquides", "tuyeres_froides")
        self.assertGreater(PR.esquive(c), 0.1)
        equiper(c, *["tuyeres_liquides"] * 30)
        self.assertEqual(PR.esquive(c), 0.4)

    def test_un_depart_sale_ou_brutal_se_paie(self):
        c = Carriere(3)
        f, avant = C.LIEUX[c.lieu]["faction"], c.vie["fatigue"]
        n = c.relations[f]
        PR.partir(c, {"moteur": "nucleaire", "acceleration": 3 * PR.G})
        self.assertLess(c.relations[f], n)
        self.assertGreater(c.vie["fatigue"], avant)


if __name__ == "__main__":
    unittest.main()
