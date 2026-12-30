"""Le premier corps réellement rencontré arrête le tir, pas son ordre de visée."""
from copy import deepcopy
import unittest

from chantier import tirs_directs as TD, registre_spatial as RS, horloge as H, quarts as Q
from chantier import chantier_naval as CN
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from tests import test_tirs_directs_monde as T
from tests.test_coques import coque


class CollisionsDirectes(unittest.TestCase):
    def situation(self):
        j,b,n = T.TirsDirectsMonde().partie()
        c = j.c
        p,v = RS.etat_cible(c, 'bord', H.instant(c))
        return c,b,n,p,v

    def tiers(self,c,n,p,v):
        q = coque(c)
        q['lieu'] = None
        autre = deepcopy(n)
        autre.update(id='essai-' + q['id'], coque=q['id'])
        autre['deviation'].update(p=list(p), v=list(v), instant=H.instant(c),
                                  depuis=RS.date_mois(c), origine='engagement')
        c.societe['navires'].append(autre)
        CN.materialiser(c.societe,c.bord.monde,q)
        return autre,q

    def test_premier_corps_sur_le_trajet_apres_reprise(self):
        c,b,n,p,v = self.situation()
        axe = b.ancrage.repere.ex
        autre,q = self.tiers(c,n,add(p,mul(axe,2500)),v)
        cible = c.societe['coques'][n['coque']]
        avant, initial = deepcopy(q.get('traces',{})),deepcopy(cible.get('traces',{}))
        connue = q.get('connue')
        f = T.TirsDirectsMonde().emettre(c,'bord',n['id'])
        c = Carriere.importer(c.exporter(avec_activite=False))
        q,cible = c.societe['coques'][q['id']],c.societe['coques'][n['coque']]
        f = RS.projectiles(c)[f['id']]
        Q.avancer_secondes(c,1)
        self.assertNotIn(f['id'],RS.projectiles(c))
        self.assertEqual(f['cible'],n['id'], 'la commande ne change pas')
        self.assertEqual(f['terminal']['cible'],autre['id'])
        self.assertNotEqual(q.get('traces',{}),avant)
        self.assertEqual(cible.get('traces',{}),initial)
        self.assertEqual(q.get('connue'),connue)
        apres=deepcopy(q)
        self.assertFalse(TD.resoudre(c,f))
        self.assertEqual(q,apres)

    def test_corps_a_cote_ne_detourne_pas_le_tir(self):
        c,b,n,p,v = self.situation()
        autre,q = self.tiers(c,n,add(add(p,mul(b.ancrage.repere.ex,2500)),mul(b.ancrage.repere.ey,5000)),v)
        avant=deepcopy(q.get('traces',{}))
        f=T.TirsDirectsMonde().emettre(c,'bord',n['id'])
        Q.avancer_secondes(c,1)
        self.assertEqual(f['terminal']['cible'],n['id'])
        self.assertEqual(q.get('traces',{}),avant)

    def test_pas_de_corps_fabrique_par_le_recensement(self):
        c,b,n,p,v = self.situation()
        avant=deepcopy(c.societe)
        self.assertIn(n['id'],TD.candidats(c))
        self.assertEqual(c.societe,avant)
        self.assertIn('bord',TD.candidats(c))
