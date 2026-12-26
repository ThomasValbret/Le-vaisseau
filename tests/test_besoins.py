"""Besoins naturels, affects et déchets."""
import json
import unittest
from copy import deepcopy

from chantier import besoins as B
from chantier import flotte as F
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit


def en_route(graine=3, jours=0, renforts=()):
    c = Carriere(graine)
    for metier in renforts:
        c.equipage[f"Renfort {metier}"] = deepcopy(next(p for p in c.equipage.values() if p["specialite"] == metier))
    c.mission = {"contenu": {"etapes": []}, "etape": -1, "duree": 400, "jours": 0, "plan": None}
    c._route(jours)
    return c


class Besoins(unittest.TestCase):
    def test_un_bord_bien_tenu_va_bien_puis_se_lasse(self):
        complet = ("machines", "intendance")   # onze à bord : toutes les couchettes prises
        court, long = B.bilan(en_route(jours=30, renforts=complet)), B.bilan(en_route(jours=250, renforts=complet))
        self.assertLess(max(court["bord"].values()), 45)
        for k in ("repas", "compagnie", "intimite"):
            self.assertGreater(long["bord"][k], court["bord"][k])

    def test_a_neuf_le_grand_vaisseau_se_salit(self):
        self.assertGreater(B.bilan(en_route(jours=30))["bord"]["hygiene"], B.bilan(en_route(jours=30, renforts=("machines", "intendance")))["bord"]["hygiene"] + 20)

    def test_chaque_equipement_compte(self):
        c = en_route()
        for tuile, besoin in (("sanitaires", "hygiene"), ("cuisine", "repas")):
            avant = B.cibles(c)[besoin]
            for p in [p for p, t in c.vaisseau.tuiles() if t["type"] == tuile]:
                c.vaisseau.cases[p]["equipement"]["etat"] = 0
            self.assertGreater(B.cibles(c)[besoin], avant + 20)
        c.vie["retards"]["eau"] = 90
        self.assertGreater(B.cibles(c)["eau"], 60)

    def test_la_privation_a_des_suites(self):
        c = en_route()
        c.vie["retards"] = {"eau": 100, "cuisine": 100, "menage": 100, "veillee": 100}
        avant = sum(p["confiance"] for p in c.equipage.values())
        for _ in range(80):
            c.jour += 1
            B.journee(c)
        self.assertLess(sum(p["confiance"] for p in c.equipage.values()), avant)
        self.assertTrue(any("est malade" in t for _, t in c.journal))

    def test_dechets(self):
        c = en_route(jours=100)
        self.assertGreater(B.bilan(c)["dechets"], 0)
        onu = c.relations["ONU"]
        executer(c, "larguer")
        self.assertEqual((B.bilan(c)["dechets"], c.relations["ONU"]), (0, onu - 2))
        c.mission = None
        with self.assertRaises(Interdit):
            B.larguer(c)

    def test_un_couple_se_forme_et_se_defait(self):
        c = en_route()
        a, b = sorted(c.equipage)[:2]
        for x, y in [(a, z) for z in c.equipage if z != a]:
            c.vie["liens"]["|".join(sorted((x, y)))] = 100
        for _ in range(60):
            c.jour += 1
            B._couples(c)
        paires = B.bilan(c)["couples"]
        self.assertEqual(len(paires), 1)
        c.vie["liens"] = {}
        B._couples(c)
        self.assertEqual(B.bilan(c)["couples"], [])

    def test_lire_ne_change_rien_et_tout_se_sauve(self):
        c = en_route()
        avant = deepcopy(c.vie)
        executer(c, "besoins")
        self.assertEqual(c.vie, avant)
        c._route(20)
        self.assertEqual(json.loads(json.dumps(c.vie["besoins"])), c.vie["besoins"])

    def test_les_envies_ne_dependent_pas_du_pas_ni_ne_changent_la_partie(self):
        un, mille = en_route(), en_route()
        nom = sorted(un.equipage)[0]
        B.avancer(un, nom, 200)
        for _ in range(200):
            B.avancer(mille, nom, 1)
        for k in B.GESTES:
            self.assertAlmostEqual(un.vie["besoins"]["envies"][nom][k], mille.vie["besoins"]["envies"][nom][k], places=6)
        faits = set()
        for _ in range(2000):  # une dizaine de jours, au rythme des envies
            B.avancer(un, nom, 10)
            g = B.pressant(un, nom)
            if g:
                self.assertTrue(g["tuiles"])
                faits.add(g["quoi"])
                B.satisfaire(un, nom, g["quoi"], g["minutes"], g["avec"])
        self.assertEqual(faits, set(B.GESTES))
        un._route(30)
        mille._route(30)
        self.assertEqual(B.bilan(un), B.bilan(mille))
        self.assertEqual(un.journal, mille.journal)

    def test_deux_cents_personnes(self):
        v = F.composer(max(F.MODELES, key=lambda k: F.MODELES[k]["equipage"]))
        c = en_route()
        c.vaisseau = v
        modele = next(iter(c.equipage.values()))
        c.equipage = {f"P{i}": dict(deepcopy(modele), specialite=["machines", "intendance", "securite"][i % 3]) for i in range(199)}
        for _ in range(365):
            c.jour += 1
            c.mission["jours"] += 1
            B.journee(c)
        self.assertEqual(set(B.bilan(c)["groupes"]), {"machines", "intendance", "securite"})


class Orbites(unittest.TestCase):
    def test_les_phases_font_le_voyage(self):
        c = Carriere(3)
        for p in PR.plans(c, {"de": "Terre", "vers": "Mars"}):
            r = PR.phases(p)
            self.assertAlmostEqual(sum(x["jours"] for x in r), p["jours"], places=1)
            self.assertEqual((r[0]["nom"], r[-1]["nom"]), ("départ d'orbite", "mise en orbite"))

    def test_une_faible_poussee_sort_lentement(self):
        self.assertGreater(PR.manoeuvre("Terre", 0.001), 30)
        self.assertLess(PR.manoeuvre("Terre", 10), 0.3)
