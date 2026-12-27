"""Un cœur à deux usages pousse fort aux deux bouts du voyage, et presque sans hydrogène en route. Voir deux_temps.py."""

import unittest
from math import inf
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import deux_temps as DX
from chantier import interface as I
from chantier import modeles_moteurs as MM
from chantier import propulsions as PR
from chantier import puits as PU
from chantier import quarts as Q
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.spatial3d import norme, sub
from tests.aide import IONIQUES, module_parole_a_fission
from tests.test_plongee import mission, navire

setUpModule = module_parole_a_fission

JOUR = 86400.0
PLACES = {(x, y) for y, ligne in enumerate(IONIQUES.splitlines()) for x, s in enumerate(ligne) if s == "~"}


def reserves(tonnes):
    return patch.dict(C.TUILES, soute=C.TUILES["soute"] | {"rations": 8000}, reservoir_hydrogene=C.TUILES["reservoir_hydrogene"] | {"tonnes": tonnes})


def lourd(jour=30, procede="deux_usages"):
    """Un cœur partout où La Parole a un moteur ionique : il faut beaucoup de cœurs pour que les arcs comptent."""
    c = navire(jour)
    for case, t in c.vaisseau.tuiles():
        if case in PLACES:
            t["type"] = "moteur_nucleaire"
    if procede:
        c.vaisseau.procedes["moteur_nucleaire"] = procede
    return c


def route(c):
    """Le plan qui tient dans les réservoirs, ou None."""
    return next((p for p in PR.plans(c, mission(c)) if p["moteur"] == "nucleaire" and not p["refus"]), None)


class Calcul(unittest.TestCase):
    """De la Terre à Mars, sans vaisseau."""

    def setUp(self):
        c, self.duree = Carriere("a"), 327 * JOUR
        self.lieu = lambda nom, s: tuple(map(tuple, B3._port(c, nom, 60 + s / JOUR)))
        self.pleins = TF.lancer(*self.lieu("Terre", 0), *self.lieu("Mars", self.duree), self.duree, 1000.0, inf, inf)[3:]

    def etapes(self, part, faible=2e-4):
        return DX.etapes("Terre", "Mars", self.lieu, self.lieu("Terre", 0), self.duree, 1.0, faible, [part * x for x in self.pleins])

    def test_seul_un_moteur_a_deux_regimes_du_meme_ergol_y_a_droit(self):
        def fiche(procede):
            r = MM.regimes("moteur_nucleaire", procede, 100.0)
            return {"poussee": r[0].poussee, "ejection": r[0].ejection, "duree": r[0].duree, "carburant": r[0].carburant, "regimes": [vars(x) for x in r]}
        fois, jet, nom = DX.sobre(fiche("deux_usages"))
        self.assertLess(fois, 1e-3)
        self.assertGreater(jet, 1.5)
        self.assertIn("arcs", nom)
        for p in MM.PROCEDES["moteur_nucleaire"]:
            if p != "deux_usages":
                self.assertIsNone(DX.sobre(fiche(p)), p)

    def test_ce_que_la_route_donne_les_coups_ne_le_donnent_plus(self):
        plein, moins = self.etapes(1.0), self.etapes(0.85)
        self.assertLess(norme(moins["depart"]) + norme(moins["frein"]), norme(plein["depart"]) + norme(plein["frein"]))
        self.assertGreater(moins["un"] + moins["deux"], plein["un"] + plein["deux"])

    def test_des_arcs_trop_faibles_ne_remplacent_rien(self):
        self.assertIsNone(self.etapes(0.5, 1e-5))


class Plan(unittest.TestCase):
    def test_le_plan_ne_partage_que_si_cela_epargne(self):
        with reserves(38):
            avec, sans = route(lourd()), route(lourd(procede=None))
            self.assertIn("deux_temps", avec)
            self.assertIn("arcs électriques", I._vol(avec))
            if sans and sans["jours"] == avec["jours"]:
                self.assertLess(avec["tonnes"]["hydrogene"], sans["tonnes"]["hydrogene"])
            self.assertTrue(sans is None or avec["jours"] <= sans["jours"])

    def test_avec_des_reservoirs_plus_grands_pousser_fort_suffit(self):
        with reserves(42):
            self.assertNotIn("deux_temps", route(lourd()))


class Vol(unittest.TestCase):
    """Le départ est volé une fois ; chaque essai le reprend."""

    @classmethod
    def setUpClass(cls):
        plus = reserves(38)
        plus.start()
        cls.addClassCleanup(plus.stop)
        c = lourd()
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
            if c.vie["solaire"].get("etape") == "route":
                break
            B3.avancer(c, 60)
        B3.avancer(c, 60)
        cls.sorti = c.exporter()
        cls.approcher(c, 2.0)
        cls.proche = c.exporter()

    def reprendre(self, partie):
        c = Carriere.importer(partie)
        B3.ouvrir(c)
        return c

    @staticmethod
    def sauter(c, jours):
        """Filer sans pousser, comme le ferait le vaisseau, mais d'un coup."""
        s, vol = c.vie["solaire"], c.bord3d.vol
        p, v = TF.propager(tuple(s["position"]), tuple(s["vitesse"]), jours * JOUR)
        s["position"], s["vitesse"], s["secondes"] = list(p), list(v), s["secondes"] + jours * JOUR
        vol.position = p
        vol._vitesse(v)

    @classmethod
    def approcher(cls, c, avant):
        """Suit la route jusqu'à `avant` jours du dernier coup."""
        for _ in range(200):
            s = c.vie["solaire"]
            loin = (s["arrivee"] - s["secondes"]) / JOUR
            if loin <= avant:
                return
            if s.get("file") and loin > 25:
                cls.sauter(c, 10)
            B3.avancer(c, 720)

    def arriver(self, c):
        """Rend le premier état vu pendant le dernier coup."""
        coup = None
        for _ in range(200):
            if B3.au_port(c):
                return coup
            s = c.vie["solaire"]
            B3.avancer(c, 360 if s["arrivee"] - s["secondes"] > 0.6 * JOUR and s.get("etape") == "route" else 30)
            if not coup and c.vie["solaire"].get("etape") != "route":
                coup = dict(c.vie["solaire"])
        self.fail("le vaisseau n'arrive pas")

    def test_le_coup_de_depart_puis_le_regime_sobre(self):
        c = self.reprendre(self.tot)
        self.assertEqual(c.vie["solaire"]["etape"], "depart")
        self.assertGreater(B3.acceleration_disponible(c), 0.5)
        self.assertEqual(PR.suites(c), [])
        d = self.reprendre(self.sorti)
        B3._garder_appoint(d)
        self.assertEqual(d.vie["solaire"]["etape"], "route")
        self.assertLess(B3.acceleration_disponible(d), 1e-3)
        moteur = next(p for p in d.bord3d.vol.propulseurs if p.carburant == "hydrogene")
        self.assertAlmostEqual(moteur.ejection, 15000.0, delta=50.0)

    def test_le_bord_garde_de_quoi_freiner(self):
        c = self.reprendre(self.sorti)
        self.assertGreater(B3.marge_freinage(c), 1.0)
        self.assertGreater(B3._pour_la_porte(c.vie["solaire"]), 1000.0)

    def test_le_coeur_refroidit_sous_les_arcs(self):
        c = self.reprendre(self.sorti)
        B3._garder_appoint(c)
        p = next(p for p in c.bord3d.vol.propulseurs if p.carburant == "hydrogene")
        self.assertFalse(c.bord3d._chauffe(p))
        c.bord3d.regler_debit({})
        self.assertTrue(c.bord3d._chauffe(p))

    def test_changer_d_allure_ramene_au_regime_fort(self):
        c = self.reprendre(self.sorti)
        choix = next(p for p in PR.suites(c) if p["jours"])
        with patch.object(PR, "suites", lambda _: [{**choix, "refus": None}]):
            PR.virer(c, choix["moteur"], choix["allure"])
        self.assertNotIn("deux_temps", c.mission["plan"])
        self.assertNotIn("etape", c.vie["solaire"])
        B3._garder_appoint(c)
        self.assertGreater(B3.acceleration_disponible(c), 0.5)

    def test_l_arrivee_en_plongeant(self):
        c = self.reprendre(self.proche)
        self.assertEqual(self.arriver(c)["plongee"]["lieu"], "Mars")
        self.assertLess(c.vie["solaire"]["secondes"] / JOUR, 1.03 * self.plan["jours"])
        self.assertLess((self.plein - c.bord3d.vol.ergols["hydrogene"]) / 1000, 1.02 * self.plan["tonnes"]["hydrogene"])

    def test_l_arrivee_tout_droit(self):
        """Là où l'on ne plonge pas, le dernier coup se donne juste avant le port."""
        c = self.reprendre(self.proche)
        s = c.vie["solaire"]
        with patch.object(PU, "PLONGE", {"Terre"}):
            x = DX.etapes(None, "Mars", lambda nom, h: B3._port(c, nom, s["jour0"] + (s["secondes"] + h) / JOUR), (tuple(s["position"]), tuple(s["vitesse"])), s["arrivee"] - s["secondes"], 2.0, 1e-3, (0.0, inf))
            porte = B3._porte_du_frein(x, 2.0, 1.77, s["secondes"])
            port, vport = B3._port(c, "Mars", s["jour0"] + s["secondes"] / JOUR)
            s["porte"], s["arrivee"] = porte, s["secondes"] + 100.0   # comme au bout de la route
            c.bord3d.vol.position = tuple(p + q for p, q in zip(port, porte["recul"]))
            c.bord3d.vol._vitesse(tuple(p - q for p, q in zip(vport, porte["frein"])))
            s["position"], s["vitesse"] = list(c.bord3d.vol.position), list(c.bord3d.vol.vitesse)
            coup = self.arriver(c)
        self.assertEqual(coup["etape"], "arrivee")
        self.assertNotIn("plongee", coup)
        s = c.vie["solaire"]
        self.assertLess(norme(sub(tuple(c.bord3d.vol.vitesse), tuple(B3._port(c, "Mars", s["jour0"] + s["secondes"] / JOUR)[1]))), 20.0)

    def test_sans_route_sobre_possible_le_regime_fort_finit(self):
        c = self.reprendre(self.proche)
        with patch.object(B3, "_viser_le_frein", lambda *_: False):
            c.vie["solaire"].pop("finit", None)
            c.vie["solaire"]["porte"]["recul"] = [5e8, 0.0, 0.0]   # hors de portée des arcs
            B3.avancer(c, 60)
        self.assertNotIn("etape", c.vie["solaire"])
        self.assertTrue(c.mission["plan"]["plongees"]["arrivee"])
        self.arriver(c)
        self.assertLess(c.vie["solaire"]["secondes"] / JOUR, 1.05 * self.plan["jours"])

    def test_un_regime_sobre_affaibli_n_empeche_pas_d_arriver(self):
        c = self.reprendre(self.proche)
        c.mission["plan"]["deux_temps"]["debit"] *= 0.7
        self.assertIn("plongee", self.arriver(c))
        self.assertLess(c.vie["solaire"]["secondes"] / JOUR, 1.03 * self.plan["jours"])


if __name__ == "__main__":
    unittest.main()
