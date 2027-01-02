"""À quai, consulter la réserve ne suppose pas de pouvoir armer un exercice."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chantier import bord3d, munitions as MU, sante
from vaisseau.jeu import Jeu
from vaisseau.sauvegarde import SauvegardeIllisible, equiper


class ReprisePort(unittest.TestCase):
    def test_sans_equipage_ni_commandement(self):
        self._reprendre(respirable=False)

    def test_le_chargement_ne_prend_pas_la_place_de_la_releve(self):
        self._reprendre(respirable=True)

    def _reprendre(self, *, respirable):
        j = Jeu()
        for nom in list(j.c.equipage):
            j.c.mourir(nom)
        titulaire = j.c.capitaine["personne_id"]
        nom = j.c.capitaine["nom"]
        if respirable:
            # La relève éventuelle appartient au monde, jamais à la lecture du fichier.
            sante.declarer_deces(j.c, nom, "essai de reprise")
        else:
            for case in j.c.bord3d.gaz:
                j.c.bord3d.gaz[case] = (0.0, 0.0, 0.0)
            bord3d.synchroniser(j.c)
            j.c.mourir()
        self.assertEqual(any(j.c.bord3d.respirable(k) for k in j.c.bord3d.gaz), respirable)
        self.assertEqual(j.c.capitaine["personne_id"], titulaire)
        self.assertFalse(j.c.equipage)
        self.assertFalse(j.commandement_disponible)
        with self.assertRaises(SauvegardeIllisible):
            equiper(j.c.exporter(avec_activite=False))

        avant = MU.etat(j.c)
        e = j.etat()
        self.assertEqual(e["port"]["armement"]["total"], avant["missiles"])
        self.assertEqual(MU.etat(j.c), avant)
        with TemporaryDirectory() as dossier:
            f = Path(dossier) / "partie-port.json"
            self.assertIsNone(j.agir({"type": "sauver", "fichier": str(f)})["refus"])
            reprise = Jeu(f)
            self.assertEqual(reprise.etat()["instant"], e["instant"])
            self.assertFalse(reprise.c.equipage)
            self.assertEqual(reprise.c.capitaine["personne_id"], titulaire)
            self.assertFalse(reprise.commandement_disponible)
            self.assertEqual(MU.etat(reprise.c), avant)
            self.assertTrue(reprise.agir({"type": "armement", "soute": {}})["refus"])
            suite = reprise.agir({"type": "temps", "secondes": 60})
            self.assertIsNone(suite["refus"])
            self.assertEqual(suite["instant"], e["instant"] + 60)
            if not respirable:
                self.assertFalse(suite["commandement_disponible"])
                self.assertEqual(reprise.c.capitaine["personne_id"], titulaire)
            elif suite["commandement_disponible"]:
                self.assertNotEqual(reprise.c.capitaine["personne_id"], titulaire)
                self.assertIn(reprise.c.capitaine["nom"], reprise.c.vie["quarts"]["gens"])
                self.assertTrue(sante.corps(reprise.c, nom)["decede"])

    def test_reserve_entamee_avec_equipage(self):
        j = Jeu()
        nombre = MU.etat(j.c)["missiles"]
        self.assertGreater(nombre, 0)
        MU.debiter(j.c, "missiles", 1)
        avant = MU.etat(j.c)
        self.assertEqual(avant["missiles"], nombre - 1)
        self.assertEqual(equiper(j.c.exporter(avec_activite=False))[1]["missiles"], nombre - 1)
        self.assertEqual(j.etat()["port"]["armement"]["total"], nombre - 1)
        self.assertEqual(MU.etat(j.c), avant)
