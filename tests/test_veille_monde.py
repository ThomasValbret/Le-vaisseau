"""La veille et la décision vivent dans la carrière, pas dans une fenêtre."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from chantier import (veille_monde as VM, branle_bas as BR, quarts as Q, horloge as H,
                      registre_spatial as RS, pistes_spatiales as PS, munitions as MU,
                      bord3d as B3, decisions_pupitres as DP, cameras as CAM)
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from chantier.vaisseau import Interdit
from tests import test_impacts_monde as IM


class VeilleMonde(unittest.TestCase):
    def situation(self, mode='valider', *, armes=True):
        j,b,n=IM.ImpactsMonde().partie(); c=j.c
        f=IM.ImpactsMonde().salve(b, 'bord', ennemi=True)
        axe=b.ancrage.repere.ex
        if armes:
            # Fixture : batterie réellement installée et approvisionnée.
            k, t=next((k,t) for k,t in c.vaisseau.tuiles() if t['type']=='arme')
            c.vaisseau.placer(k,'antimissile',t['materiau'],face=t.get('face','sol'))
            B3.reconstruire(c)
            c.vie['munitions']['antimissiles']=8
        # Reprise de la carrière seule ; aucun contrôleur actif.
        c=Carriere.importer(c.exporter(avec_activite=False))
        f=RS.projectiles(c)[f['id']]
        p,v=RS.etat_cible(c,'bord',H.instant(c))
        f.update(p=list(add(p,mul(axe,4000))),v=list(add(v,mul(axe,-100))))
        f['piste']=None
        defense=next(n for n,x in BR.affectations(c).items() if x[0]=='defense')
        c.postes['securite']=defense
        if not BR.etat(c): BR.sonner(c)
        plan=Q.Plan(c)
        for nom, x in BR.affectations(c).items():
            if x[0] not in ('defense','electronique'):
                continue
            ordre=BR.ordre(c,plan,nom)
            ordre['arrive']=True
            g=c.vie['quarts']['gens'][nom]
            g.update(case=ordre['case'],ordre=ordre,messages=[])
        B3.synchroniser(c)
        self.assertIn('electronique',BR.occupants(c))
        self.assertEqual(BR.occupants(c).get('defense'),defense)
        VM.commande(c,'veille',['defense',mode])
        c.vie[DP.CLE]['reflexion']['defense']=H.instant(c)
        return c,f

    def contres(self,c):
        return [f for f in RS.projectiles(c).values() if f['mode']=='contre']

    def test_deux_mesures_puis_decision_attribuee_hors_engagement(self):
        c,f=self.situation('officier')
        stock=MU.etat(c)['antimissiles']
        self.assertGreater(stock,0)
        Q.avancer_secondes(c,1)
        piste=PS.lire(c,'bord',f['id'])
        self.assertIsNotNone(piste); self.assertIsNone(piste['v'])
        self.assertFalse(self.contres(c))
        d=Carriere.importer(c.exporter(avec_activite=False))
        Q.avancer_secondes(d,1)
        self.assertEqual(len(self.contres(d)),1)
        decision=d.vie['decisions_spatiales'][-1]
        self.assertEqual(decision['auteur'],d.postes['securite'])
        self.assertEqual(decision['cible'],f['id'])
        self.assertEqual(decision['piste'],PS.estimer(d,'bord',f['id']))
        self.assertEqual(MU.etat(d)['antimissiles'],stock-1)
        Q.avancer_secondes(d,1)
        self.assertEqual(len(self.contres(d)),1)
        self.assertEqual(MU.etat(d)['antimissiles'],stock-1)
        self.assertEqual(len(RS.projectiles(d)[f['id']]['etat']['vivants']),1)

    def test_valider_ne_vaut_pas_autorisation(self):
        c,f=self.situation()
        stock=MU.etat(c)['antimissiles']
        Q.avancer_secondes(c,2)
        self.assertIsNotNone(PS.lire(c,'bord',f['id'])['v'])
        self.assertFalse(self.contres(c))
        self.assertEqual(MU.etat(c)['antimissiles'],stock)
        self.assertTrue(any(f['id'] in r['texte'] for r in CAM.journal_recu(c)))

    def test_pas_de_mesure_si_lecteur_absent_ou_capteurs_hors_service(self):
        c,f=self.situation()
        nom=BR.occupants(c)['electronique']
        g=c.vie['quarts']['gens'][nom]
        ordre=deepcopy(g['ordre']);g['ordre']=None
        Q.avancer_secondes(c,1)
        self.assertIsNone(PS.lire(c,'bord',f['id']))
        g['ordre']=ordre
        for _, tuile in c.vaisseau.tuiles():
            if tuile['type']=='capteur':
                tuile['etat']=0
        B3.projeter_degats(c)
        Q.avancer_secondes(c,1)
        self.assertIsNone(PS.lire(c,'bord',f['id']))

    def test_absence_de_liaison_ne_cree_pas_une_reception(self):
        c,f=self.situation()
        with patch.object(Q,'canal',return_value=('injoignable',None)):
            Q.avancer_secondes(c,2)
        self.assertIsNotNone(PS.lire(c,'bord',f['id'])['v'])
        self.assertFalse(any(f['id'] in r['texte'] for r in CAM.journal_recu(c)))

    def test_officier_isole_ne_recoit_pas_la_piste(self):
        c,f=self.situation('officier')
        avant=MU.etat(c)['antimissiles']
        original=Q.canal
        def canal(c, nom, plan=None, *, emetteur=None):
            if nom==c.postes['securite'] and emetteur==BR.occupants(c)['electronique']:
                return 'injoignable', None
            return original(c, nom, plan, emetteur=emetteur)
        with patch.object(Q,'canal',side_effect=canal):
            Q.avancer_secondes(c,2)
        self.assertIsNotNone(PS.lire(c,'bord',f['id'])['v'])
        self.assertEqual(MU.etat(c)['antimissiles'],avant)
        self.assertFalse(self.contres(c))

    def test_lecture_et_avance_nulle_ne_creent_pas_de_mesure(self):
        c,f=self.situation()
        avant=deepcopy(c.societe)
        VM.commande(c,'veille',[])
        Q.avancer_secondes(c,0)
        self.assertEqual(c.societe,avant)
        self.assertIsNone(PS.lire(c,'bord',f['id']))

    def test_refus_de_delegation_et_mode_du_commandant_actuel(self):
        c,f=self.situation()
        avant=deepcopy(c.vie[DP.CLE])
        with patch.object(Q,'canal',return_value=('injoignable',None)),self.assertRaises(Interdit):
            VM.commande(c,'veille',['defense','officier'])
        self.assertEqual(c.vie[DP.CLE],avant)
        c.vie[DP.CLE]['capitaine']='ancien commandant'
        self.assertIsNone(VM._politique(c,c.postes['securite'],H.instant(c)))
