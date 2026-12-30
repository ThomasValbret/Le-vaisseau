"""K2 : repères de commandement, exclusivement à partir des pièces connues."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import temoignages as TEM, horloge as HOR, renseignement as RE
from chantier.carriere import Carriere


class ReperesCommandement(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("parole")
        self.noms = list(self.c.equipage)

    def rapport(self, feu, date, auteur=None):
        c = self.c
        TEM.recevoir_rapport(c, "machines", {
            "capitaine": c.capitaine["nom"], "auteur": auteur or self.noms[0],
            "date": HOR.instant(c), "canal": "de vive voix", "mesures": {},
            "observations": [{"case": [1, 2], "date": date, "feu": feu, "degrade": False}]})

    def test_repere_nait_de_la_reception_et_pas_de_la_verite(self):
        c = self.c
        date = HOR.instant(c)
        TEM.fait(c, "machines", 99, "secret", {"texte": "SECRET DE SIMULATION"})
        self.assertEqual(TEM.reperes_commandement(c), [])
        self.rapport(False, date)
        v = TEM.reperes_commandement(c)[0]
        self.assertEqual(v["a"], 1)
        self.assertNotIn("divergence", v)
        self.rapport(True, date, self.noms[1])
        avant = deepcopy(c.vie)
        v = TEM.reperes_commandement(c)[0]
        self.assertEqual((v["a"], v["b"]), (2, 1))
        self.assertEqual(v["autre_source"], self.noms[0])
        self.assertIn("feu observé", v["divergence"])
        self.assertNotIn("SECRET DE SIMULATION", str(v))
        self.assertEqual(c.vie, avant)
        self.assertIn("divergence", str(TEM.vue_consultation(c, "machines", 1, v["a"], v["b"])["contenu"]))
        c.jour += 1
        self.rapport(False, HOR.instant(c))
        v = TEM.reperes_commandement(c)[0]
        self.assertNotIn("divergence", v)  # une évolution n'est pas un mensonge
        self.assertEqual(v["a"], 3)
        c.succeder(self.noms[1], "retraite")
        self.assertEqual(TEM.reperes_commandement(c), [])

    def test_relecture_remarquee_seulement(self):
        from tests.test_renseignement import un_habitat
        c = self.c
        h = un_habitat(c)
        ids = [RE._verser(c, {"sujet": "defense", "cle": [h], "valeur": v,
                             "source": RE.bureau(c), "mois": c.monde["mois"],
                             "precision": 2})["id"] for v in (1, 2)]
        self.assertEqual(TEM.reperes_commandement(c), [])
        c.postes["renseignement"] = self.noms[0]
        with patch.object(Carriere, "talent", return_value=1), \
                patch.object(RE.H, "tirage", return_value=0), \
                patch.object(RE.W, "verite", side_effect=AssertionError("oracle interdit")):
            RE._relire(c)
            avant = deepcopy(c.vie)
            reperes = TEM.reperes_commandement(c)
            self.assertEqual(len(reperes), 1)
            p = reperes[0]
            self.assertEqual(p["genre"], "relecture")
            self.assertEqual(set((p["a"], p["b"])), set(ids))
            self.assertEqual(p["source"], self.noms[0])
            self.assertEqual(c.vie, avant)

    def test_recomptage_passe_et_destinataire(self):
        c = self.c
        def verser(ecart):
            TEM.verser_document(c, "vivres", "rations", "recomptage",
                                 {"texte": f"Écart constaté : {ecart}.", "source": c.capitaine["nom"],
                                  "canal": "recomptage du stock", "ecart": ecart},
                                 destinataire="personne:" + c.capitaine["nom"])
        TEM.fait(c, "vivres", "inconnu", "larcin", {"acteur": "VOLEUR SECRET"})
        verser(20)
        p = TEM.reperes_commandement(c)[0]
        self.assertEqual(p["service"], "vivres")
        self.assertIn("Constat passé", p["texte"])
        self.assertNotIn("VOLEUR SECRET", str(p))
        verser(0)
        self.assertEqual(TEM.reperes_commandement(c), [])
