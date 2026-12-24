"""Habitats sur mesure, défenses, marchés et évènements : python3 -m unittest tests.test_habitats"""
import json
import unittest
from collections import Counter
from random import Random

from chantier import histoire as H
from societe import ecrans as E
from societe import evenements as V
from societe import habitats as B
from societe import marches as M
from societe import plans as P
from societe.ames import CAMP, VALEURS
from societe.catalogue import LIEUX, org
from societe.pieces import EQUIPEMENTS, PIECES
from societe.systeme import generer
from tests.test_societe import mois, monde

CORPS = generer("plans")


def plan(objectif="peupler", budget=60, camp="Fédéralistes", genre="etat", astre="mars", graine=1, **plus):
    return P.concevoir(Random(graine), CORPS[astre], objectif, budget, camp, genre, {v: CAMP[camp].get(v, 0) for v in VALEURS}, **plus)


class Plans(unittest.TestCase):
    def test_toute_combinaison_donne_un_plan_complet(self):
        for objectif in P.OBJECTIFS:
            for camp in CAMP:
                for astre in ("lune", "mars", "venus", "titan", "ceres", "terre"):
                    p = plan(objectif, 90, camp, astre=astre)
                    self.assertIn(p["nature"], P.natures_possibles(CORPS[astre]))
                    self.assertAlmostEqual(sum(p["parts"].values()), 90, delta=0.3)
                    self.assertGreater(p["loge"], 0)
                    self.assertTrue(set(p["defenses"]) <= set(P.DEFENSES) and set(p["equipements"]) <= set(EQUIPEMENTS))
        self.assertIsNone(plan(budget=5))

    def test_l_argent_achete_des_places_et_des_canons(self):
        petit, grand = plan("garder", 45), plan("garder", 140)
        f = [P.force(p["defenses"], p["drones"], p["automates"], p["garnison"]) for p in (petit, grand)]
        self.assertLess(f[0], f[1])
        self.assertLess(plan("peupler", 45, nature="domes")["loge"], plan("peupler", 110, nature="domes")["loge"])

    def test_le_but_l_origine_et_la_peur_partagent_le_budget(self):
        self.assertGreater(plan("garder")["parts"]["defense"], 4 * plan("accueillir")["parts"]["defense"])
        self.assertGreater(plan("extraire")["parts"]["travail"], 2 * plan("prier")["parts"]["travail"])
        self.assertGreater(plan(camp="Sécuritaires")["parts"]["defense"], plan(camp="Humanistes")["parts"]["defense"])
        self.assertGreater(plan("garder", menace=95)["parts"]["defense"], plan("garder", menace=5)["parts"]["defense"])
        self.assertIn("quai_cache", plan("cacher", astre="ceres")["pieces"])
        self.assertIn("arsenal", plan("garder")["pieces"])

    def test_qui_refuse_les_machines_se_defend_avec_des_gens(self):
        for graine in range(8):
            p = plan("garder", 120, "Humanistes", graine=graine, machines=False)
            self.assertEqual((p["drones"], p["automates"], p["defenses"].get("garde_ia", 0)), (0, 0, 0))
            self.assertGreater(p["garnison"], 0)


class Monde(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.t, cls.s = monde("habitats")
        cls.vus, cls.combien, cls.stocks = {}, Counter(), []
        for i in range(12 * 25):
            mois(cls.m, cls.t, cls.s)
            for e in V.en_cours(cls.s, cls.m):
                cls.vus[e["type"]] = e
                cls.combien[e["lieu"]] += 1
                assert e["pour"] in cls.s["orgs"] and (e["contre"] is None or e["contre"] in cls.s["orgs"]), e
                assert e["pour"] != e["contre"] and e["besoins"] and set(e["besoins"] + e["besoins_contre"]) <= set(V.BESOINS), e
                assert e["habitat"] is None or not cls.s["habitats"][e["habitat"]].get("secret"), e
            cls.stocks += [v for x in cls.s["stocks"].values() for v in x.values()]

    def test_chaque_habitat_suit_un_plan(self):
        for id_, h in self.s["habitats"].items():
            self.assertIn(h["objectif"], P.OBJECTIFS)
            self.assertEqual(h["id"], id_)
            self.assertTrue(set(h["pieces"]) <= set(PIECES) | set(P.programme(CORPS["mars"], "domes", h["valeurs"], 1, (), 90)))
            d = B.defense(self.s, id_)
            self.assertTrue(0 <= d["force"] <= 1000 and 0 <= d["ia"] <= 1000 and 0 <= d["protection"] <= 1000)
        json.dumps(self.s)

    def test_les_evenements_sont_nombreux_et_varies(self):
        self.assertGreater(len(self.vus), 20)
        self.assertEqual({e["famille"] for e in self.vus.values()}, set(V.FAMILLES))
        for l in LIEUX:
            self.assertGreater(self.combien[l] / 300, 1.5, l)

    def test_les_marches_bougent(self):
        self.assertLess(min(self.stocks), 40)
        self.assertGreater(max(self.stocks), 80)
        self.assertTrue(50 < sum(self.stocks) / len(self.stocks) < 80)

    def test_lire_ne_change_rien(self):
        avant = json.dumps(self.s)
        self.assertEqual(V.en_cours(self.s, self.m), V.en_cours(self.s, self.m))
        self.assertEqual(V.en_cours(self.s, self.m, "Mars"), [e for e in V.en_cours(self.s, self.m) if e["lieu"] == "Mars"])
        self.assertEqual(avant, json.dumps(self.s))

    def test_ecrans(self):
        self.assertIn("cherche", E.ecran(self.s, self.m, "evenements", ""))
        self.assertIn("Défense", E.ecran(self.s, self.m, "concevoir", "Sécuritaires garder Phobos 90"))
        self.assertIn("Objectifs", E.ecran(self.s, self.m, "concevoir", "n'importe quoi"))
        for h in self.s["habitats"].values():
            texte = E.ecran(self.s, self.m, "habitat", h["nom"])
            self.assertEqual(texte.startswith(h["nom"] + ","), not h.get("secret"), h["nom"])


class Agir(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("agir")

    def test_une_cache_reste_secrete_jusqu_a_sa_decouverte(self):
        o = next(o for o in self.s["orgs"] if org(self.s, o).genre == "reseau")
        c = next(c for c in generer("agir").values() if "roche_creuse" in B.natures_possibles(c) and c.region == "Ceinture")
        id_ = B.fonder(self.s, self.m, Random(1), c.id, "roche_creuse", o, 0.3)
        h = self.s["habitats"][id_]
        self.assertTrue(h["secret"] and h["objectif"] == "cacher")
        self.assertNotIn(id_, [x["id"] for x in B.escales(self.s)])
        self.assertNotIn(h["nom"], E.habitats(self.s, "Ceinture"))
        B.reveler_la_cache(self.s, self.m, id_)
        self.assertIn(id_, [x["id"] for x in B.escales(self.s)])
        e = next(e for e in V.en_cours(self.s, self.m) if e["type"] == "cache")
        self.assertEqual((e["habitat"], e["contre"]), (id_, o))
        force = B.defense(self.s, id_)["force"]
        self.assertTrue(V.resoudre(self.s, self.m, e["id"], "attaquer", True))
        self.assertLess(B.defense(self.s, id_)["force"], force)
        self.assertNotIn(e["id"], [x["id"] for x in V.en_cours(self.s, self.m)])

    def test_livrer_soulage_une_penurie(self):
        self.s["stocks"]["Mars"]["azote"] = 10
        M._coter(self.s)
        self.assertGreater(self.s["marche"]["prix"]["Mars"]["azote"], 150)
        e = next(e for e in V.en_cours(self.s, self.m, "Mars") if e["type"] == "penurie" and e["ressource"] == "azote")
        V.resoudre(self.s, self.m, e["id"], "livrer", False)
        self.assertLess(self.s["stocks"]["Mars"]["azote"], 10)
        V.resoudre(self.s, self.m, e["id"], "livrer", True)
        self.assertGreater(self.s["stocks"]["Mars"]["azote"], 15)

    def test_un_evenement_passe_n_a_plus_d_effet(self):
        avant = json.dumps(self.s)
        self.assertIsNone(V.resoudre(self.s, self.m, "f999999", "livrer", True))
        self.assertEqual(avant, json.dumps(self.s))

    def test_toutes_les_issues_tiennent(self):
        for _ in range(8):
            mois(self.m, self.t, self.s, 3)
            for e in V.en_cours(self.s, self.m):
                for camp, besoins in (("pour", e["besoins"]), ("contre", e["besoins_contre"])):
                    for b in besoins:
                        for reussi in (False, True):
                            V.resoudre(self.s, self.m, e["id"], b, reussi, camp)
        for f in self.m["factions"].values():
            self.assertTrue(0 <= f["soutien"] <= 100)
        self.assertTrue(all(0 <= x["opinion"] <= 100 and x["influence"] >= 1 for x in self.s["orgs"].values()))

    def test_un_krach_vide_les_caisses(self):
        self.s["marche"]["bulle"] = 2000
        firmes = [o for o in self.s["orgs"] if org(self.s, o).genre == "corporation"]
        avant = sum(self.s["orgs"][o]["caisse"] for o in firmes)
        M._speculer(self.s, self.m, Random(1))
        self.assertLess(sum(self.s["orgs"][o]["caisse"] for o in firmes), 0.7 * avant)
        self.assertTrue(any(e["type"] == "krach" for e in V.en_cours(self.s, self.m)))


if __name__ == "__main__":
    unittest.main()
