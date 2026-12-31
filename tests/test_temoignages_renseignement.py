"""K0 — les documents du service de renseignement ne sont pas des faits vrais."""
import json
import unittest
from copy import deepcopy
from chantier import renseignement as RE, temoignages as TEM, horloge as HOR
from chantier.carriere import Carriere
from societe import habitats as B


class ArchivesRenseignement(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("7")
        self.c.credits = 100000
        self.c.relations["ONU"] = 500
        self.h = next(h["id"] for h in B.escales(self.c.societe) if h["region"] == "Lune")

    def verser(self, valeur=2, age=0):
        c = self.c
        return RE._verser(c, {"sujet": "defense", "cle": [self.h], "valeur": valeur,
                              "source": RE.bureau(c), "mois": c.monde["mois"] - age,
                              "precision": 2}, secrete=True)

    def test_achat_reel_et_lecture_pure(self):
        c = self.c
        RE.acheter(c, 1)
        n = RE.notes(c)[0]
        avant = deepcopy(c.vie)
        documents = TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["date"], HOR.instant(c))
        self.assertEqual(documents[0]["donnees"]["valeur"], n["valeur"])
        self.assertIn(documents[0]["donnees"]["texte"], RE.commande(c, "renseignement", ["archives", str(n["id"])]))
        self.assertEqual(c.vie, avant)

    def test_evaluation_distincte_et_retrait_sans_perte(self):
        c = self.c
        n = self.verser(age=RE.PERIME)
        origine = TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)[0]
        RE._juger(c, n, False, motif="retour_acheteur")
        c.monde["mois"] += 1
        RE.mois(c)
        self.assertFalse(any(x["id"] == n["id"] for x in RE.notes(c)))
        self.assertIsNone(RE.croit(c, "defense", self.h))
        documents = TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)
        self.assertEqual(documents[0], origine)
        self.assertIn("retour_acheteur", RE.archives(c, n["id"]))
        self.assertIn(origine["donnees"]["texte"], RE.archives(c, n["id"]))
        repris = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(RE.archives(repris, n["id"]), RE.archives(c, n["id"]))

    def test_reprise_ancienne_sans_inventer_de_date(self):
        c = self.c
        n = self.verser(age=RE.PERIME)
        del c.vie[TEM.CLE]
        avant = deepcopy(c.vie)
        self.assertIn("date précise inconnue", RE.archives(c, n["id"]))
        self.assertEqual(c.vie, avant)
        c.monde["mois"] += 1
        RE.mois(c)
        h = TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)
        self.assertEqual(h[0]["nature"], "reprise_ancienne")
        self.assertIsNone(h[0]["date"])
        self.assertEqual(h[0]["donnees"]["valeur"], n["valeur"])


if __name__ == "__main__":
    unittest.main()
