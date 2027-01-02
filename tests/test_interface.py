"""Script du banc historique sans point d'entrée de jeu."""
import unittest
from vaisseau.interface import AIDE, S, ecran, executer, epilogue, simplifier
from vaisseau.moteur import Partie, OrdreInvalide


def jouer(partie: Partie, lire, ecrire):
    """Boucle principale. Renvoie False si la partie est quittée avant la fin."""
    ecrire("LE VAISSEAU, 2155\n"
           "Vous commandez un cargo qui doit freiner pour se mettre en orbite de Cérès.\n"
           f"{S.PANNES[partie.panne]}\n"
           "Donnez un ordre à chacun, lisez l'effet annoncé, puis tapez « fin ».\n\n" + AIDE)
    ecrire(ecran(partie))
    while not partie.fin:
        try:
            ligne = lire("\n> ")
        except (EOFError, StopIteration, KeyboardInterrupt):
            ecrire("\nPartie interrompue.")
            return False
        if simplifier(ligne).strip() in ("quitter", "q"):
            ecrire("Partie quittée.")
            return False
        try:
            texte, rafraichir = executer(partie, ligne)
        except OrdreInvalide as erreur:
            ecrire(f"Impossible : {erreur} Rien n'a changé.")
            continue
        ecrire(texte)
        if rafraichir and not partie.fin:
            ecrire(ecran(partie))
    ecrire(epilogue(partie))
    return True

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
                lignes = iter(COMMANDES.splitlines())
                sorties = []
                self.assertTrue(jouer(Partie(graine), lambda _: next(lignes), sorties.append))
                self.assertIn("ARRIVÉE", "".join(sorties))
                self.assertIn("l'autre décision", "".join(sorties))

    def test_erreurs_de_saisie_sans_plantage(self):
        lignes = iter(["", "bonjour", "1", "1 reparer", "1 reparer soute", "7 repos", "5 soigner x",
                       "1 repos p", "²", "² repos", "suivre", "1 r vie p extra", "aide", "quitter"])
        sorties = []
        p = Partie("saisie")
        self.assertFalse(jouer(p, lambda _: next(lignes), sorties.append))
        self.assertEqual(p.quart, 1)
        self.assertGreaterEqual(sum("Rien n'a changé" in s for s in sorties), 9)

    def test_fin_d_entree_quitte_proprement(self):
        sorties = []
        self.assertFalse(jouer(Partie("fin"), lambda _: next(iter(())), sorties.append))
        self.assertIn("interrompue", sorties[-1])


if __name__ == "__main__":
    unittest.main()
