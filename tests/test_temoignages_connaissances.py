"""K0 — les observations propres d'un officier ne valent pas transmission."""
import unittest
from copy import deepcopy
from chantier import personnes as PE, passes as PAS, temoignages as TEM
from chantier.carriere import Carriere


class Connaissances(unittest.TestCase):
    def test_observation_officier_puis_entretien(self):
        c = Carriere("parole")
        second, sujet, suivant = list(c.equipage)[:3]
        c.postes["second"] = second
        texte = PE.decouvrir(c, sujet, "religion", second, observation_officier=True)
        self.assertTrue(texte)
        self.assertNotIn(texte, str(c.dossier(sujet)["decouvert"]))
        avant = deepcopy(c.vie)
        c.dossier(sujet)
        self.assertEqual(c.vie, avant)
        PE.convoquer(c, second)
        self.assertIn(texte, str(c.dossier(sujet)["decouvert"]))
        docs = TEM.documents_prives(c, "confidences")
        self.assertTrue(any(x["nature"] == "observation_rapportee" and texte in x["donnees"]["texte"] for x in docs))
        c.succeder(suivant, "retraite")
        self.assertNotIn(texte, str(c.dossier(sujet)["decouvert"]))
        self.assertEqual(TEM.documents_prives(c, "confidences"), [])

    def test_histoire_confiee_ne_se_transmet_pas_par_succession(self):
        c = Carriere("parole")
        nom, suivant = list(c.equipage)[:2]
        cle = PAS.histoires(c, nom)[0]
        self.assertTrue(PAS.connaitre(c, nom, cle, prive=True))
        self.assertIn(PAS.HISTOIRES[cle]["resume"], PAS.connues(c, nom))
        c.succeder(suivant, "retraite")
        self.assertNotIn(PAS.HISTOIRES[cle]["resume"], PAS.connues(c, nom))


if __name__ == "__main__":
    unittest.main()
