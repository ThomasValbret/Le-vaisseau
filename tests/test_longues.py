"""Une route de plus d'un tour du Soleil, pour un moteur qui n'a pas la force de la faire en deux poussées. Voir longues.py."""

import unittest
from copy import deepcopy
from math import pi
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import detours as DT
from chantier import longues as LG
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul, norme, sub
from tests.aide import module_parole_a_fission, officiers, quitter_la_planete

setUpModule = module_parole_a_fission   # un moteur assez faible pour en avoir besoin

JOUR = 86400.0
FAIBLE = 3e-4   # m/s² : La Parole à fission


class Calcul(unittest.TestCase):
    """De la Terre à Vénus, sans vaisseau."""

    @classmethod
    def setUpClass(cls):
        c = Carriere("a")
        cls.duree = 360 * JOUR
        cls.depart = tuple(map(tuple, B3._port(c, "Terre", 241)))
        cls.port = tuple(map(tuple, B3._port(c, "Vénus", 241 + 360)))
        cls.elans = LG.route(*cls.depart, *cls.port, cls.duree)

    def test_deux_poussees_n_y_suffisent_pas(self):
        self.assertGreater(sum(TF.deux_poussees(*self.depart, *self.port, self.duree, FAIBLE)[:2]), self.duree)

    def test_la_route_mene_au_port_a_la_bonne_vitesse(self):
        """On refait le voyage heure par heure, en gardant poussée et cap pendant chaque tronçon, comme le pilote."""
        self.assertIsNotNone(self.elans)
        elans = LG.suivre(*self.depart, *self.port, self.duree, self.elans, 45)   # des tronçons de huit jours : le pilote refait le compte bien plus souvent encore
        (p, v), pas, h = self.depart, self.duree / 45, 3600.0
        for dv in elans:
            for _ in range(round(pas / h)):
                p, v = TF.propager(p, v, h / 2)
                p, v = TF.propager(p, add(v, mul(dv, h / pas)), h / 2)
        self.assertLess(norme(sub(p, self.port[0])), 0.005 * TF.UA)   # le pilote corrige ce reste en route
        self.assertLess(norme(sub(v, self.port[1])), 200)

    def test_elle_fait_plus_d_un_tour(self):
        self.assertGreater(LG._suivre(*self.depart, self.duree / len(self.elans), self.elans)[1], 2 * pi)

    def test_elle_coute_a_peu_pres_l_ecart_des_vitesses(self):
        ecart = norme(self.port[1]) - norme(self.depart[1])   # pousser en tournant : rien à gagner, presque rien à perdre
        self.assertLess(LG.total(self.elans), 1.4 * ecart)
        self.assertGreater(LG.total(self.elans), ecart)

    def test_jamais_plus_fort_que_le_moteur(self):
        pointe = LG.pointe(self.elans, self.duree)
        x = LG.tenir(*self.depart, *self.port, self.duree, self.elans, 0.9 * pointe)
        self.assertLessEqual(LG.pointe(x, self.duree), 0.9 * pointe)
        self.assertGreaterEqual(LG.total(x), 0.99 * LG.total(self.elans))
        self.assertIsNone(LG.tenir(*self.depart, *self.port, self.duree, self.elans, 0.3 * pointe))

    def test_refaite_de_la_ou_l_on_est_elle_ne_change_guere(self):
        pas = self.duree / len(self.elans)
        (p, v), fin = LG._suivre(*self.depart, pas, self.elans)[0][0], self.duree - pas
        p, v = TF.propager(p, v, pas / 2)
        x = LG.suivre(p, v, *self.port, fin, self.elans[1:])
        self.assertAlmostEqual(LG.total(x), LG.total(self.elans[1:]), delta=20)


def mission(c, vers="Vénus"):
    return {**c.mission_suivante(), "de": "Lune", "vers": vers, "etapes": []}


class Plan(unittest.TestCase):
    def ouvertes(self, jour):
        c = Carriere("a")
        c.jour, c.lieu = jour, "Lune"
        return [p for p in PR.plans(c, mission(c)) if not p["refus"]]

    def test_venus_s_ouvre_et_se_ferme(self):
        for jour, ouvert in ((241, True), (300, True), (450, False), (540, False)):
            self.assertEqual(bool(self.ouvertes(jour)), ouvert, jour)

    def test_plus_de_poussee_coute_plus_de_gaz(self):
        r = {p["allure"]: p for p in self.ouvertes(300)}
        vite, sobre = r["rapide"], r["derive"]
        self.assertTrue(vite["longue"] and sobre["longue"])
        self.assertLess(vite["jours"], sobre["jours"])
        self.assertGreater(vite["tonnes"]["gaz"], sobre["tonnes"]["gaz"])

    def test_mars_garde_ses_deux_poussees_quand_elles_suffisent(self):
        c = Carriere("a")
        c.jour, c.lieu = 40, "Lune"
        r = [p for p in PR.plans(c, mission(c, "Mars")) if not p["refus"]]
        self.assertTrue(r)
        self.assertFalse(any(p.get("longue") for p in r))


class Vol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = officiers(Carriere("a"))
        c.jour, c.lieu = 300, "Lune"
        Q.activer(c)
        m = mission(c)
        with patch.object(type(c), "mission_suivante", lambda _: m):
            c.voler("ionique", "rapide")
            c.partir()
        B3.ouvrir(c)
        B3.avancer(c, 60)
        quitter_la_planete(c)
        B3.avancer(c, 60)
        cls.tot = c.exporter()

    def setUp(self):
        self.c = Carriere.importer(deepcopy(self.tot))
        B3.ouvrir(self.c)
        B3._garder_appoint(self.c)
        self.s = self.c.vie["solaire"]

    def test_le_pilote_suit_la_route_et_tient_la_date(self):
        c, s = self.c, self.s
        self.assertIn("longue", s)
        avant, gaz = s["arrivee"], c.bord3d.vol.ergols["gaz"]
        self.assertGreater(B3.marge_freinage(c), 1.0)
        B3.avancer(c, 4 * 1440)
        self.assertAlmostEqual(s["arrivee"], avant, delta=5 * JOUR)
        self.assertLess(c.bord3d.vol.ergols["gaz"], gaz)
        vol = DT.position(c)
        self.assertIn("Soleil", vol["phase"])
        fin = tuple(map(float, vol["route"][-1][1]))
        self.assertLess(norme(sub(fin, tuple(B3._but(c, s, s["arrivee"])[0]))), 0.02 * TF.UA)

    def test_couper_les_moteurs_recule_l_arrivee_sans_perdre_la_route(self):
        d = DT.couper(self.c, 3)
        self.assertIsNone(d["refus"])
        DT.retarder(self.c, 3, d)
        B3.avancer(self.c, 60)
        self.assertIn("longue", self.s)
        self.s["coupe"] = 0.0
        B3.avancer(self.c, 60)
        self.assertIn("longue", self.s)

    def test_la_fin_de_la_route_mene_a_la_descente(self):
        """Dix jours avant la descente, on place le vaisseau là où la route devait le mener."""
        c, s = self.c, self.s
        t = s["arrivee"] - 10 * JOUR
        p, v = TF.propager(*map(tuple, B3._but(c, s, s["arrivee"])), -10 * JOUR)
        s["position"], s["vitesse"], s["secondes"] = list(p), list(add(v, (40.0, 0.0, 0.0))), t
        c.bord3d.vol.position = p
        c.bord3d.vol._vitesse(tuple(s["vitesse"]))
        s["longue"] = {"elans": [[0.0, 0.0, 0.0]] * 8}
        for _ in range(16):
            B3.avancer(c, 1440)
            if s.get("evasion"):
                break
        self.assertEqual(s["evasion"]["sens"], -1)

    def test_un_freinage_un_peu_court_va_au_bout(self):
        """À un jour et demi de la descente, il faudrait un quart de poussée en trop : on donne tout, au lieu de refaire un mois de route."""
        c, s, r = self.c, self.s, 1.5 * JOUR
        s.pop("longue")
        descente = s["porte"]["duree"]
        fin, trop = s["arrivee"], 1.25 * B3.acceleration_disponible(c) * r
        p, v = TF.propager(*map(tuple, B3._but(c, s, fin)), -r)
        s |= {"position": list(add(p, (-trop * r / 2, 0.0, 0.0))), "vitesse": list(add(v, (trop, 0.0, 0.0))), "secondes": fin - r, "finit": True}
        c.bord3d.vol.position = tuple(s["position"])
        c.bord3d.vol._vitesse(tuple(s["vitesse"]))
        B3.avancer(c, 2880)
        self.assertEqual(s["evasion"]["sens"], -1)
        self.assertLess(s["arrivee"], fin + 1.2 * descente)

    def test_le_calcul_repond_a_toutes_les_heures_d_arrivee(self):
        """Vers l'autre côté du Soleil, corriger l'inclinaison se remet à plus tard. À la limite, le calcul ne doit pas hésiter sans fin."""
        p, v = (7.918e10, 1.2023e11, -3.6e3), (-27550.6, 16181.4, 0.0)
        port, vport = (-1.70177e11, -4.7172e10, 1.98e8), (1822.7, -27762.0, -381.3)
        for h in range(0, 24 * 20, 6):
            q, w = TF.propager(port, vport, h * 3600.0)
            self.assertLess(TF.lancer(p, v, q, w, 11.6e6 + h * 3600.0, 6e-4, 0.0)[0], 60 * JOUR, h)


if __name__ == "__main__":
    unittest.main()
