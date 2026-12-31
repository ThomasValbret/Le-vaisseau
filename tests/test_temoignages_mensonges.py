"""K1 — distinguer la falsification volontaire, l'offre et son contrôle."""
import json
import unittest
from copy import deepcopy
from random import Random
from unittest.mock import patch
from chantier import renseignement as RE, temoignages as TEM
from chantier.carriere import Carriere
from societe import renseignements as W, habitats as B
from tests.test_renseignement import un_habitat


class MensongeRenseignement(unittest.TestCase):
    def test_mobile_reel_et_constat_accessible_sans_verdict_intentionnel(self):
        c = Carriere("7")
        c.credits = 100000
        h = un_habitat(c)
        source = B.maison(c.societe, c.societe["habitats"][h]["proprio"])
        p = {}
        # Même modèle de source : choisir une observation réellement falsifiée,
        # sans dépendre d'un tirage précis ni d'un niveau de défense fixé.
        c.societe["orgs"][source]["franchise"] = 0
        with patch.object(W, "ment", return_value=True), patch.object(W, "verite", return_value=3):
            note = W.observer(c.societe, c.monde, Random(3), source, "defense", [h],
                              age=0, provenance=p)
        self.assertEqual(p["mobile"], "proteger_ses_interets")
        self.assertNotEqual(p["valeur_constatee"], note["valeur"])
        self.assertNotIn("mobile", note)
        offre = {"id": "essai", "vendeur": source, "monnaie": "credits", "prix": 100,
                 "faction": "ONU", "note": note, "_provenance": {**p, "occasion": "essai"}}
        with patch.object(RE, "marche", return_value=[offre]):
            avant = deepcopy(c.vie)
            RE.vue(c)
            self.assertEqual(c.vie, avant)
            self.assertNotIn("proteger_ses_interets", json.dumps(RE.vue(c)))
            RE.acheter(c, 1)
        n = RE.notes(c)[0]
        faits = [x for x in c.vie[TEM.CLE]["faits"] if x["nature"] == "falsification_deliberee"]
        self.assertEqual(faits[0]["reference"], n["id"])
        self.assertNotIn("proteger_ses_interets", RE.archives(c, n["id"]))
        self.assertFalse(any(x["nature"] == "constat_sur_place" for x in TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)))
        # Le fournisseur ne produit un constat que sur l'habitat visité.
        RE.constater(c, None)
        with patch.object(W, "verite", return_value=3):
            reponses = RE.constater(c, h)
        self.assertTrue(any("L'intention" in x for x in reponses))
        docs = TEM.documents(c, "renseignement", RE.DOSSIER_ARCHIVE)
        self.assertEqual([x["donnees"]["valeur"] for x in docs if x["nature"] == "constat_sur_place"], [3])
        self.assertNotIn("proteger_ses_interets", RE.archives(c, n["id"]))

    def test_erreur_n_est_pas_un_mensonge(self):
        c = Carriere("7")
        h = un_habitat(c)
        source = B.maison(c.societe, c.societe["habitats"][h]["proprio"])
        p = {}
        with patch.object(W, "ment", return_value=False):
            W.observer(c.societe, c.monde, Random(8), source, "defense", [h], provenance=p)
        self.assertEqual(p, {})


if __name__ == "__main__":
    unittest.main()
