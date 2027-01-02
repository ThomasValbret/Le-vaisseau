"""Une commande de sas suit la marche et les verrouillages du volume."""
import unittest

from chantier import bord3d as B3, branle_bas as BR, horloge as H, quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import Surface
from chantier.vaisseau import Interdit
from tests.test_stabilisation_quai import reprendre


class CommandeSas(unittest.TestCase):
    sas = (2, 1, 5)
    interieur = (2, 2, 5)

    @classmethod
    def setUpClass(cls):
        c = Carriere("0")
        Q.activer(c)
        B3.ouvrir(c)
        cls.source = c

    def position(self, c):
        g = c.vie["quarts"]["gens"][c.capitaine["nom"]]
        return B3.case_volume(c, g["case"])

    def ordonner(self, c, ouvrir=True):
        Q.ordonner(c, c.capitaine["nom"], {"quoi": "porte", "case3d": list(self.sas), "ouvrir": ouvrir})

    def en_chemin(self):
        c = reprendre(self.source)
        debut = self.position(c)
        self.ordonner(c)
        self.assertEqual(self.position(c), debut)
        Q.avancer_secondes(c, 60)
        self.assertNotEqual(debut, self.position(c))
        self.assertNotIn(self.position(c), (self.interieur, self.sas))
        self.assertFalse(c.bord3d.portes[self.sas])
        return c

    def test_commande_depuis_la_face_interieure_apres_marche_et_reprise(self):
        milieu = self.en_chemin()
        for recharge, c in ((False, milieu), (True, reprendre(milieu))):
            with self.subTest(recharge=recharge):
                Q.avancer_secondes(c, 60)
                self.assertEqual(H.instant(c), H.instant(self.source) + 120)
                self.assertEqual(self.position(c), self.interieur)
                self.assertTrue(c.bord3d.portes[self.sas])
                self.ordonner(c, False)
                Q.avancer_secondes(c, 60)
                self.assertFalse(c.bord3d.portes[self.sas])
                self.assertEqual(self.position(c), self.interieur)
                self.assertNotIn(c.cases_chantier[self.sas], Q.Plan(c).voisines(c.cases_chantier[self.interieur]))

    def test_verrou_de_pression_verifie_au_geste(self):
        c = self.en_chemin()
        c.bord3d.gaz[self.sas] = (0., 0., 0.)
        messages = Q.avancer_secondes(c, 60)
        self.assertEqual(self.position(c), self.interieur)
        self.assertFalse(c.bord3d.portes[self.sas])
        self.assertTrue(any("pression" in e["texte"] and e["type"] == "bloque" for e in messages))

    def test_paroi_ajoutee_en_chemin_interdit_le_geste(self):
        c = self.en_chemin()
        cellule = c.bord3d.plan.cases[self.interieur]
        face = (0, 1, 0)
        if surface := cellule.surface(face):
            surface.ouverture = False
        else:
            cellule.surfaces.append(Surface(face))
        self.assertFalse(c.bord3d.plan.libre(self.interieur, self.sas))
        Q.avancer_secondes(c, 60)
        self.assertFalse(c.bord3d.portes[self.sas])
        self.assertNotEqual(self.position(c), self.sas)

    def test_pas_de_dispense_de_poste_pour_ouvrir(self):
        c = reprendre(self.source)
        BR.sonner(c)
        self.assertTrue(BR.protege(c, c.capitaine["nom"]))
        with self.assertRaisesRegex(Interdit, "poste de combat"):
            self.ordonner(c)
        self.assertFalse(c.bord3d.portes[self.sas])
