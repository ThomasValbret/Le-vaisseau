"""Les fonctions du vol ne vivent plus dans Bataille."""
import subprocess
import sys
import unittest

from chantier.mobile import Mobile
from chantier.salves import Salve, ATTENTE


class SalvesMonde(unittest.TestCase):
    def test_import_sans_bataille(self):
        subprocess.run([sys.executable, "-c",
                        "import sys; from chantier import salves, projectiles; "
                        "assert 'vaisseau.espace' not in sys.modules"], check=True)

    def test_identite_de_la_classe_historique(self):
        from vaisseau.espace import Salve as Ancienne
        from vaisseau.mobile import Mobile as AncienMobile
        self.assertIs(Ancienne, Salve)
        self.assertIs(AncienMobile, Mobile)

    def test_echeance_embarquee_ne_depend_pas_d_une_bataille(self):
        s = Salve("essai", "nous", Mobile(0, 0, 1, 0), {"penetrant": 1}, "froid", 500, 1)
        self.assertFalse(s.minuterie(100))
        self.assertEqual(s.limite, 100 + ATTENTE)
        self.assertFalse(s.minuterie(101))
        self.assertEqual(s.limite, 100 + ATTENTE)
        self.assertFalse(s.minuterie(102, tenue=True))
        self.assertEqual(s.limite, 102 + ATTENTE)
        self.assertFalse(s.minuterie(102 + ATTENTE))
        self.assertTrue(s.minuterie(103 + ATTENTE))


if __name__ == "__main__":
    unittest.main()
