"""Coût physique d'un même ordre, quelle que soit la découpe des appels."""
import json
import unittest
from unittest.mock import patch

from chantier.simulation3d import Simulation3D
from chantier.spatial3d import Objet, Vol3D, ZERO
from tests.test_simulation3d import plan


def banc(poussee=90):
    case = (0, 0, 0)
    sim = Simulation3D(plan(case), Vol3D(1000, {'essai': 1000}))
    moteur = Objet('Moteur', (1, 0, 0), 0, 'renforce', 'extension', 1,
                   capacites={'lieu': 'exterieur', 'vide': True, 'poussee': poussee,
                              'ejection': 100, 'carburant': 'essai'})
    sim.poser(case, moteur)
    sim.tenir((2., 0, 0))
    return sim


def reprendre(sim):
    return Simulation3D.importer(json.loads(json.dumps(sim.exporter(), allow_nan=False)))


class PariteTuyeres(unittest.TestCase):
    def test_ordre_long_et_gaz_manuels(self):
        for mode in ('auto', 'manuel'):
            with self.subTest(mode=mode):
                sim = banc()
                if mode == 'auto':
                    sim.tenir((2., 0, 0), pas=60)
                else:
                    moteur = sim.vol.propulseurs[0]
                    sim.manuel(moteur.source, .4, moteur.axe)
                sim.pas_max = 1.
                autre = reprendre(sim)
                autre.pas_max = .25
                sim.avancer(1)
                autre.avancer(1)
                self.assertLess(sim.vol.ergols['essai'], 1000)
                self.assertEqual(sim.vol.exporter(), autre.vol.exporter())

    def test_reprise_entre_deux_petites_corrections(self):
        sim = banc()
        sim.pas_max = 1.
        autre = reprendre(sim)
        autre.pas_max = .25
        for seconde in range(6):
            if seconde == 3:
                autre = reprendre(autre)
            for pilote in (sim, autre):
                pilote.tenir((.005, 0, 0))
                pilote.avancer(1)
            self.assertEqual(sim.vol.exporter(), autre.vol.exporter())

    def test_commande_en_cours_et_renouvellement(self):
        # La masse diminue. Recalculer les gaz à chaque appel changerait le débit.
        for poussee in (90, .01):
            continu = banc(poussee)
            continu.pas_max = 1.
            fin = continu.horizon
            continu.avancer(fin + 1)
            for recharger in (False, True):
                with self.subTest(poussee=poussee, reprise=recharger):
                    sim = banc(poussee)
                    sim.pas_max = .25
                    sim.avancer(.25)
                    debit = sim.vol.propulseurs[0].debit()
                    self.assertGreater(debit, 0)
                    if recharger:
                        sim = reprendre(sim)
                    for _ in range(int(fin * 4) - 1):
                        sim.avancer(.25)
                    self.assertAlmostEqual(sim.vol.ergols['essai'], 1000 - fin * debit)
                    sim.avancer(1)
                    if poussee == 90:
                        self.assertLess(sim.vol.propulseurs[0].debit(), debit)
                    self.assertEqual(sim.vol.exporter(), continu.vol.exporter())

    def test_coupure_physique_meme_sous_commande(self):
        sim = banc()
        sim.avancer(.25)
        moteur = sim.vol.propulseurs[0]
        solde = sim.vol.ergols['essai']
        self.assertLess(solde, 1000)
        sim.eteints = {moteur.source}
        sim.avancer(.25)
        self.assertEqual(sim.vol.acceleration, ZERO)
        self.assertEqual(sim.vol.ergols['essai'], solde)
        # L'arrêt physique n'efface pas la demande du pilote lors d'une reprise.
        sim = reprendre(sim)
        sim.eteints = set()
        sim.avancer(.25)
        self.assertEqual(sim.vol.propulseurs[0].debit(), moteur.debit())
        sim.vol.ergols['essai'] = 0
        sim.avancer(.25)
        self.assertEqual(sim.vol.acceleration, ZERO)
        self.assertEqual(sim.vol.ergols['essai'], 0)

    def test_ordre_remplace_sans_attendre_le_terme(self):
        for ordre in ('auto', 'manuel', 'arret'):
            with self.subTest(ordre=ordre):
                sim = banc()
                sim.avancer(.25)
                solde = sim.vol.ergols['essai']
                moteur = sim.vol.propulseurs[0]
                if ordre == 'auto':
                    sim.tenir(ZERO)
                elif ordre == 'manuel':
                    sim.manuel(moteur.source, 0., moteur.axe)
                else:
                    sim.arreter()
                sim.avancer(.25)
                self.assertEqual(sim.vol.ergols['essai'], solde)
                self.assertEqual(sim.vol.acceleration, ZERO)

    def test_ancienne_sauvegarde_et_pas_refuse(self):
        sim = banc()
        sim.avancer(.25)
        donnees = sim.exporter()
        donnees['marche'].pop('tenue_tuyeres', None)
        ancien = Simulation3D.importer(donnees)
        ancien.avancer(.25)
        self.assertGreater(ancien.vol.acceleration[0], 0)
        # Un refus au terme de la manœuvre ne consomme ni l'ordre ni le stock.
        temoin = reprendre(sim)
        with patch.object(sim, '_alerter', side_effect=ValueError('pas refusé')):
            with self.assertRaisesRegex(ValueError, 'pas refusé'):
                sim.avancer(sim.horizon - .25)
        for s in (sim, temoin):
            s.avancer(s.horizon - .25)
        self.assertEqual(sim.vol.exporter(), temoin.vol.exporter())
