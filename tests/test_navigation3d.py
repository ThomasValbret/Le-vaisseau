"""Navigation : éphémérides partagées, vitesse relative et conservation du repère."""
import json
import unittest
from vaisseau.partie3d import Partie3D
from chantier.spatial3d import norme,sub,ZERO
from societe import orbites as R
from vaisseau.navigation3d import UA


class NavigationSolaire(unittest.TestCase):
    def test_amarrage_et_depart(self):
        p=Partie3D.nouvelle("orbites")
        self.assertEqual(p.repere,"solaire")
        self.assertTrue(p.amarre)
        self.assertEqual(p.sim.vol.position,p.position_port("Terre"))
        self.assertGreater(norme(p.sim.vol.vitesse),10000)
        p.avancer(5)
        self.assertEqual(p.sim.vol.position,p.position_port("Terre"))
        p.partir()
        self.assertFalse(p.amarre)
        self.assertEqual(p.mission["port_cible"],"Lune")
        avant=p.mission["cible"]
        p.avancer(5)
        self.assertNotEqual(p.mission["cible"],avant)
        self.assertEqual(p.mission["cible"],p.position_port("Lune"))

    def test_accostage_vitesse_relative(self):
        p=Partie3D.nouvelle("capture");p.partir()
        p.sim.vol.position=p.position_port("Lune");p.sim.vol.u=ZERO
        self.assertFalse(p.rendez_vous())
        p.sim.vol._vitesse(p.vitesse_port("Lune"))
        self.assertTrue(p.rendez_vous())
        p.avancer(1)
        self.assertEqual(p.mission["phase"],"decision")
        self.assertTrue(p.amarre)
        self.assertEqual(p.sim.vol.position,p.position_port("Lune"))

    def test_reprise_et_repere(self):
        p=Partie3D.nouvelle("repere");p.partir();p.avancer(5)
        q=Partie3D.importer(json.loads(json.dumps(p.exporter())))
        self.assertEqual(q.repere,"solaire");self.assertFalse(q.amarre)
        self.assertEqual(q.sim.vol.position,p.sim.vol.position)
        q.avancer(5);p.avancer(5)
        self.assertLess(norme(sub(q.sim.vol.position,p.sim.vol.position)),1e-4)

    def test_vol_libre(self):
        p=Partie3D.nouvelle("libre");p.liberer()
        self.assertFalse(p.amarre);self.assertIsNotNone(p.sim.vol.champ)
        with self.assertRaises(ValueError):p.partir()
        p.accoster();self.assertTrue(p.amarre)
