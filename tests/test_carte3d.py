import unittest
from unittest.mock import patch
from vaisseau.partie3d import Partie3D
from vaisseau.carte3d import carte,point
from vaisseau.navigation3d import UA
from chantier.spatial3d import mul
from societe import orbites as R


class CartePublique(unittest.TestCase):
    def test_positions_et_secret(self):
        p=Partie3D.nouvelle("carte");p.initialiser_monde()
        p.societe["habitats"]["secret-test"]={"secret":True}
        d=carte(p)
        self.assertNotIn("secret-test",[x["id"] for x in d["habitats"]])
        echos = [x for x in d["navires"] if x["genre"] == "inconnu"]
        self.assertTrue(echos)
        self.assertTrue(all(x["proprio"] is None and x["vers"] is None for x in echos))
        self.assertEqual(point(d["bord"]),R.position(p.societe,"Terre",R.mois_du_jour(p.societe, p.jour_monde)))
        self.assertEqual(len(point(d["astres"][0])),3)
        f=carte(p,5)
        self.assertEqual(f["navires"],[])
        self.assertNotEqual(point(d["bord"]),point(f["bord"]))
        p.partir();d=carte(p)
        self.assertTrue(d["bord"]["trace"])
        self.assertEqual(point(d["bord"]),mul(p.sim.vol.position,1/UA))
