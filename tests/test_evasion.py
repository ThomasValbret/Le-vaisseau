"""Un moteur trop faible pour plonger quitte une planète en tournant, et s'y arrête de même. Voir evasion.py."""

import unittest
from copy import deepcopy
from math import sqrt
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import detours as DT
from chantier import eau as EAU
from chantier import evasion as EV
from chantier import propulsions as PR
from chantier import puits as PU
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import dot, norme, sub, unit
from tests.aide import module_parole_a_fission, officiers, quitter_la_planete

setUpModule = module_parole_a_fission

JOUR = 86400.0
FAIBLE = 4e-4   # m/s² : La Parole


class Route(unittest.TestCase):
    """La route elle-même, sans vaisseau."""

    def test_un_moteur_fort_retrouve_la_poussee_d_un_coup(self):
        self.assertAlmostEqual(EV.courbe(500.0, 3.0)[-1][0], sqrt(3.0 ** 2 + 2) - 1, delta=0.03)

    def test_plus_le_moteur_est_faible_plus_la_planete_coute(self):
        surcouts = [EV.courbe(f, 1.0)[-1][0] - 1.0 for f in (1.0, 0.1, 0.01, 0.003)]
        self.assertEqual(surcouts, sorted(surcouts))
        self.assertLess(surcouts[0], 0)               # il garde une part de la vitesse du port
        self.assertAlmostEqual(surcouts[-1], 0.6, delta=0.05)

    def test_l_energie_suit_la_poussee(self):
        _, x, y, u, v = EV.courbe(0.05, 0.8)[-1]
        self.assertAlmostEqual((u * u + v * v) / 2 - 1 / sqrt(x * x + y * y), 0.8 ** 2 / 2, places=3)

    def test_une_arrivee_est_un_depart_a_l_envers(self):
        part, vient = (EV.ouvrir("Mars", sens, (1.0, 0.5, 0.1), 5000.0, FAIBLE) for sens in (1, -1))
        self.assertAlmostEqual(part["elan"], vient["elan"])
        for x, debut, fin in ((part, 0.0, part["elan"]), (vient, vient["elan"], 0.0)):
            port, loin = EV.ici(x, debut), EV.ici(x, fin)
            self.assertAlmostEqual(norme(port[0]) / PU.ASTRES["Mars"].port, 1, places=3)
            self.assertAlmostEqual(norme(port[1]) / PU.orbitale("Mars"), 1, places=3)
            self.assertGreater(norme(loin[0]), 5 * norme(port[0]))
            self.assertAlmostEqual(dot(unit(loin[1]), unit((1.0, 0.5, 0.1))), 1, places=3)
            self.assertAlmostEqual(dot(unit(loin[1]), loin[2]), x["sens"], places=3)    # accélérer en partant, freiner en venant
            place, vite, _ = port
            self.assertGreater(place[0] * vite[1] - place[1] * vite[0], 0)              # on tourne comme les planètes

    def test_l_appoint_raccourcit_la_sortie(self):
        sans, avec = (EV.ouvrir("Terre", 1, (1.0, 0.0, 0.0), 4000.0, FAIBLE, elan) for elan in (0.0, 400.0))
        self.assertAlmostEqual(avec["bref"], 400.0, delta=1)
        self.assertLess(EV.secondes(avec, FAIBLE), EV.secondes(sans, FAIBLE) - 400 / FAIBLE)

    def test_qui_tourne(self):
        self.assertTrue(EV.tourne("Terre", FAIBLE))
        self.assertFalse(EV.tourne("Terre", 0.6))      # il plonge
        self.assertFalse(EV.tourne("Cérès", FAIBLE))   # trop légère pour compter
        c = Carriere("a")
        self.assertFalse(any(p.get("tours") for p in PR.plans(c, {**c.mission_suivante(), "de": "Terre", "vers": "Lune"})))


def partir(jour=40):
    c = officiers(Carriere("a"))
    c.jour, c.lieu = jour, "Lune"
    Q.activer(c)
    m = {**c.mission_suivante(), "de": "Lune", "vers": "Mars", "etapes": []}
    with patch.object(type(c), "mission_suivante", lambda _: m):
        c.voler("ionique", "rapide")
        c.partir()
    B3.ouvrir(c)
    return c


class Vol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = partir()
        B3.avancer(c, 60)
        cls.tot = c.exporter()

    def setUp(self):
        self.c = Carriere.importer(deepcopy(self.tot))   # sinon les essais se partageraient la route
        B3.ouvrir(self.c)
        B3._garder_appoint(self.c)   # les moteurs reprennent leur régime
        self.s = self.c.vie["solaire"]

    def ecart(self, lieu):
        place, vitesse = B3._port(self.c, lieu, self.s["jour0"] + self.s["secondes"] / JOUR)
        return norme(sub(tuple(self.s["position"]), tuple(place))), norme(sub(tuple(self.s["vitesse"]), tuple(vitesse)))

    def test_le_plan_suit_la_planete_et_non_la_place_de_sa_lune(self):
        c, jours = Carriere("a"), []
        for jour in range(60, 89, 7):   # un tour de Lune
            c.jour, c.lieu = jour, "Lune"
            p = next(p for p in PR.plans(c, {**c.mission_suivante(), "de": "Lune", "vers": "Mars", "etapes": []}) if p["moteur"] == "ionique" and p["allure"] == "rapide")
            self.assertEqual((p["refus"], p["tours"]), (None, {"depart": True, "arrivee": True}))
            jours.append(p["jours"])
        self.assertLess(max(jours) - min(jours), 45)

    def test_on_part_de_la_lune_et_l_on_s_eloigne_de_la_terre(self):
        self.assertLess(self.ecart("Lune")[0], 5e7)
        loin = self.ecart("Terre")[0]
        x = self.s["evasion"]
        gaz = self.c.bord3d.vol.ergols["gaz"]
        B3.avancer(self.c, 3 * 1440)
        self.assertGreater(self.ecart("Terre")[0], loin)
        self.assertLess(self.c.bord3d.vol.ergols["gaz"], gaz - 1000)
        self.assertAlmostEqual(x["donne"], 3 * JOUR * B3.acceleration_disponible(self.c), delta=0.15 * x["donne"])
        self.assertEqual(DT.position(self.c)["phase"], "montée en spirale")

    def test_la_partie_se_reprend_pendant_la_sortie(self):
        d = Carriere.importer(self.c.exporter())
        B3.ouvrir(d)
        self.assertEqual(d.vie["solaire"]["evasion"], self.s["evasion"])
        self.assertEqual(d.vie["solaire"]["porte"], self.s["porte"])

    def test_l_annonce_compte_la_descente(self):
        self.assertGreater(B3._descente(self.s), 5 * JOUR)
        fin = DT.position(self.c)["arrivee"] - self.s["jour0"]
        self.assertAlmostEqual(fin, self.c.mission["plan"]["jours"], delta=3)
        route = DT.position(self.c)["route"]
        self.assertEqual([j for j, _ in route], sorted(j for j, _ in route))
        self.assertGreater(B3.marge_freinage(self.c), 1.0)

    def test_couper_pendant_la_sortie_retarde_d_autant(self):
        avant, donne = self.s["arrivee"], self.s["evasion"]["donne"]
        self.assertEqual(DT.couper(self.c, 2)["jours"], 2)
        DT.retarder(self.c, 2)
        self.assertAlmostEqual(self.s["arrivee"] - avant, 2 * JOUR, delta=1)
        B3.avancer(self.c, 600)
        self.assertLess(self.s["evasion"]["donne"] - donne, 1.0)

    def test_on_peut_changer_d_allure_pendant_la_sortie(self):
        p = next(p for p in PR.suites(self.c) if p["moteur"] == "ionique" and p["allure"] == "continue")
        self.assertIsNone(p["refus"])
        self.assertAlmostEqual(p["jours"], 413, delta=30)
        PR.virer(self.c, "ionique", "continue")
        B3.avancer(self.c, 60)
        self.assertIn("evasion", self.s)
        self.assertIn("arrivee", self.s)

    def test_la_sortie_mene_a_la_route(self):
        quitter_la_planete(self.c)
        B3.avancer(self.c, 60)
        self.assertNotIn("evasion", self.s)
        self.assertIn("porte", self.s)
        self.assertGreater(self.ecart("Terre")[1], 500)
        self.assertEqual(B3._guidage(self.c)[0], "transfert")

    def test_la_descente_mene_au_port(self):
        c, s = self.c, self.s
        s.pop("evasion")
        s["secondes"] = s["arrivee"]
        place, vitesse = B3._but(c, s, s["arrivee"])
        s["position"], s["vitesse"] = list(place), list(vitesse)
        c.bord3d.vol.position = place
        c.bord3d.vol._vitesse(vitesse)
        B3.avancer(c, 30)
        x = s["evasion"]
        self.assertEqual((x["sens"], DT.position(c)["phase"]), (-1, "descente en spirale"))
        self.assertEqual(PR.suites(c), [])
        x["donne"] = x["elan"] - 15.0   # le dernier jour
        for _ in range(48):
            if B3.au_port(c):
                break
            B3.avancer(c, 60)
        self.assertTrue(B3.au_port(c))


class Reserves(unittest.TestCase):
    def test_l_eau_remplace_l_oxygene_perdu(self):
        c = partir()
        sim, eau = c.bord3d, EAU.etat(c, True)
        sim.alimenter()
        long = B3.autonomie_air(c)
        self.assertGreater(long, 1000)
        sim.stocks["oxygene"] -= 4.0
        plein, litres = B3.capacite_oxygene(c), eau["propre"]
        B3.electrolyser(c)
        self.assertAlmostEqual(sim.stock("oxygene"), plein)
        self.assertAlmostEqual(litres - eau["propre"], 4.0 * 18 / 16, places=3)
        sim.stocks["oxygene"], eau["propre"] = 10.0, 100.0   # ce qui reste est pour boire
        B3.electrolyser(c)
        self.assertEqual((sim.stock("oxygene"), eau["propre"]), (10.0, 100.0))

    def test_le_depart_fait_les_pleins_et_oublie_la_route_finie(self):
        c = officiers(Carriere("a"))
        B3.ouvrir(c)
        c.bord3d.vol.ergols["gaz"] = 5000.0
        B3._reprendre_ergols(c)
        c.vie["solaire"] = {**(c.vie.get("solaire") or {}), "integre": True, "finit": True}
        c.partir()
        self.assertAlmostEqual(c.bord3d.vol.ergols["gaz"] / 1000, c.vaisseau.carburants()["gaz"], delta=1)
        self.assertFalse((c.vie.get("solaire") or {}).get("finit"))


if __name__ == "__main__":
    unittest.main()
