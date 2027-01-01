"""Une décision refusée reste disponible et ne produit pas de reçu."""
import json
import unittest

from chantier.carriere import Carriere
from chantier.interface import executer
from vaisseau.jeu import Jeu


class RefusDecision(unittest.TestCase):
    def test_refus_reitere_avant_decision_effective(self):
        # La voie au jour place la première décision à portée du contrôleur.
        c = Carriere("parole")
        c.partir()
        jeu = Jeu(carriere=c)
        etat = jeu.etat()
        decision = etat["decision"]
        invalide = str(len(decision["choix"]) + 1)

        def export():
            return json.dumps(jeu.c.exporter(), ensure_ascii=False)

        # Le terminal historique conserve le retour textuel de sa commande.
        carriere, motif, continuer = executer(c, invalide)
        self.assertIs(carriere, c)
        self.assertTrue(continuer)
        self.assertTrue(motif)
        avant = export()
        for _ in range(2):
            r = jeu.agir({"type": "ligne", "ligne": invalide})
            self.assertEqual(r["refus"], motif)
            self.assertEqual(r["decision"], decision)
            self.assertEqual(r["instant"], etat["instant"])
            self.assertEqual(r["console"], etat["console"])
            self.assertTrue(export() == avant, "Une tentative refusée a changé la carrière.")
        libre = next(o for o in decision["choix"] if not o["obstacle"] and not o["combat"])
        r = jeu.agir({"type": "ligne", "ligne": str(libre["n"])})
        self.assertIsNone(r["refus"])
        self.assertNotEqual(r.get("decision"), decision)
        self.assertTrue(jeu.c.acte > 0)
