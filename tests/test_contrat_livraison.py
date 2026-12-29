"""Le retour de livraison distingue fin et suspension, pas vérité du bilan."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from vaisseau import campagne as K


class ContratLivraison(unittest.TestCase):
    def setUp(self):
        self.c, self.b = object(), object()
        self.suite = {'type': 'rencontre', 'adversaire': 'chasseur', 'lui': {}}
        self.ecrire = Mock()

    def test_suspendre_ne_solde_pas(self):
        lecteur = SimpleNamespace(suspendre=Mock(), bataille=Mock())
        with patch.object(K, 'appliquer') as appliquer:
            self.assertIs(K._livrer(self.c, self.b, lecteur, self.ecrire, self.suite), False)
        lecteur.suspendre.assert_called_once_with(self.b, self.suite)
        lecteur.bataille.assert_not_called()
        appliquer.assert_not_called()
        self.ecrire.assert_not_called()

    def test_lecteur_bloquant_solde_une_fois(self):
        lecteur = SimpleNamespace(bataille=Mock())
        with patch.object(K, 'appliquer', return_value=['bilan']) as appliquer:
            self.assertIs(K._livrer(self.c, self.b, lecteur, self.ecrire, self.suite), True)
        lecteur.bataille.assert_called_once_with(self.b)
        appliquer.assert_called_once_with(self.c, self.b)
        self.ecrire.assert_called_once()

    def test_terminal_garde_son_retour_explicite(self):
        lecteur = Mock()
        # Une fonction, pas un Mock qui invente des attributs de lecteur.
        def lire(texte):
            return lecteur(texte)
        with patch.object(K, 'jouer_combat') as jouer, patch.object(K, 'appliquer', return_value=[]) as appliquer:
            self.assertIs(K._livrer(self.c, self.b, lire, self.ecrire, self.suite), True)
        jouer.assert_called_once_with(self.b, lire, self.ecrire, quittable=False)
        appliquer.assert_called_once_with(self.c, self.b)

    def test_echec_suspendre_ne_devient_pas_une_fin(self):
        lecteur = SimpleNamespace(suspendre=Mock(side_effect=RuntimeError('refus')), bataille=Mock())
        with patch.object(K, 'appliquer') as appliquer:
            with self.assertRaisesRegex(RuntimeError, 'refus'):
                K._livrer(self.c, self.b, lecteur, self.ecrire, self.suite)
        appliquer.assert_not_called()
