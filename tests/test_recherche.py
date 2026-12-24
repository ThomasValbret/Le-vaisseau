import unittest
from random import Random

from societe import ecrans as E
from societe import politiques as P
from societe import recherche as K
from societe.catalogue import org
from technologies.catalogue import TECHNOS
from tests.test_populations import partie


def d_un(domaine):
    return next(i for i, t in TECHNOS.items() if t.domaine == domaine and t.palier == 3)


class Elan(unittest.TestCase):
    def setUp(self):
        self.s, self.m, self.monde = partie("recherche")

    def _part(self, domaine):
        K.mesurer(self.s, self.m)
        return self.s["recherche"]["domaines"][domaine]["part"]

    def _partout(self, *politiques):
        for e in self.s["orgs"].values():
            e["politiques"] = list(politiques)

    def test_la_politique_oriente(self):
        self._partout("desarmement")
        paix = self._part("armement")
        self._partout("garde_civile", "conscription")
        self.assertGreater(self._part("armement"), 3 * paix)

    def test_l_ecole_et_l_argent_donnent_l_allure(self):
        K.mesurer(self.s, self.m)
        avant = self.s["recherche"]["vitesse"]
        for p in self.s["peuples"].values():
            p["education"] = 80
        K.mesurer(self.s, self.m)
        instruit = self.s["recherche"]["vitesse"]
        for e in self.s["orgs"].values():
            e["caisse"] = 2
        K.mesurer(self.s, self.m)
        self.assertGreater(instruit, avant)
        self.assertLess(self.s["recherche"]["vitesse"], 0.7 * instruit)

    def test_les_idees_choisissent(self):
        t = max(TECHNOS, key=lambda i: TECHNOS[i].camps().get("Transhumanistes", 0) - 5 * (K.heurts(i) != {}))
        x = self.s["recherche"]
        x["freins"] = {}
        x["camps"] = dict.fromkeys(x["camps"], 0) | {"Transhumanistes": 1}
        pour = K.elan(self.s, t)
        x["camps"] = dict.fromkeys(x["camps"], 0) | {"Humanistes": 1}
        self.assertGreater(pour, K.elan(self.s, t))

    def test_un_principe_au_pouvoir_freine(self):
        self.s["recherche"]["freins"] = {}
        libre = K.elan(self.s, "ectogenese")
        self.s["recherche"]["freins"] = {"naissance": 1}
        self.assertLess(K.elan(self.s, "ectogenese"), libre)

    def test_la_guerre_presse_les_armes(self):
        self.m["hostilite"] = dict.fromkeys(self.m["hostilite"], 20)
        calme = self._part("defense")
        self.m["hostilite"] = dict.fromkeys(self.m["hostilite"], 95)
        self.assertGreater(self._part("defense"), 1.5 * calme)

    def test_toujours_dans_les_bornes(self):
        self.assertTrue(all(K.BAS <= K.elan(self.s, t) <= K.HAUT for t in TECHNOS))

    def test_on_trouve_la_ou_l_on_cherche(self):
        self.s["recherche"]["lieux"] = {"Terre": 0, "Lune": 0, "Vénus": 0, "Mars": 50, "Ceinture": 0}
        r = Random(1)
        self.assertGreater(sum(K.berceau(self.s, d_un("energie"), r) == "Mars" for _ in range(100)), 60)

    def test_les_prerequis_restent_stricts(self):
        self.assertIsNotNone(self.monde.elan)
        self.s["recherche"]["vitesse"] = 100
        for _ in range(24):
            avant = set(self.monde.connues)
            self.monde.avancer()
            for t in set(self.monde.connues) - avant:
                self.assertTrue(set(self.monde.arbre.requis[t]) <= set(self.monde.connues))


class Retour(unittest.TestCase):
    def setUp(self):
        self.s, self.m, self.monde = partie("retour")
        self.o = next(o for o in self.s["orgs"] if org(self.s, o).genre == "corporation")
        self.s["orgs"][self.o] |= {"caisse": 40.0, "politiques": []}

    def test_l_inventeur_gagne_et_les_gens_changent(self):
        t = d_un("robotique")
        p = self.s["peuples"][org(self.s, self.o).lieu]
        avant = dict(p)
        K.recolter(self.s, self.m, t, self.o)
        self.assertGreater(self.s["orgs"][self.o]["caisse"], 40)
        self.assertGreater(p["technique"], avant["technique"])
        self.assertGreater(p["inegalites"], avant["inegalites"])

    def test_le_partage_rapporte_moins_et_plait_davantage(self):
        e = self.s["orgs"][self.o]
        e |= {"politiques": ["recherche_maison", "licences"], "opinion": 50}
        K.recolter(self.s, self.m, "memoire_assistee", self.o)
        self.assertLess(e["caisse"], 45)
        self.assertGreater(e["opinion"], 50)
        self.assertGreater(self.s["recherche"]["acquis"], 0)

    def test_une_decouverte_divise_les_idees(self):
        a, b = list(self.s["orgs"])[:2]
        self.s["orgs"][a]["culture"]["corps"], self.s["orgs"][b]["culture"]["corps"] = 50, -50
        K.recolter(self.s, self.m, "ectogenese", self.o)
        self.assertGreater(self.s["orgs"][a]["culture"]["corps"], 50)
        self.assertLess(self.s["orgs"][b]["culture"]["corps"], -50)

    def test_une_loi_attend_sa_decouverte(self):
        o = self.s["pouvoir"]["Mars"]
        self.s["orgs"][o]["politiques"] = ["fichage", "prediction"]
        self.s["sues"] = []
        self.assertFalse(P.peut(self.s, o, "prevision"))
        self.monde.connues["previsions_sociales"] = (0, "Terre")
        K.appris(self.s, self.monde)
        self.assertTrue(P.peut(self.s, o, "prevision"))

    def test_ecrans(self):
        self.assertIn("LES PLUS POUSSÉS", E.ecran(self.s, self.m, "recherche", ""))
        self.assertIn("Attend une découverte", E.ecran(self.s, self.m, "politique", "naissances sans"))


if __name__ == "__main__":
    unittest.main()
