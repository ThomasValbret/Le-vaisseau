"""Un moteur fort tombe vers la planète et pousse au plus bas, au départ comme à l'arrivée. Voir puits.py."""

import unittest
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import detours as DT
from chantier import propulsions as PR
from chantier import puits as PU
from chantier import quarts as Q
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.spatial3d import dot, norme, sub, unit
from tests.aide import module_parole_a_fission, officiers

setUpModule = module_parole_a_fission

JOUR = 86400.0


def navire(jour):
    """La Parole avec six cœurs chauffés, et de l'hydrogène à la place du gaz et des soutes."""
    c, gaz, soutes = officiers(Carriere("a")), 2, 1
    c.jour = jour
    for case, t in list(c.vaisseau.tuiles()):
        if t["type"] == "moteur_ionique":
            t["type"] = "moteur_nucleaire" if case in {(6, 5), (13, 5), (6, 6), (13, 6), (9, 8), (10, 8)} else "radiateur"
        elif t["type"] == "reservoir_gaz" and gaz:
            gaz -= 1   # pour les tuyères à gaz froid
        elif t["type"] == "soute" and soutes:
            soutes -= 1
        elif t["type"] in ("reservoir_gaz", "soute"):
            t["type"] = "reservoir_hydrogene"
    return c


def grandes_reserves():
    """Une soute pour l'année et des réservoirs un peu plus serrés : le reste de la place va à l'hydrogène."""
    return patch.dict(C.TUILES, soute=C.TUILES["soute"] | {"rations": 8000}, reservoir_hydrogene=C.TUILES["reservoir_hydrogene"] | {"tonnes": 22})


def mission(c, de="Terre", vers="Mars"):
    return {**c.mission_suivante(), "de": de, "vers": vers, "etapes": []}


class Geste(unittest.TestCase):
    """La plongée elle-même, sans vaisseau."""

    def setUp(self):
        self.depart, self.arrivee = (PU.ouvrir(lieu, sens, (2000.0, 1500.0, 100.0), 0.6, 0.0) for lieu, sens in (("Terre", 1), ("Mars", -1)))

    def test_on_passe_au_plus_bas_a_la_hauteur_prevue(self):
        for x in (self.depart, self.arrivee):
            astre = PU.ASTRES[x["lieu"]]
            bas = min(norme(PU.plongee(x, x["duree"] * i / 4000)[0]) for i in range(4001))
            self.assertAlmostEqual(bas, astre.rayon + astre.ras, delta=0.02 * (astre.rayon + astre.ras))

    def test_au_plus_bas_on_va_dans_le_sens_de_la_poussee(self):
        for x, sens in ((self.depart, 1), (self.arrivee, -1)):
            _, vite = PU.plongee(x, x["duree"] if sens > 0 else 0.0)
            self.assertGreater(sens * dot(unit(vite), unit(PU.cap(x))), 0.999)

    def test_toute_la_poussee_est_due_a_la_fin(self):
        for x in (self.depart, self.arrivee):
            du = [PU.permis(x, x["duree"] * i / 200)[0] for i in range(201)]
            self.assertEqual(du, sorted(du))
            self.assertGreaterEqual(du[-1], x["elan"] - 1e-6)

    def test_plonger_coute_moins_que_filer_droit(self):
        self.assertLess(self.depart["elan"], norme(self.depart["vitesse"]))

    def test_ni_un_moteur_faible_ni_une_lune(self):
        self.assertIsNone(PU.plonger("Terre", 3000.0, 0.001))
        self.assertIsNone(PU.plonger("Lune", 3000.0, 0.6))


class Vol(unittest.TestCase):
    """De la Terre à Mars. Le départ est volé une fois ; chaque essai le reprend."""

    @classmethod
    def setUpClass(cls):
        reserves = grandes_reserves()
        reserves.start()
        cls.addClassCleanup(reserves.stop)
        c = navire(75)
        Q.activer(c)
        mi = mission(c)
        with patch.object(type(c), "mission_suivante", lambda _: mi):
            c.voler("nucleaire", "reserves")
            c.partir()
        B3.ouvrir(c)
        cls.plan, cls.plein = c.mission["plan"], c.bord3d.vol.ergols["hydrogene"]
        B3.avancer(c, 120)
        cls.tot = c.exporter()
        for _ in range(60):
            if not c.vie["solaire"].get("plongee"):
                break
            B3.avancer(c, 60)
        cls.sorti = c.exporter()

    def reprendre(self, partie):
        c = Carriere.importer(partie)
        B3.ouvrir(c)
        return c

    def brule(self, c):
        return (self.plein - c.bord3d.vol.ergols["hydrogene"]) / 1000

    def test_le_plan_dit_ou_l_on_plonge(self):
        self.assertEqual(self.plan["plongees"], {"depart": True, "arrivee": True})
        self.assertIsNone(self.plan["refus"])

    def test_le_pilote_quitte_la_terre_comme_prevu(self):
        c = self.reprendre(self.tot)
        x = c.vie["solaire"]["plongee"]
        self.assertEqual((x["lieu"], x["sens"]), ("Terre", 1))
        d = self.reprendre(self.sorti)
        self.assertNotIn("plongee", d.vie["solaire"])
        attendu = PR.masse(navire(75)) * (1 - 2.718281828 ** (-x["elan"] / (d.bord3d.vol.propulseurs[0].ejection)))
        self.assertAlmostEqual(self.brule(d), attendu, delta=0.06 * attendu)

    def test_la_partie_se_reprend_pendant_la_plongee(self):
        c = Carriere.importer(self.tot)
        self.assertEqual(self.reprendre(c.exporter()).vie["solaire"]["plongee"], self.reprendre(self.tot).vie["solaire"]["plongee"])

    def test_on_ne_se_detourne_ni_ne_coupe_au_plus_pres(self):
        c = self.reprendre(self.tot)
        self.assertIn("planète", DT.chiffrer(c, jours=2)["refus"])
        self.assertEqual(DT.couper(c, 1)["quai"], 1)
        self.assertIn("planète", DT.couper(c, -1)["refus"])
        self.assertEqual(PR.suites(c), [])

    def test_la_carte_montre_la_plongee_puis_la_route(self):
        c = self.reprendre(self.tot)
        vol = DT.position(c)
        jour, lieu = vol["route"][0]
        self.assertLess(norme(sub(lieu, tuple(B3._port(c, "Terre", jour)[0]))), 2.0e8)
        jour, lieu = vol["route"][-1]
        self.assertLess(norme(sub(lieu, tuple(B3._port(c, "Mars", jour)[0]))), 1.0e9)

    def test_l_arrivee(self):
        """Le vaisseau file jusqu'à douze jours de Mars, corrige sa route, tombe, freine au plus bas et s'amarre."""
        c = self.reprendre(self.sorti)
        s, vol = c.vie["solaire"], c.bord3d.vol
        t = s["arrivee"] - 12 * JOUR
        p, v = TF.propager(tuple(s["position"]), tuple(s["vitesse"]), t - s["secondes"])
        s["position"], s["vitesse"], s["secondes"] = list(p), list(v), t
        vol.position = p
        vol._vitesse(v)
        vus = set()
        for _ in range(24 * 14):
            B3.avancer(c, 60)
            x = c.vie["solaire"].get("plongee")
            if x:
                vus.add((x["lieu"], x["sens"]))
            if B3.au_port(c):
                break
        self.assertTrue(B3.au_port(c))
        self.assertEqual(vus, {("Mars", -1)})
        self.assertLess(norme(c.bord3d.vol.omega), 0.01)
        self.assertLessEqual(c.vie["solaire"]["secondes"], (self.plan["jours"] + 1) * JOUR)


class Moteur(unittest.TestCase):
    def test_un_moteur_eteint_refroidit(self):
        """La durée d'un moteur est celle d'une poussée d'affilée, pas celle de toute sa vie."""
        c = navire(75)
        B3.ouvrir(c)
        sim = c.bord3d
        moteur = next(p for p in sim.vol.propulseurs if p.carburant == "hydrogene")
        sim.brules[moteur.source] = 3600.0
        sim.avancer(1800.0)
        self.assertAlmostEqual(sim.brules[moteur.source], 1800.0, delta=1.0)


if __name__ == "__main__":
    unittest.main()
