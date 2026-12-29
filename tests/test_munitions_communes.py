"""Une seule réserve réelle, même avec deux lecteurs et une reprise active."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from chantier import munitions as MU, tirs as TI, tirs_recus as TR
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.moteur import OrdreInvalide
from vaisseau.jeu import Jeu
from tests import test_continuations_spatiales as continuations


class MunitionsCommunes(unittest.TestCase):
    def partie(self):
        return continuations.Continuations().ouvrir()

    def test_un_tir_lointain_et_un_tir_detaille_debitent_la_meme_soute(self):
        j = self.partie(); c, b = j.c, j.b
        avant = MU.etat(c)
        n = avant['soute']['penetrant']
        self.assertGreaterEqual(n, 2)
        TI._debiter(c, 'penetrant', 1)
        b._tirer({'charge': {'penetrant': 1}, 'regime': 'froid'})
        self.assertEqual(MU.etat(c)['soute']['penetrant'], n - 2)
        self.assertEqual(MU.etat(c)['missiles'], avant['missiles'] - 2)
        self.assertEqual(b.stocks['missiles'], MU.etat(c)['missiles'])
        self.assertEqual(len(b.salves), 1)

    def test_refus_et_relecture_ne_recreditent_rien(self):
        j = self.partie(); c, b = j.c, j.b
        n = MU.etat(c)['soute']['penetrant']
        TI._debiter(c, 'penetrant', n)
        avant = deepcopy(c.vie['munitions'])
        with self.assertRaises(OrdreInvalide):
            b._tirer({'charge': {'penetrant': 1}})
        b.tableau(); b._stocks_reels(); b._synchroniser_bord()
        self.assertEqual(c.vie['munitions'], avant)
        self.assertEqual(b.soute.get('penetrant', 0), 0)
        self.assertEqual(b.sim.stock('missile:penetrant'), 0)

    def test_apres_echeance_et_reprise_le_cache_ne_fait_pas_autorite(self):
        j = self.partie(); c, b = j.c, j.b
        MU.debiter(c, 'leurres', 1)
        MU.debiter(c, 'antimissiles', 1)
        avant = deepcopy(c.vie['munitions'])
        self.assertNotEqual(b.stocks['leurres'], avant['leurres'])
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertEqual(r.b.stocks['leurres'], avant['leurres'])
        self.assertEqual(r.b.stocks['antimissiles'], avant['antimissiles'])
        for jeu in (j, r):
            jeu.b._stocks_reels()
            self.assertEqual(jeu.c.vie['munitions'], avant)
            self.assertEqual(jeu.b.sim.stock('leurres'), avant['leurres'])
            jeu.b.rendre()
            self.assertIsNone(jeu.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
            self.assertEqual(jeu.c.vie['munitions'], avant)

    def test_un_debit_invalide_ne_modifie_pas_le_magasin(self):
        c = self.partie().c; avant = deepcopy(c.vie['munitions'])
        for genre, n, lots in [('missiles', 1, {'inconnu': 1}), ('missiles', -1, None),
                               ('leurres', 1, {'penetrant': 1}), ('missiles', 2, {'penetrant': 1})]:
            with self.subTest(genre=genre, n=n, lots=lots), self.assertRaises(Interdit):
                MU.debiter(c, genre, n, lots)
            self.assertEqual(c.vie['munitions'], avant)

    def test_les_pertes_de_capacite_ne_transforment_pas_la_charge(self):
        c = self.partie().c
        avant = deepcopy(c.vie['munitions']); total = avant['missiles']
        self.assertGreater(total, 1)
        with patch.object(MU, 'places', return_value={**{k: avant[k] for k in MU.GENRES}, 'missiles': total - 1}):
            r = MU.constater(c)
        self.assertEqual(r['missiles'], total - 1)
        self.assertEqual(sum(r['soute'].values()), r['missiles'])
        self.assertTrue(all(n <= avant['soute'][k] for k,n in r['soute'].items()))
        self.assertEqual(MU.etat(c), r, 'une réparation ne rend pas les missiles perdus')

    def test_defense_lointaine_et_vue_ne_retablissent_pas_le_stock(self):
        j = self.partie(); c, b = j.c, j.b
        avant = deepcopy(c.vie['munitions'])
        TR._depenser(c, {'nombre': 2})
        apres = deepcopy(c.vie['munitions'])
        self.assertEqual(apres['soute'], avant['soute'])
        for k, type_ in [('antimissiles', 'antimissile'), ('leurres', 'lance_leurres')]:
            self.assertEqual(apres[k], max(0, avant[k] - (2 if c.vaisseau.nombre(type_) else 0)))
        b._stocks_reels()
        self.assertEqual(c.vie['munitions'], apres)


if __name__ == '__main__':
    unittest.main()
