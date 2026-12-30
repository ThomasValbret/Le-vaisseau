"""K0 — les appréciations ne sont pas un oracle de la confiance."""
import unittest
from copy import deepcopy
from chantier import dossiers as D, personnes as PE, temoignages as TEM
from chantier.carriere import Carriere


class AvisSecond(unittest.TestCase):
    def test_entretien_reception_et_versions(self):
        c = Carriere("parole")
        second, sujet, suivant = list(c.equipage)[:3]
        c.postes["second"] = second
        avant = deepcopy(c.vie)
        self.assertIn("Aucun avis reçu", D.avis(c, sujet))
        self.assertEqual(c.vie, avant)
        PE.convoquer(c, second)
        premier = D.avis(c, sujet)
        self.assertIn("avis reçu", premier)
        documents = TEM.documents_prives(c, "avis_second")
        c.equipage[sujet]["confiance"] = 0
        c.jour += PE.CONVOCATION
        self.assertEqual(D.avis(c, sujet), premier)
        PE.convoquer(c, second)
        self.assertEqual(TEM.documents_prives(c, "avis_second")[:len(documents)], documents)
        repris = Carriere.importer(c.exporter())
        self.assertEqual(D.avis(repris, sujet), D.avis(c, sujet))
        repris.succeder(suivant, "retraite")
        self.assertEqual(TEM.documents_prives(repris, "avis_second"), [])
        self.assertNotEqual(D.avis(repris, sujet), premier)


if __name__ == "__main__":
    unittest.main()
