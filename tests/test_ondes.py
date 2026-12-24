"""Dépêches de premier ordre et réseaux saturés : python3 -m unittest tests.test_ondes"""
import json
import unittest
from collections import Counter

from chantier import histoire as H
from societe import depeches as D
from societe.catalogue import FACTION
from tests.test_societe import mois, monde


class Depeches(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("plis")

    def pli(self, famille="diplomatie", emetteur="garantie", destinataire="regolithe", **plus):
        d = {"id": "d0", "famille": famille, "objet": "Un essai", "de": "Terre", "vers": "Lune", "habitat": None, "emetteur": emetteur, "destinataire": destinataire, "vise": None, "vrai": True,
             "enjeu": 60, "connue": 100, "ne": 0, "limite": 999, "fait": None, "etat": "attend", "effet": {}} | plus
        self.s["depeches"]["d0"] = d
        return d

    def test_chaque_port_a_toujours_quelque_chose_a_dire(self):
        familles = Counter()
        for _ in range(36):
            for lieu in FACTION:
                liste = D.a_porter(self.s, self.m, lieu)
                self.assertTrue(liste, lieu)
                self.assertEqual(liste, D.a_porter(self.s, self.m, lieu))
                for d in liste:
                    familles[d["famille"]] += 1
                    self.assertIn(d["vers"], FACTION)
                    self.assertNotEqual(d["vers"], lieu)
            mois(self.m, self.t, self.s)
        self.assertEqual(set(familles), set(D.FAMILLES))
        json.dumps(self.s)

    def test_les_opposants_ont_une_raison_et_doivent_savoir(self):
        self.pli("marche", vise="ishtar")
        o = D.opposants(self.s, self.m, "d0")
        self.assertEqual(o, D.opposants(self.s, self.m, "d0"))
        self.assertIn("ishtar", [x["qui"] for x in o])
        for x in o:
            self.assertTrue(x["raison"] and x["moyens"] and set(x["moyens"]) <= set(D.MOYENS) and x["veut"] in ("arreter", "changer", "retarder") and 0 <= x["force"] <= 100)
        self.assertNotIn("garantie", [x["qui"] for x in o])

    def test_un_secret_garde_n_a_presque_pas_d_ennemis(self):
        nombres = []
        for connue in (0, 100):
            total = 0
            for k in range(20):
                self.pli("technologie", id=f"d{k}", connue=connue, effet={"techno": "fusion_compacte"}, vise="ishtar")
                total += len(D.opposants(self.s, self.m, "d0", 50))
            nombres.append(total)
        self.assertLess(nombres[0], 0.7 * nombres[1])

    def test_livrer_change_le_monde_et_mentir_se_paie(self):
        h = H.paire("ONU", "Lune")
        for issue, sens in (("exacte", -1), ("changee", 1), ("perdue", 0)):
            self.m["hostilite"][h] = 50
            avant = len(self.m["faits"])
            self.pli(effet={"hostilite": -10})
            D.confier(self.s, self.m, "d0")
            self.assertTrue(D.livrer(self.s, self.m, "d0", issue))
            ecart = self.m["hostilite"][h] - 50
            self.assertEqual((ecart > 0) - (ecart < 0), sens, issue)
            self.assertNotIn("d0", self.s["depeches"])
            self.assertEqual(any(n["type"] == "mensonge" for n in self.m["faits"][avant:]), issue == "changee")

    def test_douter_n_est_juste_que_devant_un_mensonge(self):
        e = self.s["orgs"]["garantie"]
        e["franchise"] = 60
        self.pli(vrai=True)
        D.livrer(self.s, self.m, "d0", "doute")
        self.assertEqual(e["franchise"], 60)
        self.pli(vrai=False)
        self.assertIn("raison", D.livrer(self.s, self.m, "d0", "doute"))
        self.assertLess(e["franchise"], 60)

    def test_une_condamnation_fait_tomber_un_dirigeant(self):
        chef = self.s["orgs"]["ishtar"]["dirigeant"]
        self.pli("justice", vise=chef, effet={"peine": chef})
        D.livrer(self.s, self.m, "d0", "exacte")
        nouveau = self.s["orgs"]["ishtar"]["dirigeant"]
        self.assertTrue(nouveau in self.s["ames"] and nouveau != chef)


if __name__ == "__main__":
    unittest.main()
