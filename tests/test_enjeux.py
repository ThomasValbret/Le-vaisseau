"""Ce qui compte, et les missions qui en naissent : python3 -m unittest tests.test_enjeux"""
import json
import unittest

from chantier import demandes as DE
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import executer
from societe import enjeux as J
from societe import evenements as E


class Enjeux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Carriere(7)
        cls.c.credits = 90000
        cls.c.passer(500)
        cls.s, cls.m = cls.c.societe, cls.c.monde

    def test_les_sujets_viennent_de_ce_qui_se_passe(self):
        liste = J.principaux(self.s, self.m)
        self.assertGreaterEqual(len(liste), 4)
        self.assertEqual([x["force"] for x in liste], sorted((x["force"] for x in liste), reverse=True))
        ids = {e["id"] for e in E.en_cours(self.s, self.m)}
        self.assertTrue(all(x["pire"]["id"] in ids for x in liste))
        for suivi in self.s["enjeux"]["attendues"].values():
            lecture = E.lire_occurrence(self.s, self.m, suivi["occurrence"])
            self.assertEqual((lecture["etat"], lecture["limite"]), ("active", suivi["limite"]))

    def test_un_sujet_nourri_monte_puis_s_oublie(self):
        c = Carriere(7)
        s, m = c.societe, c.monde
        e = {"type": "raid", "lieu": "Mars", "gravite": 90}
        s["enjeux"]["sujets"] = {}
        forces = []
        for evenements in ([e],) * 3 + ((),) * 9:
            J._mesurer(s, m, evenements)
            forces.append(s["enjeux"]["sujets"].get("guerre|Mars", {"force": 0})["force"])
        self.assertLess(forces[0], forces[2])
        self.assertEqual(forces[-1], 0)

    def test_presque_toutes_les_missions_viennent_du_monde(self):
        du_monde = total = 0
        c = Carriere(8)
        for lieu in ("Terre", "Mars", "Lune", "Ceinture", "Vénus"):
            c.lieu, c.credits = lieu, 50000
            c.passer(90)
            for m in T.offres(c):
                total += 1
                du_monde += "raison" in m
                if "raison" in m:
                    self.assertIn(m["raison"], m["ordre"])
                    self.assertNotEqual(m["vers"], lieu)
                    self.assertGreater(m["jour_limite"], c.jour)
        self.assertGreater(total, 12)
        self.assertGreater(du_monde / total, 0.85)

    def test_lire_les_offres_ne_change_rien(self):
        avant = json.dumps(self.c.exporter())
        DE.besoins_du_monde(self.c)
        executer(self.c, "enjeux")
        executer(self.c, "enjeux Mars")
        self.assertEqual(json.dumps(self.c.exporter()), avant)

    def test_livrer_ou_non_change_les_stocks(self):
        for reussie in (True, False):
            c = Carriere(7)
            s = c.societe
            q = next(iter(s["stocks"]["Mars"]))
            s["stocks"]["Mars"][q] = 10
            e = next(e for e in E.en_cours(s, c.monde, "Mars") if e["type"] == "penurie" and e["ressource"] == q)
            DE.issue_mission(c, {"raison": e["texte"], "evenement": e["id"], "occurrence": e["occurrence"],
                                 "besoin": "livrer", "camp": "pour", "vers": "Mars"}, reussie)
            self.assertEqual(s["stocks"]["Mars"][q] > 10, reussie)
            self.assertEqual(e["id"] in [x["id"] for x in E.en_cours(s, c.monde)], not reussie)

    def test_se_parler_eloigne_la_guerre(self):
        c = Carriere(7)
        c.monde["hostilite"]["Mars|ONU"] = 85
        e = next(e for e in E.en_cours(c.societe, c.monde) if e["id"] == "tension|Mars|ONU")
        E.resoudre(c.societe, c.monde, e["id"], "negocier", True)
        self.assertLess(c.monde["hostilite"]["Mars|ONU"], 80)

    def test_ancienne_reservation_ne_reporte_pas_l_echeance(self):
        c = Carriere(7)
        s, m = c.societe, c.monde
        id_, a = next(iter(s["enjeux"]["attendues"].items()))
        a["limite"] = m["mois"] - 1
        s["enjeux"]["pris"] = id_
        J.avancer(s, m)
        self.assertNotIn(id_, s["enjeux"]["attendues"])
        self.assertEqual(s["regles"][id_], m["mois"])

    def test_chaque_sorte_de_mission_a_une_cause_possible(self):
        utiles = {k for l in DE.TYPES.values() for k, _ in l}
        self.assertEqual(utiles, {k for k, t in T.TYPES.items() if "quete" not in t})

    def test_une_mission_du_monde_se_joue_jusqu_au_bout(self):
        for graine in range(40):
            c = Carriere(graine)
            n = next((n for n, m in enumerate(c.offres(), 1) if "raison" in m and not T.obstacles(c, m)), None)
            if n:
                break
        c.credits = 50000
        c.accepter(n)
        c.partir()
        while c.mission:
            for i in range(1, 6):
                try:
                    c.choisir(i)
                    break
                except Exception:
                    continue
        self.assertTrue(any("ce qu'on avait promis" in t or "sans vous" in t for _, t in c.journal))


if __name__ == "__main__":
    unittest.main()
