"""Reprise des pourparlers de carrière depuis un autre processus."""

import json
from copy import deepcopy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from chantier import cameras as CAM, horloge as H, identifiants as IDS, leurres as L
from chantier import quarts as Q, registre_spatial as RS, sante as SA
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from societe import enjeux as J, evenements as E
from vaisseau.jeu import Jeu
from vaisseau.pourparlers import point


CONFIDENTIEL = "Le seul destinataire du compte rendu est le titulaire initial."


def reprendre(chemin, identifiant):
    """Point d'entrée de la recette dans un interpréteur neuf."""
    j = Jeu(chemin)
    c = j.c
    debut = j.etat()
    initial = c.exporter()["mission"]["pourparlers"]
    mobile = RS.projectiles(c)[identifiant]
    position = list(mobile["p"])
    temps = j.avancer_secondes(5)
    sans_reponse = c.exporter()["mission"]["pourparlers"] == initial
    e = j.agir({"type": "ligne", "ligne": "prouver"})
    return {
        "debut": debut.get("scene"), "apres_temps": temps.get("scene"),
        "date_reprise": debut["instant"], "date_apres": e["instant"],
        "avance": temps["avance"]["jouees"], "mobile": mobile["p"] != position,
        "sans_reponse": sans_reponse, "refus": e["refus"], "dits": point(c)["dits"],
        "recu_visible": any(r["texte"] == CONFIDENTIEL for r in CAM.journal_recu(c)),
        "recu_conserve": any(r["texte"] == CONFIDENTIEL and r["capitaine_id"] == initial["destinataire"]
                             and r["source"] == "Témoin" and r["canal"] == "intercom"
                             and r["date"] == initial["date"] for r in c.vie["journal_recu"]),
        "depart": sum(texte.startswith("Départ de") for _, texte in c.journal),
    }


class PourparlersDurables(unittest.TestCase):
    def ouvrir(self, avec_occurrence=False):
        j = Jeu(graine="parole" if avec_occurrence else "pourparlers")
        c = j.c
        if avec_occurrence:
            from tests.test_occurrences import accepter_pirates
            accepter_pirates(c)
        else:
            c.choisie = {"id": "libre", "titre": "Une station", "de": c.lieu, "vers": "Lune",
                         "indemnite": 100, "ordre": "", "delai": 60}
        c.choisie["etapes"] = [{
            "moment": "depart", "texte": "La voilà.", "force": 0, "cible": "Sable-la-Neuve",
            "choix": [{"texte": "Négocier", "suite": "", "combat": "assaut",
                       "effets": {"choc": 900, "service": 2}}],
        }]
        with patch.object(c, "empechements", return_value=[]), patch("chantier.vie.etape", return_value=None), \
                patch("chantier.allegeance.etape", return_value=None):
            self.assertIsNone(j.agir({"type": "ligne", "ligne": "partir"})["refus"])
        e = j.agir({"type": "ligne", "ligne": "1"})
        self.assertEqual(e["scene"]["genre"], "pourparlers")
        self.assertTrue(e["sauvegarde_disponible"])
        self.assertIsNone(j.fil)
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "promettre"})["refus"])
        return j

    def second_processus(self, j, fichier, mobile):
        self.assertIsNone(j.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
        script = ("import json, sys; from tests.test_pourparlers_durables import reprendre; "
                  "print(json.dumps(reprendre(*sys.argv[1:])))")
        r = subprocess.run([sys.executable, "-c", script, str(fichier), mobile["id"]],
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_reprise_interprocessus_et_changements_de_contexte(self):
        j = self.ouvrir()
        c = j.c
        mobile = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        CAM.recevoir_notice(c, CONFIDENTIEL, "Témoin", "intercom", "dialogue")
        etape = c.etape()
        date = H.instant(c)
        scene = j.etat()["scene"]
        with TemporaryDirectory() as d:
            for contexte in ("inchangé", "étape remplacée", "succession"):
                with self.subTest(contexte=contexte):
                    if contexte == "étape remplacée":
                        c.mission["contenu"]["etapes"][0] = {**etape, "texte": "À une autre station."}
                    elif contexte == "succession":
                        c.mission["contenu"]["etapes"][0] = etape
                        c.succeder("Maud", "relève de recette")
                        Q.accorder_effectif(c)
                        self.assertTrue(j.commandement_disponible)
                    r = self.second_processus(j, Path(d) / "partie.json", mobile)
                    self.assertEqual(r["avance"], 5)
                    self.assertEqual((r["date_reprise"], r["date_apres"]), (date, date + 5))
                    self.assertTrue(r["mobile"] and r["sans_reponse"] and r["recu_conserve"])
                    self.assertEqual(r["depart"], 1)
                    self.assertEqual(r["recu_visible"], contexte != "succession")
                    if contexte == "inchangé":
                        self.assertEqual(r["debut"], scene)
                        self.assertEqual(r["apres_temps"], scene)
                        self.assertIsNone(r["refus"])
                        self.assertEqual(r["dits"], ["promettre", "prouver"])
                    else:
                        self.assertIsNone(r["debut"])
                        self.assertIsNone(r["apres_temps"])
                        self.assertIn("contexte actuel", r["refus"])
                        self.assertEqual(r["dits"], ["promettre"])

    def test_l_incapacite_suspend_la_reponse_et_laisse_avancer_le_temps(self):
        j = self.ouvrir()
        c = j.c
        instant = H.instant(c)
        corps = SA.corps(c, c.capitaine["nom"])
        corps["o2_cellulaire"] = 100
        self.assertIn("indisponible", j.agir({"type": "ligne", "ligne": "prouver"})["refus"])
        self.assertEqual(j.avancer_secondes(5)["avance"]["jouees"], 5)
        self.assertEqual(point(c)["dits"], ["promettre"])
        corps["o2_cellulaire"] = 1000
        self.assertEqual(j.etat()["mode"], "scene")
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "prouver"})["refus"])
        self.assertEqual(point(c)["dits"], ["promettre", "prouver"])
        self.assertEqual(H.instant(c), instant + 5)

    def test_la_suite_explicite_ne_rejoue_pas_les_pourparlers(self):
        j = self.ouvrir()
        c = j.c
        mission = c.mission
        with patch("vaisseau.assaut.parlementer", side_effect=AssertionError("second dialogue")), \
                patch("vaisseau.assaut.approcher", side_effect=lambda a, *_: setattr(a, "fin", "renonce")):
            self.assertIsNone(j.agir({"type": "ligne", "ligne": "rompre"})["refus"])
        self.assertEqual(mission["assaut"], "abandonnee")
        self.assertNotIn("pourparlers", mission)

    def test_une_rencontre_peut_commencer_pendant_l_attente(self):
        from tests.test_campagne import attendu

        j = self.ouvrir()
        attendu(j.c)
        e = j.avancer_secondes(60)
        self.assertEqual(e["mode"], "bataille")
        donnees = j.c.exporter()
        self.assertIn("activite_spatiale", donnees)
        copie = Jeu(carriere=Carriere.importer(donnees))
        self.assertEqual(copie.etat()["mode"], "bataille")
        self.assertEqual(point(copie.c), point(j.c))

    def test_un_ancien_format_ne_peut_pas_effacer_le_point_d_attente(self):
        j = self.ouvrir()
        d = j.c.exporter()
        d["version"] = 10
        with self.assertRaisesRegex(Interdit, "pourparlers"):
            Carriere.importer(d)
        d["mission"].pop("pourparlers")
        self.assertIsNone(point(Carriere.importer(d)))

    def test_le_point_repris_ne_suit_pas_le_remplacement_de_l_occurrence(self):
        initial = self.ouvrir(avec_occurrence=True)
        ref = deepcopy(point(initial.c)["occurrence"])
        self.assertEqual(ref, initial.c.mission["contenu"]["occurrence"])
        self.assertIsNot(point(initial.c)["occurrence"], initial.c.mission["contenu"]["occurrence"])
        j = Jeu(carriere=Carriere.importer(initial.c.exporter()))
        c = j.c
        self.assertEqual(point(c)["occurrence"], ref)
        self.assertEqual(E.lire_occurrence(c.societe, c.monde, ref)["etat"], "active")
        self.assertEqual(j.etat()["scene"], initial.etat()["scene"])
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "prouver"})["refus"])

        acteur = c.societe["orgs"]["o51"]
        influence = acteur["influence"]
        for valeur, etat in ((0, "caduque"), (influence, "remplacee")):
            acteur["influence"] = valeur
            c.monde["mois"] += 1
            J.avancer(c.societe, c.monde)
            self.assertEqual(E.lire_occurrence(c.societe, c.monde, ref)["etat"], etat)
            self.assertNotIn("scene", j.etat())

        nouvelle = next(e["occurrence"] for e in E.en_cours(c.societe, c.monde) if e["id"] == ref["cle"])
        self.assertEqual(nouvelle, {"cle": ref["cle"], "numero": ref["numero"] + 1})
        lecture = E.lire_occurrence(c.societe, c.monde, nouvelle)
        self.assertEqual(lecture["etat"], "active")
        checkpoint = deepcopy(point(c))
        self.assertIn("contexte actuel", j.agir({"type": "ligne", "ligne": "menacer"})["refus"])
        self.assertIn("contexte actuel", j.agir({"type": "ligne", "ligne": "1"})["refus"])
        self.assertEqual(point(c), checkpoint)
        self.assertEqual(point(c)["occurrence"], ref)
        self.assertEqual(E.lire_occurrence(c.societe, c.monde, nouvelle), lecture)

    def test_reprise_d_un_dialogue_evenementiel_sans_reference_propre(self):
        initial = self.ouvrir(avec_occurrence=True)
        sauve = initial.c.exporter()
        ancien = sauve["mission"]["pourparlers"]
        ancien.pop("occurrence")
        j = Jeu(carriere=Carriere.importer(sauve))
        self.assertNotIn("scene", j.etat())
        self.assertIn("contexte actuel", j.agir({"type": "ligne", "ligne": "prouver"})["refus"])
        self.assertEqual(point(j.c), ancien)
        instant = H.instant(j.c)
        self.assertEqual(j.avancer_secondes(5)["avance"]["jouees"], 5)
        self.assertEqual(H.instant(j.c), instant + 5)
        self.assertEqual(point(j.c), ancien)
