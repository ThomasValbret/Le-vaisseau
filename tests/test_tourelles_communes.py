"""Les emplacements, les dates et les refus appartiennent aux vrais objets."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import bord3d as B3, horloge as H, quarts as Q, tourelles as TU
from chantier.carriere import Carriere
from vaisseau.combat3d import Combat3D
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.rencontres import dictionnaire
from .test_coques import coque
from . import test_impacts_monde as IM


def bord():
    c = Carriere('parole')
    Q.activer(c)
    B3.ouvrir(c)
    return c


class MonturesCommunes(unittest.TestCase):
    def test_le_monde_reserve_une_monture_sans_bataille(self):
        c = bord()
        cles = tuple(TU.supports_bord(c))
        self.assertTrue(cles)
        self.assertTrue(TU.engager(c, cles, 17))
        fin = H.instant(c) + 17
        self.assertEqual(TU.lire(TU.supports_bord(c), cles)[1], fin)
        avant = c.exporter()
        self.assertFalse(TU.engager(c, cles, 17))
        self.assertEqual(c.exporter(), avant)
        b = Combat3D(PartieHybride(c), 'chasseur')
        self.assertEqual(b.montures[0]['pret'], fin)
        # Le temps du monde suffit ; aucune scène ne recharge les armes.
        c.jour += 1
        self.assertTrue(TU.engager(c, cles, 17))
        b._actualiser_montures()
        self.assertEqual(b.montures[0]['pret'], H.instant(c) + 17)

    def test_tir_effectif_refus_et_reprise_de_la_coque(self):
        c = bord()
        b = Combat3D(PartieHybride(c), 'chasseur')
        x = b.montures[0]
        x['emploi'] = 'attaque'
        self.assertFalse(b._engager_monture(x, 12))  # pas de pupitre de tir tenu
        self.assertEqual(TU.lire(TU.supports_bord(c), b._supports_montures[0])[1], 0)
        with patch.object(b, 'vide', return_value=False), patch.object(b, 'distance', return_value=1), \
             patch.object(b, '_chance_monture', return_value=900), patch.object(b, '_reussit', return_value=False):
            b._tirer_montures()
            self.assertEqual(b.tirs, 1)
            b._tirer_montures()
            self.assertEqual(b.tirs, 1)
        fin = x['pret']
        self.assertGreater(fin, H.instant(c))
        d = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        nouveau = Combat3D(PartieHybride(d), 'chasseur')
        self.assertEqual(nouveau.montures[0]['pret'], fin)
        self.assertNotIn(TU.CLE, repr(d.vaisseau.exporter().get('echeances_armes', {})))
        self.assertFalse(any('echeances_armes' in t for t in d.vaisseau.exporter()['tuiles']))

    def test_armurerie_et_tactique_meme_implantation_meme_en_panne(self):
        c = bord()
        j = Jeu(carriere=c)
        n = len(TU.supports_bord(c))
        self.assertGreater(n, 0)
        avant = j._vitrine_armes()['montees']
        for x in TU.supports_bord(c).values():
            if isinstance(x['support'], dict):
                x['support']['etat'] = 0
            else:
                x['support'].etat = 0
        B3.projeter_degats(c)
        self.assertEqual(j._vitrine_armes()['montees'], avant)
        b = Combat3D(PartieHybride(c), 'chasseur')
        self.assertEqual([x['type'] for x in b.montures], avant)
        self.assertTrue(all(x['etat'] == 0 for x in b.montures))

    def test_defense_et_attaque_partagent_le_delai(self):
        from vaisseau.espace import Salve
        c = bord()
        b = Combat3D(PartieHybride(c), 'chasseur')
        x = b.montures[0]
        x['emploi'] = 'defense'
        self.assertGreater(b.arme(x)['defense'], 0)
        salve = Salve('essai', 'ennemi', b.nous, {'penetrant': 1}, 'croisiere', 900, 1)
        salve.x += 1
        b.salves.append(salve)
        with patch.object(b, 'vide', return_value=False), patch.object(b, 'vue', return_value=True), \
             patch.object(b, '_reussit', return_value=False):
            b._tirer_montures()
        fin = x['pret']
        self.assertGreater(fin, H.instant(c))
        x['emploi'] = 'attaque'
        self.assertFalse(b._engager_monture(x, 12))
        self.assertEqual(x['pret'], fin)

    def test_autorisation_ne_suit_pas_un_changement_de_cible(self):
        from . import test_adversaires as AD
        b = AD.bataille('suiveur', 'chasseur')
        e, f, g = b.adversaires
        b.forcer('tir', {'monture': 0, 'emploi': 'attaque', 'contre': f.id})
        x = b.montures[0]
        self.assertTrue(b._choix_monture(x, f))
        self.assertFalse(b._choix_monture(x, e))
        b._appliquer('tir', {'monture': 0, 'contre': g.id})
        self.assertFalse(b._choix_monture(x, g))

    def test_panne_reparation_et_degats_sans_double_debit(self):
        c = bord()
        b = Combat3D(PartieHybride(c), 'chasseur')
        x = b.montures[0]; cles = b._supports_montures[0]
        self.assertTrue(TU.engager(c, cles, 12))
        fin = H.instant(c) + 12
        support = TU.supports_bord(c)[cles[0]]
        machine = support['machine']
        ancien = machine.service
        machine.service = 0.
        b._actualiser_montures()
        self.assertEqual(x['etat'], 0)
        self.assertEqual(x['pret'], fin)
        self.assertFalse(TU.engager(c, cles, 12))
        machine.service = ancien
        b._endommager_monture(x, 500)
        self.assertEqual(machine.objet.etat, 500)
        self.assertEqual(support['support']['etat'], 500)
        B3.projeter_degats(c)
        self.assertEqual(machine.objet.etat, 500)
        self.assertEqual(TU.lire(TU.supports_bord(c), cles)[1], fin)
        # Une réparation réelle rend le service, sans effacer l'échéance.
        support['support']['etat'] = 1000
        B3.projeter_degats(c)
        c.bord3d.alimenter()
        b._actualiser_montures()
        self.assertEqual(x['etat'], 1000)
        self.assertEqual(x['pret'], fin)

    def test_plusieurs_emplacements_et_remplacement(self):
        from vaisseau.arsenal import CANONS, places
        modele = next(k for k in CANONS if places(k) > 1)
        n = places(modele)
        supports = {str(i): {'support': {}, 'etat': 1000, 'machine': None} for i in range(n)}
        (g,) = TU.repartir([modele], supports)
        self.assertEqual(set(g), set(supports))
        TU.inscrire(supports, g, 25)
        supports[g[-1]]['etat'] = 0
        self.assertEqual(TU.lire(supports, g), (0, 25))
        # Un remplacement est un nouvel exemplaire ; les autres supports
        # gardent leur historique. Une place manquante bloque toute la monture.
        supports[g[-1]] = {'support': {}, 'etat': 1000, 'machine': None}
        self.assertEqual(TU.lire(supports, g), (1000, 25))
        del supports[g[-1]]
        self.assertEqual(TU.lire(supports, g)[0], 0)

    def test_migration_et_reprise_active(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        cles = b._supports_montures[0]
        del b._montures_communes
        b.montures[0]['pret'] = H.instant(c) + 19
        r = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        fin = b.montures[0]['pret']
        self.assertEqual(TU.lire(TU.supports_bord(r.c), cles)[1], fin)
        self.assertEqual(r.b.montures[0]['pret'], fin)
        r2 = Jeu(carriere=Carriere.importer(json.loads(json.dumps(r.c.exporter()))))
        self.assertEqual(r2.b.montures[0]['pret'], fin)

    def test_coque_tierce_retrouve_ses_dates_apres_nouveau_calcul(self):
        c = bord()
        q = coque(c, militarisation=80)
        d = dictionnaire(c.societe, c.bord.monde, q, 1)
        b = Combat3D(PartieHybride(c), d)
        self.assertTrue(b.montures_lui)
        x = b.montures_lui[0]
        groupe = b.f['montures_supports'][0]
        self.assertTrue(b._engager_monture_lui(x, 23))
        fin = H.instant(c) + 23
        self.assertEqual(TU.date_tiers(q, groupe), fin)
        autre = Combat3D(PartieHybride(c), dictionnaire(c.societe, c.bord.monde, q, 1))
        self.assertEqual(autre.montures_lui[0]['pret'], fin)
        self.assertFalse(autre._engager_monture_lui(autre.montures_lui[0], 23))
        d2 = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        self.assertEqual(TU.date_tiers(d2.societe['coques'][q['id']], groupe), fin)
        # Une véritable refonte est une nouvelle configuration matérielle.
        q['refonte'] += 1
        self.assertEqual(TU.date_tiers(q, groupe), 0)
        self.assertFalse(autre._engager_monture_lui(autre.montures_lui[0], 23))
        del c.societe['coques'][q['id']]
        self.assertFalse(autre._engager_monture_lui(autre.montures_lui[0], 23))


if __name__ == '__main__':
    unittest.main()
