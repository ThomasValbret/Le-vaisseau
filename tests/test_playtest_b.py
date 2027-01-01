"""Parcours de campagne du menu commun. Aucun accès à une carrière d'exercice."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chantier import horloge
from vaisseau.jeu import Jeu


class MenuCampagne(unittest.TestCase):
    def test_premier_lancement_sans_monde_implicite(self):
        with TemporaryDirectory() as dossier, patch.object(Path, "cwd", return_value=Path(dossier)):
            with patch("vaisseau.jeu.Carriere", side_effect=AssertionError("monde prématuré")):
                jeu = Jeu(accueil=True, choisir_monde=True, graine="Méridien")
                debut = jeu.etat()
                self.assertTrue(debut["premier_lancement"])
                self.assertEqual(debut["graine"], "Méridien")
                self.assertNotIn("chronique", debut)
                for action in ({"type": "temps", "secondes": 1}, {"type": "ligne", "ligne": "finir"},
                               {"type": "partie", "faire": "nouvelle"},
                               {"type": "partie", "faire": "generer", "graine": "sans accord"},
                               {"type": "partie", "faire": "reprendre", "fichier": str(Path(dossier) / "absent")}):
                    self.assertTrue(jeu.agir(action)["refus"])
                    self.assertIsNone(jeu.c)
            creation = {"type": "partie", "faire": "generer", "graine": "2",
                        "confirmation": True, "premier_lancement": True}
            fait = jeu.agir(creation)
            self.assertTrue(fait["chronique"])
            monde = jeu.c
            self.assertEqual(monde.graine, "2")
            self.assertTrue(jeu.agir({**creation, "graine": "autre"})["refus"])
            self.assertIs(jeu.c, monde)
            self.assertEqual(list(Path(dossier).iterdir()), [])

    def test_import_sans_generer_et_retour_avec_sauvegarde(self):
        with TemporaryDirectory() as dossier, patch.object(Path, "cwd", return_value=Path(dossier)):
            partie = Path(dossier) / "ailleurs.json"
            original = Jeu(graine="voyage")
            partie.write_text(json.dumps(original.c.exporter()), encoding="utf-8")
            avant = partie.read_bytes()
            jeu = Jeu(accueil=True, choisir_monde=True)
            self.assertIsNone(jeu.c)
            with patch.object(jeu, "_offres", return_value=[]):
                e = jeu.agir({"type": "partie", "faire": "reprendre", "fichier": str(partie)})
            self.assertIsNone(e["refus"])
            self.assertEqual(jeu.c.graine, original.c.graine)
            self.assertEqual(partie.read_bytes(), avant)
            partie.rename(Path(dossier) / "partie-voyage.json")
            menu = Jeu(accueil=True, choisir_monde=True).etat()
            self.assertFalse(menu.get("premier_lancement"))
            self.assertEqual(menu["sauvegardes"], ["partie-voyage.json"])

    def test_confirmer_puis_embarquer_dans_le_monde_presente(self):
        jeu = Jeu(accueil=True)
        avant = jeu.c
        ordre = {"type": "partie", "faire": "generer", "graine": "Méridien"}
        self.assertTrue(jeu.agir(ordre)["refus"])
        self.assertIs(jeu.c, avant)
        accueil = jeu.agir({**ordre, "confirmation": True})
        self.assertFalse(accueil["en_cours"])
        self.assertEqual(accueil["graine"], "Méridien")
        self.assertTrue(accueil["chronique"])
        monde = jeu.c
        self.assertIsNot(monde, avant)
        instant = horloge.instant(monde)
        with TemporaryDirectory() as dossier:
            fichier = str(Path(dossier) / "partie.json")
            # Les essais du moteur de jeu couvrent déjà le calcul des offres.
            with patch.object(jeu, "_offres", return_value=[]):
                bord = jeu.agir({"type": "partie", "faire": "nouvelle",
                                 "graine": accueil["graine"], "fichier": fichier})
                self.assertEqual(bord["mode"], "bord")
                self.assertIs(jeu.c, monde)
                self.assertTrue(bord["gens"])
                menu = jeu.agir({"type": "partie", "faire": "accueil"})
                self.assertTrue(menu["en_cours"])
                self.assertEqual(menu["chronique"], accueil["chronique"])
                retour = jeu.agir({"type": "partie", "faire": "continuer"})
                self.assertEqual(retour["instant"], instant)
                self.assertIs(jeu.c, monde)
            self.assertFalse(Path(fichier).exists())

    def test_les_archives_ne_revelent_pas_un_evenement_posterieur(self):
        jeu = Jeu(accueil=True)
        accueil = jeu.etat()
        self.assertTrue(accueil["chronique"])
        self.assertNotIn("societe", accueil)
        self.assertNotIn("gens", accueil)
        jeu.c.monde["faits"].append({"id": jeu.c.societe["depart"], "texte": "rapport jamais reçu"})
        self.assertEqual(jeu.etat()["chronique"], accueil["chronique"])
        # Même une pièce antérieure à l’embarquement peut être confidentielle.
        index = jeu.c.societe["depart"] - 1
        fait = jeu.c.monde["faits"][index]
        fait["secret"] = True
        with patch("societe.reseau.vu_du_bord", return_value=("lecture publique", 95)) as lire:
            jeu.etat()
            self.assertFalse(any(appel.args[2] is fait for appel in lire.call_args_list))

    def test_reprise_refusee_et_generation_sans_ecrasement(self):
        jeu = Jeu()
        monde = jeu.c
        jeu.agir({"type": "partie", "faire": "accueil"})
        with TemporaryDirectory() as dossier, patch.object(Path, "cwd", return_value=Path(dossier)):
            valide = Path(dossier) / "partie-test.json"
            valide.write_text(json.dumps(monde.exporter()), encoding="utf-8")
            donnees = valide.read_bytes()
            erreur = Path(dossier) / "partie-invalide.json"
            erreur.write_text("pas une sauvegarde", encoding="utf-8")
            self.assertEqual(jeu.etat()["sauvegardes"], [valide.name])
            for nom in [erreur, valide]:
                with patch("vaisseau.jeu.H.reprendre", side_effect=ValueError("reprise interrompue")):
                    refus = jeu.agir({"type": "partie", "faire": "reprendre", "fichier": str(nom)})
                self.assertTrue(refus["refus"])
                self.assertTrue(refus["en_cours"])
                self.assertIs(jeu.c, monde)
            nouveau = jeu.agir({"type": "partie", "faire": "generer", "graine": "delta", "confirmation": True})
            self.assertFalse(nouveau["en_cours"])
            self.assertEqual(valide.read_bytes(), donnees)
