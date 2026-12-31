"""K2 — confrontation des seuls documents reçus."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import temoignages as TEM, renseignement as RE, horloge as HOR
from chantier import cameras as CAM
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.test_renseignement import un_habitat


class Confrontation(unittest.TestCase):
    def test_notes_comparables_sans_consulter_la_verite(self):
        c = Carriere("7")
        h = un_habitat(c)
        source = RE.bureau(c)
        def note(v, mois):
            return RE._verser(c, {"sujet": "defense", "cle": [h], "valeur": v,
                                  "source": source, "mois": mois, "precision": 2})
        mois = c.monde["mois"]
        a, b, d = (note(v, m)["id"] for v, m in [(1, mois), (2, mois), (1, mois-1)])
        TEM.fait(c, "renseignement", a, "secret", {"texte": "NE PAS MONTRER"})
        avant = deepcopy(c.vie)
        with patch.object(RE.W, "verite", side_effect=AssertionError("oracle interdit")):
            texte = RE.commande(c, "renseignement", ["confronter", str(a), str(b)])
            self.assertIn("divergentes", texte)
            self.assertIn("Même source", texte)
            self.assertNotIn("NE PAS MONTRER", texte)
            self.assertIn("Dates déclarées différentes", RE.confronter(c, a, d))
        self.assertEqual(c.vie, avant)
        with self.assertRaises(Interdit):
            RE.confronter(c, a, max(a,b,d)+1)

    def test_rapports_versions_et_temoin_rejoint_par_ordre(self):
        c = Carriere("parole")
        auteur, autre = list(c.equipage)[:2]
        date = HOR.instant(c)
        def rapport(nom, feu, t):
            r = {"capitaine": c.capitaine["nom"], "auteur": nom, "date": HOR.instant(c),
                 "canal": "de vive voix", "observations": [{"case": [1,2], "date": t,
                                                            "feu": feu, "degrade": False}],
                 "mesures": {}}
            TEM.recevoir_rapport(c, "machines", r)
        rapport(auteur, False, date)
        rapport(autre, True, date)
        rapport(auteur, True, date+1)
        avant = deepcopy(c.vie)
        self.assertIn("divergence", str(TEM.confronter_rapports(c, "machines", 1, 2)))
        self.assertIn("pas de contradiction", str(TEM.confronter_rapports(c, "machines", 1, 3)))
        with patch.object(CAM, "demander_rapport", return_value=(auteur, "messager", 5)) as demande:
            TEM.joindre_auteur(c, "machines", 1)
        demande.assert_called_once_with(c, "machines", auteur)
        self.assertEqual(c.vie, avant)
        c.succeder(autre, "retraite")
        with self.assertRaises(ValueError):
            TEM.confronter_rapports(c, "machines", 1, 2)


    def test_terminal_compare_sans_acquisition(self):
        from vaisseau.jeu import Jeu
        j = Jeu(graine="parole")
        c = j.c
        h = un_habitat(c)
        ids = [RE._verser(c, {"sujet": "defense", "cle": [h], "valeur": v,
                             "source": RE.bureau(c), "mois": c.monde["mois"],
                             "precision": 2})["id"] for v in (1, 2)]
        avant = deepcopy(c.vie)
        j._ligne({"ligne": f"renseignement confronter {ids[0]} {ids[1]}"})
        self.assertIn("divergentes", str(j.console))
        self.assertEqual(c.vie, avant)


if __name__ == "__main__":
    unittest.main()
