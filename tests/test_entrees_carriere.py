"""Reprise des rencontres et du calendrier par les entrées de carrière."""
import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import horloge as H, leurres as L, quarts as Q, sante as SA
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class EntreesCarriere(unittest.TestCase):
    def test_le_terminal_reprend_et_enregistre_la_rencontre(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        with TemporaryDirectory() as dossier:
            avant = Path(dossier) / "avant.json"
            apres = Path(dossier) / "après le contact.json"
            self.assertIsNone(j.agir({"type": "sauver", "fichier": str(avant)})["refus"])
            resultat = subprocess.run(
                [sys.executable, "-m", "chantier", str(avant)],
                input=f"temps 60\nsauver {apres}\nquitter\n", encoding="utf-8",
                capture_output=True, check=True, timeout=60)
            self.assertIn("Tactique", resultat.stdout)
            self.assertTrue(apres.exists(), resultat.stdout)
            p = PartieHybride.charger(apres)
        self.assertEqual(H.instant(p.c), H.instant(j.c) + 60)
        self.assertIs(p.combat, p.c.activite_spatiale["calcul"])
        self.assertIs(p.combat.sim, p.sim)
        self.assertIsNone(p.c.vie["quarts"].get("rencontre"))

    def test_la_facade_reprend_une_rencontre_deja_due_au_prochain_pas(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        Q.avancer_secondes(j.c, 60)  # état qu'une ancienne façade pouvait sauvegarder
        instant = H.instant(j.c)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "partie.json"
            fichier.write_text(json.dumps(j.c.exporter()), encoding="utf-8")
            p = PartieHybride.charger(fichier)
        self.assertIsNone(p.combat)
        self.assertEqual(H.instant(p.c), instant)
        p.avancer(60)
        self.assertEqual(H.instant(p.c), instant + 60)
        self.assertIs(p.combat, p.c.activite_spatiale["calcul"])
        self.assertIsNone(p.c.vie["quarts"].get("rencontre"))

    def test_absence_du_capitaine_refuse_les_ordres_et_laisse_voler_le_leurre(self):
        p = PartieHybride.nouvelle()
        p.partir()
        c, j = p.c, p.jeu
        f = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        for nom in (p.capitaine, *c.equipage):
            SA.corps(c, nom)["decede"] = True
        Q._constater_deces(c)
        Q.accorder_effectif(c)
        self.assertFalse(j.etat()["commandement_disponible"])
        avant = deepcopy(c.exporter())
        position, instant = list(f["p"]), H.instant(c)
        for demande in (
            {"type": "ligne", "ligne": "branlebas sonner"},
            {"type": "homme", "action": "postes"},
            {"type": "radio", "faire": "parler"},
        ):
            self.assertIn("indisponible", j.agir(demande)["refus"])
        with self.assertRaisesRegex(Interdit, "indisponible"):
            p.autoriser_navigation()
        self.assertEqual(c.exporter(), avant)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual((H.instant(c), f["instant"]), (instant + 1, instant + 1))
        self.assertNotEqual(f["p"], position)

    def test_nouvelle_carriere_ne_peut_pas_lancer_un_exercice_isole(self):
        p = PartieHybride.nouvelle()
        p.partir()
        avant = deepcopy(p.c.exporter())
        with self.assertRaisesRegex(Interdit, "contact du monde"):
            p.engager_combat()
        self.assertEqual(p.c.exporter(), avant)
        self.assertIsNone(p.combat)
