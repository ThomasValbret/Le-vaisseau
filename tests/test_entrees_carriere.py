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
from vaisseau import campagne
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

    def test_point_entree_campagne_conserve_le_calcul_persistant(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        entree = iter(("temps 60", "quitter"))
        sorties = []
        instant = H.instant(j.c)
        campagne.jouer(j.c, lambda _: next(entree), sorties.append)
        self.assertEqual(H.instant(j.c), instant + 60)
        self.assertEqual(j.c.activite_spatiale["suite"]["type"], "rencontre")
        self.assertIs(j.c.activite_spatiale["calcul"].sim, j.c.bord3d)
        self.assertTrue(any("Tactique" in texte for texte in sorties))

    def test_titulaire_inconscient_ne_commande_pas_et_le_monde_avance(self):
        for succession in (False, True):
            with self.subTest(succession=succession):
                j = Jeu()
                j.agir({"type": "ligne", "ligne": "partir"})
                c = j.c
                titulaire = c.capitaine["nom"]
                if succession:
                    titulaire = next(iter(c.equipage))
                    for nom in (c.capitaine["nom"], *c.equipage):
                        if nom != titulaire:
                            SA.declarer_deces(c, nom, "Situation d’essai")
                    Q._constater_deces(c)
                    Q.accorder_effectif(c)
                self.assertEqual(c.capitaine["nom"], titulaire)
                self.assertIn(titulaire, c.vie["quarts"]["gens"])
                corps = SA.corps(c, titulaire)
                corps["o2_cellulaire"] = 100
                self.assertEqual(SA.signes(c, titulaire)["etat"], "inconscient")
                leurre = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
                position, instant = list(leurre["p"]), H.instant(c)
                ordre = {"type": "ligne", "ligne": "branlebas sonner"}
                etat = j.agir(ordre)
                self.assertFalse(etat["commandement_disponible"])
                self.assertIn("indisponible", etat["refus"])
                self.assertEqual(H.instant(c), instant)
                self.assertIsNone(j.avancer_secondes(1)["refus"])
                self.assertEqual((H.instant(c), leurre["instant"]), (instant + 1, instant + 1))
                self.assertNotEqual(leurre["p"], position)
                self.assertEqual(c.capitaine["nom"], titulaire)
                corps["o2_cellulaire"] = 1000
                self.assertTrue(j.etat()["commandement_disponible"])
