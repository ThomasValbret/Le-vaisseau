import unittest
from chantier import calibration_sante as C, rayonnement as R
class Calibration(unittest.TestCase):
    def test_os_ordre_de_grandeur(self):
        self.assertTrue(10<=C.PERTE_OS_JOUR*30.4375<=15)
    def test_portee_proton_nist(self):
        self.assertAlmostEqual(R.portee(100,"p"),7.718)
        self.assertEqual(R.energie_residuelle(100,"p",8),0)
    def test_transport_conserve_energie(self):
        for spec in R.SPECTRES:
            a,b=R.transfert(spec,())
            self.assertAlmostEqual(a,1)
            self.assertEqual(b,0)
            a,b=R.transfert(spec,(("acier",2.),("composite",5.)))
            self.assertGreaterEqual(a,0)
            self.assertGreaterEqual(b,0)
            self.assertLessEqual(a+b,1+1e-9)
    def test_reference_rad(self):
        d=R.doses(((("aluminium",5.),),)*6,C.RAD_CROISIERE,0)
        self.assertAlmostEqual(sum(d.values()),C.RAD_CROISIERE)
    def test_traversee_ceinture_sans_saut(self):
        r=R.CEINTURES["terre"][0]
        a=(-8*r,0,0);b=(8*r,0,0);m=(0,0,0)
        entier=R.dose_ceinture_segment("terre",a,b,60)
        d1=R.dose_ceinture_segment("terre",a,m,30)
        d2=R.dose_ceinture_segment("terre",m,b,30)
        self.assertGreater(entier[0],0)
        self.assertGreater(entier[1],0)
        for k in range(2):self.assertAlmostEqual(entier[k],d1[k]+d2[k])
        self.assertEqual(R.dose_ceinture_segment("terre",(10*r,0,0),(11*r,0,0),60),(0,0))
    def test_ceintures_jupiter_plus_intenses(self):
        a=R.dose_ceinture_segment("terre",(4*R.CEINTURES["terre"][0],0,0),(4*R.CEINTURES["terre"][0],0,0),60)
        b=R.dose_ceinture_segment("jupiter",(4*R.CEINTURES["jupiter"][0],0,0),(4*R.CEINTURES["jupiter"][0],0,0),60)
        self.assertGreater(b[1],a[1])
