"""Tirs, pistes et forme persistent sans contrôleur d'engagement."""
import unittest
from copy import deepcopy
from chantier import tirs_directs as TD, pistes_spatiales as PS, registre_spatial as RS, horloge as H, chantier_naval as CN, quarts as Q
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from vaisseau.arsenal import arme
from tests import test_impacts_monde as IM


class TirsDirectsMonde(unittest.TestCase):
    def partie(self):
        j,b,n = IM.ImpactsMonde().partie()
        c = j.c
        p,v = RS.etat_cible(c, 'bord', H.instant(c))
        n['deviation'].update(p=list(add(p,mul(b.ancrage.repere.ex, 5000))), v=list(v), instant=H.instant(c))
        return j,b,n

    def emettre(self,c,origine,cible,offset=(0,0,0),arme_id='laser_lourd'):
        p,v=RS.etat_cible(c,cible,H.instant(c))
        f=TD.preparer(c,origine,cible,{'p':list(add(p,offset)), 'v':list(v),'instant':H.instant(c),'marge':0},arme(arme_id))
        self.assertIsNotNone(f)
        return TD.inscrire(c,f)

    def test_impact_apres_reprise_sans_bataille(self):
        j,b,n=self.partie(); c=j.c
        q=c.societe['coques'][n['coque']]
        avant=deepcopy(q.get('traces',{}))
        f=self.emettre(c,'bord',n['id'])
        self.assertEqual(q.get('traces',{}),avant)
        c=Carriere.importer(c.exporter(avec_activite=False)); q=c.societe['coques'][n['coque']]
        connue=q.get('connue'); t=H.instant(c)
        Q.avancer_secondes(c,1)
        self.assertEqual(H.instant(c),t+1)
        self.assertNotIn(f['id'],RS.projectiles(c))
        self.assertNotEqual(q.get('traces',{}),avant)
        self.assertEqual(q.get('connue'),connue)
        apres=deepcopy(q); RS.resoudre_contacts(c); self.assertEqual(q,apres)

    def test_mauvaise_piste_ne_fabrique_pas_un_impact(self):
        j,b,n=self.partie(); c=j.c; q=c.societe['coques'][n['coque']]
        avant=deepcopy(q.get('traces',{}))
        f=self.emettre(c,'bord',n['id'],mul(b.ancrage.repere.ey,5000))
        Q.avancer_secondes(c,1)
        self.assertEqual(q.get('traces',{}),avant)
        self.assertNotIn('terminal',f)

    def test_premiere_mesure_sans_vitesse_et_observateurs_distincts(self):
        j,b,n=self.partie(); c=j.c
        p,v=RS.etat_cible(c,'bord',H.instant(c))
        a=PS.relever(c,n['id'],'bord',p,5000,900,'test capteur')
        self.assertIsNone(a['v'])
        self.assertEqual(a,PS.relever(c,n['id'],'bord',add(p,(100,0,0)),5000,900,'autre'))
        avant=deepcopy(c.societe['pistes_spatiales'])
        self.assertIsNone(TD.preparer(c,n['id'],'bord',PS.estimer(c,n['id'],'bord'),arme('laser_lourd')))
        self.assertEqual(avant,c.societe['pistes_spatiales'])
        Q.avancer_secondes(c,1)
        a=PS.relever(c,n['id'],'bord',add(p,v),5000,900,'test capteur')
        self.assertIsNotNone(a['v'])
        d=Carriere.importer(c.exporter(avec_activite=False))
        self.assertEqual(PS.lire(d,n['id'],'bord'),a)
        self.assertEqual(PS.lire(c,n['id'],'bord'),a)

    def test_forme_figee_sans_materiel_expose(self):
        j,b,n=self.partie(); c=j.c; q=c.societe['coques'][n['coque']]
        self.assertIn('forme_physique',q)
        plan=deepcopy(q['forme_physique'])
        v=CN.dessiner(c.societe,c.bord.monde,q)
        CN._faits.clear()
        self.assertEqual(v.exporter(),CN.materialiser(c.societe,c.bord.monde,q).exporter())
        self.assertEqual(plan,q['forme_physique'])
        d=Carriere.importer(c.exporter(avec_activite=False))
        self.assertEqual(plan,d.societe['coques'][n['coque']]['forme_physique'])

    def test_tourelle_reserve_une_fois_et_emet_sans_impact_instantane(self):
        from unittest.mock import patch
        from chantier import tourelles as TU
        j,b,n=self.partie(); c=j.c; q=c.societe['coques'][n['coque']]
        x=b.montures[0]; x['emploi']='attaque'
        self.assertTrue(b._id_monde(b._a))
        p,v=RS.etat_cible(c,n['id'],H.instant(c))
        # Fixture : l'opérateur dispose de deux mesures acquises.
        piste={'p':list(p),'v':list(v),'instant':H.instant(c),'marge':0,'marge_v':0,
               'qualite':1000,'source':'capteur test','mesures':2}
        c.societe.setdefault('pistes_spatiales',{}).setdefault('bord',{})[n['id']]=piste
        avant=deepcopy(q.get('traces',{}))
        with patch.object(b,'vide',return_value=False), patch.object(b,'_tirable',return_value=True), patch.object(b,'surchauffe',return_value=False):
            b.piste_lui=None
            b._tirer_monture(x)
            tirs=[f for f in RS.projectiles(c).values() if f['mode']==TD.MODE]
            self.assertEqual(len(tirs),1)
            self.assertGreater(TU.lire(TU.supports_bord(c),b._supports_montures[x['id']])[1],H.instant(c))
            b._tirer_monture(x)
        self.assertEqual(len([f for f in RS.projectiles(c).values() if f['mode']==TD.MODE]),1)
        self.assertEqual(q.get('traces',{}),avant)

    def test_choix_tiers_ne_prend_pas_pour_piste_la_position_reelle(self):
        j,b,n=self.partie(); c=j.c; a=b._a
        c.societe.setdefault('pistes_spatiales',{}).pop(n['id'],None)
        self.assertIsNone(b._choisir_proie(a))
        self.assertEqual(b._distance_piste(a,b.bord),float('inf'))
        p,v=RS.etat_cible(c,'bord',H.instant(c))
        PS.relever(c,n['id'],'bord',p,5000,900,'capteur test')
        self.assertLess(b._distance_piste(a,b.bord),float('inf'))
        self.assertIs(b._choisir_proie(a),b.bord)

    def test_vue_premiere_mesure_ne_revele_pas_la_vitesse(self):
        j,b,n=self.partie(); c=j.c
        vue=b.tableau()
        self.assertIsNone(vue['vitesse'])
        self.assertIsNone(vue['lui']['vx'])
        self.assertIsNone(vue['croisement']['dans'])
        self.assertFalse(vue['lui']['vitesse_connue'])
        self.assertNotIn('forme_physique',str(vue))
        # La lecture n'a pas acquis une deuxième mesure.
        self.assertIsNone(PS.lire(c,'bord',n['id'])['v'])
