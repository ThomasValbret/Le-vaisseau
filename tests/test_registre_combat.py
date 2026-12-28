"""Le combat de carrière ne possède pas une copie de l'équipage."""
import unittest
from unittest.mock import patch
from chantier import branle_bas as BR, operateurs as OP, sante as SA, horloge as H, acceleration as AC
from vaisseau.jeu import Jeu
from vaisseau import campagne
from vaisseau.registre_bord import RegistreBord


class RegistreCombat(unittest.TestCase):
    def test_pas_de_partie_ni_de_points_de_vie_tactiques(self):
        j = Jeu(graine="parole")
        c = j.c
        with patch("vaisseau.combat3d.Partie", side_effect=AssertionError("double équipage")), \
             patch("vaisseau.sauvegarde.Partie", side_effect=AssertionError("double équipage")):
            j._lancer(lambda lire,ecrire: campagne.rencontrer(c,"chasseur",lire,ecrire))
        b = j.b
        self.assertIsInstance(b.p, RegistreBord)
        self.assertIs(b.p.c, c)
        self.assertNotIn("sante", b.depart)
        self.assertNotIn("equipage", vars(b.p))
        self.assertNotIn("_postes_exercice", vars(b))
        self.assertIsInstance(b.pesee, AC.VueAcceleration)
        self.assertEqual(set(b.p.vivants()), set(OP.vivants(c)))
        nom = next(iter(c.equipage))
        corps = SA.corps(c, nom)
        n = len(corps["lesions"])
        t = H.instant(c)
        with self.assertRaises(TypeError):
            b.p.equipage[nom]["sante"] = 0
        b._atteindre_personne(nom, 400, False, "eclats")
        self.assertGreater(len(corps["lesions"]), n)
        self.assertEqual(b.p.capacite(nom), OP.capacite(c, nom))
        self.assertEqual(H.instant(c), t)
        self.assertTrue(all("sante" not in g for g in b.tableau()["gens"]))
        b._atteindre_personne(nom, 1000, True, "eclats")
        self.assertNotIn(nom, b.p.vivants())
        self.assertNotIn(nom, c.equipage)
        self.assertNotIn(nom, b.postes.values())
        self.assertEqual(H.instant(c), t)
        b.rendre()
        self.assertIsNone(j.agir({"type":"bataille","action":"quitter"})["refus"])
        self.assertTrue(corps["decede"])
        self.assertNotIn(nom, c.equipage)


if __name__ == "__main__":
    unittest.main()
