"""K0 — les dépêches du fournisseur historique, sans révéler leur vérité."""
import unittest
from copy import deepcopy
from chantier import temoignages as TEM, plis as PL, horloge as HOR
from chantier.carriere import Carriere
from chantier.interface import ecran_etape
from tests.test_plis import depart, choisir, opposant


class ArchivesDepeches(unittest.TestCase):
    def test_prise_en_charge_et_lecture_ne_revelent_pas_la_veracite(self):
        for vrai in (True, False):
            c = depart(vrai=vrai)
            pli = c.mission["contenu"]["pli"]
            docs = TEM.documents_prives(c, "depeches")
            self.assertEqual(len(docs), 1)
            self.assertEqual(docs[0]["reference"], pli)
            self.assertNotIn("vrai", docs[0]["donnees"])
            avant = deepcopy(c.vie[TEM.CLE])
            ecran_etape(c)
            TEM.lire_documents_prives(c, "depeches")
            self.assertEqual(c.vie[TEM.CLE], avant)
            self.assertEqual(TEM.documents_prives(c, "depeches"), docs)

    def test_recoupement_et_livraison_conservent_le_document(self):
        c = depart(vrai=False)
        pli = c.mission["contenu"]["pli"]
        choisir(c, "Le confronter")
        docs = TEM.documents_prives(c, "depeches")
        self.assertIn("L'archive contredit l'acte.", docs[-1]["donnees"]["texte"])
        self.assertLessEqual(docs[-1]["date"], HOR.instant(c))
        choisir(c, "Le lire, puis dire")
        self.assertNotIn(pli, c.societe["depeches"])
        self.assertEqual(TEM.documents_prives(c, "depeches")[:len(docs)], docs)
        faits = [x for x in c.vie[TEM.CLE]["faits"] if x["fournisseur"] == "depeches"]
        self.assertTrue(any(x["nature"] == "livraison" and x["donnees"]["issue"] == "doute" for x in faits))
        d = Carriere.importer(c.exporter())
        self.assertEqual(TEM.documents_prives(d, "depeches"), TEM.documents_prives(c, "depeches"))
        nom = next(iter(d.equipage))
        d.succeder(nom, "retraite")
        self.assertEqual(TEM.documents_prives(d, "depeches"), [])

    def test_modification_privee_et_recoupement_explicite(self):
        c = depart([opposant(Carriere(), moyens=["pression"])])
        PL.appliquer(c, {"pli": "changee"})
        docs = TEM.documents_prives(c, "depeches")
        self.assertEqual(len(docs), 1)
        self.assertNotIn("diffère", str(docs))
        choisir(c, "Monter")
        choisir(c, "Relire")
        self.assertIn("diffère", TEM.documents_prives(c, "depeches")[-1]["donnees"]["texte"])
        self.assertEqual(TEM.documents_prives(c, "depeches")[0], docs[0])


if __name__ == "__main__":
    unittest.main()
