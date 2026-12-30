"""Le lecteur lointain ne reçoit pas de défense gratuite."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import defense_route as DR, cadences_defense as CD, contre_mesures as CM
from chantier import munitions as MU, horloge as H
from chantier.carriere import Carriere
from tests import test_tirs_recus as TR
from tests import test_interceptions_monde as IM


class DefenseRoute(unittest.TestCase):
    def test_payer_une_tentative_par_missile_et_partager_cadence(self):
        c = Carriere('parole')
        with patch.object(DR, '_moyens', return_value=(None, 4, False)):
            stock = MU.etat(c)
            c.vie['munitions'] = {**stock, 'antimissiles': 1}
            avant = deepcopy(c.vie)
            self.assertAlmostEqual(DR.estimation(c, 'bord', 8, True), .25 / 8)
            self.assertEqual(c.vie, avant)
            self.assertEqual(DR.filtrer(c, 'bord', 8, True, lambda: 0.), 7)
            self.assertEqual(MU.etat(c)['antimissiles'], 0)
            self.assertFalse(CD.prete(c, 'contre'))

    def test_batterie_physique_et_macro_se_partagent_le_delai(self):
        c = IM.monde()
        s = IM.salve(c)
        with patch.object(DR, '_moyens', side_effect=lambda c, origine, prevenu:
                          (None, int(prevenu and CD.prete(c, 'contre')), False)):
            self.assertEqual(DR.filtrer(c, 'bord', 1, True, lambda: 1.), 1)
            with self.assertRaises(ValueError):
                IM.tirer(c, s)
            self.assertEqual(c.vie['munitions']['antimissiles'], 11)
            IM.temps(c, CD.CONTRE_BORD)
            IM.tirer(c, s)
            self.assertEqual(DR.filtrer(c, 'bord', 1, True, lambda: 0.), 1)
            self.assertEqual(c.vie['munitions']['antimissiles'], 10)

    def test_ecran_deja_debourse_et_salve_cachee(self):
        c = Carriere('parole')
        avant = MU.etat(c)
        self.assertEqual(DR.filtrer(c, 'bord', 3, False, lambda: 0.), 3)
        self.assertEqual(MU.etat(c), avant)
        with patch.object(CM, 'lire', return_value={'fin': H.instant(c)+1}):
            self.assertEqual(DR.filtrer(c, 'bord', 3, False, lambda: 0.), 0)
        self.assertEqual(MU.etat(c), avant)

    def test_reserve_tierce_distincte_et_sans_rechargement_magique(self):
        f = TR.Recus(); f.setUp(); c, n, q = f.c, f.n, f.q
        q['munitions'] = {'antimissiles': 1}
        avant = MU.etat(c)
        with patch.object(DR, '_moyens', side_effect=lambda c, origine, prevenu:
                          (q, 2 if prevenu and CD.prete(c, 'contre', q) else 0, False)):
            self.assertEqual(DR.filtrer(c, n['id'], 3, True, lambda: 0.), 2)
            self.assertEqual(DR.filtrer(c, n['id'], 3, True, lambda: 0.), 3)
        self.assertEqual(q['munitions']['antimissiles'], 0)
        self.assertEqual(MU.etat(c), avant)
