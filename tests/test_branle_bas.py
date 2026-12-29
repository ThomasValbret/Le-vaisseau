"""Aux postes de combat : un ordre de la vie du bord, à toute heure, ennemi ou pas."""
import unittest

from chantier import branle_bas as BR
from chantier import quarts as Q
from chantier.interface import executer
from chantier.vaisseau import Interdit
from vaisseau.campagne import engager
from vaisseau.moteur import OrdreInvalide

from .test_quarts import neuve


class TempsReel:
    def bataille(self, b):
        pass


class Postes(unittest.TestCase):
    def setUp(self):
        self.c = neuve()
        self.gens = self.c.vie["quarts"]["gens"]

    def tenir(self, minutes, pas=1):
        return [e for _ in range(minutes) for e in Q.avancer(self.c, pas, pas)]

    def dormir(self):
        self.c.vie["quarts"]["minute"] = 23 * 60
        for g in self.gens.values():
            g["quart"] = "matin"
        self.tenir(20)

    def test_l_ordre_se_donne_sans_ennemi_et_chacun_marche(self):
        avant = {n: tuple(g["case"]) for n, g in self.gens.items()}
        self.assertFalse(BR.danger(self.c))
        self.assertIn("se mettent en route", executer(self.c, "branlebas sonner")[1])
        self.assertEqual({n: tuple(g["case"]) for n, g in self.gens.items()}, avant, "personne ne se téléporte")
        with self.assertRaises(Interdit):
            BR.sonner(self.c)
        dits = self.tenir(15)
        self.assertTrue(any("Tout le monde est à son poste" in e["texte"] and e["pause"] for e in dits))
        self.assertEqual(BR.attendus(self.c), [])
        plan = Q.Plan(self.c)
        for nom, g in self.gens.items():
            self.assertIn(tuple(g["case"]), plan.sol)
            self.assertIn("à son poste de combat", g["fait"])

    def test_la_fin_rend_a_chacun_ce_qu_il_faisait(self):
        nom, loin = next(iter(self.c.equipage)), max(Q.Plan(self.c).sol)
        Q.ordonner(self.c, nom, {"quoi": "repos"})
        Q.ordonner(self.c, nom, {"quoi": "aller", "case": loin}, ensuite=True)
        BR.sonner(self.c)
        self.tenir(10)
        BR.rompre(self.c)
        g = self.gens[nom]
        self.assertEqual((g["ordre"]["quoi"], [o["quoi"] for o in g["file"]]), ("repos", ["aller"]))
        self.assertTrue(all((g["ordre"] or {}).get("quoi") != "poste" for g in self.gens.values()))
        with self.assertRaises(Interdit):
            BR.rompre(self.c)

    def test_un_dormeur_met_plus_longtemps_et_l_exercice_raccourcit(self):
        self.assertGreater(BR.reaction(self.c, True), BR.reaction(self.c, False))
        neuf = BR.reaction(self.c, True)
        self.assertTrue(BR.progresser(self.c))
        self.assertFalse(BR.progresser(self.c), "une fois par jour")
        self.assertLess(BR.reaction(self.c, True), neuf)
        ici = BR.pratique(self.c)
        self.c.jour += 20
        self.assertLess(BR.pratique(self.c), ici, "sans exercice, on oublie")

    def test_crier_au_loup_fait_trainer_et_murmurer(self):
        neuf, confiance = BR.reaction(self.c, False), {n: p["confiance"] for n, p in self.c.equipage.items()}
        for _ in range(4):
            BR.sonner(self.c)
            BR.rompre(self.c)
        self.assertGreater(BR.reaction(self.c, False), neuf + 2)
        self.assertLess(sum(p["confiance"] for p in self.c.equipage.values()), sum(confiance.values()))

    def test_avec_quelqu_un_en_vue_personne_ne_le_reproche(self):
        self.c.vie["poursuite"] = {"vu": self.c.jour}
        for _ in range(4):
            BR.sonner(self.c)
            BR.rompre(self.c)
        self.assertEqual(BR.vue(self.c)["pour_rien"], 0)

    def test_tenir_trop_longtemps_epuise(self):
        BR.sonner(self.c)
        self.tenir(10)
        fatigue, fait = self.c.vie["fatigue"], dict(self.c.vie["quarts"]["faits"])
        self.tenir(18, 20)
        self.assertGreater(self.c.vie["fatigue"], fatigue + 3)
        self.assertEqual(self.c.vie["quarts"]["faits"], fait, "aux postes, le travail du jour attend")

    def test_le_combat_commence_la_ou_sont_les_gens(self):
        self.dormir()
        surpris, prevenus = BR.retards(self.c, True), BR.retards(self.c)
        self.assertGreater(min(s for _, s in surpris.values()), 120)
        self.assertLess(max(s for _, s in prevenus.values()), min(s for _, s in surpris.values()))
        b = engager(self.c, "corsaire", TempsReel(), surprise=True)
        self.assertTrue(b.vide("tir"))
        with self.assertRaises(OrdreInvalide):
            b.forcer("machines", {"radiateurs": False})
        # L'ancien compte à rebours fictif ne doit plus rendre un poste actif.
        self.assertIsNone(BR.etat(self.c))
        self.assertFalse(b.prise)
        BR.sonner(self.c)
        b.confier("tir", "capitaine")
        self.assertTrue(b.vide("tir"))
        for _ in range(20):
            self.tenir(1)
            b.suivre_postes()
            if not b.vide("tir"):
                break
        self.assertFalse(b.vide("tir"))
        self.assertEqual(b.p.nom(b.postes["tir"]), BR.occupants(self.c)["tir"])
        self.assertTrue(any("est à son pupitre" in t for _, t in self.c.journal))

    def test_deja_aux_postes_les_pupitres_sont_tenus(self):
        self.dormir()
        BR.sonner(self.c)
        self.tenir(15)
        self.assertEqual({s for _, s in BR.retards(self.c, True).values()}, {0})
        b = engager(self.c, "corsaire", TempsReel(), surprise=True)
        self.assertFalse(b.prise)
        self.assertEqual(b.p.nom(b.postes["tir"]), BR.retards(self.c)["tir"][0], "celui qui a couru au pupitre est celui qui le tient")


if __name__ == "__main__":
    unittest.main()
