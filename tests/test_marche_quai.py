"""À quai, une commande longue ne fait sauter ni marche ni observation."""
from math import dist
from types import SimpleNamespace
import unittest

from chantier import horloge as H, parois as PA, quarts as Q
from tests.test_stabilisation_quai import amarrer, reprendre


class MarcheQuai(unittest.TestCase):
    def test_arrivee_observee_et_pesee_des_la_premiere_minute(self):
        c = amarrer()
        debut = H.instant(c)
        nom = c.capitaine["nom"]
        depart = tuple(c.vie["quarts"]["gens"][nom]["case"])
        destination = next(iter(Q.Plan(c).voisines(depart)))
        Q.ordonner(c, nom, {"quoi": "aller", "case": destination})
        # À 25 cases/min au plus, la première seconde ne suffit pas.
        Q.avancer_secondes(c, 1, pas=10)
        self.assertEqual(tuple(c.vie["quarts"]["gens"][nom]["case"]), depart)
        Q.avancer_secondes(c, 58, pas=10)
        # La reprise garde la position réellement atteinte, y compris si
        # la marche intermédiaire a déjà franchi la case voisine.
        position = tuple(c.vie["quarts"]["gens"][nom]["case"])
        self.assertIn(position, (depart, destination))
        self.assertEqual(c.bord3d.plan.gens[nom].case, c.cases3d[position])
        c = reprendre(c)
        self.assertEqual(H.instant(c), debut + 59)
        self.assertEqual(tuple(c.vie["quarts"]["gens"][nom]["case"]), position)
        self.assertEqual(c.bord3d.plan.gens[nom].case, c.cases3d[position])
        Q.avancer_secondes(c, 1, pas=10)
        self.assertEqual(tuple(c.vie["quarts"]["gens"][nom]["case"]), destination)
        for bord in (c, reprendre(c)):
            self.assertEqual(H.instant(bord), debut + 60)
            plan = bord.bord3d.plan
            for personne, g in bord.vie["quarts"]["gens"].items():
                self.assertEqual(plan.gens[personne].case, bord.cases3d[tuple(g["case"])])
            self.assertEqual(bord.bord3d.vol.centre_masse, PA.centre_vol(plan))
            ici = ",".join(map(str, destination))
            self.assertEqual(bord.vie["observations_bord"][nom][ici]["date"], debut + 60)

    def test_memes_cases_dates_et_rotation_apres_reprise(self):
        reference = amarrer()
        autre = reprendre(reference)
        debut = H.instant(reference)
        Q.avancer_secondes(reference, 180, pas=1)
        Q.avancer_secondes(autre, 60, pas=10)
        autre = reprendre(autre)
        Q.avancer_secondes(autre, 120, pas=10)
        for c in (reference, autre):
            self.assertEqual(H.instant(c), debut + 180)
            dernier = max(v["date"] for vues in c.vie["observations_bord"].values() for v in vues.values())
            self.assertEqual(dernier, debut + 180)
        for nom, g in reference.vie["quarts"]["gens"].items():
            self.assertEqual(autre.vie["quarts"]["gens"][nom]["case"], g["case"], nom)
        for cle in ("observations_bord", "mesures_bord"):
            self.assertEqual(autre.vie.get(cle), reference.vie.get(cle), cle)
        v, w = reference.bord3d.vol, autre.bord3d.vol
        self.assertEqual(v.centre_masse, w.centre_masse)
        self.assertEqual(v.ergols, w.ergols)
        self.assertEqual(PA.ergols_presents_t(reference), PA.ergols_presents_t(autre))
        self.assertLess(dist(v.omega, w.omega), 1e-12)
        self.assertLess(dist(v.attitude, w.attitude), 1e-12)

    def test_echeance_des_actes_et_fin_du_contexte_a_minuit(self):
        c = SimpleNamespace(jour=1, mission=None, societe={},
                            vie={"quarts": {"minute": 1439}, "horloge": {"seconde": 59}})
        dates = []

        def actes(n):
            dates.append(H.instant_du_pas(c))
            q = c.vie["quarts"]
            jours, q["minute"] = divmod(q["minute"] + n, 1440)
            c.jour += jours
            return []

        H.avancer(c, 61, lambda dt: None, actes, lambda: 1)
        self.assertEqual(dates, [H.JOUR, H.JOUR + 60])
        self.assertEqual(H.instant(c), dates[-1])

        def interrompre(n):
            self.assertEqual(H.instant_du_pas(c), H.JOUR + 120)
            raise RuntimeError("interruption du service")

        with self.assertRaisesRegex(RuntimeError, "interruption du service"):
            H.avancer(c, 60, lambda dt: None, interrompre, lambda: 1)
        self.assertEqual(H.instant_du_pas(c), H.instant(c))
