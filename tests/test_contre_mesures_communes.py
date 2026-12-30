"""Un écran ne se renouvelle ni en changeant de vue ni en rechargeant."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from chantier import contre_mesures as CM, horloge as H, munitions as MU
from chantier import chantier_naval as CN
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, Vaisseau
from vaisseau.combat3d import Combat3D
from vaisseau.jeu import Jeu
from vaisseau.moteur import OrdreInvalide
from vaisseau.partie_hybride import PartieHybride
from .test_coques import coque
from .test_tourelles_communes import bord
from . import test_impacts_monde as IM


class ContreMesuresCommunes(unittest.TestCase):
    def test_le_monde_largue_et_la_vue_ne_rejoue_rien(self):
        c = bord()
        avant = MU.etat(c)['leurres']
        note = CM.lancer_bord(c, 'feux')
        self.assertEqual(MU.etat(c)['leurres'], avant - 1)
        b = Combat3D(PartieHybride(c), 'chasseur')
        self.assertEqual(b.leurres_jusqu, note['fin'])
        self.assertEqual(b.leurres_genre, 'feux')
        self.assertGreater(b.leurre('missile_chaleur'), 0)
        self.assertEqual(b.leurre('missile_radar'), 0)
        etat = deepcopy(c.vie['munitions'])
        b.vue_regards(); b.tableau(); b._stocks_reels()
        self.assertEqual(c.vie['munitions'], etat)
        d = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        autre = Combat3D(PartieHybride(d), 'chasseur')
        self.assertEqual(CM.lire(d), note)
        self.assertEqual(autre.leurres_jusqu, note['fin'])
        self.assertEqual(MU.etat(d)['leurres'], avant - 1)
        d.jour += 1
        self.assertIsNone(CM.lire(d))
        self.assertEqual(autre.leurre('missile_chaleur'), 0)
        self.assertEqual(MU.etat(d)['leurres'], avant - 1)

    def test_pupitre_et_lanceur_reels_avant_debit(self):
        c = bord(); b = Combat3D(PartieHybride(c), 'chasseur')
        avant = deepcopy(c.vie['munitions'])
        with patch.object(b, 'vide', return_value=True), self.assertRaises(OrdreInvalide):
            b._larguer_leurres('feux')
        self.assertEqual(c.vie['munitions'], avant)
        self.assertIsNone(c.vaisseau.ecran_leurres)
        for m in c.bord3d.machines.values():
            if m.objet.type == 'lance_leurres':
                m.service = 0.
        with self.assertRaises(Interdit):
            CM.lancer_bord(c, 'feux')
        self.assertEqual(c.vie['munitions'], avant)
        self.assertIsNone(c.vaisseau.ecran_leurres)

    def test_le_lot_emis_est_fige_et_prive(self):
        c = bord()
        lot = {'nom': 'lot de test', 'niveau': 'simple', 'nombre': 2}
        note = CM.lancer_bord(c, 'complet', lot)
        lot['nombre'] = 999
        note['lot']['nombre'] = 999
        self.assertEqual(CM.lire(c)['lot']['nombre'], 2)
        # La copie de coque ne duplique pas le nuage physique.
        copie = c.vaisseau.copie()
        copie.ecran_leurres['ids'].clear()
        self.assertTrue(c.vaisseau.ecran_leurres['ids'])
        self.assertEqual(CM.lire(c)['lot']['nombre'], 2)
        self.assertNotIn('ecran_leurres', c.vaisseau.exporter())
        self.assertEqual(Vaisseau.importer(c.vaisseau.exporter(avec_echeances=True)).ecran_leurres,
                         c.vaisseau.ecran_leurres)
        self.assertIsNone(Vaisseau.depart().ecran_leurres)

    def test_sauvegarde_active_et_migration_sans_nouveau_debit(self):
        j, b, _ = IM.ImpactsMonde().partie(); c = j.c
        with patch.object(b, 'vide', return_value=False):
            b._larguer_leurres('paillettes')
        note = deepcopy(CM.lire(c)); avant = MU.etat(c)
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(CM.lire(r.c), note)
        self.assertEqual(r.b.leurres_jusqu, note['fin'])
        self.assertEqual(MU.etat(r.c), avant)
        del b._leurres_communs
        c.vaisseau.ecran_leurres = None
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(CM.lire(r.c), note)
        self.assertEqual(MU.etat(r.c), avant)

    def test_reserve_et_ecran_de_chaque_coque_tierce(self):
        c = bord(); q = coque(c, militarisation=100); autre = coque(c, militarisation=100)
        v = CN.dessiner(c.societe, c.bord.monde, q)
        self.assertGreater(v.nombre('lance_leurres'), 0)
        n = CM.reserve_tiers(q, v)
        lot = {'nom': 'lot de test', 'niveau': 'simple', 'nombre': 2}
        note = CM.lancer_tiers(c, q, lot)
        self.assertIsNotNone(note)
        self.assertEqual(CM.reserve_tiers(q, v), n - 1)
        self.assertEqual(CM.reserve_tiers(autre, v), n)
        self.assertIsNone(CM.lire(c, autre))
        avant = deepcopy(q)
        self.assertIsNone(CM.lancer_tiers(c, q, lot))
        self.assertEqual(q, avant)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        qq = d.societe['coques'][q['id']]
        self.assertEqual(CM.lire(d, qq), note)
        self.assertEqual(CM.reserve_tiers(qq, v), n - 1)
        d.jour += 1
        self.assertIsNone(CM.lire(d, qq))
        self.assertEqual(CM.reserve_tiers(qq, v), n - 1)

    def test_refus_genre_et_stock_vides_ne_creent_pas_d_ecran(self):
        c = bord(); avant = MU.etat(c)
        with self.assertRaises(Interdit):
            CM.lancer_bord(c, 'inconnu')
        self.assertEqual(MU.etat(c), avant)
        MU.debiter(c, 'leurres', avant['leurres'])
        apres = MU.etat(c)
        with self.assertRaises(Interdit):
            CM.lancer_bord(c, 'feux')
        self.assertEqual(MU.etat(c), apres)
        self.assertIsNone(CM.lire(c))

    def test_le_calcul_tiers_relit_lot_et_stock_et_ne_largue_pas_deux_fois(self):
        from vaisseau.rencontres import dictionnaire
        c = bord(); q = coque(c, militarisation=100)
        v = CN.dessiner(c.societe, c.bord.monde, q)
        n = CM.reserve_tiers(q, v)
        lot = {'nom': 'lot acquis', 'niveau': 'simple', 'nombre': 2}
        note = CM.lancer_tiers(c, q, lot)
        self.assertIsNotNone(note)
        b = Combat3D(PartieHybride(c), dictionnaire(c.societe, c.bord.monde, q, 4))
        self.assertEqual(b.lot_lui, lot)
        self.assertEqual(b.lot_lui_t, note['debut'])
        self.assertEqual(b._lots_lui, n - 1)
        b._leurrer_lui(1)
        self.assertEqual(CM.reserve_tiers(q, v), n - 1)
        self.assertEqual(CM.lire(c, q), note)

    def test_batterie_proche_tierce_sans_phase_globale_ni_double_tir(self):
        from chantier import cadences_defense as CD
        from vaisseau.rencontres import dictionnaire
        c = bord(); q = coque(c, militarisation=100); autre = coque(c, militarisation=100)
        H.reprendre(c)
        c.vie['horloge']['seconde'] = 1
        self.assertNotEqual(H.instant(c) % CD.PROCHE_TIERS, 0)
        b = Combat3D(PartieHybride(c), dictionnaire(c.societe, c.bord.monde, q, 1))
        self.assertGreater(b._engager_proche_lui(), 0)
        fin = CD.lire(c, 'proche', q)
        self.assertGreater(fin, H.instant(c))
        self.assertEqual(b._engager_proche_lui(), 0)
        self.assertTrue(CD.prete(c, 'contre', q))
        self.assertTrue(CD.prete(c, 'proche', autre))
        d = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        qq = d.societe['coques'][q['id']]
        reprise = Combat3D(PartieHybride(d), dictionnaire(d.societe, d.bord.monde, qq, 1))
        self.assertEqual(CD.lire(d, 'proche', qq), fin)
        self.assertEqual(reprise._engager_proche_lui(), 0)
        d.jour += 1
        self.assertGreater(reprise._engager_proche_lui(), 0)
