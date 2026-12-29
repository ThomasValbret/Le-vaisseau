"""Vrais widgets Qt : une vue de carrière ne devient pas un diagnostic."""
import os
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication
    from vaisseau.desktop_3d import Atelier3D
except ImportError as e:
    if not any(x in str(e) for x in ("PySide6", "libEGL", "Qt")):
        raise
    QApplication = None

from chantier import cameras as CAM
from vaisseau.partie_hybride import PartieHybride
from vaisseau.partie3d import Partie3D


@unittest.skipIf(QApplication is None, "PySide6 indisponible")
class ConnaissancesQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_inspecteur_et_journal_ne_lisent_pas_les_averies_cachees(self):
        p = PartieHybride.nouvelle("cameras")
        a = Atelier3D(p.sim.plan, p.sim.vol, partie=p)
        self.addCleanup(a.close)
        avant = a.info_sim.text(), a.journal_sim.toPlainText()
        p.sim.noter("AVARIE SECRETE DU SOLVEUR")
        p.sim.fuites[(999, 999, 999)] = 999
        a.actualiser()
        self.assertEqual((a.info_sim.text(), a.journal_sim.toPlainText()), avant)
        self.assertNotIn("Pression", a.info.text())
        self.assertNotIn("AVARIE SECRETE", a.journal_sim.toPlainText())
        a.show()
        self.app.processEvents()
        self.assertFalse(a.toile.grab().isNull())

    def test_le_rapport_recu_est_affiche_avec_sa_source(self):
        p = PartieHybride.nouvelle("cameras")
        a = Atelier3D(p.sim.plan, p.sim.vol, partie=p)
        self.addCleanup(a.close)
        CAM.transmettre_rapport(p.c, "Maud", "machines")
        a.actualiser()
        self.assertIn("Source : Maud", a.info_sim.text())
        self.assertIn("reçu à", a.info_sim.text())
        self.assertIn("observé", a.journal_sim.toPlainText())
        p.sim.noter("AUTRE VERITE NON TRANSMISE")
        avant = a.info_sim.text(), a.journal_sim.toPlainText()
        a.actualiser()
        self.assertEqual((a.info_sim.text(), a.journal_sim.toPlainText()), avant)

    def test_le_banc_technique_garde_son_diagnostic_explicite(self):
        p = Partie3D.nouvelle("banc-capitaine")
        a = Atelier3D(p.sim.plan, p.sim.vol, partie=p)
        self.addCleanup(a.close)
        p.sim.noter("DIAGNOSTIC DE BANC")
        a.actualiser()
        self.assertIn("Énergie", a.info_sim.text())
        self.assertIn("DIAGNOSTIC DE BANC", a.journal_sim.toPlainText())
