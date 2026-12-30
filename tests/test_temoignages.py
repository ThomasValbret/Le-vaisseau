"""K0 : historique en mémoire et après sérialisation, sans règles de jeu figées."""
import json
import unittest
from types import SimpleNamespace
from copy import deepcopy
from chantier import temoignages as T, horloge as H


def partie():
    return SimpleNamespace(jour=4, vie={"quarts": {"minute": 12},
                                         "horloge": {"seconde": 3}},
                           capitaine={"nom": "A"})


def rapport(c, feu=False):
    return {"capitaine": c.capitaine["nom"], "auteur": "B",
            "date": H.instant(c), "canal": "de vive voix",
            "observations": [{"case": [1, 2, 0], "date": H.instant(c),
                              "feu": feu, "degrade": feu}], "mesures": {}}


class Historique(unittest.TestCase):
    def setUp(self):
        self.c = partie()

    def recevoir(self, feu=False):
        r = rapport(self.c, feu)
        T.recevoir_rapport(self.c, "machines", r)
        self.c.vie.setdefault("rapports_bord", {})["machines"] = r
        return r

    def test_observer_ou_lire_ne_transmet_rien(self):
        self.c.vie["observations_bord"] = {"B": rapport(self.c)["observations"]}
        avant = deepcopy(self.c.vie)
        self.assertEqual(T.rapports_recus(self.c, "machines"), [])
        self.assertEqual(T.notices_recues(self.c), [])
        self.assertEqual(self.c.vie, avant)

    def test_versions_inchangees_meme_a_la_meme_seconde(self):
        premier = self.recevoir(True)
        self.recevoir(False)
        premier["observations"][0]["feu"] = False
        r = T.rapports_recus(self.c, "machines")
        self.assertEqual([x["observations"][0]["feu"] for x in r], [True, False])
        r[0]["observations"].clear()
        self.assertTrue(T.rapports_recus(self.c, "machines")[0]["observations"])

    def test_cache_modifie_ne_fabrique_pas_une_version(self):
        r = self.recevoir(True)
        r["observations"][0]["feu"] = False
        self.assertEqual(len(T.rapports_recus(self.c, "machines")), 1)
        self.assertTrue(T.rapports_recus(self.c, "machines")[0]["observations"][0]["feu"])

    def test_ancienne_sauvegarde_et_succession(self):
        self.c.vie["rapports_bord"] = {"machines": rapport(self.c, True)}
        avant = deepcopy(self.c.vie)
        self.assertEqual(len(T.rapports_recus(self.c, "machines")), 1)
        self.assertEqual(self.c.vie, avant)
        self.c.capitaine["nom"] = "B"
        self.assertEqual(T.rapports_recus(self.c, "machines"), [])
        self.recevoir(False)
        self.c.capitaine["nom"] = "A"
        self.assertTrue(T.rapports_recus(self.c, "machines")[0]["observations"][0]["feu"])

    def test_date_et_destinataire(self):
        r = rapport(self.c)
        r["date"] -= 1
        with self.assertRaises(ValueError):
            T.recevoir_rapport(self.c, "machines", r)
        r = rapport(self.c)
        r["capitaine"] = "C"
        with self.assertRaises(ValueError):
            T.recevoir_rapport(self.c, "machines", r)
        self.assertNotIn(T.CLE, self.c.vie)

    def test_sauvegarde_json_et_secrets(self):
        self.recevoir(True)
        T.fait(self.c, "exemple", 17, "evenement", {"texte": "SECRET"})
        avant = deepcopy(self.c.vie)
        self.c.vie = json.loads(json.dumps(self.c.vie))
        self.assertEqual(self.c.vie, avant)
        self.assertEqual(self.c.vie[T.CLE]["faits"][0]["date"], H.instant(self.c))
        self.assertNotIn("SECRET", str(T.archives(self.c, "machines", 1)))
        self.assertNotIn("SECRET", str(T.notices_recues(self.c)))

    def test_faute_ancienne_et_etats_passes(self):
        f = {"id": 7, "preuve": 40, "jour": 2}
        T.reprendre_faute(self.c, f)
        f["preuve"] = 0
        T.archiver_faute(self.c, f, "etouffement")
        h = self.c.vie[T.CLE]["faits"]
        self.assertIsNone(h[0]["date"])
        self.assertEqual([x["donnees"]["preuve"] for x in h], [40, 0])

    def test_journal_pages_et_destinataires(self):
        self.c.vie["journal_recu"] = [
            {"capitaine": "A", "date": i, "source": "B", "canal": "radio", "texte": str(i)}
            for i in range(450)]
        self.c.vie["journal_recu"].append({"capitaine": "C", "date": 450,
                                           "source": "B", "canal": "radio", "texte": "SECRET"})
        self.assertEqual(len(T.notices_recues(self.c)), 450)
        self.assertIn("1 · 0 s", T.archives(self.c, "journal", 23)[0])
        self.assertNotIn("SECRET", str(T.archives(self.c, "journal")))


class FautesReelles(unittest.TestCase):
    def test_etouffement_conserve_le_fait_sans_recreer_la_preuve(self):
        from chantier.carriere import Carriere
        from chantier import fautes as F
        c = Carriere("parole")
        c.credits = 100000
        f = F.commettre(c, "mensonge", 30, "avoir trompé un client",
                       temoins=[], preuve=40)
        F.etouffer(c, f["id"])
        self.assertEqual(f["preuve"], 0)
        h = [x for x in c.vie[T.CLE]["faits"]
             if x["fournisseur"] == "fautes" and x["reference"] == f["id"]]
        self.assertEqual([x["donnees"]["preuve"] for x in h], [40, 0])
        self.assertEqual([x["date"] for x in h], [H.instant(c)] * 2)
        repris = Carriere.importer(c.exporter())
        self.assertEqual(repris.vie[T.CLE], c.vie[T.CLE])
        self.assertNotIn("avoir trompé", str(T.archives(repris, "journal")))


if __name__ == "__main__":
    unittest.main()
