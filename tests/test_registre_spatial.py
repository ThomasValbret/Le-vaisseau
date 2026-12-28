"""Le registre est l'autorité physique, y compris après la fermeture d'une vue."""
import json
import unittest
from math import dist
from types import SimpleNamespace

from chantier import horloge as H, registre_spatial as RS, alentours as AL
from chantier.carriere import Carriere
from societe import navires as N
from vaisseau.jeu import Jeu
from vaisseau.espace import Salve


class Registre(unittest.TestCase):
    def test_migration_sans_copie_ni_doublon(self):
        p, q = {"id": "t1", "arrive": 2}, {"id": "r1", "arrive": 3}
        c = SimpleNamespace(societe={}, vie={"tirs": [p], "recus": [q]})
        r = RS.projectiles(c)
        self.assertIs(r["t1"], p)
        self.assertIs(r["r1"], q)
        self.assertEqual(c.vie, {})
        self.assertIs(RS.projectiles(c), r)
        self.assertEqual(RS.routes(c, "emis"), [p])
        self.assertEqual(RS.routes(c, "recu"), [q])
        with self.assertRaises(ValueError):
            RS.enregistrer(c, dict(p))
        RS.retirer(c, q)
        self.assertNotIn("r1", r)
        json.dumps(c.societe)

    def test_horloge_de_bataille_et_salves_lisent_le_monde(self):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({"type":"partie","faire":"scenario","scenario":"voyage","graine":"parole"})["refus"])
        c = j.c
        j.agir({"type":"temps","n":1})
        x = next(x for x in AL.contacts(c, AL.heure(c)) if x["a_vue"])
        self.assertIsNone(j.agir({"type":"ligne","ligne":"attaquer " + x["id"]})["refus"])
        b = j.b
        self.assertNotIn("_t_banc", vars(b))
        self.assertEqual(b.instant, H.instant(c))
        self.assertEqual(b.t, 0)
        self.assertTrue(all(t > H.instant(c) for t in b.reflexion.values()))
        with self.assertRaises(AttributeError):
            b.t = 9
        a = b.adversaires[0]
        n = N.au_registre(c.societe, x)
        self.assertIs(a.eux.etat, n["deviation"])
        self.assertNotIn("x", vars(b.nous))
        s = Salve("essai", "nous", b.nous, {"penetrant": 1}, "croisiere", 500, 1)
        s.adv = a
        s = b._inscrire_salve(s, b.nous)
        # Le solveur et le monde agissent sur la même fiche et la même réserve.
        fiche = RS.projectiles(c)[s.id]
        self.assertIs(s.fiche, fiche)
        self.assertEqual(fiche["liens"]["adv"], n["id"])
        self.assertEqual(fiche["naissance"], H.instant(c))
        self.assertIs(next(iter(b.salves)), s)
        s.reserve -= .1
        self.assertEqual(fiche["etat"]["reserve"], s.reserve)
        self.assertLess(dist(fiche["p"], c.bord3d.vol.position), .01)
        avant = H.instant(c)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual((H.instant(c), b.instant, b.t), (avant + 1, avant + 1, 1))
        self.assertEqual(fiche["instant"], avant + 1)
        json.dumps(c.exporter())
        if not b.fin:
            b.rendre()
        self.assertIsNone(j.agir({"type":"bataille","action":"quitter"})["refus"])
        self.assertIs(RS.projectiles(c)[s.id], fiche)
        self.assertIsNone(fiche["engagement"])
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(fiche["instant"], avant + 2)
        repris = Carriere.importer(c.exporter())
        self.assertEqual(json.dumps(RS.projectiles(repris)[s.id], sort_keys=True), json.dumps(fiche, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
