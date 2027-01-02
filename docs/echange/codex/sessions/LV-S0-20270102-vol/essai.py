from dataclasses import replace
import json
import unittest
from alerte import Avis, H6, borne, a_signaler

a = Avis("freinage-7", "ordre-a", H6 + 100, 18, "p1")


class Seuil(unittest.TestCase):
    def test_longue_et_reprise_libre(self):
        self.assertEqual(borne(20, 172800, "p1", [a], set()), 80)
        self.assertFalse(a_signaler(95, "p1", [a], set()))
        self.assertEqual(borne(95, 10, "p1", [a], set()), 5)
        cles = a_signaler(100, "p1", [a], set())
        self.assertEqual(cles, {a.cle})
        signales = {tuple(c) for c in json.loads(json.dumps(list(cles)))}
        self.assertEqual(borne(100, 1800, "p1", [a], signales), 1800)
        self.assertFalse(a_signaler(101, "p1", [a], signales))

    def test_reception_tardive_et_destinataire(self):
        tardif = replace(a, recu=125)
        self.assertEqual(borne(100, 25, "p1", [tardif], set()), 25)
        self.assertEqual(borne(125, 1000, "p1", [tardif], set()), 0)
        self.assertFalse(a_signaler(125, "p2", [tardif], set()))
        self.assertFalse(a_signaler(125, "p1", [], set()))
        self.assertFalse(a_signaler(a.manoeuvre, "p1", [tardif], set()))

    def test_avance_longue_interceptee_par_une_remise_tardive(self):
        debut, demande, remise = 20, 172800, 125
        # Aucun message futur dans la connaissance du destinataire.
        joue = borne(debut, demande, "p1", [], set(), prochaine_remise=remise)
        self.assertEqual(joue, 105)
        self.assertFalse(a_signaler(debut + joue, "p1", [], set()))
        tardif = replace(a, recu=remise)
        reste = demande - joue
        self.assertEqual(borne(remise, reste, "p1", [tardif], set()), 0)
        cles = a_signaler(remise, "p1", [tardif], set())
        self.assertEqual(cles, {tardif.cle})
        self.assertEqual(borne(remise, reste, "p1", [tardif], cles), reste)
        # En cas d'échec de la remise, ni pause ni restriction de reprise.
        self.assertEqual(borne(remise, reste, "p1", [], set()), reste)

    def test_retrait_et_remise_au_seuil(self):
        self.assertEqual(borne(20, 600, "p1", [a], set(), prochaine_remise=100), 80)
        # Traiter le retrait avant l'alerte, même à date identique.
        self.assertFalse(a_signaler(100, "p1", [], set()))
        self.assertEqual(borne(100, 520, "p1", [], set()), 520)
        # Un ordre réellement remplacé reste soumis à sa nouvelle échéance.
        b = replace(a, revision_ordre="ordre-b", recu=100, manoeuvre=H6 + 400)
        self.assertEqual(borne(100, 520, "p1", [b], set()), 300)
        self.assertEqual(a_signaler(400, "p1", [b], set()), {b.cle})

    def test_pas_de_rearmement_par_eta(self):
        recu = {a.cle}
        self.assertEqual(borne(101, 999, "p1", [replace(a, recu=101)], recu), 999)
        b = replace(a, revision_ordre="ordre-b", manoeuvre=H6 + 300)
        self.assertEqual(borne(101, 999, "p1", [b], recu), 199)
        self.assertFalse(a_signaler(300, "p1", [], recu))

    def test_plusieurs_ordres_une_pause(self):
        b = replace(a, occurrence="approche-3")
        self.assertEqual(a_signaler(100, "p1", [b,a,a], set()), {a.cle,b.cle})
        self.assertEqual(borne(100, 4, "p1", [a,b], {a.cle,b.cle}), 4)


if __name__ == "__main__":
    unittest.main()
