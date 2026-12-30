"""Une batterie ne se recharge ni en changeant de cible ni en changeant de vue."""
from copy import deepcopy
import json
import unittest

from chantier import cadences_defense as CD, horloge as H
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu
from vaisseau.combat3d import Combat3D
from vaisseau.partie_hybride import PartieHybride
from . import test_interceptions_monde as IM
from .test_impacts_monde import ImpactsMonde
from .test_tourelles_communes import bord
from .test_coques import coque


class CadencesDefense(unittest.TestCase):
    def test_deux_cibles_partagent_la_batterie_du_registre(self):
        c = IM.monde()
        s = IM.salve(c, (200_000., 0, 0), (0, 0, 0))
        autre = IM.salve(c, (300_000., 0, 0), (0, 0, 0))
        f = IM.tirer(c, s)[0]
        fin = CD.lire(c, 'contre')
        self.assertGreater(fin, H.instant(c))
        avant = deepcopy((c.vie, c.societe, c.vaisseau.echeances_armes))
        with self.assertRaises(ValueError):
            IM.tirer(c, autre)
        self.assertEqual((c.vie, c.societe, c.vaisseau.echeances_armes), avant)
        IM.temps(c, fin - H.instant(c))
        g = IM.tirer(c, autre)[0]
        self.assertNotEqual(f['id'], g['id'])
        self.assertEqual(c.vie['munitions']['antimissiles'], 10)

    def test_calcul_et_lancement_direct_ne_possedent_pas_deux_dates(self):
        j, b, _ = ImpactsMonde().partie()
        c = j.c
        s = IM.salve(c, (200_000., 0, 0), (0, 0, 0))
        IM.tirer(c, s)
        fin = CD.lire(c, 'contre')
        b._actualiser_defense()
        self.assertEqual(b.pret_contre, fin)
        b._echeance_defense('contre', fin - 1)
        self.assertEqual(b.pret_contre, fin)
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(r.b.pret_contre, fin)
        self.assertFalse(CD.prete(r.c, 'contre'))
        b.rendre()
        self.assertIsNone(j.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        autre = Combat3D(PartieHybride(d), 'chasseur')
        self.assertEqual(autre.pret_contre, fin)
        self.assertNotIn('echeances_armes', d.vaisseau.exporter())

    def test_ancienne_sauvegarde_active_recupere_les_dates(self):
        j, b, _ = ImpactsMonde().partie()
        c = j.c
        del b._defense_commune
        fin = H.instant(c) + 10
        b.pret_contre = fin
        b.pret_proche = fin + 1
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(CD.lire(r.c, 'contre'), fin)
        self.assertEqual(CD.lire(r.c, 'proche'), fin + 1)
        self.assertEqual(r.b.pret_proche, fin + 1)
        r2 = Jeu(carriere=Carriere.importer(json.loads(json.dumps(r.c.exporter()))))
        self.assertEqual(r2.b.pret_contre, fin)

    def test_coques_independantes_et_refonte(self):
        c = bord()
        q = coque(c, militarisation=80)
        autre = coque(c, militarisation=80)
        self.assertNotEqual(q['id'], autre['id'])
        fin = H.instant(c) + 12
        CD.inscrire(c, 'contre', fin, q)
        self.assertEqual(CD.lire(c, 'contre', q), fin)
        self.assertTrue(CD.prete(c, 'contre', autre))
        self.assertTrue(CD.prete(c, 'contre'))
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(CD.lire(d, 'contre', d.societe['coques'][q['id']]), fin)
        q['refonte'] += 1
        self.assertTrue(CD.prete(c, 'contre', q))

    def test_defense_rapprochee_conserve_sa_date_independamment_des_contres(self):
        c = bord()
        b = Combat3D(PartieHybride(c), 'chasseur')
        fin = H.instant(c) + CD.PROCHE_BORD
        b._echeance_defense('proche', fin)
        self.assertTrue(CD.prete(c, 'contre'))
        autre = Combat3D(PartieHybride(c), 'chasseur')
        self.assertEqual(autre.pret_proche, fin)
        self.assertFalse(CD.prete(c, 'proche'))
        c.jour += 1
        self.assertTrue(CD.prete(c, 'proche'))
