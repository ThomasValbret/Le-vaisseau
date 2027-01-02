"""Rendu d'un rapport effectivement reçu par le capitaine."""
import unittest
from chantier import horloge as HOR, sante as SA
from tests.aide import ancien_vaisseau, officiers
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu


class PupitreMedical(unittest.TestCase):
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
        w = Fenetre(jeu)
        self.addCleanup(w.close)
        w.onglet("medical")
        self.assertIn("Aucun rapport médical reçu", w.panneau())
        self.assertNotIn("coupure au bras gauche", w.panneau())
        self.assertFalse(w.js("etat.medical.diagnostics"))
        self.assertFalse(w.js("etat.medical.appareils"))
        date = HOR.instant(c)
        w.bouton("Demander un rapport au médecin")
        self.assertEqual(HOR.instant(c), date)
        self.assertIn("Rapport de Awa", w.panneau())
        self.assertIn("coupure au bras gauche", w.panneau())
        self.assertEqual(w.js("etat.medical"), jeu.etat()["medical"])
