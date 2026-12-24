"""Ce que pèsent et craignent les objets : python3 -m unittest"""

import unittest

from chantier import contenu, personnel
from objets.catalogue import OBJETS
from objets.physique import CATEGORIES, CONSERVATIONS, CRAINTES, DANGERS, FICHES, USAGES, abime, fiche, fumee, physique, prend_feu

SANS_FICHE = {"salle", "salle_station", "personnel", "existant"}


class Fiches(unittest.TestCase):
    def test_tout_ce_qui_se_range_a_une_fiche(self):
        for o in OBJETS.values():
            self.assertEqual(physique(o.id) is None, o.type in SANS_FICHE and o.id.removeprefix("objet:") not in FICHES, o.id)
        for k in [*personnel.OBJETS, *contenu.MATERIAUX]:
            self.assertIsNotNone(physique(k), k)

    def test_valeurs_connues(self):
        for k in FICHES:
            p = fiche(k)
            self.assertTrue(p.nom, k)
            self.assertIn(p.categorie, CATEGORIES, k)
            self.assertIn(p.conservation, CONSERVATIONS, k)
            self.assertIn(p.danger, DANGERS, k)
            self.assertLessEqual(set(p.craint), set(CRAINTES), k)
            self.assertTrue(p.usages and set(p.usages) <= set(USAGES), k)
            self.assertTrue(p.masse > 0 and p.litres > 0 and 0 <= p.inflammable <= 100 and p.usure >= 0 and p.garde >= 0, k)
            self.assertTrue(p.pile or p.cases > 1, k)

    def test_la_masse_du_catalogue_reste_la_reference(self):
        for o in OBJETS.values():
            if "masse" in o.valeurs and o.type in ("arme", "defense", "composant", "detecteur"):
                self.assertEqual(fiche(o.id).masse, o.valeurs["masse"], o.id)

    def test_ce_qui_exige_des_soins_refuse_la_soute(self):
        for k in ("sang", "hydrogene", "antimatiere", "torpille_fission", "missile_leger", "munitions", "greffon"):
            self.assertFalse(fiche(k).soute, k)
        for k in ("rations", "carnet", "acier", "trousse_outils"):
            self.assertTrue(fiche(k).soute, k)

    def test_dictionnaire_complet(self):
        p = physique("sang")
        self.assertLessEqual({"nom", "categorie", "conservation", "masse", "litres", "inflammable", "danger", "usure", "garde", "craint", "usages", "mains", "pile", "cases", "fixations", "soute"}, set(p))
        p["masse"] = 0
        self.assertNotEqual(physique("sang")["masse"], 0)     # chacun reçoit sa copie
        self.assertIsNone(physique("inconnu"))

    def test_porter(self):
        self.assertEqual(fiche("carnet").mains, 1)
        self.assertEqual(fiche("bois").mains, 1)
        self.assertGreater(fiche("canon_rail").mains, 10)


class Vie(unittest.TestCase):
    def test_au_mauvais_endroit_le_sang_se_perd(self):
        sang = physique("sang")
        self.assertEqual(abime(sang, 1000, 1), 1000)
        self.assertEqual(abime(sang, 1000, 2, conserve=False), 0)

    def test_l_usage_use_et_ce_que_l_on_craint_abime(self):
        filtre = physique("filtres")
        self.assertEqual(abime(filtre, 1000, 45, usage=1), 500)
        self.assertLess(abime(filtre, 1000, 5, subit=("eau",)), abime(filtre, 1000, 5, subit=("froid",)))

    def test_feu(self):
        self.assertEqual(prend_feu(physique("acier"), 1000), 0)
        self.assertGreater(prend_feu(physique("papier"), 500), prend_feu(physique("rations"), 500))
        self.assertGreater(fumee(physique("bois"), 10)[0], fumee(physique("bois"))[0])


if __name__ == "__main__":
    unittest.main()
