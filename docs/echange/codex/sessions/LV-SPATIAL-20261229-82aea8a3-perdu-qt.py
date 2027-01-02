"""Recette Qt externe de la défaite et du vol autonome.

La scène est fournie par la version testée. Les assertions sont celles de
a84648156adf6a9145d418c7dd807c3d451baa14. Chaque sauvegarde a un nom
propre pour respecter le refus de remplacer une sauvegarde existante.
Lancer avec PYTHONPATH à la racine du jeu et QT_QPA_PLATFORM=offscreen.
"""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chantier import horloge as H
from tests import test_drones_monde
from vaisseau.jeu import Jeu


class PerduQt(unittest.TestCase):
    situation = test_drones_monde.DronesMonde.situation

    def test_defaite_independante_de_la_vue_et_de_la_reprise_qt(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError as e:
            if e.name != 'PySide6':
                raise
            self.skipTest('installer requirements-desktop.txt pour tester Qt')
        from vaisseau.desktop import Fenetre

        app = QApplication.instance() or QApplication([])
        j, _, _, drone = self.situation()
        ident = drone['id']

        def sauvegarder(fenetre, fichier):
            fenetre.agir({'type': 'sauver', 'fichier': str(fichier)})
            self.assertIsNone(fenetre.e['refus'])

        def charger(fenetre, fichier, tactique):
            fenetre.agir({'type': 'partie', 'faire': 'reprendre', 'fichier': str(fichier)})
            self.assertIsNone(fenetre.e['refus'])
            if tactique:
                fenetre.voir_tactique()
            else:
                fenetre.voir_interieur()
            self.assertEqual(fenetre.toile.genre, 'bataille' if tactique else 'bord')

        def relever(fenetre):
            c = fenetre.jeu.c
            return (H.instant(c), deepcopy(c.vie['drones'][ident]),
                    c.vie.get('generation_coque', 0), set(c.vie['quarts']['gens']))

        reference = None
        with TemporaryDirectory() as dossier, patch(
            'vaisseau.desktop.QMessageBox.warning', side_effect=AssertionError('Avertissement Qt')
        ):
            depart = Path(dossier) / 'depart.json'
            self.assertIsNone(j.agir({'type': 'sauver', 'fichier': str(depart)})['refus'])
            for tactique in (False, True):
                for sauvegarde in ('aucune', 'avant', 'après'):
                    reprise = Path(dossier) / f'reprise-{int(tactique)}-{sauvegarde}.json'
                    with self.subTest(tactique=tactique, sauvegarde=sauvegarde):
                        fenetre = Fenetre(jeu=Jeu(accueil=True))
                        try:
                            charger(fenetre, depart, tactique)
                            for module in ('reacteur', 'passerelle'):
                                fenetre.jeu.b._porter_module(module, 1000, 'Essai de défaite')
                            if sauvegarde == 'avant':
                                sauvegarder(fenetre, reprise)
                                charger(fenetre, reprise, tactique)
                            fenetre.pas(1)
                            self.assertIsNone(fenetre.e['refus'])
                            self.assertEqual(fenetre.jeu.b.fin, 'perdu')
                            instant, au_perdu, coque, equipage = relever(fenetre)
                            if sauvegarde == 'après':
                                sauvegarder(fenetre, reprise)
                                charger(fenetre, reprise, tactique)
                                self.assertEqual(relever(fenetre), (instant, au_perdu, coque, equipage))
                            parcours = []
                            position = au_perdu['position']
                            for delai in range(1, 4):
                                fenetre.pas(1)
                                self.assertIsNone(fenetre.e['refus'])
                                date, fiche, coque_actuelle, equipage_actuel = relever(fenetre)
                                self.assertEqual((date, fiche['instant_vol']), (instant + delai,) * 2)
                                self.assertIsNone(fenetre.jeu.b)
                                self.assertEqual(fenetre.e['mode'], 'bord')
                                self.assertEqual((coque_actuelle, equipage_actuel), (coque, equipage))
                                self.assertTrue(fiche['vol_autonome'])
                                self.assertEqual(fiche['statut'], 'déployé')
                                for champ in ('id', 'mission', 'reserve', 'coque_vol'):
                                    self.assertEqual(fiche[champ], au_perdu[champ], champ)
                                self.assertEqual(fiche.get('piste_retour'), au_perdu.get('piste_retour'))
                                self.assertNotEqual(fiche['position'], position)
                                position = fiche['position']
                                parcours.append(fiche)
                            if reference is None:
                                reference = parcours
                            self.assertEqual(parcours, reference)
                        finally:
                            fenetre.close()
                            app.processEvents()


if __name__ == '__main__':
    unittest.main(verbosity=2)
