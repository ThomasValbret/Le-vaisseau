"""Le vol d'un contre suit aussi la trajectoire agrégée, hors sélection."""
from copy import deepcopy
import json
import unittest
from chantier import horloge as H, registre_spatial as RS, interceptions as IN
from chantier.transferts import UA
from . import test_interceptions_monde as IM


def route(c, nombre=2, ecart=0., duree=60):
    c.bord3d.vol.position = (UA, 0., 0.)
    c.bord3d.vol.vitesse = (0., 30_000., 0.)
    return RS.enregistrer(c, dict(id='route-test', mode='route', sens='recu',
        p=[UA + 1000., ecart, 0.], v=[-2000., 30_000., 0.],
        jour=H.date(c), arrive=H.date(c) + duree / H.JOUR, nombre=nombre))


def depart(c, s, nombre=1, piste=None):
    # Mesure idéale fournie par la fixture ; le fournisseur ne la recalcule pas.
    p = piste or dict(p=s['p'][:], v=s['v'][:], instant=H.instant(c))
    return IN.lancer(c, 'bord', s['id'], p, nombre, 1000, 1000)


class ContreRoute(unittest.TestCase):
    def test_depart_paye_puis_contact_et_reprise(self):
        c=IM.monde(); s=route(c); f=depart(c,s)[0]
        self.assertEqual(s['nombre'],2)
        self.assertEqual(c.vie['munitions']['antimissiles'],11)
        d=deepcopy(c); d.societe=json.loads(json.dumps(d.societe))
        IM.temps(c,1); IM.temps(d,1)
        self.assertEqual(s['nombre'],1)
        self.assertEqual(f['evenement']['resultat'],'munition neutralisée')
        self.assertEqual(c.societe,d.societe)
        IM.temps(c,2)
        self.assertEqual(s['nombre'],1)

    def test_piste_erronee_neutralise_rien(self):
        c=IM.monde(); s=route(c,ecart=500.)
        piste=dict(p=[UA+1000.,0.,0.], v=s['v'][:], instant=0)
        f=depart(c,s,piste=piste)[0]
        IM.temps(c,1)
        self.assertEqual(s['nombre'],2)
        self.assertEqual(f['etat'],'actif')
        self.assertEqual(f['piste'],piste)

    def test_derniere_charge_retiree_une_fois(self):
        c=IM.monde(); s=route(c,nombre=1)
        a,b=depart(c,s,nombre=2)
        IM.temps(c,1)
        self.assertNotIn(s['id'],RS.projectiles(c))
        self.assertEqual(a['etat'],'detruit')
        self.assertEqual(b['etat'],'actif')
        self.assertEqual(c.vie['munitions']['antimissiles'],10)

    def test_pas_de_collision_avec_route_arrivee(self):
        c=IM.monde(); s=route(c,duree=.25)
        f=depart(c,s)[0]
        IM.temps(c,1)
        self.assertEqual(s['nombre'],2)
        self.assertEqual(f['etat'],'actif')
        self.assertIsNone(RS.etat_projectile(c,s,H.instant(c)))
        avant=deepcopy(c.vie)
        with self.assertRaises(ValueError): depart(c,s)
        self.assertEqual(avant,c.vie)

    def test_contact_avant_arrivee_fractionnaire(self):
        c=IM.monde(); s=route(c,duree=.25)
        s['p'][0] = UA + 200.
        f=depart(c,s)[0]
        IM.temps(c,1)
        self.assertEqual(s['nombre'],1)
        self.assertEqual(f['evenement']['resultat'],'munition neutralisée')
