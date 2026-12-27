"""Les salves que les autres nous envoient de très loin : les mêmes lois que pour les nôtres, et de quoi s'en défendre."""
import json
import unittest
from unittest.mock import patch

from chantier import chantier_naval as CN
from chantier import fautes as F
from chantier import tirs as TI
from chantier import tirs_recus as TR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from objets.munitions import SERIE
from societe import coques as Q
from societe import navires as N
from societe import orbites as R


class Recus(unittest.TestCase):
    def setUp(self):
        self.c = c = Carriere("a")
        c.mission = {"jours": 0, "duree": 90, "contenu": {"de": c.lieu, "vers": "Mars"}}
        c.vie["quarts"] = {"voyage": None}             # quelqu'un commande : le pilote n'esquive pas seul
        self.n = next(n for n in N.en_route(c.societe, R.mois_du_jour(c.societe, c.jour)) if n["genre"] == "patrouille" and TR.Tireur(c, Q.coque(c.societe, n)).tubes)
        self.q = Q.coque(c.societe, self.n)

    def salve(self, jours=5.5, reperee=False, **plus):
        """Une salve partie de ce navire, sur une route quelconque : seuls comptent ses nombres."""
        c, x = self.c, TR.Tireur(self.c, self.q)
        p, v = TI.nous(c)
        s = {"jours": jours, "reste": 3.0, "approche": 15.0, "depart": v}
        t = TI.salve("r1", "Missile de série", SERIE, 3, "sobre", s, c.jour, p, x.erreur, tireur=self.q["id"], nom=self.n["nom"], raison="guerre", esquive=0.0, reperee=reperee and c.jour, **plus)
        c.vie["recus"] = [t]
        return t

    def test_il_faut_une_raison(self):
        c, q = self.c, {**self.q, "metier": "patrouille"}
        self.assertIsNone(TR.raison(c, q))
        with patch.object(TR.A, "hostile", lambda c, q: True):
            c.relations = dict.fromkeys(c.relations, -20)
            self.assertEqual(TR.raison(c, q), "guerre")
            self.assertEqual(TR.raison(c, {**q, "metier": "rodeur"}), "proie")
        f = F.commettre(c, "arme", 50, "avoir tiré", envers=q["proprio"])
        c.relations = dict.fromkeys(c.relations, 0)
        self.assertIsNone(TR.raison(c, q))                # personne ne le sait encore
        f["sue"] = c.jour
        self.assertEqual(TR.raison(c, q), "riposte")

    def test_les_memes_lois_que_nous(self):
        x, tuiles = TR.Tireur(self.c, self.q), [t for _, t in self.c.vaisseau.tuiles()]
        nav = self.c.equipage[self.c.postes["navigation"]]["competence"] if self.c.postes.get("navigation") else 0
        self.assertEqual(TI.erreurs(self.c), TI.precision(tuiles, TI.connues_a_bord(self.c.bord), nav, False))
        self.assertGreater(x.missiles, 0)

    def test_ce_qu_il_tire_lui_manque(self):
        x = TR.Tireur(self.c, self.q)
        s = {"jours": 3.5, "reste": 3.0, "approche": 15.0, "depart": (0.0, 0.0, 0.0), "elan": 3.0}
        t = TR.tirer(self.c, self.n, self.q, x, "guerre", "Missile de série", SERIE, "froid", s)
        self.assertEqual(TR.Tireur(self.c, self.q).missiles, x.missiles - t["nombre"])
        self.q["refonte"] += 1
        self.assertEqual(CN.missiles(self.q, x.v), x.v.somme("missiles"))
        json.dumps(self.c.vie["recus"])

    def test_un_pirate_ne_dit_pas_ou_il_est(self):
        self.assertTrue(TR._nous_situe(self.c, self.n, 1))
        self.c.allegeance["statut"] = "pirate"
        with patch.object(TR, "dist", lambda a, b: TR.UA):
            self.assertFalse(TR._nous_situe(self.c, self.n, 3))

    def test_une_salve_que_personne_n_a_vue_n_est_montree_nulle_part(self):
        self.salve()
        self.assertEqual(TR.vue(self.c), [])
        self.assertNotIn("r1", executer(self.c, "tirs")[1])
        with self.assertRaises(Interdit):
            TR.esquiver(self.c, "r1")

    def test_vue_elle_arrete_le_voyage_et_se_montre(self):
        t = self.salve()
        with patch.object(TI, "_hasard", lambda *a: 0):
            TR.jour(self.c)
        self.assertTrue(t["reperee"])
        self.assertIn("SALVE EN APPROCHE", self.c.vie["alarme_salve"])
        self.assertEqual(TR.vue(self.c)[0]["id"], "r1")
        self.assertIn("r1", executer(self.c, "tirs")[1])

    def test_s_ecarter_coute_et_sauve(self):
        t = self.salve(2.5, True)
        with patch.object(TI, "_hasard", lambda *a: .99), patch.object(TR, "_recaler", lambda *a: None):
            avant, risque = TI.ecart(t), TR._risque(self.c, t)
            executer(self.c, "tirs esquiver r1")
            self.assertTrue(self.c.mission["brule"])
            self.assertGreater(TI.ecart(t), avant + 1000)
            self.assertLess(TR._risque(self.c, t), risque + 1)
        with self.assertRaises(Interdit):
            t["fixe"] -= 1
            TR.esquiver(self.c, "r1")

    def test_il_recale_sa_salve_tant_qu_il_est_la(self):
        t = self.salve(1.5)
        t["fixe"] -= 4
        with patch.object(TI, "_hasard", lambda *a: .99):
            TR._recaler(self.c, t)
            self.assertEqual(t["fixe"], self.c.jour)
            t["fixe"] -= 4
            self.q["fin"] = "detruit"
            TR._recaler(self.c, t)
        self.assertEqual(t["fixe"], self.c.jour - 4)

    def test_intercepter_vide_notre_soute(self):
        self.salve(2.5, True)
        soute = sum(n for *_, n in TI.modeles(self.c).values())
        with patch.object(TR, "chance_interception", lambda *a: 1):
            executer(self.c, "tirs intercepter r1 3")
        self.assertEqual(self.c.vie["recus"], [])
        self.assertEqual(sum(n for *_, n in TI.modeles(self.c).values()), soute - 3)

    def test_au_but_la_coque_souffre_et_l_autre_s_en_souvient(self):
        t = self.salve(1.0)
        self.c.jour += 1
        avant = sum(x["etat"] for _, x in self.c.vaisseau.tuiles())
        with patch.object(TI, "chance", lambda *a: 1), patch.object(TR, "defense", lambda *a: 0):
            TR.jour(self.c)
        self.assertLess(sum(x["etat"] for _, x in self.c.vaisseau.tuiles()), avant)
        self.assertEqual(self.q["vecu"][-1][1], "attaque")
        self.assertNotIn(t, TR.en_route(self.c))
        self.assertTrue(any("sans que personne" in x for _, x in self.c.journal))

    def test_au_port_elle_arrive_trop_tard(self):
        self.salve(reperee=True)
        self.c.mission = None
        TR.jour(self.c)
        self.assertEqual(TR.en_route(self.c), [])

    def test_etre_prevenu_double_la_defense(self):
        self.assertAlmostEqual(TI.arret(3, 1, True), 2 * TI.arret(3, 1, False))
        self.assertGreater(TI.visible(.01, .01, 8), TI.visible(.01, .01, 2))


if __name__ == "__main__":
    unittest.main()
