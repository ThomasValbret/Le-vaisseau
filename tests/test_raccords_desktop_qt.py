"""Ouverture réelle des dialogues Qt sur une carrière, et non le banc 3D."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication, QDialog
except ImportError:
    QApplication = None

from societe import reseau as SO
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


@unittest.skipIf(QApplication is None, "PySide6 absent : tests graphiques non exécutés")
class DialoguesCarriere(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from vaisseau.desktop_3d import Atelier3D
        j = Jeu(accueil=True)
        e = j.agir({"type": "partie", "faire": "scenario",
                    "scenario": "voyage", "graine": "parole"})
        self.assertIsNone(e["refus"])
        self.partie = PartieHybride(j.c)
        self.fenetre = Atelier3D(self.partie.sim.plan, self.partie.sim.vol, partie=self.partie)
        self.addCleanup(self.fenetre.close)

    def test_carte_en_route_rendue_avec_position_du_bord(self):
        from vaisseau.desktop_carte3d import FenetreCarte3D
        d = FenetreCarte3D(self.partie, self.fenetre)
        self.addCleanup(d.close)
        d.show()
        self.app.processEvents()
        self.assertEqual(d.toile.donnees["bord"]["id"], "bord")
        self.assertFalse(d.grab().isNull())
        with patch.object(FenetreCarte3D, "exec", return_value=0) as ouvrir:
            self.fenetre.carte_systeme()
        ouvrir.assert_called_once()

    def test_dialogue_des_depeches_sans_erreur_de_format(self):
        c = self.partie.c
        n = SO._publier(c.societe, c.monde, "Dépêche de contrôle", (), type_="annonce")
        SO._recevoir(c.societe, c.monde, n, SO.BORD, 73, SO.EXACTE, "Source de contrôle")
        with patch.object(QDialog, "exec", return_value=0) as ouvrir:
            self.fenetre.rapport_monde()
        ouvrir.assert_called_once()
