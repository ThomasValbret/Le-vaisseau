import unittest
from random import Random

from societe import arsenal as W
from societe import ecrans as E
from societe import evenements as V
from societe import habitats as B
from societe.catalogue import au, org
from tests.test_populations import partie


class Arsenal(unittest.TestCase):
    def setUp(self):
        self.s, self.m, _ = partie("arsenal")
        etats = [o for o in au(self.s, "Terre") if org(self.s, o).genre == "etat"]
        self.a, self.b = etats[:2]
        for o in etats:
            self.s["orgs"][o]["politiques"] = []
        self.s["armes"] = {"detenteurs": {g: {} for g in W.REGIMES}, "programmes": {}, "traites": {}}
        self.s["armes"]["detenteurs"]["nucleaire"][self.a] = {"voie": "heritage", "aupres": None, "depuis": -900, "secret": False}

    def _ouvertes(self, credit):
        return {v["voie"] for v in W.voies(self.s, self.m, W.BORD, "nucleaire", lambda o: credit) if not v["manque"]}

    def test_sans_titre_rien(self):
        self.assertEqual(W.titres(self.s, W.BORD), ())
        self.assertEqual(self._ouvertes(0), {"vol"})
        self.assertIsNone(W.obtenir(self.s, self.m, W.BORD, "nucleaire", "autorisation", self.s["pouvoir"]["ONU"]))
        self.assertEqual(W.titres(self.s, W.BORD), ())

    def test_la_confiance_ouvre_des_voies(self):
        self.assertIn("autorisation", self._ouvertes(80))
        onu = self.s["pouvoir"]["ONU"]
        self.assertTrue(W.obtenir(self.s, self.m, W.BORD, "nucleaire", "autorisation", onu, lambda o: 80))
        self.assertEqual(W.titres(self.s, W.BORD), ("nucleaire",))
        self.assertEqual(W.ports_fermes(self.s, W.BORD), [])
        self.assertEqual(W.voies(self.s, self.m, W.BORD, "nucleaire"), [])

    def test_un_vol_se_paie_quand_il_se_sait(self):
        self.s["armes"]["traites"]["nucleaire"] = [self.s["pouvoir"]["Mars"]]
        self.assertEqual(W.obtenir(self.s, self.m, W.BORD, "nucleaire", "vol", self.a)["type"], "vol_arme")
        self.assertEqual(W.ports_fermes(self.s, W.BORD), [])
        self.assertEqual(W.reveler(self.s, self.m, W.BORD, "nucleaire")["type"], "proliferation")
        self.assertEqual(W.ports_fermes(self.s, W.BORD), ["Mars"])
        self.assertTrue(all(n > 0 for n in W.reactions(self.s, W.BORD, "nucleaire").values()))
        W.rendre(self.s, self.m, W.BORD, "nucleaire")
        self.assertEqual(W.ports_fermes(self.s, W.BORD), [])

    def test_une_force_tierce_suit_les_memes_regles(self):
        k = B.A.cle(self.a, self.b)
        self.s["ententes"][k] = -50
        self.assertFalse(any(v["aupres"] == self.a and v["voie"] != "vol" and not v["manque"] for v in W.voies(self.s, self.m, self.b, "nucleaire")))
        self.s["ententes"][k], self.s["orgs"][self.b]["caisse"] = 80, 90
        W.obtenir(self.s, self.m, self.b, "nucleaire", "partage", self.a)
        self.assertEqual(W.titres(self.s, self.b), ("nucleaire",))
        self.assertEqual(self.s["orgs"][self.b]["caisse"], 60)

    def test_la_frappe(self):
        h = max((k for k, y in self.s["habitats"].items() if not y.get("secret")), key=lambda k: self.s["habitats"][k]["population"])
        avant = self.s["habitats"][h]["population"]
        self.assertIsNone(W.employer(self.s, self.m, self.b, "nucleaire", h, Random(1)))
        n = W.employer(self.s, self.m, self.a, "nucleaire", h, Random(1))
        self.assertTrue(0 < n["morts"] <= W.PIRE)
        self.assertLess(self.s["habitats"][h]["population"], avant)
        e = next(e for e in V.en_cours(self.s, self.m) if e["type"] == "frappe")
        self.assertEqual(e["gravite"], 100)

    def test_l_ecran_tait_les_secrets(self):
        nom = org(self.s, self.a).nom[2:]
        self.assertIn(nom, E.ecran(self.s, self.m, "arsenaux", ""))
        self.s["armes"]["detenteurs"]["nucleaire"][self.a]["secret"] = True
        self.assertNotIn(nom, E.ecran(self.s, self.m, "arsenaux", ""))

    def test_chaque_regime_a_ses_technologies(self):
        from technologies.catalogue import TECHNOS
        self.assertTrue(all(t in TECHNOS for x in W.REGIMES.values() for t in x[1]))


if __name__ == "__main__":
    unittest.main()
