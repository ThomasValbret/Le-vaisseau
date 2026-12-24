"""Dépêches de premier ordre et réseaux saturés : python3 -m unittest tests.test_ondes"""
import json
import unittest
from collections import Counter
from random import Random

from chantier import histoire as H
from societe import depeches as D
from societe import ecrans as E
from societe import ondes as O
from societe import reseau as R
from societe.catalogue import FACTION, LIEUX, au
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


class Ondes(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("ondes")

    def test_une_planete_tient_a_peine_et_les_lignes_debordent(self):
        lieux, lignes, coupees = [], [], 0
        for _ in range(36):
            mois(self.m, self.t, self.s)
            lieux += [x["charge"] for x in self.s["ondes"]["lieux"].values()]
            for cle, l in self.s["ondes"]["liens"].items():
                coupees += l["coupure"] == "soleil"
                if cle != "Lune|Terre":
                    lignes.append(l["charge"])
                else:
                    self.assertNotEqual(l["coupure"], "soleil")
        self.assertTrue(0.6 < sum(lieux) / len(lieux) < 1.3)
        self.assertGreater(sum(lignes) / len(lignes), 10)
        self.assertGreater(coupees, 0)

    def test_la_distance_les_relais_et_le_bruit_decident_du_debit(self):
        o, r = self.s["ondes"], Random(1)
        O._mesurer(self.s, self.m, r)
        lune, confins = O.lien(self.s, "Terre", "Lune")["passe"], O.lien(self.s, "Terre", "Confins")["passe"]
        self.assertGreater(lune, 2 * confins)
        avant = O.lien(self.s, "Terre", "Mars")["charge"]
        o["essaims"].append({"maitre": "garantie", "cible": "regolithe", "lieu": "Terre", "taille": 60, "fin": 999})
        O._mesurer(self.s, self.m, Random(1))
        bruyante = O.lien(self.s, "Terre", "Mars")["charge"]
        self.assertGreater(bruyante, avant)
        for l in ("Terre", "Mars"):
            self.s["effets"][l]["relais"] = 4
        O._mesurer(self.s, self.m, Random(1))
        self.assertLess(O.lien(self.s, "Terre", "Mars")["charge"], bruyante)

    def test_celui_qui_tient_le_relais_passe_devant_et_trie(self):
        a, b = au(self.s, "Terre")[:2]
        c = au(self.s, "Mars")[0]
        self.s["ondes"]["relais"] = {"Terre": a, "Mars": a}
        l = O.lien(self.s, "Terre", "Mars")
        l.update(passe=0.5, detour=None)
        self.assertGreater(O.passe(self.s, a, c), O.passe(self.s, b, c))
        l["detour"] = {"qui": a, "contre": b, "fin": 999, "doute": False}
        self.assertLess(O.passe(self.s, b, c), 0.2)
        self.assertEqual(O.liaison(self.s, self.m, "Mars", "Terre")["detour"], a)

    def test_une_ligne_ecoutee_livre_les_secrets(self):
        d = {"de": "Terre", "vers": "Mars"}
        l = O.lien(self.s, "Terre", "Mars")
        l["pirate"] = None
        libre = O.fuiter(self.s, d, Random(3))
        l["pirate"] = {"qui": "pallas", "fin": 999, "doute": False}
        self.assertGreater(O.fuiter(self.s, d, Random(3)), libre + 5)
        self.assertNotIn("soupçonne", E.ondes(self.s, "Mars"))
        l["pirate"]["doute"] = True
        self.assertIn("on soupçonne une écoute", E.ondes(self.s, "Mars"))

    def test_un_message_coupe_n_empeche_pas_le_garant(self):
        for l in self.s["ondes"]["liens"].values():
            l["passe"] = 0.0
        fait = H.ajouter(self.m, "accident", "Mars", texte="un essai")["id"]
        R._ecouter_l_histoire(self.s, self.m)
        R.temoigner(self.s, self.m, fait, "Terre", True)
        n = next(n for n in self.s["nouvelles"] if n["fait"] == fait)
        self.assertTrue(all(n["recues"][o][1] == 95 for o in au(self.s, "Terre")))

    def test_les_coupables_finissent_devant_un_juge(self):
        o = self.s["ondes"]
        o["essaims"] = [{"maitre": "regolithe", "cible": "garantie", "lieu": "Terre", "taille": 10, "fin": 9999}]
        r = Random(4)
        while any(e["maitre"] == "regolithe" and e["fin"] == 9999 for e in o["essaims"]):
            O._essaims(self.s, self.m, r)
        n = next(n for n in self.m["faits"] if n["type"] == "essaim" and n["qui"] == "regolithe")
        self.assertIn("9 000 voix inventées", n["texte"])

    def test_ecrans(self):
        for l in (None, *LIEUX):
            self.assertIn("ENTRE LES MONDES", E.ondes(self.s, l))
            self.assertIn("garant", E.depeches(self.s, l))


if __name__ == "__main__":
    unittest.main()
