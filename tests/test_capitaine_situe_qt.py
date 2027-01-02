"""Observations du capitaine et données internes du banc."""
import unittest
from chantier import cameras as CAM
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu
from vaisseau.partie3d import Partie3D


class ConnaissancesQt(unittest.TestCase):
    def test_inspecteur_et_journal_ne_lisent_pas_les_averies_cachees(self):
        jeu = Jeu(graine="cameras")
        w = Fenetre(jeu)
        self.addCleanup(w.close)
        w.onglet("rapports")
        avant = w.panneau()
        sim = jeu.c.bord3d
        sim.noter("AVARIE SECRETE DU SOLVEUR")
        sim.fuites[(999, 999, 999)] = 999
        w.actualiser()
        self.assertEqual(w.panneau(), avant)
        self.assertNotIn("AVARIE SECRETE", w.js("document.body.innerText"))
        self.assertTrue(w.image("carte"))

    def test_le_rapport_recu_est_affiche_avec_sa_source(self):
        jeu = Jeu(graine="cameras")
        w = Fenetre(jeu)
        self.addCleanup(w.close)
        CAM.transmettre_rapport(jeu.c, "Maud", "machines")
        w.actualiser()
        w.onglet("rapports")
        self.assertIn("Source : Maud", w.panneau())
        self.assertIn("reçu à", w.panneau())
        self.assertIsNotNone(w.js("etat.rapports_bord.machines.date"))
        jeu.c.bord3d.noter("AUTRE VERITE NON TRANSMISE")
        avant = w.panneau()
        w.actualiser()
        self.assertEqual(w.panneau(), avant)

    def test_le_banc_technique_garde_son_diagnostic_explicite(self):
        p = Partie3D.nouvelle("banc-capitaine")
        p.sim.noter("DIAGNOSTIC DE BANC")
        self.assertEqual(p.sim.journal[-1]["texte"], "DIAGNOSTIC DE BANC")
