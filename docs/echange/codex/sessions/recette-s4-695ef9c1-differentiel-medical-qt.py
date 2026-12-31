"""Recette S1-002 exécutée sur les arbres main, S4 et candidat S0."""

from copy import deepcopy
import unittest

from PySide6.QtWidgets import QApplication, QPushButton

from chantier import cameras as CAM, horloge as HOR, infirmerie as INF, sante as SA
from tests.aide import ancien_vaisseau, officiers
from vaisseau.desktop_3d import Atelier3D
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class ConfidentialitePupitre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_les_widgets_attendent_le_rapport_attribue(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        c = officiers(jeu.c)
        gens = c.vie["quarts"]["gens"]
        gens["Awa"]["case"] = list(gens[c.capitaine["nom"]]["case"])
        for camera in CAM.de(c.vaisseau):
            camera["coupee"] = True
        vues, formes, _ = CAM.regard(c)
        patient = "Lin"
        hors_vue = CAM._bord(c.vaisseau) - vues - formes
        self.assertTrue(hors_vue)
        gens[patient]["case"] = list(min(hors_vue))

        partie = PartieHybride(c, jeu=jeu)
        fenetre = Atelier3D(partie.sim.plan, partie.sim.vol, partie=partie)
        fenetre.horloge.stop()
        self.addCleanup(fenetre.close)
        services = fenetre.panneau_services

        def instantane():
            fenetre.actualiser()
            return (services.rapports.text(), deepcopy(partie.propositions_bord),
                    HOR.instant(c), deepcopy(c.vie.get("journal_recu", ())))

        avant = instantane()
        INF.marquer(c, patient, 4)
        self.assertTrue(INF.malade(c, patient))
        apres = instantane()
        self.assertEqual(apres[2:], avant[2:])
        self.assertEqual(apres[:2], avant[:2])
        self.assertIn("Aucun rapport médical reçu", apres[0])

        medical = fenetre.panneau_medical
        minute = SA.corps(c, patient)["minute"]
        lesion = SA.traumatisme(c, patient, "bras_gauche", "tranchant", 500, "muscle", minute)
        SA.diagnostiquer(c, patient, lesion["id"], minute, competence=1000, materiel=1000, soignant="Awa")
        SA.consentir(c, patient, "commandement")
        self.assertEqual(instantane(), avant)
        self.assertNotIn("coupure au bras gauche", medical.resume.text())
        bouton = next(b for b in medical.findChildren(QPushButton) if b.text() == "Demander un rapport au médecin")
        bouton.click()
        self.assertEqual(HOR.instant(c), avant[2])
        self.assertIn("Rapport de Awa", services.rapports.text())
        self.assertIn(f"reçu à {avant[2]:.0f} s", services.rapports.text())
        self.assertIn("coupure au bras gauche", medical.resume.text())
        self.assertEqual(fenetre.etat_public["medical"]["auteur"], "Awa")
        self.assertEqual(fenetre.etat_public["medical"]["date"], avant[2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
