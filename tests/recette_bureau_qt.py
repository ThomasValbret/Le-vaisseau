"""Recette facultative avec Qt WebEngine, à lancer par python -m tests.recette_bureau_qt."""
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWidgets import QApplication, QMessageBox

from vaisseau.bureau_qt import Passerelle, lancer
from vaisseau.jeu import Jeu


class FenetreQt(unittest.TestCase):
    def test_accueil_origine_fermeture_et_arret_serveur(self):
        app = QApplication.instance() or QApplication(["Recette du bureau"])
        sonde = QTimer()
        port, erreurs = [], []

        def examiner():
            try:
                fenetre = next(f for f in app.topLevelWidgets() if isinstance(f, Passerelle))
                if fenetre.url().port() <= 0 or fenetre.page().isLoading():
                    return
                sonde.stop()
                page = fenetre.page()
                port.append(page.url().port())
                self.assertTrue(page.profile().isOffTheRecord())
                self.assertEqual(page.url().host(), '127.0.0.1')
                for url, accepte in [(f'http://127.0.0.1:{port[0]}/etat', True),
                                     ('http://127.0.0.1:0/etat', False),
                                     ('https://exemple.invalid/', False),
                                     ('file:///essai', False)]:
                    requete = Mock()
                    requete.requestUrl.return_value = QUrl(url)
                    fenetre.acces.interceptRequest(requete)
                    self.assertEqual(requete.block.called, not accepte)
                self.assertFalse(page.acceptNavigationRequest(QUrl('data:text/plain,test'), None, True))
                fenetre.plein_ecran()
                self.assertTrue(fenetre.isFullScreen())
                fenetre.plein_ecran()
                self.assertFalse(fenetre.isFullScreen())
                choix = QMessageBox.StandardButton
                with patch.object(QMessageBox, 'question', side_effect=(choix.No, choix.Yes)):
                    self.assertFalse(fenetre.close())
                    self.assertTrue(fenetre.isVisible())
                    self.assertTrue(fenetre.close())
            except Exception as erreur:
                erreurs.append(erreur)
                app.exit(1)

        sonde.timeout.connect(examiner)
        sonde.start(100)
        limite = QTimer()
        limite.setSingleShot(True)
        limite.timeout.connect(lambda: app.exit(2))
        limite.start(30000)
        with TemporaryDirectory() as dossier, patch.object(Path, 'cwd', return_value=Path(dossier)):
            jeu = Jeu(accueil=True, choisir_monde=True)
            code = lancer(jeu)
            limite.stop()
            sonde.stop()
            if erreurs:
                raise erreurs[0]
            self.assertEqual(code, 0)
            self.assertIsNone(jeu.c)
            self.assertEqual(list(Path(dossier).iterdir()), [])
        with self.assertRaises(OSError):
            with socket.create_connection(('127.0.0.1', port[0]), timeout=2):
                self.fail('Serveur resté en écoute')


if __name__ == '__main__':
    unittest.main()
