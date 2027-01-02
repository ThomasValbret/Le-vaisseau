"""L'hôte est un choix local. La partie et les sauvegardes n'en dépendent jamais."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vaisseau import lancement as L, __main__ as entree
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur


class Ouverture(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(L, "dossier", return_value=self.dossier))

    def test_une_icone_sans_mode_impose_ne_remplace_pas_un_fichier_existant(self):
        from outils import installer_raccourci as raccourci
        for systeme in ("linux", "darwin"):
            with patch.object(sys, "platform", systeme):
                icone = raccourci.installer(self.dossier)
                texte = icone.read_text(encoding="utf-8")
                self.assertIn("Le Vaisseau.command", texte)
                self.assertNotIn("--client", texte)
                with self.assertRaises(FileExistsError):
                    raccourci.installer(self.dossier)
                self.assertEqual(icone.read_text(encoding="utf-8"), texte)

    def test_rememorisation_et_oubli(self):
        with patch.object(L, "demander", side_effect=[("bureau", True), ("web", False), (None, False)]) as choix:
            self.assertEqual(L.choisir(), "bureau")
            self.assertEqual(L.choisir(), "bureau")
            self.assertEqual(choix.call_count, 1)
            self.assertEqual(L.choisir(forcer=True), "web")
            self.assertIsNone(L.preference())
            self.assertIsNone(L.choisir())
        with self.assertRaises(ValueError):
            L.memoriser("qt3d")
        (self.dossier / "ouverture").write_bytes(b"erreur\xff")
        self.assertIsNone(L.preference())

    def test_annuler_avant_toute_carriere(self):
        with patch.object(sys, "argv", ["vaisseau"]), patch.object(L, "demander", return_value=(None, False)), \
                patch.object(entree, "ouvrir_carriere", side_effect=AssertionError):
            self.assertEqual(entree.main(), 0)

    def test_un_seul_controleur_avec_les_deux_hotes(self):
        with patch.object(Path, "cwd", return_value=self.dossier):
            with L.session():
                with self.assertRaises(OSError):
                    with L.session():
                        self.fail("deuxième processus")
            with L.session():
                pass

    def test_choix_des_deux_hotes_et_reprise_sans_ecraser_la_preference(self):
        for hote in L.HOTES:
            with self.subTest(hote=hote), patch.object(sys, "argv", ["vaisseau", "--partie", "ancienne.json"]), \
                    patch("outils.lancer_qt.choisir_python", return_value=sys.executable), \
                    patch.object(Path, "cwd", return_value=self.dossier), patch.object(entree, "ouvrir_carriere") as ouvrir:
                L.memoriser(hote)
                entree.main()
                o, _ = ouvrir.call_args.args
                self.assertEqual((o.client, o.partie), (hote, "ancienne.json"))
        with patch.object(sys, "argv", ["vaisseau", "--client", "web"]), \
                patch.object(Path, "cwd", return_value=self.dossier), patch.object(entree, "ouvrir_carriere"):
            entree.main()
        self.assertEqual(L.preference(), "bureau")

    def test_choisir_le_bureau_dans_le_python_local_ne_cree_pas_deux_jeux(self):
        L.memoriser("bureau")
        with patch.object(sys, "argv", ["vaisseau", "--partie", "ma partie.json", "--port", "9876"]), \
                patch("outils.lancer_qt.choisir_python", return_value="python-local"), \
                patch.object(entree, "ouvrir_carriere", side_effect=AssertionError), patch("subprocess.call") as appel:
            entree.main()
            appel.assert_called_once_with(["python-local", "-m", "vaisseau", "--client", "bureau",
                                           "--port", "9876", "--partie", "ma partie.json"])

    def test_preference_locale_et_une_seule_ecriture_a_revision_identique(self):
        jeu = Jeu(accueil=True, choisir_monde=True)
        with creer_serveur(jeu=jeu) as serveur:
            fil = Thread(target=serveur.serve_forever, daemon=True)
            fil.start()
            base = f"http://127.0.0.1:{serveur.server_port}"

            def post(chemin, donnees=None, **entetes):
                with urlopen(Request(base + chemin, json.dumps(donnees).encode(), entetes), timeout=80) as r:
                    return json.load(r)
            try:
                with urlopen(base + "/etat") as r:
                    e = json.load(r)
                entetes = {"X-Session-Jeu": e["session_temps"], "X-Ouverture": "bureau"}
                for supplement in ({"Origin": "https://ailleurs.fr"}, {"X-Session-Jeu": "autre"}, {"X-Ouverture": "qt3d"}):
                    with self.assertRaises(HTTPError):
                        post("/ouverture", **(entetes | supplement))
                self.assertIsNone(L.preference())
                self.assertEqual(post("/ouverture", **entetes)["ouverture"], "bureau")
                self.assertIsNone(jeu.c)
                ordre = dict(type="partie", faire="generer", graine="parole", confirmation=True,
                             revision=e["revision"], session_temps=e["session_temps"])
                for absent in ("revision", "session_temps"):
                    r = post("/commande", {k: v for k, v in ordre.items() if k != absent})
                    self.assertTrue(r["perimee"])
                    self.assertIsNone(jeu.c)
                fait = post("/commande", ordre | {"fenetre": "a"})
                self.assertIsNone(fait["refus"])
                carriere = jeu.c
                double = post("/commande", ordre | {"fenetre": "b"})
                self.assertIn("autre fenêtre", double["refus"])
                for ancien in ("revision", "session_temps"):
                    invalide = ordre | {k: fait[k] for k in ("revision", "session_temps")}
                    invalide[ancien] = e[ancien]
                    self.assertTrue(post("/commande", invalide)["perimee"], ancien)
                self.assertIs(jeu.c, carriere)
                self.assertEqual(double["revision"], fait["revision"])
                self.assertNotIn("ouverture", jeu.c.exporter())
            finally:
                serveur.shutdown()
                fil.join(3)
