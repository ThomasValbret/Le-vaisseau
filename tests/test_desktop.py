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

    def test_dossier_de_commandement_sans_saisie_terminal(self):
        from PySide6.QtWidgets import QPushButton
        from chantier import cameras as CAM, temoignages as TEM
        self.f.nouvelle()
        c = self.f.jeu.c
        nom = "Solène"
        # Fixture de présence : deux comptes rendus du fournisseur réel,
        # et non deux textes injectés dans la console du client.
        gens = c.vie["quarts"]["gens"]
        gens[nom]["case"] = list(gens[c.capitaine["nom"]]["case"])
        CAM.transmettre_rapport(c, nom, "machines")
        CAM.transmettre_rapport(c, nom, "machines")
        self.f.e = self.f.jeu.etat()
        self.f.onglets.setCurrentIndex(self.f.ONGLETS.index("Rapports"))
        self.app.processEvents()

        def cliquer(texte):
            boutons = self.f.scroll.widget().findChildren(QPushButton)
            b = next((b for b in boutons if b.text() == texte), None)
            self.assertIsNotNone(b, texte)
            self.assertTrue(b.isEnabled(), texte)
            b.click()
            self.app.processEvents()
            self.assertIsNone(self.f.e.get("refus"))

        cliquer("Historique — Machines")
        self.assertEqual(self.f.e["archives"]["total"], 2)
        cliquer("Lire la pièce 1")
        self.assertEqual(self.f.e["archives"]["a"], 1)
        cliquer("Comparer 1 et 2")
        self.assertEqual(self.f.e["archives"]["b"], 2)
        self.assertIn("Même auteur", str(self.f.e["archives"]["contenu"]))
        cliquer("Demander un nouveau compte rendu à " + nom)
        self.assertIn("reste à recevoir", self.f.e["archives"]["message"])
        self.assertEqual(len(TEM.rapports_recus(c, "machines")), 2)
        self.assertEqual(gens[nom]["ordre"]["rapport"], "machines")

    def test_repere_du_commandement_ouvre_les_pieces_reelles(self):
        from PySide6.QtWidgets import QPushButton
        from chantier import temoignages as TEM, horloge as HOR
        self.f.nouvelle()
        c = self.f.jeu.c
        date = HOR.instant(c)
        # Fixture de deux documents reçus qui diffèrent sur la même case
        # à la même date. Le client ne consulte pas l'état réel du feu.
        for nom, feu in zip(list(c.equipage)[:2], (False, True)):
            TEM.recevoir_rapport(c, "machines", {
                "capitaine": c.capitaine["nom"], "auteur": nom, "date": date,
                "canal": "de vive voix", "mesures": {},
                "observations": [{"case": [1, 2], "date": date,
                                  "feu": feu, "degrade": False}]})
        self.f.e = self.f.jeu.etat()
        self.f.onglets.setCurrentIndex(self.f.ONGLETS.index("Commandement"))
        self.f.afficher(force=True)
        self.app.processEvents()
        avant = TEM.rapports_recus(c, "machines")
        boutons = self.f.scroll.widget().findChildren(QPushButton)
        b = next(b for b in boutons if b.text() == "Comparer les pièces — Machines")
        b.click()
        self.app.processEvents()
        self.assertIsNone(self.f.e.get("refus"))
        self.assertEqual(self.f.onglets.currentIndex(), self.f.ONGLETS.index("Rapports"))
        self.assertEqual((self.f.e["archives"]["a"], self.f.e["archives"]["b"]), (2, 1))
        self.assertIn("divergence", str(self.f.e["archives"]["contenu"]))
        self.assertEqual(TEM.rapports_recus(c, "machines"), avant)
        self.assertEqual(HOR.instant(c), date)

    def test_repas_et_incendie(self):
        self.f.nouvelle("incendie")
        # Le feu n'est listé que s'il est vu ; l'alarme, elle, dit la pièce partout.
        self.assertTrue(self.f.e["objets"]["feux"] or self.f.e["objets"]["alarmes"])
        self.assertEqual(self.f.vitesse, 0)
        self.f.ligne("repas personnel")
        self.assertIsNone(self.f.e["refus"])
        self.f.onglets.setCurrentIndex(4)
        self.assertEqual(self.f.toile.genre, "bord")

    def test_atelier_3d_est_la_meme_carriere(self):
        from vaisseau.desktop_3d import Atelier3D
        self.f.nouvelle()
        vu = {}

        def faux_exec(atelier):
            vu["sim"] = atelier.sim
            vu["banc"] = atelier._banc()
            return 0

        with patch.object(Atelier3D, "exec", faux_exec):
            self.f.ouvrir_3d()
        self.assertIs(vu["sim"], self.f.jeu.c.bord3d)
        self.assertFalse(vu["banc"])

    def test_combat_et_pause(self):
        self.f.nouvelle("combat")
        self.f.pas(60)
        self.assertEqual(self.f.e["mode"], "bataille")
        self.assertEqual(self.f.vitesse, 0)
        self.assertIsNotNone(self.f.e["bataille"]["adversaire"])
        self.f.pas(1)
        # Décision du responsable (28/12) : le combat ne change pas la vue choisie.
        self.assertEqual(self.f.toile.genre, "bord")
        self.f.voir_tactique()
        self.assertEqual(self.f.toile.genre, "bataille")
        self.f.voir_carte()
        self.assertEqual(self.f.toile.genre, "carte")
        self.f.voir_interieur()
        self.assertEqual(self.f.toile.genre, "bord")

    def test_ouvrir_3d_pendant_une_bataille_conserve_le_bord(self):
        from vaisseau.desktop_3d import Atelier3D
        self.f.nouvelle("escorte")
        self.f.pas(60)
        j=self.f.jeu
        self.assertIsNotNone(j.b)
        b,sim,t=j.b,j.c.bord3d,j.b.t
        def examiner(a):
            self.assertIs(a.partie.jeu,j)
            self.assertIs(a.partie.combat,b)
            self.assertIs(a.sim,sim)
            self.assertFalse(a.vue_tactique)
            a.basculer_tactique()
            self.assertTrue(a.vue_tactique)
            a.avancer_de(1)
            self.assertEqual(b.t,t+1)
            return 0
        with patch.object(Atelier3D,"exec",examiner):
            self.f.ouvrir_3d()
        self.assertIs(j.b,b)
        self.assertIs(j.c.bord3d,sim)
        self.assertEqual(b.t,t+1)
        b.rendre()
        self.f.agir({"type":"bataille","action":"quitter"})

    def test_vue_interieure_et_styles(self):
        self.f.nouvelle()
        self.app.processEvents()
        t=self.f.toile
        self.assertEqual(t.genre,"bord")
        self.assertFalse(t.scene().itemsBoundingRect().isEmpty())
        self.assertTrue(self.f.options_bord.isVisible())
        self.assertGreater(t.viewport().width(),200)
        self.assertGreater(t.transform().m11(),0)
        self.f.b_style.click()
        self.assertEqual(t.style_bord,"tuiles")
        self.f.b_style.click()
        self.assertEqual(t.style_bord,"detail")
        self.f.boutons_bord["locaux"].click()
        self.assertFalse(t.couches_bord["locaux"])
        self.f.boutons_bord["locaux"].click()
        self.assertTrue(t.couches_bord["locaux"])
        self.assertFalse(t.grab().isNull())

    def test_carte_couches_cadrages_projection_et_retour(self):
        self.f.nouvelle("voyage")
        self.f.b_carte.click()
        self.app.processEvents()
        t=self.f.toile
        self.assertTrue(self.f.options_carte.isVisible())
        self.assertEqual(len(self.f.boutons_carte),7)
        self.assertTrue(any(i.data(0)=="orbites" for i in t.scene().items()))
        self.f.boutons_carte["orbites"].click()
        self.assertFalse(any(i.data(0)=="orbites" for i in t.scene().items()))
        self.f.boutons_carte["orbites"].click()
        t.cadrer_carte("systeme")
        z=t.transform().m11()
        t.cadrer_carte("proche")
        self.assertGreater(t.transform().m11(),z)
        t.cadrer_carte("route")
        self.f.projeter(5)
        self.assertEqual(self.f.carte_jours,5)
        self.assertAlmostEqual(self.f.e["carte"]["jour"],self.f.e["jour"]+self.f.e["minute"]/1440+5)
        self.f.selection_carte("bord",True)
        self.assertEqual(t.carte_selection,"bord")
        self.assertFalse(t.grab().isNull())
        self.f.b_interieur.click()
        self.assertEqual(t.genre,"bord")
        self.assertNotIn("carte",self.f.e)
        self.assertTrue(self.f.options_bord.isVisible())


if __name__ == "__main__":
    unittest.main()
