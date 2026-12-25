import unittest
from unittest.mock import patch

from chantier import acceleration as A
from chantier import amenagement as AME
from chantier import contenu as C
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit, Vaisseau
from objets.catalogue import OBJETS, sues


def riche():
    c = Carriere(3)
    c.credits = 1e6
    return c


class Amenagements(unittest.TestCase):
    def test_chaque_materiel_a_un_support_qui_existe(self):
        for k, o in OBJETS.items():
            if o.type == "materiel":
                self.assertTrue(o.details["dans"] in C.TUILES or OBJETS[o.details["dans"]].type == "salle", k)

    def test_installer_prend_du_temps_de_l_argent_et_dans_l_ordre(self):
        c = riche()
        with self.assertRaises(Interdit):
            AME.installer(c, "casier_sec")  # il faut le garde-manger
        jour, credits, prix = c.jour, c.credits, AME.cout(c, "garde_manger")
        executer(c, "amenager garde_manger")
        self.assertGreater(c.jour, jour)
        self.assertLessEqual(c.credits, credits - prix)
        AME.installer(c, "casier_sec")
        with self.assertRaises(Interdit):
            AME.installer(c, "casier_sec")
        with self.assertRaises(Interdit):
            AME.retirer(c, "garde_manger")
        self.assertEqual(Vaisseau.importer(c.vaisseau.exporter()).amenagements, ["garde_manger", "casier_sec"])
        AME.retirer(c, "casier_sec")
        self.assertEqual(c.vaisseau.amenagements, ["garde_manger"])
        self.assertIn("Garde-manger", AME.ecran(c))

    def test_la_place_manque_et_l_argent_aussi(self):
        c = riche()
        with self.assertRaises(Interdit):
            AME.installer(c, "salle_cuves")  # inconnue en 2155
        c.vaisseau.amenagements = [k for k, o in OBJETS.items() if o.type == "salle" and k != "garde_manger"][:AME.places(c.vaisseau)[1]]
        self.assertIn("place", AME.refus(c, "garde_manger"))
        c.vaisseau.amenagements, c.credits = [], 1
        with self.assertRaises(Interdit):
            AME.installer(c, "garde_manger")

    def test_les_effets_arrivent_au_vaisseau_sans_additionner_deux_sieges(self):
        c = riche()
        avant = A.limite_ia(c, 1)
        c.vaisseau.amenagements = ["fauteuil_moule"]
        c._actualiser()
        un = A.limite_ia(c, 1)
        self.assertGreater(un, avant)
        c.vaisseau.amenagements = ["fauteuil_moule", "cuve_pilotage"]
        self.assertEqual(AME.effets(c)["endurance_g"], OBJETS["cuve_pilotage"].ameliorees(sues(c.bord))["endurance_g"])
        for p, t in c.vaisseau.tuiles():
            if t["type"] == "pilotage":
                t["etat"] = 0
        self.assertEqual(AME.effets(c), {})

    def test_un_objet_qui_a_sa_tuile_se_pose_au_chantier(self):
        c = riche()
        k = "congelateur"
        self.assertIn(k, AME.catalogue(c))
        with patch.dict(C.TUILES, {k: {**C.TUILES["cuisine"], "symbole": "?"}}):
            self.assertNotIn(k, AME.catalogue(c))
            for x in (50, 51):
                c.vaisseau.placer((x, 50), k, "acier")
            attendu = {g: n for g, n in OBJETS[k].ameliorees(sues(c.bord)).items() if g not in AME.DEJA}
            self.assertEqual(AME.effets(c), attendu)  # deux tuiles comptent une fois
            c._un_jour()
            self.assertEqual(c.vaisseau.effets["rations"], attendu["rations"])
            for x in (50, 51):
                c.vaisseau.cases[x, 50]["equipement"]["etat"] = 0
            c._un_jour()
            self.assertNotIn("rations", c.vaisseau.effets)


if __name__ == "__main__":
    unittest.main()
