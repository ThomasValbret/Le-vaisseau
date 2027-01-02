"""La taille de la demande d'avance ne commande pas les tuyères à quai."""
import json
import unittest
from math import dist

from chantier import bord3d as B3, detours as DT, horloge as H, quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import norme
from tests.test_trajets import partir


def amarrer():
    """Même coque que le témoin J51, avec une rotation résiduelle à l'accostage."""
    c = partir("garant")
    s = c.vie["solaire"]
    for phase in ("evasion", "spirale", "plongee"):
        s.pop(phase, None)
    position, vitesse = B3._port(c, "Lune", s["jour0"])
    s.update(position=position, vitesse=vitesse, quai=7)
    vol = c.bord3d.vol
    vol.position = tuple(position)
    vol._vitesse(tuple(vitesse))
    vol.omega = (0., -1.43e-4, -1.59e-4)
    DT.accoster(c)
    return c


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter(), allow_nan=False)))


class StabilisationQuai(unittest.TestCase):
    def comparer(self, c, temoin):
        self.assertEqual(H.instant(c), H.instant(temoin))
        self.assertTrue(DT.amarre(c))
        self.assertEqual(DT.port_amarrage(c), "Lune")
        for cle in ("escale", "secondes"):
            self.assertEqual(c.vie["solaire"][cle], temoin.vie["solaire"][cle])
        v, attendu = c.bord3d.vol, temoin.bord3d.vol
        self.assertEqual(v.ergols, attendu.ergols)
        self.assertEqual(c.vie["reserves"]["ergols"], temoin.vie["reserves"]["ergols"])
        self.assertEqual(c.bord3d.mode, temoin.bord3d.mode)
        self.assertEqual(v.position, attendu.position)
        self.assertEqual(v.vitesse, attendu.vitesse)
        self.assertLess(dist(v.omega, attendu.omega), 1e-12)
        self.assertLess(dist(v.attitude, attendu.attitude), 1e-12)

    def test_premier_freinage_et_reprise(self):
        # Premiers appels du bord à 08 h 15 pour les demandes de 1 800 et 1 801 s.
        source = amarrer()
        temoin = reprendre(source)
        Q.avancer_secondes(temoin, 300, pas=1)
        self.assertLess(temoin.bord3d.vol.ergols["gaz"], source.bord3d.vol.ergols["gaz"])
        self.assertLess(norme(temoin.bord3d.vol.omega), norme(source.bord3d.vol.omega))
        for coupe, reprise in ((0, False), (60, False), (60, True)):
            with self.subTest(coupe=coupe, reprise=reprise):
                c = reprendre(source)
                if coupe:
                    Q.avancer_secondes(c, coupe, pas=10)
                if reprise:
                    c = reprendre(c)
                Q.avancer_secondes(c, 300 - coupe, pas=10)
                self.comparer(c, temoin)

    def test_coupure_pendant_le_freinage(self):
        source = amarrer()
        temoin = reprendre(source)
        Q.avancer_secondes(temoin, 60)
        for coupe, reprise in ((30, False), (30, True), (1, True), (17, True), (59, True)):
            with self.subTest(coupe=coupe, reprise=reprise):
                c = reprendre(source)
                Q.avancer_secondes(c, coupe)
                if reprise:
                    c = reprendre(c)
                self.assertEqual(c.bord3d.maintien_restant((0, 0, 0)), 60 - coupe)
                self.assertEqual(c.bord3d.maintien_restant((1, 0, 0)), 0)
                Q.avancer_secondes(c, 60 - coupe)
                self.comparer(c, temoin)

    def test_retrait_de_delegation_pendant_le_freinage(self):
        c = amarrer()
        Q.avancer_secondes(c, 17)
        c = reprendre(c)
        reserves = c.bord3d.vol.ergols.copy()
        c.vie.setdefault("navigation", {})["delegation"] = None
        Q.avancer_secondes(c, 43)
        self.assertEqual(c.bord3d.vol.ergols, reserves)
        self.assertEqual(c.bord3d.mode, "manuel")

    def test_freinage_sans_gaz_et_retour_au_pas_large(self):
        source = amarrer()
        for liquide in (0., source.bord3d.vol.ergols["liquide"]):
            c = reprendre(source)
            c.bord3d.vol.ergols.update(gaz=0., liquide=liquide)
            B3._reprendre_ergols(c)
            temoin = reprendre(c)
            Q.avancer_secondes(temoin, 60)
            vol = temoin.bord3d.vol
            self.assertLess(norme(vol.omega), norme(c.bord3d.vol.omega))
            self.assertEqual(vol.ergols["gaz"], 0.)
            if liquide:
                self.assertLess(vol.ergols["liquide"], liquide)
            else:
                self.assertEqual(vol.ergols, c.bord3d.vol.ergols)
            self.assertEqual(B3._pas_de_vol(temoin, 60), 60)
            for coupe in (1, 30):
                for reprise in (False, True):
                    with self.subTest(liquide=liquide, coupe=coupe, reprise=reprise):
                        autre = reprendre(c)
                        Q.avancer_secondes(autre, coupe)
                        if reprise:
                            autre = reprendre(autre)
                        Q.avancer_secondes(autre, 60 - coupe)
                        self.comparer(autre, temoin)
                        self.assertEqual(autre.bord3d.vol.centre_masse, vol.centre_masse)
                        self.assertEqual(autre.vie["observations_bord"], temoin.vie["observations_bord"])

    def test_reservoirs_vides_sans_delegation(self):
        c = amarrer()
        c.bord3d.vol.ergols.update(gaz=0., liquide=0.)
        B3._reprendre_ergols(c)
        c.vie.setdefault("navigation", {})["delegation"] = None
        c = reprendre(c)
        Q.avancer_secondes(c, 60)
        self.assertEqual(c.bord3d.mode, "manuel")
        self.assertEqual(c.bord3d.vol.volants, (0., 0., 0.))
        self.assertEqual(c.bord3d.vol.ergols, {"gaz": 0., "liquide": 0.})
        self.assertEqual(B3._pas_de_vol(c, 60), 60)

    def test_pas_de_freinage_sans_delegation(self):
        c = amarrer()
        c.vie.setdefault("navigation", {})["delegation"] = None
        avant = c.bord3d.vol
        reserves = avant.ergols.copy()
        Q.avancer_secondes(c, 300, pas=10)
        self.assertEqual(c.bord3d.vol.ergols, reserves)
        self.assertNotEqual(c.bord3d.vol.attitude, avant.attitude)

    def test_pas_large_au_repos_et_borne_des_travaux(self):
        c = amarrer()
        c.bord3d.vol.omega = (0., 0., 0.)
        self.assertEqual(B3._pas_de_vol(c, B3.PAS_LARGE), B3.PAS_LARGE)
        s = c.vie["solaire"]
        s["escale"] = s["secondes"] + 17
        self.assertEqual(B3._pas_de_vol(c, 900), 17)
