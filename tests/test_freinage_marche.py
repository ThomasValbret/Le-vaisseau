"""Témoin de raccord entre organisation du bord et stabilisation du quai."""
from unittest import TestCase

from chantier import horloge as H, organisation as ORG, quarts as Q
from tests.test_stabilisation_quai import amarrer, reprendre


class FreinageMarche(TestCase):
    def test_le_freinage_suit_le_trajet_avant_la_fin_de_minute(self):
        source = amarrer()
        q = source.vie["quarts"]
        nom = source.capitaine["nom"]
        ORG.planifier(source, dict(noms=["Maud"], tache="menage", minute=q["minute"],
                                   jour=source.jour, duree=20))
        self.assertTrue(ORG.courant(source, q["gens"]["Maud"]))
        ici = tuple(q["gens"][nom]["case"])
        plan = Q.Plan(source)
        but = max(plan.ilot(ici), key=lambda k: (Q.ecart(ici, k), k))
        Q.ordonner(source, nom, {"quoi": "aller", "case": but})

        def parcours(coupe, recharger):
            c = reprendre(source)
            if coupe:
                Q.avancer_secondes(c, coupe)
            g = c.vie["quarts"]["gens"][nom]
            if coupe == 30:
                self.assertNotEqual(tuple(g["case"]), ici)
            position = tuple(g["case"])
            debit = g.get("marche_deja", 0)
            if recharger:
                c = reprendre(c)
                g = c.vie["quarts"]["gens"][nom]
                self.assertEqual(tuple(g["case"]), position)
                self.assertEqual(g.get("marche_deja", 0), debit)
            Q.avancer_secondes(c, 60 - coupe)
            self.assertEqual(H.instant(c), H.instant(source) + 60)
            gens = c.vie["quarts"]["gens"]
            self.assertTrue(ORG.courant(c, gens["Maud"]))
            self.assertFalse(any(g.get("marche_deja") for g in gens.values()))
            vol = c.bord3d.vol
            self.assertLess(vol.ergols["gaz"], source.bord3d.vol.ergols["gaz"])
            return ({n: g["case"] for n, g in gens.items()}, vol.centre_masse,
                    vol.omega, vol.attitude, vol.ergols, c.vie["reserves"]["ergols"],
                    c.vie["observations_bord"], c.vie["quarts"]["faits"])

        temoin = parcours(0, False)
        for coupe in (0, 1, 30):
            for recharger in (False, True):
                if not coupe and not recharger:
                    continue
                with self.subTest(coupe=coupe, recharger=recharger):
                    self.assertEqual(parcours(coupe, recharger), temoin)
