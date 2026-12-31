"""Régressions sommeil et contamination : mêmes entrées, mêmes résultats."""
import unittest
from copy import deepcopy
from types import SimpleNamespace
from chantier import sommeil as SOM, hygiene as HY, sante as SA
from chantier import bord3d as B3, detours as DT, quarts as Q
from chantier.carriere import Carriere

def bord():
    c = SimpleNamespace(vie={}, graine=71, jour=1)
    for n in ("A", "B"):
        SA.initialiser(c, n)
    SA.infecter(c, "A", "norovirus", 300, 0)
    return c

class Sommeil(unittest.TestCase):
    def test_restriction_chronique_dose_reponse(self):
        def nuits(h):
            p = {}
            for j in range(14):
                debut = j*1440
                SOM.avancer(p, debut, (24-h)*60, False)
                SOM.avancer(p, debut+(24-h)*60, h*60, True, .9)
            return p
        a, b, d = (nuits(h) for h in (8,6,4))
        self.assertAlmostEqual(a["sommeil"]["dette"], 0, places=8)
        self.assertGreater(b["sommeil"]["dette"], 10)
        self.assertGreater(d["sommeil"]["dette"], b["sommeil"]["dette"])
        self.assertGreater(SOM.facteurs(a)["cognition"], SOM.facteurs(b)["cognition"])
        self.assertGreater(SOM.facteurs(b)["cognition"], SOM.facteurs(d)["cognition"])

    def test_repos_alite_distinct_inconscience(self):
        self.assertTrue(SOM.dort_en_repos("guérit sur sa couchette", "dormir", True))
        self.assertFalse(SOM.dort_en_repos("guérit sur sa couchette", "libre", True))
        self.assertFalse(SOM.dort_en_repos("guérit sur sa couchette", "dormir", True, True))

    def test_rattrapage_restreint(self):
        p = {}
        SOM.rattraper(p, 0, 1440*14, heures=6)
        self.assertGreater(p["sommeil"]["dette"], 10)

    def test_recuperation_suit_amarrage_apres_reprise(self):
        carriere = Carriere("sommeil-quarts")
        Q.activer(carriere)
        nom = carriere.capitaine["nom"]
        contrat = {"de": carriere.lieu, "vers": carriere.lieu, "etapes": []}
        carriere.mission = {"contenu": contrat, "etape": -1, "duree": 1, "jours": 0}
        solaire = B3.placer_solaire(carriere)
        solaire["quai"] = 1
        self.assertTrue(DT.accoster(carriere))
        initial = carriere.exporter()

        for amarre, dette, attendu in ((True, 16, 600), (False, 16, 480), (True, 0, 480)):
            sauvegarde = deepcopy(initial)
            if not amarre:
                sauvegarde["vie"]["solaire"].pop("escale")
            for avec_contrat in (False, True):
                with self.subTest(amarre=amarre, dette=dette, contrat=avec_contrat):
                    reprise = Carriere.importer(sauvegarde)
                    if not avec_contrat:
                        reprise.mission = None
                    corps = SA.corps(reprise, nom)
                    corps["profil_sommeil"]["besoin_heures"] = 8
                    corps.setdefault("sommeil", {})["dette"] = dette
                    self.assertEqual(DT.amarre(reprise), amarre)
                    minutes = sum(Q.moment(reprise, nom, minute) == "dormir" for minute in range(Q.JOUR))
                    self.assertEqual(minutes, attendu)

class Contamination(unittest.TestCase):
    def test_pas_et_ordre_identiques(self):
        a,b,d = bord(),bord(),bord()
        acts = {"A":{"case": (0,0)}, "B":{"case": (0,0), "lavage":True}}
        HY.pas(a, acts, 60)
        for _ in range(6):
            HY.pas(b, dict(reversed(list(acts.items()))), 10)
        for _ in range(60):
            HY.pas(d, acts, 1)
        self.assertEqual(HY.etat(a), HY.etat(b))
        self.assertEqual(HY.etat(a), HY.etat(d))
        self.assertGreater(HY.etat(a)["agents_contacts"]["B"]["norovirus"], 0)

    def test_nettoyage_effectif(self):
        c = bord()
        HY.pas(c, {"A":{"case":(0,0)}}, 60)
        avant = HY.etat(c)["locaux"]["0,0"]["agents"]["norovirus"]
        HY.pas(c, {"B":{"case":(0,0), "nettoyage":True}}, 60)
        self.assertLess(HY.etat(c)["locaux"]["0,0"]["agents"]["norovirus"], avant)

    def test_infectiosite_variable_meme_temps_meme_dose(self):
        a,b = bord(),bord()
        acts = {"A":{"case": (0,0)}, "B":{"case": (0,0)}}
        SA.avancer(a, 60, avant_minute=lambda _: HY.pas(a, acts, 1))
        for _ in range(6):
            SA.avancer(b, 10, avant_minute=lambda _: HY.pas(b, dict(reversed(list(acts.items()))), 1))
        self.assertEqual(HY.etat(a), HY.etat(b))
        self.assertEqual(SA.corps(a,"A"), SA.corps(b,"A"))
