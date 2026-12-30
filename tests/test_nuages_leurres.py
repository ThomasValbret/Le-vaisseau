"""Le nuage a une trajectoire et une durée indépendantes du porteur."""
from copy import deepcopy
import json
import unittest

from chantier import contre_mesures as CM, horloge as H, registre_spatial as RS, munitions as MU, quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from tests import test_impacts_monde as IM


class NuagesLeurres(unittest.TestCase):
    def situation(self):
        j,b,n = IM.ImpactsMonde().partie()
        return j.c,b,n

    def nuages(self,c):
        return [f for f in RS.projectiles(c).values() if f['mode'] == CM.MODE]

    def test_largage_materialise_une_seule_fois_et_reprise(self):
        c,b,n = self.situation()
        p,v = RS.etat_cible(c,'bord',H.instant(c))
        avant = MU.etat(c)['leurres']
        note = CM.lancer_bord(c,'feux')
        (f,) = self.nuages(c)
        self.assertEqual((tuple(f['p']),tuple(f['v'])),(tuple(p),tuple(v)))
        self.assertEqual(c.vaisseau.ecran_leurres['id'],f['id'])
        self.assertNotIn('lot',c.vaisseau.ecran_leurres)
        self.assertEqual(MU.etat(c)['leurres'],avant-1)
        self.assertEqual(CM.lire(c),note)
        d=Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        self.assertEqual(self.nuages(d),[f])
        self.assertEqual(CM.lire(d),note)
        self.assertEqual(MU.etat(d)['leurres'],avant-1)

    def test_le_nuage_ne_suit_pas_la_coque_et_deux_largages_coexistent(self):
        c,b,n = self.situation()
        CM.lancer_bord(c,'feux')
        (f,) = self.nuages(c)
        origine=deepcopy(f)
        vol=c.bord3d.vol
        ancien=vol.position
        vol.position=add(ancien,mul(b.ancrage.repere.ey,3*f['rayon']))
        self.assertIsNone(CM.lire(c))
        self.assertEqual(f,origine)
        note=CM.lancer_bord(c,'paillettes')
        self.assertEqual(len(self.nuages(c)),2)
        self.assertEqual(CM.lire(c),note)
        vol.position=ancien
        self.assertEqual(CM.lire(c)['genre'],'feux')
        self.assertEqual(f,origine)

    def test_migration_sans_position_ne_cree_pas_un_nuage(self):
        c,b,n=self.situation()
        t=H.instant(c)
        note=CM.reprendre(c,'feux',None,t,t+CM.duree('feux',None))
        self.assertEqual(CM.lire(c),note)
        self.assertEqual(self.nuages(c),[])
        self.assertNotIn('p',note)

    def test_expiration_ne_depend_pas_du_calcul_tactique(self):
        c,b,n=self.situation()
        note=CM.lancer_bord(c,'feux')
        (f,)=self.nuages(c)
        d=Carriere.importer(c.exporter(avec_activite=False))
        # Une échéance de durée révolue est sans effet avant même le nettoyage.
        d.jour += 1
        self.assertIsNone(CM.lire(d))
        RS.avancer_projectiles(d,{})
        self.assertNotIn(f['id'],RS.projectiles(d))
