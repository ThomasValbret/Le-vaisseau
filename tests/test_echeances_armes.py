"""Le rechargement suit le matériel, non l'ouverture d'une rencontre."""
import json
import unittest
from copy import deepcopy
from chantier import echeances_armes as EA, horloge as H, munitions as MU, tirs as TI
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, Vaisseau
from vaisseau.combat3d import Combat3D
from vaisseau.jeu import Jeu
from vaisseau.moteur import OrdreInvalide
from vaisseau.partie_hybride import PartieHybride
from . import test_impacts_monde as IM

class Echeances(unittest.TestCase):
    def test_tir_detaille_et_route_partagent_le_rechargement(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        n = len(EA.prets(c)); self.assertGreater(n, 1)
        avant = MU.etat(c)['missiles']
        b._tirer({'charge': {'penetrant': 1}, 'regime': 'froid'})
        self.assertEqual(TI.tubes(c), n - 1)
        self.assertEqual(MU.etat(c)['missiles'], avant - 1)
        EA.tirer_route(c, 'penetrant', 1)
        self.assertEqual(TI.tubes(c), n - 2)
        self.assertEqual(MU.etat(c)['missiles'], avant - 2)
        b._actualiser_echeances()
        self.assertEqual(sum(t <= b.instant for t in b.tubes), n - 2)
        self.assertEqual(sorted(t for t in b.tubes if t > b.instant), [H.instant(c) + b.recharge] * 2)

    def test_sauvegarde_et_nouveau_calcul_conservent_la_date(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        b._tirer({'charge': {'penetrant': 1}, 'regime': 'froid'})
        dates = [EA.date(t) for t in EA.supports(c)]
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(r.b.tubes, dates)
        r.b.rendre()
        self.assertIsNone(r.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
        c2 = Carriere.importer(json.loads(json.dumps(r.c.exporter())))
        autre = Combat3D(PartieHybride(c2), 'chasseur')
        self.assertEqual(autre.tubes, dates)
        self.assertNotIn('echeances_armes', c2.vaisseau.exporter())
        self.assertFalse(any('echeances_armes' in t for t in c2.vaisseau.exporter()['tuiles']))

    def test_un_refus_ne_debite_ni_ne_recharge(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        self.assertGreater(TI.tubes(c), 0)
        EA.inscrire(EA.prets(c), H.instant(c) + b.recharge)
        avant = deepcopy(c.vie['munitions'])
        dates = [EA.date(t) for t in EA.supports(c)]
        with self.assertRaises(OrdreInvalide):
            b._tirer({'charge': {'penetrant': 1}, 'regime': 'froid'})
        with self.assertRaises(Interdit):
            EA.tirer_route(c, 'penetrant', 1)
        self.assertEqual(c.vie['munitions'], avant)
        self.assertEqual([EA.date(t) for t in EA.supports(c)], dates)

    def test_equipement_remplace_et_copie_independante(self):
        c = Carriere('echeances')
        t = next(t for t in EA.supports(c) if isinstance(t[0], dict))
        EA.inscrire([t], H.instant(c) + EA.RECHARGE_TUBE)
        copie = c.vaisseau.copie()
        d = Vaisseau.importer(c.vaisseau.exporter(avec_echeances=True))
        k, tuile = next((k, x) for k, x in c.vaisseau.tuiles() if x is t[0])
        self.assertEqual(copie.cases[k]['equipement']['echeances_armes'], tuile['echeances_armes'])
        self.assertEqual(d.cases[k]['equipement']['echeances_armes'], tuile['echeances_armes'])
        c.vaisseau.placer(k, tuile['type'], tuile['materiau'], tuile.get('config', 'fixe'), tuile.get('face', 'sol'))
        self.assertNotIn('echeances_armes', c.vaisseau.cases[k]['equipement'])
        self.assertIn('echeances_armes', copie.cases[k]['equipement'])

    def test_date_mondiale_suffit_sans_calcul(self):
        c = Carriere('echeances')
        n = TI.tubes(c); self.assertGreater(n, 0)
        EA.inscrire(EA.prets(c)[:1], H.instant(c) + EA.RECHARGE_TUBE)
        self.assertEqual(TI.tubes(c), n - 1)
        c.jour += 1
        self.assertEqual(TI.tubes(c), n)

    def test_ancien_instantane_recupere_les_dates_connues(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        del b._echeances_communes
        self.assertGreater(len(b.ids_tubes), 0)
        fin = H.instant(c) + b.recharge
        b.tubes[0] = fin
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertIn(fin, r.b.tubes)
        self.assertEqual(TI.tubes(r.c), len(r.b.tubes) - 1)
