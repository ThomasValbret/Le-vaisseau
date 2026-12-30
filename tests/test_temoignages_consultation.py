"""Recette du dossier consultable : pas de vérité, pas de document acquis."""
import unittest
from copy import deepcopy
from chantier import temoignages as TEM, horloge as HOR
from chantier.carriere import Carriere


class Consultation(unittest.TestCase):
    def test_pages_et_identifiants_stables(self):
        c = Carriere("parole")
        auteur = next(iter(c.equipage))
        for i in range(13):
            TEM.recevoir_document_prive(c, "confidences", auteur, "entretien", f"Texte {i}", auteur, "de vive voix")
        TEM.fait(c, "confidences", auteur, "secret", {"texte": "NE PAS MONTRER"})
        avant = deepcopy(c.vie)
        v = TEM.vue_consultation(c, "confidences", 2, 1)
        self.assertEqual(v["total"], 13)
        self.assertEqual([x["id"] for x in v["pieces"]], [1])
        self.assertIn("Texte 0", str(v["contenu"]))
        self.assertNotIn("NE PAS MONTRER", str(v))
        self.assertEqual(c.vie, avant)
        c.succeder(auteur, "retraite")
        self.assertEqual(TEM.vue_consultation(c, "confidences")["pieces"], [])
        with self.assertRaises(ValueError):
            TEM.vue_consultation(c, "confidences", 1, 1)

    def test_comparer_les_rapports_reellement_recus(self):
        c = Carriere("parole")
        nom, autre = list(c.equipage)[:2]
        date = HOR.instant(c)
        for auteur, feu in ((nom, False), (autre, True)):
            TEM.recevoir_rapport(c, "machines", {"capitaine": c.capitaine["nom"], "auteur": auteur,
                "date": date, "canal": "de vive voix", "observations": [{"case": [1, 2], "date": date,
                "feu": feu, "degrade": False}], "mesures": {}})
        avant = deepcopy(c.vie)
        v = TEM.vue_consultation(c, "machines", 1, 1, 2)
        self.assertIn("divergence", str(v["contenu"]))
        self.assertTrue(v["joindre"])
        self.assertEqual(c.vie, avant)
        self.assertEqual(TEM.date_lisible(90061), "Jour 2, 01:01:01")
        for args in [(0, None, None), (1, 2, 2), (1, None, 2)]:
            with self.assertRaises(ValueError):
                TEM.vue_consultation(c, "machines", *args)
