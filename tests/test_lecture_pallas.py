"""La lecture publique prend deux heures du monde, même à cheval sur une reprise."""
import json
import unittest

from chantier import bord3d as B3, horloge as H, identifiants as IDS, quarts as Q
from chantier.carriere import Carriere, Interdit
from chantier.missions import MISSIONS
from tests.test_escale_lunaire import approche


def rendez_vous():
    """Dernier point de l'approche préparé. Le voyage complet reste dans test_hybride."""
    c = approche(0, 0)
    assert B3.au_port(c)
    c.mission["contenu"]["etapes"] = list(MISSIONS[0]["etapes"])
    c.vie["quarts"]["voyage"]["fini"] = False
    c._parvenir()
    return c


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def bilan(c):
    return c.credits, c.service, list(c.drapeaux), dict(c.relations)


class LecturePallas(unittest.TestCase):
    def test_reprise_avant_et_apres_le_dernier_nom(self):
        c = rendez_vous()
        debut, avant = H.instant(c), bilan(c)
        c.choisir(1)
        self.assertEqual((H.instant(c), bilan(c)), (debut, avant))
        self.assertIsNone(c.etape())
        self.assertEqual(c.mission["lecture_pallas"]["lecteur"], IDS.personne(c))
        with self.assertRaises(Interdit):
            c.choisir(2)
        Q.avancer_secondes(c, 7199, pas=10)
        c = reprendre(c)
        self.assertEqual((H.instant(c), bilan(c)), (debut + 7199, avant))
        self.assertIsNone(c.etape())
        ev = Q.avancer_secondes(c, 1)
        self.assertEqual(H.instant(c), debut + 7200)
        self.assertEqual(sum("familles viennent" in e["texte"] for e in ev), 1)
        self.assertIsNone(c.mission)
        self.assertEqual(c.lieu, "Lune")
        self.assertEqual(c.service, avant[1] + 12)
        self.assertEqual(c.credits, avant[0] + 600)
        self.assertEqual(c.relations["ONU"], avant[3]["ONU"] + 6)
        self.assertEqual(c.relations["Lune"], avant[3]["Lune"] + 3)
        self.assertEqual(c.drapeaux.count("parole_tenue"), 1)
        apres = bilan(c)
        c = reprendre(c)
        Q.avancer_secondes(c, 60)
        self.assertEqual(bilan(c), apres)

    def test_demande_plus_longue_et_depart_hors_minute(self):
        c = rendez_vous()
        Q.avancer_secondes(c, 7, attendre_decision=False)
        debut = H.instant(c)
        c.choisir(1)
        ev = Q.avancer_secondes(c, 8000, pas=30)
        self.assertEqual(H.instant(c), debut + 7200)
        self.assertIsNone(c.mission)
        self.assertTrue(any(e["type"] == "mission" and e["pause"] for e in ev))
        Q.avancer_secondes(c, 800)
        self.assertEqual(H.instant(c), debut + 8000)

    def test_absence_du_lecteur_ne_vaut_pas_lecture(self):
        c = rendez_vous()
        avant = bilan(c)
        c.choisir(1)
        Q.avancer_secondes(c, 7)
        c = reprendre(c)
        c.perso["absents"][c.capitaine["nom"]] = {}
        t = H.instant(c)
        Q.avancer_secondes(c, 1)
        self.assertEqual(H.instant(c), t + 1)
        self.assertNotIn("lecture_pallas", c.mission)
        self.assertEqual(bilan(c), avant)
        with self.assertRaises(Interdit):
            c.choisir(1)

    def test_la_lecture_ne_se_transmet_pas_et_ne_suit_pas_un_depart(self):
        origine = rendez_vous()
        avant = bilan(origine)
        origine.choisir(1)
        for cause in ("autre lecteur", "rendez-vous perdu"):
            with self.subTest(cause=cause):
                c = reprendre(origine)
                if cause == "autre lecteur":
                    c.mission["lecture_pallas"]["lecteur"] = IDS.personne(c, next(iter(c.equipage)))
                else:
                    c.vie["solaire"]["position"][0] += 2 * B3.RAYON_PORT
                    self.assertFalse(B3.au_port(c))
                Q.avancer_secondes(c, 1, attendre_decision=False)
                self.assertEqual(bilan(c), avant)
                self.assertIsNotNone(c.etape())
                self.assertNotIn("lecture_pallas", c.mission)

    def test_un_impact_recu_ne_disparait_pas_au_dernier_nom(self):
        c = rendez_vous()
        c.choisir(1)
        Q.avancer_secondes(c, 7199, pas=30)

        def impact(dt):
            self.assertEqual(dt, 1)
            c.vie["alarme_salve"] = "Choc reçu"
            c.vie["preuve_alarme_salve"] = {"source": "Notre coque", "canal": "choc perçu"}

        ev = Q.avancer_secondes(c, 1, physique=impact)
        self.assertCountEqual([e["type"] for e in ev if e["pause"]], ["impact", "mission"])
        self.assertEqual(c.drapeaux.count("parole_tenue"), 1)

    def test_sans_reponse_et_autres_choix(self):
        c = reprendre(rendez_vous())
        debut, avant = H.instant(c), bilan(c)
        Q.avancer_secondes(c, 7200, pas=30, attendre_decision=False)
        self.assertEqual((H.instant(c), bilan(c)), (debut + 7200, avant))
        self.assertIn("1 312", c.choix()[0][0]["texte"])
        for option, service in [(2, 4), (3, 7)]:
            with self.subTest(option=option):
                autre = reprendre(c)
                autre.choisir(option)
                self.assertIsNone(autre.mission)
                self.assertEqual((H.instant(autre), autre.service), (debut + 7200, avant[1] + service))
                self.assertNotIn("parole_tenue", autre.drapeaux)
