"""Les tirs que l'on n'attend que dans des jours : la physique, l'erreur, la discrétion, et ce qu'il en coûte."""
import json
import unittest
from math import dist
from unittest.mock import patch

from chantier import carte as CA
from chantier import tirs as TI
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from objets import munitions as M
from societe import navires as N
from societe import orbites as R


class Tirs(unittest.TestCase):
    def setUp(self):
        """À quai pour les règles du port, mais « en vol » pour celles du tir : seule compte la place, et l'élan qui va avec."""
        self.c = c = Carriere("carte")
        c.mission = {"jours": 0, "duree": 60, "contenu": {"de": c.lieu, "vers": "Mars"}}
        self.patient = M.modele("patient")
        q = R.mois_du_jour(c.societe, c.jour)
        sur_la_carte = {n["id"] for n in CA.carte(c)["navires"]}
        visibles = [n for n in N.en_route(c.societe, q) if n["id"] in sur_la_carte]
        self.n, self.s = next((n, x) for n in visibles for x in [TI.facons(c, n, self.patient)] if "froid" in x and x["froid"]["jours"] > 5)
        for quoi in (patch.object(TI, "modeles", lambda c: {"penetrant": ("Patient", self.patient, 8)}),):
            quoi.start()
            self.addCleanup(quoi.stop)

    def tirer(self, facon="froid", nombre=2):
        TI.lancer(self.c, self.n["id"], facon, nombre)
        return TI.en_route(self.c)[-1]

    def test_le_missile_passe_ou_sera_la_cible(self):
        t = self.tirer("sobre")
        la, _ = TI.cible(self.c, self.n, t["arrive"])
        self.assertLess(dist(TI.place(t, t["arrive"]), la), 1e6)              # à mille kilomètres près, sur des millions
        self.assertGreater(dist(TI.cible(self.c, self.n, self.c.jour)[0], la), 1e10)      # elle a fait du chemin

    def test_l_elan_du_vaisseau_compte(self):
        p, v = TI.nous(self.c)
        self.assertGreater(TI.norme(v), 2e4)                                   # la Terre nous emporte à 30 km/s
        with patch.object(TI, "nous", lambda c: (p, (0.0, 0.0, 0.0))):
            self.assertEqual(TI.facons(self.c, self.n, self.patient), {})      # à l'arrêt, aucun missile chimique ne le rejoindrait

    def test_a_froid_rien_ne_s_allume(self):
        self.assertLessEqual(self.s["froid"]["elan"], self.patient.gaz)
        self.assertAlmostEqual(self.s["froid"]["reste"], self.patient.reserve)

    def test_sans_coeur_de_veille_il_ne_dure_pas(self):
        court = M.Munition([x for x in self.patient.pieces if x != "coeur_veille"])
        self.assertTrue(all(s["jours"] <= M.VEILLE for s in TI.solutions(self.c, self.n, court)))
        self.assertGreater(self.patient.veille, 300)

    def test_les_pieces_reduisent_l_erreur(self):
        avant = TI.erreurs(self.c)[0]
        self.assertEqual(TI.liaison(self.c), "radio")
        with patch.object(TI, "_a_bord", lambda c, k: True):
            self.assertLess(TI.erreurs(self.c)[0], avant / 3)
            self.assertEqual(TI.liaison(self.c), "faisceau")

    def test_corriger_remet_l_erreur_a_presque_rien(self):
        t = self.tirer()
        avant, reste = TI.reussite(t, self.n), t["reste"]
        self.c.jour = int(t["arrive"])
        with patch.object(TI, "_hasard", lambda *a: .99):
            TI.corriger(self.c, t["id"])
        self.assertLess(t["reste"], reste)
        self.assertGreater(TI.reussite(t, self.n), avant + .1)
        with self.assertRaises(Interdit):
            TI.corriger(self.c, t["id"])                                        # deux fois le même jour ne sert à rien

    def test_une_liaison_entendue_met_la_cible_en_garde(self):
        t = self.tirer()
        self.c.jour += 3
        with patch.object(TI, "_hasard", lambda *a: 0):
            TI.corriger(self.c, t["id"])
        self.assertTrue(t["alerte"] and t["signe"])
        muet = {**t, "alerte": False}
        self.assertGreater(TI.ecart(t), 3 * TI.ecart(muet))

    def jusqu_a_l_impact(self, t, de):
        self.c.jour = int(t["arrive"]) + 1
        with patch.object(TI, "reussite", lambda *a: de):
            TI.jour(self.c)
        self.assertEqual(TI.en_route(self.c), [])

    def test_manque_il_se_detruit(self):
        self.jusqu_a_l_impact(self.tirer(), 0)
        self.assertIn(self.n["id"], [n["id"] for n in self.c.societe["navires"]])
        self.assertIn("se détruit", self.c.journal[-1][1])

    def test_au_but_personne_n_a_rien_vu_mais_c_est_une_faute(self):
        self.jusqu_a_l_impact(self.tirer(nombre=2), 1)
        self.assertNotIn(self.n["id"], [n["id"] for n in self.c.societe["navires"]])
        q = self.c.societe["coques"].get(self.n.get("coque"))
        self.assertEqual((q["fin"], q["vecu"][-1][1]), ("detruit", "frappe"))       # le registre le sait aussi
        self.assertIsNone(TI.F.etat(self.c)["fautes"][-1]["sue"])

    def test_vu_partir_on_sait_qui_a_tire(self):
        with patch.object(TI, "_hasard", lambda *a: 0):
            t = self.tirer("sobre")
        self.assertTrue(t["signe"])
        self.jusqu_a_l_impact(t, 1)
        self.assertIsNotNone(TI.F.etat(self.c)["fautes"][-1]["sue"])

    def test_les_ordres_en_mots_et_la_sauvegarde(self):
        i = self.n["id"]
        self.assertIn("froid", executer(self.c, f"tirs viser {i}")[1])
        self.assertIn("Tir t1", executer(self.c, f"tirs lancer {i} froid 2")[1])
        self.assertIn("t1", executer(self.c, "tirs")[1])
        self.assertEqual(len(TI.vue(self.c)[0]["trace"]), 25)
        json.dumps(TI.en_route(self.c))
        self.assertIn("détruite", executer(self.c, "tirs detruire t1")[1])

    def test_a_quai_on_ne_tire_pas(self):
        self.c.mission = None
        with self.assertRaises(Interdit):
            TI.lancer(self.c, self.n["id"], "froid")


class Soute(unittest.TestCase):
    def test_les_missiles_partis_quittent_la_soute(self):
        c = Carriere("tirs")
        avant = TI.modeles(c)["penetrant"][2]
        TI._debiter(c, "penetrant", 3)
        self.assertEqual(TI.modeles(c)["penetrant"][2], avant - 3)
