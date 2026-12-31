"""K0 — les relevés historiques du monde ne sont pas un journal reçu."""
import unittest
from copy import deepcopy
from chantier import temoignages as TEM, histoire as H, horloge as HOR
from chantier.carriere import Carriere


class MondeHistorique(unittest.TestCase):
    def test_versions_des_faits_et_lecture_privee(self):
        c = Carriere("parole")
        n = H.ajouter(c.monde, "mensonge", "ONU", "Mars", secret=True, texte="SECRET HISTORIQUE")
        TEM.relever_faits_monde(c)
        avant = deepcopy(c.vie[TEM.CLE])
        TEM.relever_faits_monde(c)
        self.assertEqual(c.vie[TEM.CLE], avant)
        n["secret"] = False
        c.jour += 1
        TEM.relever_faits_monde(c)
        versions = [x for x in c.vie[TEM.CLE]["faits"]
                    if x["fournisseur"] == "monde" and x["reference"] == n["id"]]
        self.assertEqual([x["donnees"]["secret"] for x in versions], [True, False])
        self.assertEqual(versions[-1]["date"], HOR.instant(c))
        self.assertNotIn("SECRET HISTORIQUE", str(TEM.archives(c, "journal")))
        d = Carriere.importer(c.exporter())
        self.assertEqual(d.vie[TEM.CLE], c.vie[TEM.CLE])


if __name__ == "__main__":
    unittest.main()
