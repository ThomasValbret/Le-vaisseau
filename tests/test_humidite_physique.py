import unittest
from chantier import humidite as H
from chantier.simulation3d import Simulation3D,Vol3D,VOLUME
from .test_simulation3d import plan
class Humidite(unittest.TestCase):
    def test_saturation(self):
        self.assertAlmostEqual(H.saturation(20),2338.3,delta=2)
        self.assertAlmostEqual(H.relatif(H.masse_reference(20,1),20,1),.4)
    def test_conservation_et_pas(self):
        for m,source,fuite,recycle in ((.1,.003,.001,.002),(.01,.003,0.,0.),(.08,.001,.01,.003)):
            a=H.bilan(m,source,fuite,recycle,.04,.1,60)
            b=[m,0.,0.]
            for _ in range(6):
                x,y,z=H.bilan(b[0],source,fuite,recycle,.04,.1,10)
                b=[x,b[1]+y,b[2]+z]
            self.assertAlmostEqual(sum(a),m+source*60,places=9)
            for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=8)
    def test_sauvegarde_et_migration(self):
        case=(0,0,0);s=Simulation3D(plan(case),Vol3D(1000))
        s.vapeur[case]*=.7;s.eau_latente=.2;s.condensat=.1
        d=s.exporter()
        r=Simulation3D.importer(d)
        self.assertEqual(r.exporter()["humidite"],d["humidite"])
        del d["humidite"]
        a=Simulation3D.importer(d)
        self.assertAlmostEqual(a.humidite_relative(case),.4)
    def test_melange_ne_cree_pas_eau(self):
        a,b=(0,0,0),(1,0,0)
        s=Simulation3D(plan(a,b),Vol3D(1000))
        s.vapeur[a]=.001;s.vapeur[b]=.003
        s._melanger()
        self.assertAlmostEqual(sum(s.vapeur.values()),.004)
        self.assertAlmostEqual(s.vapeur[a],s.vapeur[b])
