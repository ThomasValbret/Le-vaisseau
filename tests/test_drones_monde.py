"""Le vol du même drone subsiste sans lecteur de combat."""
from copy import deepcopy
import unittest
from chantier import drones_monde as DM, bord3d as B3, quarts as Q, horloge as H, registre_spatial as RS
from chantier.carriere import Carriere
from objets.atelier import modele
from vaisseau.partie_hybride import PartieHybride
from chantier import alentours as AL
from vaisseau.jeu import Jeu
from vaisseau import scenarios


class DronesMonde(unittest.TestCase):
    def situation(self):
        def preparer(c):
            k, t = next((k, t) for k, t in c.vaisseau.tuiles() if t['type'] == 'soute')
            c.vaisseau.placer(k, 'hangar', t['materiau'], face=t.get('face', 'sol'))
            B3.reconstruire(c)
            c.vie['quarts']['atelier'] = {'plans': {}, 'drones': [modele('eclaireur').exporter()]}
        j=Jeu(accueil=True)
        self.assertIsNone(j.agir({'type':'partie','faire':'nouvelle','graine':'parole'})['refus'])
        preparer(j.c)
        scenarios.appliquer(j,'voyage')
        self.assertIsNone(j.agir({'type':'temps','n':1})['refus'])
        x=next(x for x in AL.contacts(j.c,AL.heure(j.c)) if x['a_vue'])
        self.assertIsNone(j.agir({'type':'ligne','ligne':'attaquer '+x['id']})['refus'])
        b=j.b
        self.assertIsNotNone(b.ancrage)
        self.assertEqual(len(b.flotte), 1)
        g = b.groupes[0]
        # Fixture : drone lancé, séparé du bord, vol connu dans le repère.
        g.amarre = False
        g.x, g.y = b.nous.x + 2, b.nous.y
        g.vx, g.vy = b.nous.vx, b.nous.vy + .1
        b._affecter(g, 'eclairage')
        b._etat_drones()
        d = j.c.vie['drones'][b._ids_drones[id(b.flotte[0])]]
        self.assertTrue(DM.ancre(d))
        return j, b, g, d

    def test_detachement_et_bilan_ne_reembarquent_pas(self):
        j,b,g,d = self.situation();c=j.c
        ident = d['id']; reserve=d['reserve']; avant=deepcopy(d)
        b.rendre()
        self.assertTrue(j._calcul_restituable())
        self.assertIsNone(j.agir({'type':'bataille','action':'quitter'})['refus'])
        self.assertIsNone(j.b)
        self.assertEqual(d['statut'], 'déployé')
        self.assertTrue(d['vol_autonome'])
        self.assertEqual(d['mission'], avant['mission'])
        self.assertEqual(d['position'], avant['position'])
        self.assertFalse(PartieHybride(c).drones_embarquables())
        r=Carriere.importer(c.exporter(avec_activite=False));f=r.vie['drones'][ident]
        date=H.instant(r)
        Q.avancer_secondes(r, 1)
        self.assertEqual(f['instant_vol'], date+1)
        self.assertNotEqual(f['position'], avant['position'])
        self.assertEqual(f['reserve'], reserve)
        self.assertEqual(f['statut'],'déployé')
        self.assertFalse(PartieHybride(r).drones_embarquables())

    def test_defaite_transfere_le_vol_avant_la_restitution_du_calcul(self):
        j, b, g, d = self.situation()
        c = j.c
        for module in ('reacteur', 'passerelle'):
            b._porter_module(module, 1000, 'Essai de défaite')
            self.assertEqual(b.p.modules[module], 0)
        self.assertIsNone(j.avancer_secondes(1)['refus'])
        self.assertEqual(b.fin, 'perdu')
        self.assertIs(j.b, b)
        self.assertTrue(d['vol_autonome'])
        instant, reserve, mission = H.instant(c), d['reserve'], b.mission(g)
        self.assertEqual(d['instant_vol'], instant)
        self.assertEqual(d['mission'], mission)
        p, v = DM.position(c, d, instant + 1)

        Q.avancer_secondes(c, 1)
        self.assertIs(j.b, b)
        self.assertEqual(d['position'], list(p))
        self.assertEqual(d['vitesse'], list(v))
        r = Jeu(carriere=Carriere.importer(c.exporter()))
        f = r.c.vie['drones'][d['id']]
        self.assertEqual(f, d)
        self.assertIsNone(r.avancer_secondes(1)['refus'])
        self.assertIsNone(r.b)
        self.assertEqual((H.instant(r.c), f['instant_vol']), (instant + 2, instant + 2))
        self.assertEqual((f['statut'], f['mission'], f['reserve']), ('déployé', mission, reserve))
        self.assertFalse(PartieHybride(r.c).drones_embarquables())

    def test_ancienne_defaite_reprend_le_dernier_echantillon_date(self):
        j, b, _, d = self.situation()
        c = j.c
        b._finir('perdu', 'Défaite sauvegardée avant transfert du vol')
        instant, reserve = H.instant(c), d['reserve']
        Q.avancer_secondes(c, 2)
        self.assertEqual(H.instant(c), instant + 2)
        self.assertEqual(d['instant_vol'], instant)
        r = Jeu(carriere=Carriere.importer(c.exporter()))
        f = r.c.vie['drones'][d['id']]
        p, v = DM.position(r.c, f, instant + 3)
        self.assertTrue(r._calcul_restituable())
        self.assertIsNone(r.avancer_secondes(1)['refus'])
        self.assertIsNone(r.b)
        self.assertEqual((H.instant(r.c), f['instant_vol']), (instant + 3, instant + 3))
        self.assertEqual((f['position'], f['vitesse']), (list(p), list(v)))
        self.assertEqual(f['reserve'], reserve)

    def test_defaite_ne_remplace_pas_la_piste_de_retour(self):
        j, b, g, d = self.situation()
        g.x, g.y = b.nous.x + .1, b.nous.y
        g.vx, g.vy = b.nous.vx, b.nous.vy
        b._affecter(g, 'bord')
        b._etat_drones()
        b._finir('perdu', 'Défaite sauvegardée avant transfert du vol')
        sauvegarde, reserve = j.c.exporter(), d['reserve']
        for cas, statut in (('hangar utilisable', 'bord'), ('hangar hors service', 'déployé'),
                            ('autre coque', 'déployé')):
            with self.subTest(cas=cas):
                r = Jeu(carriere=Carriere.importer(sauvegarde))
                c = r.c
                if cas == 'hangar hors service':
                    for _, tuile in c.vaisseau.tuiles():
                        if tuile['type'] == 'hangar':
                            tuile['etat'] = 0
                    B3.projeter_degats(c)
                elif cas == 'autre coque':
                    c.vie['generation_coque'] = c.vie.get('generation_coque', 0) + 1
                f = c.vie['drones'][d['id']]
                self.assertIsNone(r.avancer_secondes(1)['refus'])
                self.assertEqual(f['statut'], statut)
                self.assertEqual(f['piste_retour'], d['piste_retour'])
                self.assertEqual(f['coque_vol'], d['coque_vol'])
                self.assertLessEqual(f['reserve'], reserve)
                if cas == 'autre coque':
                    self.assertEqual(f['reserve'], reserve)

    def test_defaite_conserve_un_appareil_deja_amarre(self):
        j, b, g, d = self.situation()
        g.amarre = True
        b._affecter(g, 'bord')
        b._etat_drones()
        reserve = d['reserve']
        b._finir('perdu', 'Défaite avec drone déjà amarré')
        self.assertIsNone(j.avancer_secondes(1)['refus'])
        self.assertIsNone(j.b)
        self.assertEqual((d['statut'], d['reserve']), ('bord', reserve))
        self.assertFalse(d['vol_autonome'])

    def test_retour_deja_recu_rend_la_main_au_monde(self):
        j,b,g,d=self.situation();c=j.c
        g.x,g.y=b.nous.x+.1,b.nous.y
        g.vx,g.vy=b.nous.vx,b.nous.vy
        b._affecter(g,'bord')
        b._etat_drones()
        b.rendre()
        self.assertIsNone(j.agir({'type':'bataille','action':'quitter'})['refus'])
        self.assertEqual(d['statut'],'déployé')
        plein=d['reserve']
        Q.avancer_secondes(c,1)
        self.assertEqual(d['statut'],'bord')
        self.assertFalse(d['vol_autonome'])
        self.assertLessEqual(d['reserve'],plein)
        self.assertEqual([x[0] for x in PartieHybride(c).drones_embarquables()],[d['id']])

    def test_une_autre_coque_ne_recupere_pas_le_drone(self):
        j,b,g,d=self.situation();c=j.c
        g.x,g.y=b.nous.x+.1,b.nous.y
        g.vx,g.vy=b.nous.vx,b.nous.vy
        b._affecter(g,'bord')
        b._etat_drones();b.rendre();b.solder_drones()
        c.vie['generation_coque']=c.vie.get('generation_coque',0)+1
        avant=deepcopy(d)
        Q.avancer_secondes(c,1)
        self.assertEqual(d['statut'],'déployé')
        self.assertEqual(d['reserve'],avant['reserve'])
        self.assertNotEqual(d['position'],avant['position'])

    def test_retour_sans_reserve_independant_du_pas_demande(self):
        j, b, g, d = self.situation()
        g.x, g.y = b.nous.x - .6, b.nous.y
        g.vx, g.vy = b.nous.vx + .04, b.nous.vy
        b._affecter(g, 'bord')
        b._etat_drones()
        b.rendre()
        self.assertIsNone(j.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
        d['reserve'] = 0
        sauvegarde = j.c.exporter(avec_activite=False)
        continu = Carriere.importer(sauvegarde)
        regroupe = Carriere.importer(sauvegarde)
        for _ in range(4):
            Q.avancer_secondes(continu, 1)
        Q.avancer_secondes(regroupe, 4, pas=20)
        f = continu.vie['drones'][d['id']]
        self.assertEqual(f['statut'], 'bord')
        self.assertEqual(f['reserve'], 0)
        self.assertEqual(regroupe.vie['drones'][d['id']], f)

    def test_un_hangar_hors_service_ne_recupere_pas(self):
        j,b,g,d=self.situation();c=j.c
        g.x,g.y=b.nous.x+.1,b.nous.y
        g.vx,g.vy=b.nous.vx,b.nous.vy
        b._affecter(g,'bord');b._etat_drones();b.rendre();b.solder_drones()
        for _,tuile in c.vaisseau.tuiles():
            if tuile['type']=='hangar':tuile['etat']=0
        B3.projeter_degats(c)
        Q.avancer_secondes(c,1)
        self.assertEqual(d['statut'],'déployé')
        self.assertTrue(d['vol_autonome'])
