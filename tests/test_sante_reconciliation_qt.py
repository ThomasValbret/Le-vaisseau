"""Le pupitre natif 3D rend le même rapport reçu que la passerelle commune."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication, QPushButton
    from vaisseau.desktop_3d import Atelier3D
except ImportError:
    QApplication = None

from chantier import horloge as HOR, sante as SA
from tests.aide import ancien_vaisseau, officiers
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


@unittest.skipUnless(QApplication, "Qt non installé")
class PupitreMedical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_le_clic_actualise_le_rapport_natif_sans_avancer_le_temps(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        c = officiers(jeu.c)
        gens = c.vie["quarts"]["gens"]
        gens["Awa"]["case"] = list(gens[c.capitaine["nom"]]["case"])
        minute = SA.corps(c, "Lin")["minute"]
        lesion = SA.traumatisme(c, "Lin", "bras_gauche", "tranchant", 500, "muscle", minute)
        SA.diagnostiquer(c, "Lin", lesion["id"], minute, competence=1000, materiel=1000, soignant="Awa")
        SA.consentir(c, "Lin", "commandement")
        partie = PartieHybride(c, jeu=jeu)
        fenetre = Atelier3D(partie.sim.plan, partie.sim.vol, partie=partie)
        fenetre.horloge.stop()
        self.addCleanup(fenetre.close)
        panneau = fenetre.panneau_medical
        self.assertIn("Aucun rapport médical reçu", panneau.resume.text())
        self.assertNotIn("coupure au bras gauche", panneau.resume.text())
        self.assertEqual(panneau.patients.count(), 0)
        bouton = next(b for b in panneau.findChildren(QPushButton) if b.text() == "Demander un rapport au médecin")
        date = HOR.instant(c)
        bouton.click()
        self.assertEqual(HOR.instant(c), date)
        self.assertIn("Rapport de Awa", panneau.resume.text())
        self.assertIn("coupure au bras gauche", panneau.resume.text())
        self.assertEqual(fenetre.etat_public["medical"], jeu.etat()["medical"])
