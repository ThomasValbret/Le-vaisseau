"""Raccord des vues sans nouvelle carrière ni nouvel engagement."""
import tempfile
import unittest
from pathlib import Path

from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.carte3d import carte
from chantier.vaisseau import Interdit


class UniversDesktop(unittest.TestCase):
    def test_horloge_et_bataille_partagees(self):
        j=Jeu(accueil=True)
        e=j.agir({"type":"partie","faire":"scenario","scenario":"escorte"})
        self.assertIsNone(e["refus"])
        c=j.c
        p=PartieHybride(c,jeu=j)
        self.assertIs(p.raccorder(),j)
        self.assertIs(p.sim,c.bord3d)
        t=c.vie["quarts"]["minute"]
        p.avancer(30)
        self.assertEqual(c.vie["quarts"]["minute"],t)
        p.avancer(30)
        self.assertIs(p.combat,j.b)
        self.assertIsNotNone(j.b)
        self.assertIs(p.c,c)
        b=j.b;temps=b.t
        j.agir({"type":"carte","ouvrir":True})
        j.agir({"type":"alentours","ouvrir":True})
        self.assertEqual(b.t,temps)
        self.assertIs(p.combat,b)
        self.assertEqual(carte(p)["bord"]["x"],j.carte_connue()["bord"]["x"])
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"partie.json"
            f.write_text("ancien")
            p.sauver(f)
            repris = PartieHybride.charger(f)
            self.assertIsNotNone(repris.combat)
            self.assertEqual(repris.combat.t, b.t)
            self.assertIs(repris.combat.sim, repris.sim)
        b.rendre()
        p.terminer_combat()
        self.assertIsNone(j.b)
        self.assertIsNone(p.combat)
        self.assertIs(p.c,j.c)
        with self.assertRaises(ValueError):p.terminer_combat()

    def test_deux_vues_ne_creent_pas_de_nouvelle_horloge(self):
        j=Jeu()
        p=PartieHybride(j.c,jeu=j)
        q=PartieHybride(j.c,jeu=j)
        minute=j.c.vie["quarts"]["minute"]
        p.avancer(30);q.avancer(30)
        self.assertEqual(j.c.vie["quarts"]["minute"],minute+1)
        self.assertEqual(j.reste_secondes,0)


if __name__=="__main__":
    unittest.main()
