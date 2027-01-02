"""Le démarrage et la poursuite du soin exigent un contact physique."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from chantier import bord3d, medecine_bord as MB, sante
from vaisseau.jeu import Jeu


SAS = (2, 1, 5)
FACE = (2, 2, 5)


class ContactClinique(unittest.TestCase):
    def setUp(self):
        self.jeu = Jeu(graine="0")
        self.c = self.jeu.c
        self.assertFalse(self.c.bord3d.portes[SAS])
        self.placer("Lin", SAS)
        self.placer("Awa", FACE)
        self.ordre = {"quoi": "soigner", "cible": "Lin", "reste": 60}
        self.c.vie["quarts"]["gens"]["Awa"]["ordre"] = self.ordre
        # Isoler la portée du geste : l'appareil reste disponible côté patient.
        self.enterContext(patch.object(MB, "_appareils", return_value=["3d:temoin"]))

    def placer(self, nom, case):
        self.c.vie["quarts"]["gens"][nom].update(
            case=list(self.c.cases_chantier[case]), chemin=[], trace=[])
        bord3d._replacer_gens(self.c)

    def commencer(self):
        return MB.procedure(self.c, "ventilation_medicale", "Lin", "Awa",
                            "installation_respiratoire", 800)

    def test_refus_sans_reservation_puis_meme_case(self):
        self.assertIsNone(self.commencer())
        self.assertFalse(self.c.vie.get("medical_appareils"))
        self.placer("Awa", SAS)
        self.assertIsNotNone(self.commencer())

    def test_ouverture_puis_fermeture_pendant_le_soin(self):
        self.c.bord3d.porte(SAS, True)
        uid = self.commencer()
        self.assertIsNotNone(uid)
        self.ordre["procedure"] = uid
        MB.actualiser(self.c)
        self.assertEqual(MB.en_cours(self.c, "Awa"), uid)
        self.c.bord3d.porte(SAS, False)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "geste.json"
            self.assertFalse(self.jeu.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
            for reprise, c in ((False, self.c), (True, Jeu(fichier).c)):
                with self.subTest(reprise=reprise):
                    self.assertFalse(c.bord3d.portes[SAS])
                    self.assertEqual(MB.en_cours(c, "Awa"), uid)
                    MB.actualiser(c)
                    self.assertNotIn(uid, c.vie["medical_appareils"])
                    ordre = c.vie["quarts"]["gens"]["Awa"]["ordre"]
                    self.assertEqual(ordre["issue_procedure"], "interrompue")
                    c.bord3d.porte(SAS, True)
                    MB.actualiser(c)
                    self.assertIsNone(MB.en_cours(c, "Awa"))
                    suivi = sante.corps(c, "Lin")["suivi_medical"]["procedures"]
                    self.assertEqual([t["etat"] for t in suivi], ["interrompue"])

    def test_patient_absent_malgre_son_ancienne_position(self):
        self.c.bord3d.porte(SAS, True)
        sante.corps(self.c, "Lin")["hors_bord"] = True
        self.assertFalse(MB._ensemble(self.c, "Lin", "Awa"))
        self.assertIsNone(self.commencer())
