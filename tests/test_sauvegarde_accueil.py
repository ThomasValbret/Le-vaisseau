"""Le nom choisi à l'accueil peut être pris avant la première sauvegarde."""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from chantier.fichiers import ecrire
from vaisseau.jeu import Jeu


class SauvegardeAccueil(unittest.TestCase):
    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.nom = Path(dossier.name) / "campagne.json"

    def test_nom_pris_apres_le_briefing_puis_nouvel_emplacement(self):
        jeu = Jeu(accueil=True)
        debut = jeu.agir({"type": "partie", "faire": "nouvelle", "fichier": str(self.nom)})
        self.assertIsNone(debut["refus"])
        self.assertFalse(self.nom.exists())
        autre = Jeu()
        autre.agir({"type": "temps", "secondes": 7})
        self.assertIsNone(autre.agir({"type": "sauver", "fichier": str(self.nom)})["refus"])
        avant = self.nom.read_bytes()
        for _ in range(2):
            refus = jeu.agir({"type": "sauver"})
            self.assertEqual(self.nom.read_bytes(), avant)
            self.assertIn("déjà utilisé", refus["refus"])
            self.assertEqual(refus["instant"], debut["instant"])
        libre = self.nom.with_name("autre.json")
        self.assertIsNone(jeu.agir({"type": "ligne", "ligne": f"sauver {libre}"})["refus"])
        jeu.agir({"type": "temps", "secondes": 3})
        self.assertIsNone(jeu.agir({"type": "sauver"})["refus"])
        self.assertEqual(Jeu(libre).etat()["instant"], debut["instant"] + 3)
        self.assertEqual(self.nom.read_bytes(), avant)
        jeu.agir({"type": "partie", "faire": "accueil"})
        repris = jeu.agir({"type": "partie", "faire": "reprendre", "fichier": str(self.nom)})
        self.assertEqual(repris["instant"], debut["instant"] + 7)
        jeu.agir({"type": "temps", "secondes": 1})
        self.assertIsNone(jeu.agir({"type": "sauver"})["refus"])
        self.assertEqual(Jeu(self.nom).etat()["instant"], debut["instant"] + 8)

    def test_deux_creations_concurrentes_un_seul_fichier_complet(self):
        depart = Barrier(2)

        def publier(valeur):
            depart.wait(timeout=10)
            try:
                ecrire(self.nom, json.dumps(valeur), creation=True)
            except FileExistsError:
                return None
            return valeur

        with ThreadPoolExecutor(max_workers=2) as pool:
            resultats = list(pool.map(publier, ["a" * 10000, "b" * 10000]))
        self.assertEqual(resultats.count(None), 1)
        self.assertEqual(json.loads(self.nom.read_text()), next(r for r in resultats if r))
        self.assertEqual(list(self.nom.parent.iterdir()), [self.nom])

    def test_creation_ne_suit_pas_un_lien_apparu_entre_temps(self):
        cible = self.nom.with_name("cible.json")
        try:
            self.nom.symlink_to(cible)
        except OSError:
            self.skipTest("Liens symboliques indisponibles")
        for existe in (False, True):
            if existe:
                cible.write_text("original")
            with self.assertRaises(FileExistsError):
                ecrire(self.nom, "neuf", creation=True)
            self.assertTrue(self.nom.is_symlink())
            self.assertEqual(cible.exists(), existe)
        self.assertEqual(cible.read_text(), "original")

    def test_echec_avant_publication_ne_reserve_pas_le_nom(self):
        with patch("chantier.fichiers.os.fsync", side_effect=OSError("disque plein")):
            with self.assertRaises(OSError):
                ecrire(self.nom, "incomplet", creation=True)
        self.assertEqual(list(self.nom.parent.iterdir()), [])
        ecrire(self.nom, "nouvel essai", creation=True)
        self.assertEqual(self.nom.read_text(), "nouvel essai")
