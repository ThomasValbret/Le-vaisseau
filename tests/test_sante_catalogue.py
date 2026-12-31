"""Le format historique des plans utilise un symbole par type."""
import unittest
from chantier import contenu as C
class Catalogue(unittest.TestCase):
    def test_symboles_uniques(self):
        vus={}
        for type_,fiche in C.TUILES.items():
            symbole=fiche["symbole"]
            self.assertNotIn(symbole,vus,f"{type_} et {vus.get(symbole)} partagent {symbole!r}")
            vus[symbole]=type_
        self.assertEqual(vus["h"],"echelle")
        self.assertEqual(vus["η"],"hygrometre_medical")
