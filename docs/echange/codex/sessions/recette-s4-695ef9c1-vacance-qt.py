"""Le dossier déjà ouvert dans Qt doit disparaître à la vacance du bord."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from chantier import horloge as HOR, identifiants as IDS, quarts as Q, sante as SA, temoignages as TEM
from tests.aide import ancien_vaisseau, officiers
from vaisseau.desktop_3d import Atelier3D
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class VacanceMedicaleQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        c = officiers(jeu.c)
        partie = PartieHybride(c, jeu=jeu)
        partie.partir()
        self.assertTrue(c.mission)
        gens = c.vie["quarts"]["gens"]
        nom = c.capitaine["nom"]
        identite = IDS.personne(c)
        self.assertIsNotNone(identite)
        gens["Awa"]["case"] = list(gens[nom]["case"])
        minute = SA.corps(c, "Lin")["minute"]
        lesion = SA.traumatisme(c, "Lin", "bras_gauche", "tranchant", 500, "muscle", minute)
        SA.diagnostiquer(c, "Lin", lesion["id"], minute, competence=1000, materiel=1000, soignant="Awa")
        SA.consentir(c, "Lin", "commandement")
        etat = jeu.agir({"type": "medical", "action": "rapport"})
        self.assertIsNone(etat["refus"])
        recu, = TEM.rapports_recus(c, "medical")
        self.assertEqual(recu["auteur"], "Awa")
        self.jeu, self.partie, self.recu, self.nom, self.identite = jeu, partie, recu, nom, identite

        atelier = Atelier3D(partie.sim.plan, partie.sim.vol, partie=partie)
        atelier.horloge.stop()
        self.addCleanup(atelier.close)
        dialogue, fenetre = atelier.preparer_passerelle(7)
        fenetre.horloge.stop()
        self.addCleanup(dialogue.close)
        self.assertIs(fenetre.jeu, jeu)
        self.assertEqual(fenetre.ONGLETS[fenetre.onglets.currentIndex()], "Rapports")
        self.atelier, self.fenetre = atelier, fenetre

    def creer_vacance(self):
        c = self.jeu.c
        for occupant in (self.nom, *c.equipage):
            SA.declarer_deces(c, occupant, "Vacance de recette")
        Q._constater_deces(c)
        Q.accorder_effectif(c)
        self.assertFalse(c.equipage)
        self.assertEqual(IDS.personne(c), self.identite)
        self.assertFalse(self.jeu.commandement_disponible)

    def test_le_dossier_disparait_sans_nouvelle_demande_et_sans_successeur(self):
        fenetre, jeu, c = self.fenetre, self.jeu, self.jeu.c

        def cliquer(texte):
            bouton = next(b for b in fenetre.scroll.widget().findChildren(QPushButton) if b.text() == texte)
            self.assertTrue(bouton.isEnabled())
            bouton.click()
            self.assertIsNone(fenetre.e["refus"])

        def texte_affiche():
            return "\n".join(label.text() for label in fenetre.scroll.widget().findChildren(QLabel))

        cliquer("Consulter les pièces reçues")
        fenetre._demande_piece(service="medical", a=1)
        self.assertEqual(fenetre.e["archives"]["selection"]["source"], "Awa")
        self.assertIn("coupure au bras gauche", texte_affiche())
        instant = HOR.instant(c)

        self.creer_vacance()

        # Première réponse passive. Aucun clic, refus ou changement de vue ne
        # doit être nécessaire pour effacer le document déjà affiché.
        fenetre.e = jeu.etat()
        fenetre.afficher()
        self.assertIsNone(fenetre.e["archives"])
        self.assertFalse(fenetre.e["reperes_commandement"])
        self.assertNotIn("coupure au bras gauche", texte_affiche())
        self.assertEqual(TEM.rapports_recus(c, "medical"), [self.recu])
        self.assertEqual(HOR.instant(c), instant)

        refus = jeu.agir({"type": "archives", "service": "medical", "a": 1, "capitaine": self.nom})
        self.assertIn("indisponible", refus["refus"])
        self.assertIsNone(refus["archives"])
        self.assertIsNone(jeu.avancer_secondes(1)["refus"])
        self.assertEqual(HOR.instant(c), instant + 1)
        self.assertIsNone(jeu.etat()["archives"])

    def test_le_recu_disparait_des_pupitres_et_reste_au_registre_apres_reprise(self):
        self.atelier.actualiser()
        self.assertIn("coupure au bras gauche", self.atelier.panneau_medical.resume.text())
        self.assertEqual(self.partie.rapports_services()["medical"]["source"], "Awa")
        self.creer_vacance()
        etat = self.jeu.etat()
        self.assertIsNone(etat["medical"])
        self.assertEqual(etat["infirmerie"]["patients"], [])
        self.atelier.actualiser()
        self.assertNotIn("coupure au bras gauche", self.atelier.panneau_medical.resume.text())
        self.assertIsNone(self.partie.rapports_services()["medical"]["source"])

        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "vacance.json"
            sauvegarde = self.jeu.agir({"type": "sauver", "fichier": str(fichier)})
            self.assertIsNone(sauvegarde["refus"])
            reprise = Jeu(fichier=fichier)
            self.assertFalse(reprise.commandement_disponible)
            reprise_etat = reprise.etat()
            self.assertIsNone(reprise_etat["archives"])
            self.assertIsNone(reprise_etat["medical"])
            self.assertEqual(TEM.rapports_recus(reprise.c, "medical"), [self.recu])
            refus = reprise.agir({"type": "archives", "service": "medical", "a": 1, "capitaine": self.nom})
            self.assertIn("indisponible", refus["refus"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
