"""Contrat du lanceur de carrière. La recette de fenêtre utilise Qt WebEngine en plus."""
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from outils import lancer_qt
from vaisseau import __main__ as entree
from vaisseau.jeu import Jeu


class EntreeQt(unittest.TestCase):
    def test_accueil_sans_monde_sans_autre_client_et_avec_graine(self):
        qt = Mock()
        qt.lancer.return_value = 0
        with TemporaryDirectory() as dossier, patch.object(Path, 'cwd', return_value=Path(dossier)), \
                patch.dict(sys.modules, {'vaisseau.bureau_qt': qt}), \
                patch.object(sys, 'argv', ['vaisseau', '--client', 'bureau', '--graine', 'Méridien', '--port', '9210']), \
                patch('vaisseau.serveur.lancer', side_effect=AssertionError('deuxième client')), \
                patch('vaisseau.jeu.Carriere', side_effect=AssertionError('monde prématuré')):
            self.assertEqual(entree.main(), 0)
            qt.lancer.assert_called_once()
            jeu, port = qt.lancer.call_args.args
            self.assertIsInstance(jeu, Jeu)
            self.assertIsNone(jeu.c)
            self.assertTrue(jeu.etat()['premier_lancement'])
            self.assertEqual(jeu.etat()['graine'], 'Méridien')
            self.assertEqual(port, 9210)

    def test_reprise_du_meme_fichier_sans_reecriture(self):
        qt = Mock()
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "ma partie.json"
            jeu = Jeu(graine='parole')
            self.assertIsNone(jeu.agir({'type': 'sauver', 'fichier': str(fichier)})['refus'])
            avant = fichier.read_bytes()
            with patch.dict(sys.modules, {'vaisseau.bureau_qt': qt}), \
                    patch.object(sys, 'argv', ['vaisseau', '--client', 'bureau', '--partie', str(fichier)]):
                entree.main()
            repris, port = qt.lancer.call_args.args
            self.assertEqual(port, 0)
            self.assertEqual(repris.fichier, fichier)
            self.assertFalse(repris.accueil)
            self.assertEqual(repris.c.graine, jeu.c.graine)
            self.assertEqual(repris.etat()['instant'], jeu.etat()['instant'])
            self.assertEqual(fichier.read_bytes(), avant)

    def test_indisponible_indique_la_dependance_facultative(self):
        with patch.dict(sys.modules, {'vaisseau.bureau_qt': None}), \
                patch.object(sys, 'argv', ['vaisseau', '--client', 'bureau']), \
                patch.object(Jeu, '_sauvegardes', return_value=[]), \
                redirect_stderr(StringIO()) as erreurs, self.assertRaises(SystemExit) as sortie:
            entree.main()
        self.assertEqual(sortie.exception.code, 2)
        self.assertIn("requirements-qt.txt", erreurs.getvalue())


class PreparationQt(unittest.TestCase):
    def test_refus_sans_telechargement_ni_creation(self):
        with patch.object(lancer_qt, 'disponible', return_value=False), \
                patch('builtins.input', return_value='n'), \
                patch('builtins.print'), patch('subprocess.run') as installer:
            self.assertIsNone(lancer_qt.choisir_python())
            installer.assert_not_called()

    def test_installation_consentie_dans_le_dossier_prive(self):
        with patch.object(lancer_qt, 'disponible', return_value=False), \
                patch('builtins.input', return_value='oui'), patch('builtins.print'), \
                patch('subprocess.run') as installer:
            self.assertEqual(lancer_qt.choisir_python(), lancer_qt.LOCAL)
            self.assertEqual([a.args[0] for a in installer.call_args_list], [
                [sys.executable, '-m', 'venv', lancer_qt.ENV],
                [lancer_qt.LOCAL, '-m', 'pip', 'install', '-r', 'requirements-qt.txt']])

    def test_deja_present_pas_de_question_ni_installation(self):
        with patch.object(lancer_qt, 'disponible', side_effect=(False, True)), \
                patch('builtins.input', side_effect=AssertionError('nouvelle installation')):
            self.assertEqual(lancer_qt.choisir_python(), sys.executable)
