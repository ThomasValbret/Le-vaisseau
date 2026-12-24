import subprocess
import sys
import unittest
from pathlib import Path

from vaisseau.interface import jouer
from vaisseau.moteur import Partie

RACINE = Path(__file__).resolve().parents[1]
# Une partie raisonnable, tapée comme le ferait un joueur.
COMMANDES = """
1 réparer vie pièce
2 reparer vie
3 tenir passerelle
fin
4 confirmer
1 repos
2 r reacteur
fin
2 d
1 r vie
fin
ignorer
4 d
fin
3 d
6 t
2 r reacteur
fin
3 t
6 r vie
fin
2 d
fin
2 r reacteur
fin
3 t
fin
fin
"""


class PartieAuClavier(unittest.TestCase):
    def test_partie_complete_en_ligne_de_commande(self):
        for graine in ("1", "2", "3", "4"):
            with self.subTest(graine=graine):
                r = subprocess.run([sys.executable, "-m", "vaisseau", "--texte", "--graine", graine], input=COMMANDES,
                                   text=True, encoding="utf-8", capture_output=True, cwd=RACINE, timeout=30)
                self.assertEqual((r.returncode, r.stderr), (0, ""))
                self.assertIn("ARRIVÉE", r.stdout)
                self.assertIn("l'autre décision", r.stdout)

    def test_erreurs_de_saisie_sans_plantage(self):
        lignes = iter(["", "bonjour", "1", "1 reparer", "1 reparer soute", "7 repos", "5 soigner x",
                       "1 repos p", "²", "² repos", "suivre", "1 r vie p extra", "aide", "quitter"])
        sorties = []
        p = Partie("saisie")
        self.assertFalse(jouer(p, lambda _: next(lignes), sorties.append))
        self.assertEqual(p.quart, 1)
        self.assertGreaterEqual(sum("Rien n'a changé" in s for s in sorties), 9)

    def test_fin_d_entree_quitte_proprement(self):
        r = subprocess.run([sys.executable, "-m", "vaisseau", "--texte"], input="", text=True, encoding="utf-8",
                           capture_output=True, cwd=RACINE, timeout=30)
        self.assertEqual(r.returncode, 0)
        self.assertIn("interrompue", r.stdout)


if __name__ == "__main__":
    unittest.main()
