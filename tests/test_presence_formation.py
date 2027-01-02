"""Une démonstration met en présence deux personnes, y compris après reprise."""
import unittest

from chantier import biographies, bord3d, horloge, sante, vie
from tests.test_stabilisation_quai import reprendre
from tests.test_transmission_metier import recus
from vaisseau.jeu import Jeu


class PresenceFormation(unittest.TestCase):
    sas = (2, 1, 5)
    face = (2, 2, 5)

    @classmethod
    def setUpClass(cls):
        c = Jeu(graine="parole").c
        # Isoler le binôme sans changer les compétences ni les cas étudiés.
        for n in ("Idriss", "Lin"):
            sante.corps(c, n)["hors_bord"] = True
        cls.placer(c, "Maud", cls.sas)
        cls.placer(c, "Jun", cls.face)
        cls.source = c

    @staticmethod
    def placer(c, nom, case):
        c.vie["quarts"]["gens"][nom].update(case=list(c.cases_chantier[case]), chemin=[], trace=[])
        bord3d._replacer_gens(c)

    def verifier(self, c, attendu, maitre="Maud"):
        date = horloge.instant(c)
        porte = c.bord3d.portes[self.sas]
        niveau = c.equipage["Jun"]["competence"]
        liens = dict(c.vie["liens"])
        vie._former(c)
        if attendu:
            self.assertGreater(c.equipage["Jun"]["competence"], niveau)
            cle = vie._cle(maitre, "Jun")
            self.assertGreater(c.vie["liens"][cle], liens.get(cle, 0))
            recu, = recus(c, "Jun")
            self.assertEqual(recu["donnees"]["auteur"], c.equipage[maitre]["personne_id"])
        else:
            self.assertEqual(c.equipage["Jun"]["competence"], niveau)
            self.assertEqual(c.vie["liens"], liens)
            self.assertFalse(recus(c, "Jun"))
        self.assertEqual(c.bord3d.portes[self.sas], porte)
        self.assertEqual(horloge.instant(c), date)

    def test_face_libre_ou_sas_ferme_et_reprise(self):
        for ouvert in (False, True):
            c = reprendre(self.source)
            if ouvert:
                c.bord3d.porte(self.sas, True)
            for recharge, partie in ((False, c), (True, reprendre(c))):
                with self.subTest(ouvert=ouvert, reprise=recharge):
                    self.verifier(partie, ouvert)

    def test_meme_cellule_du_sas_ferme(self):
        c = reprendre(self.source)
        self.placer(c, "Jun", self.sas)
        self.verifier(c, True)

    def test_une_adresse_residuelle_ne_suffit_pas(self):
        for n in ("Maud", "Jun"):
            for cause in ("hors_bord", "decede"):
                with self.subTest(n=n, cause=cause):
                    c = reprendre(self.source)
                    self.placer(c, "Jun", self.sas)
                    sante.corps(c, n)[cause] = True
                    self.verifier(c, False)

    def test_la_personne_la_plus_qualifiee_ne_bloque_pas_un_autre_binome(self):
        c = reprendre(self.source)
        sante.corps(c, "Idriss")["hors_bord"] = False
        self.placer(c, "Idriss", self.face)
        self.verifier(c, True, "Idriss")
        self.assertNotIn(vie._cle("Maud", "Jun"), c.vie["liens"])

    def test_deux_adresses_ne_creent_pas_un_second_participant(self):
        c = reprendre(self.source)
        self.placer(c, "Jun", self.sas)
        c.equipage["Jun"]["personne_id"] = c.equipage["Maud"]["personne_id"]
        self.verifier(c, False)

    def test_le_recit_oral_suit_la_portee_de_la_demonstration(self):
        c = reprendre(self.source)
        biographies.transmettre_exercice(c, "Maud", "Jun")
        self.assertFalse(recus(c, "Jun"))
        c.bord3d.porte(self.sas, True)
        biographies.transmettre_exercice(c, "Maud", "Jun")
        self.assertTrue(recus(c, "Jun"))
