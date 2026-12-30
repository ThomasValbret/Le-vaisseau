"""K1/K2 — omission d'inventaire existante, trace du compte et confrontation."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import vivres as VI, temoignages as TEM, horloge as HOR
from chantier.carriere import Carriere
from tests.test_vivres import en_route


class OmissionInventaire(unittest.TestCase):
    def test_le_recomptage_revele_un_ecart_pas_le_voleur(self):
        c = en_route()
        qui = VI.responsable(c)
        avant = VI.compte(c)
        pris = VI.voler(c, qui, 20, raison="envie")
        self.assertGreater(pris, 0)
        VI.journee(c)
        c.jour += VI.INVENTAIRE
        VI.journee(c)
        self.assertEqual(VI.compte(c), avant)
        self.assertEqual(VI.reel(c), avant - pris)
        faits = [x for x in c.vie[TEM.CLE]["faits"] if x["fournisseur"] == "vivres"]
        self.assertEqual([x["nature"] for x in faits], ["larcin", "inventaire_non_corrige"])
        self.assertEqual(faits[-1]["donnees"]["acteur"], qui)
        self.assertEqual(faits[-1]["donnees"]["larcins_recents"][0]["nombre"], pris)
        self.assertEqual(TEM.documents_prives(c, "vivres"), [])
        memo = deepcopy(c.vie)
        TEM.archives(c, "vivres")
        self.assertEqual(c.vie, memo)
        VI.compter(c)
        docs = TEM.documents_prives(c, "vivres")
        self.assertEqual(docs[-1]["donnees"]["ecart"], pris)
        self.assertIn(f"Il en manque {pris}", str(TEM.archives(c, "vivres", 1)))
        self.assertNotIn(qui, docs[-1]["donnees"]["texte"])
        self.assertEqual(VI.reel(c), VI.compte(c))
        repris = Carriere.importer(c.exporter())
        self.assertEqual(TEM.documents_prives(repris, "vivres"), docs)
        self.assertEqual(repris.vie[TEM.CLE], c.vie[TEM.CLE])
        nouveau = next(n for n in repris.equipage if n != qui)
        repris.succeder(nouveau, "retraite")
        self.assertEqual(TEM.documents_prives(repris, "vivres"), [])

    def test_perte_non_deliberee_ne_cree_pas_un_mensonge(self):
        c = en_route()
        VI.egarer(c)
        VI.journee(c)
        c.jour += VI.INVENTAIRE
        VI.journee(c)
        self.assertFalse(any(x["fournisseur"] == "vivres" and x["nature"] == "inventaire_non_corrige"
                             for x in c.vie.get(TEM.CLE, {}).get("faits", ())))


    def test_terminal_consulte_un_recomptage_passe_sans_actualisation(self):
        from vaisseau.jeu import Jeu
        j = Jeu(graine="parole")
        c = j.c
        c.partir()
        pris = VI.voler(c, VI.responsable(c), 10)
        self.assertGreater(pris, 0)
        VI.compter(c)
        VI.egarer(c)
        avant = deepcopy(c.vie)
        j._ligne({"ligne": "archives vivres 1"})
        self.assertIn(f"Il en manque {pris}", str(j.console))
        self.assertEqual(c.vie, avant)


class InventairesContradictoires(unittest.TestCase):
    def test_comparer_les_lignes_communes_pas_les_piles_absentes(self):
        c = en_route()
        noms = list(c.equipage)
        date = HOR.instant_du_pas(c)
        def rapport(auteur, piles):
            TEM.recevoir_rapport(c, "intendance",
                                  {"capitaine": c.capitaine["nom"], "auteur": auteur,
                                   "date": date, "canal": "de vive voix", "observations": [],
                                   "mesures": {"date": date, "piles": piles}})
        p = {"id": 7, "objet": "rations", "case": [1, 2], "nombre": 20}
        rapport(noms[0], [p, {**p, "id": 8}])
        rapport(noms[1], [{**p, "nombre": 12}])
        avant = deepcopy(c.vie)
        with patch.object(VI, "reel", side_effect=AssertionError("stock privé")):
            texte = "\n".join(TEM.confronter_rapports(c, "intendance", 1, 2))
        self.assertIn("20 / 12", texte)
        self.assertIn("divergence de quantité", texte)
        self.assertIn("pas une perte démontrée", texte)
        self.assertNotIn("Pile 8", texte)
        self.assertEqual(c.vie, avant)


if __name__ == "__main__":
    unittest.main()
