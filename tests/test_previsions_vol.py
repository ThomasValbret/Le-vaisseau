"""Une estimation de navigation ne commande ni les moteurs ni l'arrivée."""
import unittest
from copy import deepcopy

from chantier import bord3d as B3, detours as DT, horloge as H
from tests.test_stabilisation_quai import reprendre
from tests.test_trajets import partir
from vaisseau.jeu import Jeu


class PrevisionsVol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.depart = partir("garant")
        avance = Jeu(carriere=cls.depart).avancer_secondes(1)["avance"]
        assert avance == dict(demandees=1, jouees=1, restantes=0)

    def setUp(self):
        self.c = reprendre(self.depart)
        self.s = self.c.vie["solaire"]
        self.assertEqual(H.instant(self.c), 21601)

    def test_derniere_minute_et_prevision_depassee(self):
        c, s = self.c, self.s
        for reste, texte in ((23, "dans 23 s"), (0, "à réévaluer"), (-1, "à réévaluer")):
            with self.subTest(reste=reste):
                s["arrivee"] = s["secondes"] + reste
                vol = DT.position(c)
                self.assertAlmostEqual((vol["arrivee"] - H.date(c)) * H.JOUR, reste)
                self.assertIn(texte, DT.dire_vol(c, vol))
                self.assertFalse(B3.au_port(c))
                self.assertFalse(DT.amarre(c))
                self.assertEqual(H.instant(c), 21601)
                self.assertEqual(s["arrivee"], s["secondes"] + reste)

    def test_minuit_a_une_seconde_pres_et_travaux_apres_contact(self):
        c, s = self.c, self.s
        s["arrivee"] = s["secondes"] + H.JOUR - H.dans_le_jour(c)
        self.assertEqual(DT.prevoir(c, False), 1)
        s["arrivee"] += 1
        self.assertEqual(DT.prevoir(c, False), 2)
        s["quai"] = 1
        self.assertEqual(DT.prevoir(c, False), 3)
        self.assertAlmostEqual(DT.position(c)["arrivee"], 2 + 1 / H.JOUR)
        self.assertFalse(DT.amarre(c))

    def test_consulter_ne_regle_pas_les_moteurs(self):
        c, sim = self.c, self.c.bord3d
        sim.eteints = frozenset(p.source for p in sim.vol.propulseurs)
        avant = sim.eteints
        for _ in range(2):
            DT.position(c)
            self.assertEqual(sim.eteints, avant)
        sim.regler_debit({})
        arrivee = self.s["arrivee"]
        DT.position(c)
        self.assertEqual(sim.debits, {})
        self.assertEqual(self.s["arrivee"], arrivee)

    def test_la_carte_ne_rejoue_pas_le_pilote(self):
        c, s = self.c, self.s
        # Un élan prévu mais pas encore engagé ne doit pas fixer de réserve.
        c.mission["plan"].update(appoint="chimique", lance={"carburant": "liquide", "tonnes": 1})
        avant = deepcopy((s, c.mission["plan"], c.bord3d.vol.ergols))
        DT.position(c)
        self.assertEqual((s, c.mission["plan"], c.bord3d.vol.ergols), avant)

    def test_publier_et_reprendre_sans_reviser_ni_avancer(self):
        c = self.c
        self.s["arrivee"] = self.s["secondes"] + 23
        for tentative in range(2):
            with self.subTest(reprise=bool(tentative)):
                jeu = Jeu(carriere=c)
                avant = deepcopy((c.vie["solaire"], c.mission["plan"], c.bord3d.vol.ergols))
                for _ in range(2):
                    etat = jeu.etat()
                    self.assertEqual(etat["instant"], 21601)
                    self.assertIn("dans 23 s", etat["mission"]["phase"])
                    self.assertEqual((c.vie["solaire"], c.mission["plan"], c.bord3d.vol.ergols), avant)
                c = reprendre(c)

    def test_phase_et_date_civile_sur_le_meme_instant_prevu(self):
        jeu = Jeu(carriere=self.c)
        for heure, texte in ((21624, "dans 23 s"), (21601, "à réévaluer"),
                             (21600, "à réévaluer"), (86400, "estimée")):
            with self.subTest(heure=heure):
                self.s["arrivee"] = self.s["secondes"] + heure - H.instant(self.c)
                etat = jeu.etat()
                self.assertEqual(etat["instant"], 21601)
                self.assertEqual(etat["organisation"]["arrivee_estimee"], heure)
                self.assertIn(texte, etat["mission"]["phase"])
                self.assertFalse(DT.amarre(self.c))

    def test_devis_sans_execution_meme_apres_reprise(self):
        for recharge in (False, True):
            for devis in (DT.couper, DT.chiffrer):
                with self.subTest(reprise=recharge, devis=devis.__name__):
                    c = reprendre(self.depart)
                    sim = c.bord3d
                    avant = sim.eteints = frozenset(p.source for p in sim.vol.propulseurs)
                    if recharge:
                        c = reprendre(c)
                    self.assertEqual(c.bord3d.eteints, avant)
                    prix = devis(c, jours=1)
                    self.assertEqual(c.bord3d.eteints, avant)
                    self.assertTrue(prix.get("refus") or prix.get("quai"))
