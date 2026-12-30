"""Le tir défensif est un départ, puis un contact dans le monde."""
import unittest
from unittest.mock import patch

from chantier import horloge as H, registre_spatial as RS, tirs_directs as TD, pistes_spatiales as PS, quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from vaisseau.arsenal import arme
from tests import test_tirs_directs_monde as T
from tests import test_impacts_monde as IM


class TirsDefensifs(unittest.TestCase):
    def situation(self):
        j,b,n = T.TirsDirectsMonde().partie()
        c=j.c
        f=IM.ImpactsMonde().salve(b, 'bord', ennemi=True)
        p,v=RS.etat_cible(c,'bord',H.instant(c))
        f.update(p=list(add(p,mul(b.ancrage.repere.ex,1000))),v=list(v))
        return c,b,f

    def depart(self,c,f,offset=(0,0,0)):
        piste=dict(p=list(add(f['p'],offset)),v=f['v'][:],instant=H.instant(c),marge=0)
        tir=TD.preparer(c,'bord',f['id'],piste,arme('laser_lourd'),nature_cible='salve',efficacite=1000,discrimination=1000)
        self.assertIsNotNone(tir)
        return TD.inscrire(c,tir)

    def test_depart_puis_contact_apres_reprise(self):
        c,b,s=self.situation()
        tir=self.depart(c,s)
        self.assertEqual(len(s['etat']['vivants']),1)
        d=Carriere.importer(c.exporter(avec_activite=False))
        salve=RS.projectiles(d)[s['id']]; f=RS.projectiles(d)[tir['id']]
        Q.avancer_secondes(d,1)
        self.assertEqual(salve['etat']['vivants'],[])
        self.assertEqual(f['terminal']['motif'],'contact projectile')
        self.assertNotIn(f['id'],RS.projectiles(d))
        self.assertFalse(TD.resoudre(d,f))
        self.assertEqual(len(s['etat']['vivants']),1)

    def test_mauvaise_piste_ne_neutralise_pas(self):
        c,b,s=self.situation()
        f=self.depart(c,s,mul(b.ancrage.repere.ey,500))
        Q.avancer_secondes(c,1)
        self.assertEqual(len(s['etat']['vivants']),1)
        self.assertNotIn('terminal',f)

    def test_memes_contacts_dans_le_pas_actif_et_mondial(self):
        c,b,s=self.situation();f=self.depart(c,s)
        # Le lecteur actif a avancé la salve ; sa défense doit être traitée
        # avant son impact historique, puis ignorée au passage mondial.
        from chantier import bord3d as B3
        vue=b.salves.vue(s)
        def physique(dt):
            avant=(tuple(s['p']),tuple(s['v']))
            B3.avancer(c,dt/60)
            vue.avancer()
            b.contres.intercepter(vue,avant)
            self.assertEqual(s['etat']['vivants'],[])
            self.assertEqual(f['terminal']['motif'],'contact projectile')
        Q.avancer_secondes(c,1,physique=physique)
        self.assertNotIn(f['id'],RS.projectiles(c))
        self.assertEqual(s['etat']['vivants'],[])

    def test_tourelle_exige_mesure_et_operateur_et_reserve_une_fois(self):
        c,b,s=self.situation();x=b.montures[0];x['emploi']='defense'
        self.assertGreater(b.arme(x)['defense'],0)
        def tirs():
            return [f for f in RS.projectiles(c).values() if f['mode']==TD.MODE]
        with patch.object(b,'vue',return_value=True),patch.object(b,'surchauffe',return_value=False),patch.object(b,'vide',return_value=False):
            b._tirer_monture(x)
            self.assertIsNone(PS.lire(c,'bord',s['id'])['v'])
            self.assertFalse(tirs())
            # Une seconde mesure, fournie par le pas du monde.
            Q.avancer_secondes(c,1)
            with patch.object(b,'vide',return_value=True):
                b._tirer_monture(x)
            self.assertFalse(tirs())
            b._tirer_monture(x)
            self.assertEqual(len(tirs()),1)
            self.assertTrue(TD.vers_salve(tirs()[0]))
            b._tirer_monture(x)
            self.assertEqual(len(tirs()),1)
        self.assertEqual(len(s['etat']['vivants']),1)

    def test_salve_non_observee_ne_cree_pas_de_piste(self):
        c,b,s=self.situation()
        with patch.object(b,'vue',return_value=False):
            b._pistes_salves_bord()
        self.assertIsNone(PS.lire(c,'bord',s['id']))

    def test_deux_tirs_ne_retouchent_pas_une_salve_videe(self):
        c,b,s=self.situation()
        a,g=self.depart(c,s),self.depart(c,s)
        Q.avancer_secondes(c,1)
        self.assertEqual(a['terminal']['motif'],'contact projectile')
        self.assertEqual(s['etat']['vivants'],[])
        self.assertNotEqual(g.get('terminal',{}).get('motif'),'contact projectile')
