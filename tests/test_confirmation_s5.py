"""Une écriture de fichier ne livre pas un rapport au capitaine."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from chantier.interface import journal_recus
from vaisseau.jeu import Jeu


class ConfirmationSauvegarde(unittest.TestCase):
    def test_sauves_reiterees_et_reprise_sans_nouveau_recu(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "quart.json"
            jeu = Jeu(chemin)
            jeu._ecrire("Message de veille.")
            avant = deepcopy(jeu.c.vie["journal_recu"])
            journal = journal_recus(jeu.c)
            self.assertEqual(avant[-1]["texte"], "Message de veille.")
            for _ in range(2):
                jeu._sauver({})
                self.assertIn("Partie sauvegardée", jeu.console[-1])
                self.assertEqual(len(jeu.c.vie["journal_recu"]), len(avant))
                self.assertEqual(jeu.c.vie["journal_recu"], avant)
                self.assertEqual(journal_recus(jeu.c), journal)
            reprise = Jeu(chemin)
            self.assertEqual(reprise.c.vie["journal_recu"], avant)
            self.assertEqual(journal_recus(reprise.c), journal)
            self.assertNotIn(str(chemin), chemin.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
