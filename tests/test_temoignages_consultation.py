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


class ControleurConsultation(unittest.TestCase):
    def test_action_structuree_et_succession(self):
        from vaisseau.jeu import Jeu
        from chantier.vaisseau import Interdit
        j = Jeu(graine="parole")
        c = j.c
        ancien = c.capitaine["nom"]
        auteur = next(iter(c.equipage))
        TEM.recevoir_document_prive(c, "confidences", auteur, "entretien", "SECRET RECU", auteur, "de vive voix")
        req = {"type": "archives", "capitaine": ancien, "service": "confidences", "a": 1}
        memo = deepcopy(c.vie[TEM.CLE])
        e = j.agir(req)
        self.assertIsNone(e["refus"])
        self.assertIn("SECRET RECU", str(e["archives"]["contenu"]))
        self.assertEqual(c.vie[TEM.CLE], memo)
        j._ligne({"ligne": "archives confidences 1"})
        c.succeder(auteur, "retraite")
        with self.assertRaises(Interdit):
            j._archives(req)
        self.assertIsNone(j._archives_vue)
        self.assertNotIn("SECRET RECU", str(j.console))

    def test_demande_de_rapport_reutilise_le_circuit_et_ne_cree_pas_de_reponse(self):
        from vaisseau.jeu import Jeu
        from unittest.mock import patch
        j = Jeu(graine="parole")
        c = j.c
        auteur = next(iter(c.equipage))
        TEM.recevoir_rapport(c, "machines", {"capitaine": c.capitaine["nom"], "auteur": auteur,
            "date": HOR.instant(c), "canal": "de vive voix", "observations": [], "mesures": {}})
        req = {"type": "archives", "capitaine": c.capitaine["nom"], "service": "machines", "a": 1, "action": "joindre"}
        memo = TEM.rapports_recus(c, "machines")
        with patch("chantier.cameras.demander_rapport", return_value=(auteur, "messager", 5)) as demande:
            j._archives(req)
        demande.assert_called_once_with(c, "machines", auteur)
        self.assertIn("reste à recevoir", j._archives_vue["message"])
        self.assertEqual(TEM.rapports_recus(c, "machines"), memo)
