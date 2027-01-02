"""Un ordre d'équipement ne dit ni où se trouve le matériel, ni si le geste a réussi."""
import unittest

from chantier.spatial3d import AXES, NOMS_AXES
from vaisseau.jeu import dire_ordre


class Appuis(unittest.TestCase):
    def test_gestes_opposes_dans_la_file(self):
        cas = [
            ({"action": "attacher", "protection": ""}, "se détacher"),
            ({"action": "attacher", "protection": "fauteuil"}, "s’attacher au fauteuil"),
            ({"action": "attacher", "protection": "caisson"}, "entrer dans le caisson"),
            ({"action": "bottes", "porter": False}, "retirer les bottes magnétiques"),
            ({"action": "bottes", "porter": True}, "mettre les bottes magnétiques"),
        ]
        for ordre, attendu in cas:
            with self.subTest(ordre=ordre):
                self.assertEqual(dire_ordre(dict(quoi="equipement", **ordre)), attendu)

    def test_orientation_reprise_du_json(self):
        for face, nom in zip(AXES, NOMS_AXES, strict=True):
            with self.subTest(face=face):
                ordre = dict(quoi="equipement", action="orienter", face=list(face))
                self.assertEqual(dire_ordre(ordre), f"orienter les pieds · {nom}")

    def test_version_incomplete_sans_sens_invente(self):
        for action in ("attacher", "bottes", "orienter"):
            with self.subTest(action=action):
                self.assertEqual(dire_ordre(dict(quoi="equipement", action=action)),
                                 "geste d’équipement non précisé")
