"""Essais du client natif sur le moteur réel, sans écran ni serveur."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication
    from vaisseau.desktop import Fenetre
except ModuleNotFoundError as e:
    if e.name != "PySide6":
        raise
    QApplication = None


@unittest.skipIf(QApplication is None, "installer requirements-desktop.txt pour tester Qt")
class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.f = Fenetre()
        self.f.show()
        self.app.processEvents()
        self.addCleanup(self.f.close)
        avertissements = patch("vaisseau.desktop.QMessageBox.warning", side_effect=AssertionError("Erreur inattendue de l'interface"))
        avertissements.start()
        self.addCleanup(avertissements.stop)

    def test_accueil_depart_et_sauvegarde(self):
        self.assertTrue(self.f.e["accueil"])
        with patch("webbrowser.open", side_effect=AssertionError("navigateur interdit")), \
             patch("http.server.ThreadingHTTPServer", side_effect=AssertionError("serveur interdit")):
            self.f.nouvelle()
            self.assertEqual(self.f.e["mode"], "bord")
            self.f.onglets.setCurrentIndex(5)
            self.f.ligne("partir")
            if self.f.e.get("decision"):
                self.f.ligne("1")
            if not self.f.e.get("en_route"):
                self.f.ligne("partir")
            self.assertTrue(self.f.e["en_route"])
            self.f.pas(1)
            with tempfile.TemporaryDirectory() as dossier:
                fichier = str(Path(dossier) / "partie.json")
                self.f.agir({"type": "sauver", "fichier": fichier})
                self.assertTrue(Path(fichier).exists())
                jour = self.f.e["jour"]
                self.f.agir({"type":"partie", "faire":"accueil"})
                self.f.agir({"type":"partie", "faire":"reprendre", "fichier":fichier})
                self.assertEqual(self.f.e["jour"], jour)

    def test_panneaux_et_carte(self):
        self.f.nouvelle()
        for i in range(len(self.f.ONGLETS)):
            self.f.onglets.setCurrentIndex(i)
            self.app.processEvents()
            self.assertIsNotNone(self.f.scroll.widget())
            if i == 8:
                self.assertIn("carte", self.f.e)
                self.assertEqual(self.f.toile.genre, "carte")
            if i == 9:
                self.assertIn("atelier", self.f.e)
                self.assertNotIn("carte", self.f.e)

    def test_repas_et_incendie(self):
        self.f.nouvelle("incendie")
        self.assertTrue(self.f.e["objets"]["feux"])
        self.assertEqual(self.f.vitesse, 0)
        self.f.ligne("repas personnel")
        self.assertIsNone(self.f.e["refus"])
        self.f.onglets.setCurrentIndex(4)
        self.assertEqual(self.f.toile.genre, "bord")

    def test_combat_et_pause(self):
        self.f.nouvelle("combat")
        self.f.pas(1)
        self.assertEqual(self.f.e["mode"], "bataille")
        self.assertEqual(self.f.vitesse, 0)
        self.assertIsNotNone(self.f.e["bataille"]["adversaire"])
        self.f.pas(1)
        self.assertEqual(self.f.toile.genre, "bataille")


if __name__ == "__main__":
    unittest.main()
