import unittest

from objets import effort as E
from objets.atelier import SEUIL_MARCHE, Plan, modele

TENUES = [10.0, 6.0, 8.0]


class Drone(unittest.TestCase):
    def test_l_ia_s_arrete_avant_la_piece_la_plus_fragile(self):
        self.assertAlmostEqual(E.limite(TENUES), 5.4)
        self.assertAlmostEqual(E.permise(TENUES, 9), 5.4)
        self.assertEqual(E.permise(TENUES, 3), 3)
        self.assertEqual(E.permise(TENUES, 9, force=True), 9)
        self.assertEqual(E.subir(TENUES, None, E.limite(TENUES), 1e5)[1], [0, 0, 0])

    def test_le_dommage_arrive_apres_un_delai(self):
        d = E.delai(6, 9)
        efforts, pertes = E.subir(TENUES, None, 9, d * 0.99)
        self.assertEqual(pertes, [0, 0, 0])
        efforts, pertes = E.subir(TENUES, efforts, 9, 1)
        self.assertGreater(pertes[1], 0)
        self.assertEqual([pertes[0], pertes[2]], [0, 0])
        self.assertEqual([i for i, _ in E.menacees(TENUES, 9)], [1, 2])

    def test_on_recupere_avant_la_fissure_pas_apres(self):
        self.assertEqual(E.subir_piece(0.9, 6, 1, 60), (0.0, 0))
        self.assertEqual(E.subir_piece(1.2, 6, 1, 1e6), (1.2, 0))
        self.assertGreater(E.subir_piece(1.2, 6, 7, 0.5)[1], 0)

    def test_petits_et_grands_pas_se_valent(self):
        efforts, total = None, [0, 0, 0]
        for _ in range(100):
            efforts, p = E.subir(TENUES, efforts, 15, 0.1)
            total = [a + b for a, b in zip(total, p)]
        grands, pertes = E.subir(TENUES, None, 15, 10)
        for a, b in zip(efforts, grands):
            self.assertAlmostEqual(a, b)
        self.assertTrue(all(abs(a - b) <= 1 for a, b in zip(total, pertes)))
        self.assertGreater(pertes[1], pertes[2])

    def test_un_drone_force_perd_ses_pieces_dans_l_ordre(self):
        plan = modele("eclaireur")
        tenues = [6.0 + i for i in range(len(plan.actives))]
        noms = [p["id"] for p in plan.actives]
        self.assertEqual(E.fragile(plan, tenues), (5.4, noms[0]))
        self.assertEqual(E.secouer(plan, tenues, 5.4, 3600, SEUIL_MARCHE), [])
        self.assertEqual(E.secouer(plan, tenues, 14, 2, SEUIL_MARCHE), [])  # le délai
        self.assertEqual(E.secouer(plan, tenues, 14, 4, SEUIL_MARCHE)[0], noms[0])
        self.assertEqual(Plan.importer(plan.exporter()).pieces[0]["effort"], plan.pieces[0]["effort"])


if __name__ == "__main__":
    unittest.main()
