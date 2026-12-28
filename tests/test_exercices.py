"""S'exercer au combat : le même moteur, une copie du bord, de vrais coûts."""
import json
import unittest
from unittest.mock import patch

from chantier import branle_bas as BR
from chantier.vaisseau import Interdit
from vaisseau import exercices as EX
from vaisseau.campagne import tour
from vaisseau.jeu import Jeu
from vaisseau.moteur import OrdreInvalide

from .test_quarts import neuve


class TempsReel:
    """Joue seul : chacun suit ce que proposent les officiers."""

    def __init__(self, abandon=False):
        self.abandon = abandon

    def bataille(self, b):
        self.b = b
        if self.abandon:
            b.avancer(30)
            return b.rendre()
        while not b.fin and b.t < 1500:
            b.avancer(60)
            for p in list(b.propositions):
                try:
                    b.valider(p["id"])
                except OrdreInvalide:
                    pass
        if not b.fin:
            b.rendre()


class Exercices(unittest.TestCase):
    def setUp(self):
        self.c, self.dits = neuve(), []

    def mener(self, contre="automate", lire=None):
        return EX.mener(self.c, contre, lire or TempsReel(True), self.dits.append)

    def test_rien_n_est_vrai_sauf_le_cout_et_la_lecon(self):
        c = self.c
        corps = {n: dict(p) for n, p in c.equipage.items()}
        tuiles, credits, pratique, munitions = c.vaisseau.exporter(), c.credits, BR.pratique(c), json.dumps(c.vie.get("munitions"))
        with patch.object(EX, "ACCIDENT", 0):
            b = self.mener(lire=TempsReel())
        self.assertTrue(b.fin)
        self.assertEqual(len(c.equipage), len(corps))
        self.assertEqual(c.vaisseau.exporter()["tuiles"], tuiles["tuiles"], "aucun coup n'a porté")
        self.assertEqual(json.dumps(c.vie.get("munitions")), munitions)
        self.assertLessEqual(c.credits, credits - EX.LOCATION)
        self.assertGreater(BR.pratique(c), pratique)
        self.assertIsNotNone(BR.etat(c), "la fin de l’exercice ne libère pas les postes")
        BR.rompre(c)
        self.assertIsNone(BR.etat(c))
        self.assertEqual(BR.vue(c)["pour_rien"], 0, "personne ne prend une séance pour une fausse alerte")
        self.assertTrue(any("Les arbitres comptent" in t for t in self.dits))

    def test_le_meme_moteur_et_l_on_part_d_ou_l_on_est(self):
        from vaisseau.espace import Bataille
        lire = TempsReel(True)
        self.c.vie["quarts"]["minute"] = 23 * 60
        for g in self.c.vie["quarts"]["gens"].values():
            g["quart"] = "matin"
        self.mener(lire=lire)
        self.assertIsInstance(lire.b, Bataille)
        # Les délais sont dans les quarts de l'arbitrage, pas dans Bataille.
        c = lire.b.carriere.c
        self.assertFalse(lire.b.prise)
        self.assertTrue(BR.etat(c)["dormeurs"])
        self.assertEqual(BR.occupants(c), {})
        self.assertTrue(any(m["dans"] > 0 for g in c.vie["quarts"]["gens"].values() for m in g["messages"] if m["ordre"]["quoi"] == "poste"))
        self.assertTrue(lire.b.tableau()["exercice"])

    def test_ceux_des_pupitres_progressent_dans_leur_metier(self):
        avant = {n: dict(p.get("competences", {})) for n, p in self.c.equipage.items()}
        class Seance(TempsReel):
            def bataille(self, b):
                self.b = b
                from chantier import quarts as Q
                for _ in range(20):
                    if BR.occupants(b.carriere.c):
                        break
                    Q.avancer(b.carriere.c, 1)
                self.assertion = bool(BR.occupants(b.carriere.c))
                b.rendre()
        lire = Seance()
        self.mener(lire=lire)
        self.assertTrue(lire.assertion)
        self.assertTrue(any(p["competences"][k] > avant[n].get(k, 1000) for n, p in self.c.equipage.items() for k in p.get("competences", {})))

    def test_un_accident_reste_possible(self):
        tuiles = self.c.vaisseau.exporter()["tuiles"]
        with patch.object(EX, "ACCIDENT", 1000):
            self.mener()
        self.assertNotEqual(self.c.vaisseau.exporter()["tuiles"], tuiles)
        self.assertTrue(any("Accident" in t for t in self.dits))

    def test_les_refus(self):
        c = self.c
        self.mener()
        self.assertIn("par jour", EX.refus(c, "automate"))
        c.vie["quarts"]["exercice"] = -1
        c.credits = 0
        self.assertIn("crédits", EX.refus(c, "automate"))
        with patch.object(EX, "_drones", lambda c: 0):
            self.assertIn("Aucun drone", EX.refus(c, "drones"))
        with patch.object(EX, "_drones", lambda c: 3):
            self.assertIsNone(EX.refus(c, "drones"))
            self.assertEqual(len(EX.adversaires(c, "drones")[1]), 2)
        c.vie["poursuite"] = {"vu": 1}
        self.assertIn("vraiment", EX.refus(c, "drones"))
        with self.assertRaises(Interdit):
            EX.mener(c, "lune", None, print)

    def test_la_commande_et_la_page(self):
        tour(self.c, "manoeuvres", ecrire=self.dits.append)
        self.assertIn("charges inertes", self.dits[-1])
        j = Jeu(graine="a")
        e = j.agir({"type": "homme", "action": "manoeuvres", "contre": "automate"})
        self.assertEqual((e["refus"], e["mode"]), (None, "bataille"))
        self.assertTrue(e["bataille"]["exercice"])
        j.agir({"type": "bataille", "action": "rendre"})
        e = j.agir({"type": "bataille", "action": "quitter"})
        self.assertEqual((e["refus"], e["mode"]), (None, "bord"))
        self.assertIn("FIN DE L'EXERCICE", e["console"][-1])


if __name__ == "__main__":
    unittest.main()
