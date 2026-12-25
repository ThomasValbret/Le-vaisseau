import unittest

from societe import doctrines as D
from societe import ecrans as E
from societe import recherche as R
from societe.catalogue import LIEUX
from tests.test_populations import partie


class Doctrines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.m, _ = partie(7, mois=60)

    def test_chacun_a_une_ligne_sur_les_sujets_de_son_genre(self):
        for o, e in self.s["orgs"].items():
            self.assertEqual(set(D.lignes_de(self.s, o)), {a.id for a in D.axes(self.s, o)}, o)
            self.assertTrue(all(0 <= n <= 3 for n in D.lignes_de(self.s, o).values()), o)

    def test_une_mesure_en_place_tient_le_cran(self):
        for o, e in self.s["orgs"].items():
            for p in e.get("politiques", ()):
                for axe, (bas, haut) in D.BORNES.get(p, {}).items():
                    n = D.niveau(self.s, o, axe)
                    if n is not None and sum(axe in D.BORNES.get(q, {}) for q in e["politiques"]) == 1:
                        self.assertTrue(bas <= n <= haut, (o, p, axe, n))

    def test_les_parties_different(self):
        autre, _, _ = partie(8)
        self.assertNotEqual([D.ici(self.s, l, a) for l in LIEUX for a in D.AXES], [D.ici(autre, l, a) for l in LIEUX for a in D.AXES])

    def test_sans_regles_on_va_plus_vite(self):
        o = next(o for o in self.s["orgs"] if D.niveau(self.s, o, "bioethique") is not None)
        avant = self.s["orgs"][o]["doctrines"]
        vitesses = []
        for cran in (0, 3):
            D._garder(self.s, o, D.lignes_de(self.s, o) | {"bioethique": cran})
            vitesses.append(R._ethique(self.s, o, "genetique"))
        self.s["orgs"][o]["doctrines"] = avant
        self.assertGreater(vitesses[0], vitesses[1])

    def test_mars_a_sa_part(self):
        parts = dict.fromkeys(R.PORTS, 0.0)
        for d in R.DOMAINES:
            w = R.chances(self.s, d)
            for l, x in zip(R.PORTS, w):
                parts[l] += x / sum(w) / len(R.DOMAINES)
        self.assertTrue(0.12 < parts["Mars"] < 0.35, parts)
        self.assertEqual(max(parts, key=parts.get), "Terre")

    def test_ecrans(self):
        for l in LIEUX:
            self.assertIn("bioéthique", E.ecran(self.s, self.m, "doctrines", l))
        self.assertIn("Qui fait la règle", E.ecran(self.s, self.m, "doctrines", ""))
        self.assertIn("aucune règle", E.ecran(self.s, self.m, "doctrine", "bioéthique"))
        self.assertIn("Guerre", E.ecran(self.s, self.m, "doctrine", ""))
        self.assertIn("La règle sur Mars", E.ecran(self.s, self.m, "recherche", "Mars"))


if __name__ == "__main__":
    unittest.main()
