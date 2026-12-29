"""Une histoire ne change pas implicitement de pilote temporel."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from chantier.carriere import Carriere
from chantier import quarts as Q, vie as V


class ConsignesHistoriques(unittest.TestCase):
    def demande(self):
        return {'quarts_bord': {'noms': ['Maud', 'Solène'], 'ensemble': False}}

    def test_decision_ne_cree_pas_un_temps_continu(self):
        c = Carriere()
        jour = c.jour
        V.appliquer_quarts(c, self.demande())
        self.assertFalse(Q.actif(c))
        self.assertIsNone(getattr(c, 'bord3d', None))
        self.assertEqual(c.jour, jour)

    def test_decision_preserve_identite_export_import(self):
        c = Carriere()
        V.appliquer_quarts(c, self.demande())
        sauvegarde = c.exporter()
        self.assertEqual(Carriere.importer(sauvegarde).exporter(), sauvegarde)

    def test_intention_est_reprise_une_seule_fois_a_activation_explicite(self):
        c = Carriere()
        V.appliquer_quarts(c, self.demande())
        c = Carriere.importer(c.exporter())
        with patch.object(Q, 'verifier_canal', return_value=('messager', 5)):
            q = Q.activer(c)
            messages = deepcopy(q['gens']['Solène']['messages'])
            Q.activer(c)
        self.assertEqual(len(messages), 1)
        self.assertEqual(q['gens']['Solène']['messages'], messages)
        self.assertEqual(q['gens']['Solène']['quart'], 'matin')
        Q._recevoir(c, 'Solène', q['gens']['Solène']['messages'].pop()['ordre'], False)
        self.assertNotEqual(q['gens']['Solène']['quart'], 'matin')
        self.assertNotIn('consignes_quart', c.vie)

    def test_une_reponse_n_interrompt_pas_la_mission_historique(self):
        c = Carriere()
        c.vie['affaires'] = [{'type': 'dispute', 'noms': ['Maud', 'Solène'], 'tache': 'coque'}]
        etape = V.etape(c)
        c.mission = {'contenu': {'id': 'libre', 'etapes': [etape]}, 'etape': 0, 'duree': 2, 'jours': 0}
        with patch.object(c, '_avancer'):
            c.choisir(2)
        self.assertFalse(Q.actif(c))
        self.assertEqual(len(c.vie['consignes_quart']), 1)

    def test_destinataire_parti_ne_revient_pas_lors_de_la_reprise(self):
        c = Carriere()
        V.appliquer_quarts(c, self.demande())
        c.equipage.pop('Solène')
        q = Q.activer(c)
        self.assertNotIn('Solène', q['gens'])
        self.assertNotIn('consignes_quart', c.vie)


if __name__ == '__main__':
    unittest.main()
