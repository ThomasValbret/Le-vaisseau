"""Une intervention nécessaire ne vaut pas permission de quitter l'affectation."""
import unittest
from chantier import branle_bas as BR, quarts as Q, infirmerie as INF
from chantier.vaisseau import Interdit
from .test_quarts import neuve


class Interventions(unittest.TestCase):
    def setUp(self):
        self.c = neuve()
        self.q = self.c.vie["quarts"]

    def attendre(self, condition, maximum=100):
        for _ in range(maximum):
            if condition():
                return
            Q.avancer(self.c, 1)
        self.assertTrue(condition(), "le trajet ou la tâche n'a pas abouti")

    def mobiliser(self):
        BR.sonner(self.c)
        self.attendre(lambda: not BR.attendus(self.c), 25)

    def test_reparation_temporaire_du_seul_mecanicien(self):
        c = self.c
        mecanicien = next(n for n, a in BR.attributions(c).items() if a[0] == "machines")
        for n, f in c.equipage.items():
            if n != mecanicien and f["specialite"] == "machines":
                f["specialite"] = "intendance"
        self.mobiliser()
        self.assertEqual(BR.occupants(c)["machines"], mecanicien)
        g = self.q["gens"][mecanicien]
        plan = Q.Plan(c)
        affectation = list(BR.affectations(c)[mecanicien])
        postes = BR.cases_pupitre(plan, "machines")
        case, t = max(((k,t) for k,t in c.vaisseau.tuiles() if c.vaisseau.dessus(k) is t and k not in postes and t["type"] != "coque" and plan.pres(k) and plan.chemin(tuple(g["case"]), plan.pres(k), mecanicien) is not None), key=lambda x: Q.ecart(x[0], g["case"]))
        limite = Q.remise(t["type"])
        t["etat"] = limite - 5
        Q.ordonner(c, mecanicien, {"quoi":"reparer", "case":case})
        self.attendre(lambda: (g["ordre"] or {}).get("quoi") == "reparer", 5)
        self.assertNotEqual(BR.occupants(c).get("machines"), mecanicien)
        self.assertEqual(BR.affectations(c)[mecanicien], affectation)
        self.assertEqual(g["file"][0]["pupitre"], "machines")
        self.attendre(lambda: t["etat"] >= limite and BR.occupants(c).get("machines") == mecanicien, 50)
        self.assertTrue(BR.etat(c))

    def test_ordre_ordinaire_differe_et_dispense_explicite(self):
        c = self.c
        self.mobiliser()
        nom = BR.occupants(c)["tir"]
        g = self.q["gens"][nom]
        with self.assertRaises(Interdit):
            Q.ordonner(c, nom, {"quoi":"repos"})
        with self.assertRaises(Interdit):
            Q.annuler(c, nom)
        Q._recevoir(c, nom, {"quoi":"repos", "reste":60}, False)
        self.assertEqual(g["ordre"]["quoi"], "poste")
        self.assertEqual(g["avant"][-1]["quoi"], "repos")
        BR.dispenser(c, nom)
        self.assertTrue(BR.etat(c))
        self.assertNotIn(nom, BR.affectations(c))
        self.assertNotEqual(BR.occupants(c).get("tir"), nom)
        self.assertEqual(g["ordre"]["quoi"], "repos")

    def test_releve_attend_presence_effective(self):
        c = self.c
        self.mobiliser()
        titulaire = BR.occupants(c)["tir"]
        remplacant = next(n for n,a in BR.affectations(c).items() if a[1] == "avaries")
        BR.reaffecter(c, "tir", remplacant)
        self.assertEqual(BR.occupants(c)["tir"], titulaire)
        self.assertEqual(BR.affectations(c)[titulaire][0], "tir")
        self.attendre(lambda: BR.occupants(c).get("tir") == remplacant, 20)
        self.assertEqual(BR.affectations(c)[titulaire][1], "avaries")
        self.assertTrue(BR.etat(c))

    def test_medecin_soigne_et_retourne_a_la_veille(self):
        c = self.c
        self.mobiliser()
        medic = next(n for n,a in BR.affectations(c).items() if a[1] == "infirmerie")
        patient = BR.occupants(c)["tir"]
        INF.marquer(c, patient, 2)
        g = self.q["gens"][medic]
        self.attendre(lambda: (g["ordre"] or {}).get("quoi") == "soigner", 15)
        self.assertEqual(g["ordre"]["cible"], patient)
        self.assertTrue(g["ordre"]["intervention"])
        self.assertEqual(BR.affectations(c)[medic][1], "infirmerie")
        self.assertEqual(g["file"][0]["poste"], "infirmerie")
        self.attendre(lambda: (g["ordre"] or {}).get("quoi") == "poste" and g["ordre"]["arrive"], 100)
        self.assertTrue(BR.etat(c))
        self.assertEqual(self.q["gens"][patient]["soin"]["jour"], c.jour)


if __name__ == "__main__":
    unittest.main()
