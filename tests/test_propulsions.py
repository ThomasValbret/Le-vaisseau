import unittest
from math import inf, sqrt
from unittest.mock import patch

from chantier import contenu as C
from chantier import personnel as P
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from technologies.catalogue import TECHNOS

MARS = {"de": "Terre", "vers": "Mars"}


def equiper(c, *types):
    for i, t in enumerate(types):
        c.vaisseau.placer((50 + 2 * i, 50), t, "titane")
    return c


def par(c, mission=MARS):
    return {(p["moteur"], p["allure"]): p for p in PR.plans(c, mission)}


class Vols(unittest.TestCase):
    def test_la_mecanique(self):
        d, a = 1.5 * PR.UA, 0.1
        plein = PR.voler(d, a, "continue", 1)
        self.assertAlmostEqual(plein["jours"], 2 * sqrt(d / a) / PR.JOUR, delta=0.01)
        demi, longue = PR.voler(d, a, "derive", 1), PR.voler(d, a, "longue_derive", 1)
        self.assertAlmostEqual(demi["jours"] / plein["jours"], 1.155, delta=0.01)
        self.assertAlmostEqual(demi["ergols"] / plein["ergols"], 0.577, delta=0.01)
        self.assertGreater(longue["jours"], demi["jours"])
        self.assertLess(longue["ergols"], demi["ergols"])

    def test_les_reserves_reglent_la_derive(self):
        d = 1.5 * PR.UA
        avant = inf
        for ergols in (2, 5, 10, 20):
            v = PR.voler(d, 0.1, "reserves", 1, ergols)
            self.assertAlmostEqual(v["ergols"], ergols, delta=0.05)
            self.assertLess(v["jours"], avant)
            avant = v["jours"]
        self.assertEqual(PR.voler(d, 0.1, "reserves", 1, 500)["derive"], 0)
        self.assertIsNone(PR.voler(d, 0.1, "reserves", 1, 0))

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
        relais = PR.voler(d, 5, "relais", 0, inf, None, 5)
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

    def test_le_plus_fragile_decide_et_l_equipement_aide(self):
        c = Carriere(3)
        nom, n = PR.fragile(c)
        base = PR.limite(c)(1)
        for f in (c.capitaine, *c.equipage.values()):
            P.vie(f)["implants"]["endurance_g"] = {"actif": True}
        self.assertAlmostEqual(PR.limite(c)(1) / base, 1.4, delta=0.01)
        avec = PR.limite(c)(1)
        equiper(c, "cuve_g", "cuve_g", "cuve_g")
        self.assertGreater(PR.limite(c)(1), avec * 1.5)
        avant = PR.fragile(c)[1]
        c.equipage[nom]["repos"] = c.jour + 9
        self.assertLess(PR.fragile(c)[1], avant)

    def test_sans_equipage_seule_la_structure_compte(self):
        d, a = 0.00257 * PR.UA, 200
        habite = PR.voler(d, a, "continue", 0, inf, PR.limite(Carriere(3)))
        vide = PR.voler(d, a, "continue")
        self.assertEqual(vide["acceleration"], 200)
        self.assertLess(habite["acceleration"], 30)
        self.assertLess(vide["jours"], habite["jours"])
        self.assertIsNone(PR.voler(d, a, "survol", 0, inf, PR.limite(Carriere(3))))
        self.assertLess(PR.voler(d, a, "survol")["jours"], vide["jours"])
        c = Carriere(3)
        with patch.object(PR, "poussee", return_value=1e6):
            self.assertEqual(PR.utile(c, 1, False)[0], PR.STRUCTURE)
            self.assertEqual(PR.utile(c, 1)[0], PR.limite(c)(1))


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
        self.assertIn("vivres", v["voile_solaire", "continue"]["refus"])
        self.assertEqual(v["voile_laser", "continue"]["ergols"], 0)
        self.assertIsNone(v["voile_laser", "relais"]["refus"])
        self.assertIn("voile magnétique", v["voile_laser", "voile_frein"]["refus"])
        self.assertFalse(any(allure == "survol" for _, allure in v))
        for k, (techno, a, conso, allures, _) in PR.SANS_PORT.items():
            self.assertIn(techno, TECHNOS)
            for allure in allures:
                self.assertTrue(PR.voler(PR.UA, a, allure, conso), k)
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

    def test_un_depart_sale_ou_brutal_se_paie(self):
        c = Carriere(3)
        f, avant = C.LIEUX[c.lieu]["faction"], c.vie["fatigue"]
        n = c.relations[f]
        PR.partir(c, {"moteur": "nucleaire", "acceleration": 3 * PR.G})
        self.assertLess(c.relations[f], n)
        self.assertGreater(c.vie["fatigue"], avant)


if __name__ == "__main__":
    unittest.main()
