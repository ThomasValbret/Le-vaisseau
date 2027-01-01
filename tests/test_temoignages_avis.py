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


    def test_liens_ne_sont_pas_actualises_a_la_lecture(self):
        from chantier import vie as V
        c = Carriere("parole")
        second, a, b = list(c.equipage)[:3]
        c.postes["second"] = second
        c.vie["liens"][V._cle(a, b)] = V.AMIS + 1
        self.assertEqual(D.vus(c), [])
        PE.convoquer(c, second)
        rapport = D.rapport_relations(c)
        self.assertIsNotNone(rapport)
        avant = D.vus(c)
        c.vie["liens"][V._cle(a, b)] = V.FACHES - 1
        self.assertEqual(D.vus(c), avant)
        self.assertEqual(D.rapport_relations(c), rapport)


if __name__ == "__main__":
    unittest.main()
