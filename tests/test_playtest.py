"""Raccords du playtest : repas, froid, accueil et scénarios, sur le vrai moteur."""

import json
import tempfile
import unittest
from pathlib import Path

from chantier import intendance as INT
from chantier import objets_bord as OB
from chantier import quarts as Q
from chantier import repas as RP
from chantier.carriere import Carriere
from chantier.interface import executer
from vaisseau.jeu import Jeu


class RepasRaccord(unittest.TestCase):
    def test_un_jour_de_quarts_retire_les_rations_une_seule_fois(self):
        c = Carriere("repas-raccord")
        Q.activer(c)
        c.partir()
        if c.etape():
            c.choisir(1)
            if not c.mission:
                c.partir()
        avant = OB.nombre(c, "rations")
        Q.avancer(c, 1440, 30)
        self.assertTrue(INT.actif(c))
        self.assertLess(OB.nombre(c, "rations"), avant)
        apres = OB.nombre(c, "rations")
        OB.nuit(c, Q.Plan(c))
        self.assertEqual(OB.nombre(c, "rations"), apres)

    def test_la_journee_sans_quarts_sert_aussi(self):
        c = Carriere("repas-jour")
        c.mission = {"contenu": {}, "jours": 0, "duree": 2}
        INT.journee(c)
        self.assertTrue(INT.actif(c))
        self.assertTrue(c.vie["repas"].get("hier") or c.vie["repas"].get("services"))

    def test_meme_faim_en_minutes_ou_d_un_coup(self):
        a, b = Carriere("meme-faim"), Carriere("meme-faim")
        for c in (a, b):
            Q.activer(c)
            c.partir()
            if c.etape():
                c.choisir(1)
                if not c.mission:
                    c.partir()
        Q.avancer(a, 400, 1)
        Q.avancer(b, 400, 30)
        nom = a.capitaine["nom"]
        self.assertEqual(RP.faim(a, nom, INT.minute(a)), RP.faim(b, nom, INT.minute(b)))

    def test_la_commande_repas_ne_change_rien_en_lecture(self):
        c = Carriere("lecture-repas")
        Q.activer(c)
        avant = json.dumps(c.exporter(), sort_keys=True)
        texte = executer(c, "repas")[1]
        self.assertIn("Distribution", texte)
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)


class FroidRaccord(unittest.TestCase):
    def test_la_viande_se_range_au_congelateur_et_non_en_soute(self):
        c = Carriere("froid")
        Q.activer(c)
        case = Q.Plan(c).libres[0]
        c.vaisseau.placer(case, "congelateur", "acier")
        self.assertIsNone(OB.peut_ranger(c.vaisseau, "viande", case))
        soute = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "soute")
        self.assertIsNotNone(OB.peut_ranger(c.vaisseau, "viande", soute))
        OB.poser(c, "viande", 1, case)
        self.assertTrue(OB.range_(c, OB.etat(c)["piles"][-1]))


class Accueil(unittest.TestCase):
    def test_l_accueil_puis_une_partie_et_une_sauvegarde(self):
        j = Jeu(accueil=True)
        e = j.etat()
        self.assertTrue(e["accueil"])
        self.assertTrue(e["scenarios"])
        e = j.agir({"type": "partie", "faire": "nouvelle", "graine": "parole"})
        self.assertEqual(e["mode"], "bord")
        self.assertEqual(e["capitaine"], j.c.capitaine["nom"])
        with tempfile.TemporaryDirectory() as dossier:
            f = Path(dossier) / "partie.json"
            j.agir({"type": "sauver", "fichier": str(f)})
            repris = Jeu(f)
            self.assertEqual(repris.etat()["jour"], e["jour"])
            self.assertEqual(repris.c.graine, "parole")

    def test_un_scenario_de_feu_utilise_le_vrai_bord(self):
        j = Jeu(accueil=True)
        e = j.agir({"type": "partie", "faire": "scenario", "scenario": "incendie", "graine": "parole"})
        self.assertTrue(e["en_route"])
        self.assertTrue(j.c.vie["quarts"]["objets"]["feux"])
