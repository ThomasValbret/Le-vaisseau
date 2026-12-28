"""Avant un combat : remarquer, reconnaître, décider, être dessiné, puis venir de là où l'on était."""
import json
import unittest
from math import dist
from unittest.mock import patch

from chantier import approches as AP
from chantier import carte as CA
from chantier import chantier_naval as CN
from chantier import motifs as MO
from chantier import tirs_recus as TR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import coques as Q
from societe import guet as G
from societe import navires as N
from societe import orbites as R


class Approches(unittest.TestCase):
    def setUp(self):
        self.c = c = Carriere("a")
        c.courriers = 1
        c.mission = {"jours": 0, "duree": 90, "contenu": {"de": c.lieu, "vers": "Confins"}}
        c.vie["quarts"] = {"voyage": None}
        ici = R.mois_du_jour(c.societe, c.jour)
        # celui qui a de quoi nous joindre : tous ne l'ont pas
        for n in N.en_route(c.societe, ici):
            q = Q.coque(c.societe, n) if n["genre"] in N.DISCRETS else None
            if q and (s := AP.couper(c, n, CN.dessiner(c.societe, c.bord.monde, q))):
                self.n, self.q, self.s = n, q, s
                return
        self.fail("personne ne peut nous joindre")

    def venir(self, pourquoi=("proie", "il veut le fret")):
        with patch.object(TR, "etudier", lambda *a: None):
            return AP.attaquer(self.c, self.n, self.q, pourquoi)

    def test_la_carte_et_le_vaisseau_dessine_comptent_les_memes_capteurs(self):
        for q in list(self.c.societe["coques"].values())[:40]:
            self.assertEqual(Q.capteurs(q), CN.cahier(q, CN.sues(self.c.societe, self.c.bord.monde, q))["plus"]["capteur"])

    def test_les_zones_suivent_ce_que_l_on_montre(self):
        z, pousse, tait = G.zones(4), G.montre(), G.montre(pousse=False, cache=True)
        self.assertGreater(G.porte(z, G.montre(eclaire=True)), G.porte(z, pousse))
        self.assertLess(G.porte(z, tait), G.porte(z, pousse) / 2)
        eclaire = G.zones(4, True)                        # le radar rattrape une part de ce qui se cache, de plus près
        self.assertGreater(eclaire["active"], 0)
        self.assertLess(eclaire["active"], eclaire["passive"])

    def test_remarquer_n_est_pas_reconnaitre(self):
        c, m = self.c, (1.0, 1.0)
        AP.regler(c, "silence")
        with patch.object(AP, "dist", lambda a, b: .01), patch.object(AP, "_hasard", lambda c, q, quoi: 0 if quoi == "vu" else .999):
            self.assertEqual(AP.remarquer(c, self.n, self.q, m), {"vu": c.jour, "su": None})
        with patch.object(AP, "dist", lambda a, b: 3.0):
            c.jour += AP.OUBLI + 1
            self.assertIsNone(AP.remarquer(c, self.n, self.q, m), "il nous a perdus")
        AP.regler(c, "annonce")
        self.assertEqual(AP.remarquer(c, self.n, self.q, m)["su"], c.jour, "le transpondeur dit notre nom")

    def test_rien_n_est_dessine_avant_la_decision(self):
        with patch.object(CN, "dessiner", side_effect=AssertionError("trop tôt")), patch.object(MO, "raison", lambda c, q: None):
            AP.jour(self.c)
        self.assertTrue(AP.echos(self.c))
        with patch.object(MO, "raison", lambda c, q: ("proie", "il veut le fret") if q is self.q else None), patch.object(AP, "_hasard", lambda *a: 0), patch.object(CN, "dessiner", wraps=CN.dessiner) as dessine:
            AP.jour(self.c)
        self.assertEqual({a.args[2]["id"] for a in dessine.call_args_list}, {self.q["id"]})

    def test_il_part_d_ou_il_est_et_nous_rejoint(self):
        c, s, ici = self.c, self.c.societe, R.mois_du_jour(self.c.societe, self.c.jour)
        avant = N.situer(self.n, ici)
        self.assertEqual(self.venir(), "approche")
        p, self.n = AP.poursuite(c), N.voyage(s, self.q["id"])          # le registre a gardé sa nouvelle route
        self.assertLess(dist(avant, N.situer(self.n, ici + 1e-6)), 1e-4)
        self.assertLess(dist(N.situer(self.n, R.mois_du_jour(s, p["arrive"])), CA.notre_position(c, p["arrive"] - c.jour)), 1e-3)
        self.assertLess(dist(N.situer(self.n, self.n["arrivee"] - 1e-6), R.suivre(self.n, self.n["arrivee"])), 1e-3, "ensuite il regagne son port")
        json.dumps([c.vie, self.n])
        AP._lacher(c, self.n)
        self.assertLess(N.voyage(s, self.q["id"])["deviation"]["jusque"], R.mois_du_jour(s, p["arrive"]))

    def test_une_etape_deja_franchie_laisse_un_trou(self):
        self.assertFalse(AP.prevue({"etapes": [None, {"choix": [{"texte": "Passer au large"}]}]}))
        self.assertTrue(AP.prevue({"etapes": [None, {"choix": [{"combat": "percer"}]}]}))

    def test_des_moteurs_trop_faibles_et_il_renonce(self):
        with patch.object(AP, "moteurs", lambda v: [(1e-7, 1.0)]):
            self.assertIsNone(self.venir())
        self.assertIsNone(AP.poursuite(self.c))

    def test_vu_il_arrete_le_voyage_et_se_combat_de_loin(self):
        self.venir()
        with patch.object(AP, "visible", lambda c, n: True):
            AP._suivre(self.c, (1, 1))
        self.assertIn("nous ne savons pas pourquoi", self.c.vie["alarme_salve"])
        self.assertNotIn(self.n["nom"], self.c.vie["alarme_salve"])
        self.assertEqual(AP.vue(self.c)["vient"]["navire"], self.n["id"])
        self.assertIn("VIENT SUR NOUS", executer(self.c, "approches")[1])
        self.arriver(True)
        self.assertEqual(self.c.vie["rencontre"]["geometrie"]["distance"], AP.PRES)

    def arriver(self, vu):
        self.c.jour = int(AP.poursuite(self.c)["arrive"]) + 1
        with patch.object(AP, "visible", lambda c, n: vu):
            AP._suivre(self.c, (1, 1))
        self.assertEqual(self.c.vie["rencontre"]["coque"], self.q["id"])
        self.assertIsNone(AP.poursuite(self.c))

    def test_sans_l_avoir_vu_on_l_apprend_par_ses_missiles(self):
        self.venir()
        self.assertIsNone(AP.vue(self.c)["vient"])
        self.assertNotIn("VIENT", executer(self.c, "approches")[1])
        self.arriver(False)
        self.assertTrue(self.c.vie["rencontre"]["surprise"])
        self.assertLess(self.c.vie["rencontre"]["geometrie"]["distance"], AP.PRES)

    def test_changer_d_elan_coute_et_peut_suffire(self):
        self.venir()
        with self.assertRaises(Interdit):
            AP.fuir(self.c, self.n["id"])                 # on ne fuit pas ce que l'on n'a pas vu
        AP.poursuite(self.c)["vu"] = self.c.jour
        executer(self.c, f"approches fuir {self.n['id']}")
        self.assertTrue(self.c.mission["brule"])
        self.assertGreater(AP.poursuite(self.c)["fuite"], 0)
        with patch.object(AP, "couper", lambda *a: None):
            AP._suivre(self.c, (1, 1))
        self.assertIsNone(AP.poursuite(self.c))
        self.assertTrue(any("plus de quoi" in t for _, t in self.c.journal))

    def test_se_taire_le_perd(self):
        self.venir()
        AP.echos(self.c)[self.q["id"]] = {"vu": self.c.jour, "su": self.c.jour}
        AP.regler(self.c, "silence")
        self.c.jour += AP.OUBLI + 1
        with patch.object(AP, "dist", lambda a, b: 3.0):
            AP._suivre(self.c, AP._montre(self.c))
        self.assertIsNone(AP.poursuite(self.c))
        self.assertNotIn("rencontre", self.c.vie)

    def test_un_vaisseau_sans_nom_inquiete_les_patrouilles(self):
        c = self.c
        AP.regler(c, "silence")
        q = {**self.q, "metier": "patrouille"}
        avant = dict(c.relations)
        with patch.object(AP, "_hasard", lambda *a: 0):
            AP._interpeller(c, q, self.n)
            AP._interpeller(c, q, self.n)
        self.assertEqual(sum(avant.values()) - sum(c.relations.values()), 1)

    def test_au_port_tout_s_arrete(self):
        self.venir()
        self.c.mission = None
        AP.jour(self.c)
        self.assertIsNone(AP.poursuite(self.c))
        self.assertNotIn("echos", self.c.vie)


if __name__ == "__main__":
    unittest.main()
