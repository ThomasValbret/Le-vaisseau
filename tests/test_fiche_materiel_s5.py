"""La fiche de modèle dépend de la connaissance qui ouvre le catalogue du port."""
import unittest

from chantier import amenagement
from objets import industrie
from technologies.bord import COMPRISE
from vaisseau.jeu import Jeu


class FicheMateriel(unittest.TestCase):
    def test_presse_de_reprise(self):
        jeu = Jeu(graine="parole")
        c = jeu.c
        cle = "presse_reprise"

        def choix():
            return {r["id"]: r for r in jeu._amenagements()["choix"]}

        if cle not in amenagement.catalogue(c):
            self.assertNotIn(cle, choix())
        for savoir in ("tri_alliages", "matricage_froid"):
            c.bord._savoir(savoir, COMPRISE, ["Maud"])
        avant = c.exporter()
        notice = choix()[cle]
        self.assertEqual(notice["prix"], amenagement.cout(c, cle))
        self.assertEqual(notice["refus"], amenagement.refus(c, cle))
        fiche = notice["technique"]
        self.assertEqual(fiche["dimensions_cm"], industrie.fiche(cle)["dimensions_cm"])
        self.assertEqual(fiche["cycle"]["composants"], industrie.REPRISE[cle].pieces)
        self.assertNotIn("stock", fiche)
        self.assertNotIn("etat", fiche)
        self.assertEqual(notice, choix()[cle])
        self.assertEqual(c.exporter(), avant)
