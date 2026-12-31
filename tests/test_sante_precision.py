"""Tests de précision et de migration : paramètres du jeu, non validation clinique."""
import unittest
from chantier import physiologie as PH, sommeil as SOM

class Precision(unittest.TestCase):
    def test_sursaturation_independante_du_pas(self):
        for initial, air, pression in ((80000,35000,50000),(20000,80000,50000),(80000,10000,50000)):
            a=PH.sursaturation(initial,air,pression,12.,60.)
            for pas in (1,10,15):
                n,c=initial,12.
                for _ in range(60//pas):
                    n,c=PH.sursaturation(n,air,pression,c,pas)
                self.assertAlmostEqual(n,a[0],places=8)
                self.assertAlmostEqual(c,a[1],places=8)

    def test_reserves_age_et_migration_unique(self):
        jeune={"minute":0,"constitution":500}
        vieux={"minute":0,"constitution":500}
        PH.initialiser(jeune,25)
        PH.initialiser(vieux,70)
        for k in PH.ORGANE_USURE:
            self.assertLess(vieux["reserve_organes"][k],jeune["reserve_organes"][k])
        vieux["reserve_organes"]["reins"]-=10
        avant=dict(vieux["reserve_organes"])
        PH.initialiser(vieux,70)
        self.assertEqual(avant,vieux["reserve_organes"])

    def test_cycles_sommeil_et_reveil(self):
        p={}
        SOM.avancer(p,0,180,True)
        s=p["sommeil"]
        self.assertGreater(s["minutes_stades"]["N3"],0)
        self.assertGreater(s["minutes_stades"]["REM"],0)
        SOM.avancer(p,180,10,False)
        self.assertEqual(s["stade"],"veille")
        self.assertEqual(s["reveils"],1)
        self.assertEqual(s["continu"],0)
