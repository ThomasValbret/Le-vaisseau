"""Le découpage des commandes ne change ni la marche ni la prise de cap."""
import unittest

from chantier import horloge as H
from tests.test_stabilisation_quai import reprendre
from tests.test_trajets import partir
from vaisseau.jeu import Jeu


def etat(c):
    v = c.bord3d.vol
    return {
        "temps": H.instant(c),
        "positions": {n: tuple(g["case"]) for n, g in c.vie["quarts"]["gens"].items()},
        "observations": {(r["coque"], r["observateur_id"], k): r["date"]
                         for vues in c.vie.get("observations_bord", {}).values() for k, r in vues.items()},
        "centre": v.centre_masse, "position": v.position, "vitesse": v.vitesse,
        "rotation": v.omega, "attitude": v.attitude, "ergols": dict(v.ergols),
    }


class MarcheVol(unittest.TestCase):
    def test_prise_de_cap_et_observations_en_vol(self):
        source = partir("garant")
        initial = etat(source)

        def parcours(coupe=None, recharger=False):
            j = Jeu(carriere=reprendre(source))
            if coupe:
                self.assertEqual(j.avancer_secondes(coupe)["avance"]["jouees"], coupe)
                if recharger:
                    j = Jeu(carriere=reprendre(j.c))
            reste = 1801 - (coupe or 0)
            self.assertEqual(j.avancer_secondes(reste)["avance"]["jouees"], reste)
            return etat(j.c)

        attendu = parcours()
        self.assertEqual(attendu["temps"], initial["temps"] + 1801)
        self.assertNotEqual(attendu["positions"], initial["positions"])
        self.assertLess(attendu["ergols"]["gaz"], initial["ergols"]["gaz"])
        self.assertGreater(len(attendu["observations"]), len(initial["observations"]))
        for coupe, reprise in ((1, False), (1, True), (30, True)):
            with self.subTest(coupe=coupe, reprise=reprise):
                suite = parcours(coupe, reprise)
                for cle in attendu:
                    self.assertEqual(suite[cle], attendu[cle], cle)
