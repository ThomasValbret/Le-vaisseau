"""Du devis de procédé aux charges dont les deux sorties ont une place."""
import json
import unittest
from copy import deepcopy

from chantier import amenagement, horloge, objets_bord as OB
from chantier.carriere import Carriere
from chantier.reprise_metaux import diagnostiquer
from chantier.vaisseau import Interdit
from objets.industrie import cout_variable, prevoir_habitat, prevoir_rangement
from technologies.bord import COMPRISE
from vaisseau.jeu import Jeu


class Fabrique(unittest.TestCase):
    def test_seul_le_travail_retenu_est_chiffre_a_la_cadence_du_tour_use(self):
        h = {"id": "h", "proprio": "tiers", "pieces": {"fabrique": 1}, "equipements": {"tour": 50}}
        avant = deepcopy(h)
        d = prevoir_habitat(h, {"usinage", "metrologie_fine"}, ferraille=3, kwh=42, heures=12)
        copie = deepcopy(d)
        r = prevoir_rangement(d, place_composants_l=144, place_residus_l=16)
        self.assertEqual((r["lots"], r["lots_sans_place"], r["ferraille_kg"]), (2, 1, 80))
        self.assertEqual((r["heures"], r["kwh"]), (8, 28))
        self.assertEqual(r["sorties"], {"composants": 32, "chutes_triees": 16})
        self.assertEqual(cout_variable(r, cr_par_charge=5, cr_par_kwh=0.25, cr_par_heure=3),
                         {"ferraille": 10, "energie": 7, "conduite": 24, "total": 41})
        self.assertEqual((d, h), (copie, avant))
        self.assertEqual(r, prevoir_rangement(json.loads(json.dumps(d)), place_composants_l=144,
                                             place_residus_l=16))

    def test_tarif_absent_distinct_de_gratuite_et_de_production_nulle(self):
        h = {"pieces": {"fabrique": 1}, "equipements": {"presse_quartier": 100}}
        d = prevoir_habitat(h, {"tri_alliages", "matricage_froid"}, machine="presse_quartier",
                            ferraille=2, kwh=20, heures=2)
        r = prevoir_rangement(d, place_composants_l=54, place_residus_l=8)
        self.assertEqual((r["lots"], r["heures"], r["kwh"]), (1, 1, 10))

        def cout(devis, tarif):
            return cout_variable(devis, cr_par_charge=2, cr_par_kwh=tarif, cr_par_heure=1)

        self.assertEqual(cout(r, None), {"ferraille": 2, "energie": None, "conduite": 1, "total": None})
        self.assertEqual(cout(r, 0)["total"], 3)
        for tarif in (True, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                cout(r, tarif)
        r = prevoir_rangement(d, place_composants_l=54, place_residus_l=None)
        self.assertEqual((r["ferraille_kg"], r["heures"], r["kwh"], cout(r, None)["total"]), (0, 0, 0, 0))


class Presse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Jeu(graine="parole").c
        c.credits = 100000
        for ident in ("tri_alliages", "matricage_froid"):
            c.bord._savoir(ident, COMPRISE, ["Maud"])
        amenagement.installer(c, "presse_reprise")
        cls.atelier = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "atelier")
        occupees = {tuple(p["case"]) for p in OB.etat(c)["piles"]}
        cls.sec, cls.bac, cls.autre = [k for k, t in c.vaisseau.tuiles()
                                      if t["type"] == "soute" and k not in occupees][:3]
        OB.poser(c, "ferraille", 2, cls.atelier)
        cls.ident = next(p["id"] for p in OB.etat(c)["piles"] if p["objet"] == "ferraille")
        cls.partie = json.dumps(c.exporter())

    def setUp(self):
        self.c = Carriere.importer(json.loads(self.partie))
        self.options = dict(pile_id=self.ident, charges_triees=2, case_atelier=self.atelier, case_composants=self.sec,
                            case_chutes=self.bac, kwh=24, heures=8, interdit=False)

    def lire(self, **champs):
        return diagnostiquer(self.c, **(self.options | champs))

    def test_poids_du_bac_limitant_malgre_le_volume_et_reprise_sans_debit(self):
        # Six nouveaux kg de chutes tiennent, douze non. Il reste plus de douze litres.
        place = OB.libre(self.c, self.bac, "chutes_triees")
        OB.poser(self.c, "chutes_triees", place - 6, self.bac)
        avant = json.dumps(self.c.exporter(), sort_keys=True)
        r = self.lire()
        self.assertEqual((r["instant"], r["pile_id"]), (horloge.instant(self.c), self.ident))
        self.assertEqual(r["a_acheminer_kg"], 0)
        self.assertEqual((r["lots"], r["ferraille_kg"], r["heures"], r["kwh"]), (1, 40, 4, 12))
        self.assertEqual(r["sorties"], {"composants": 17, "chutes_triees": 6})
        self.assertEqual(self.lire(), json.loads(json.dumps(r)))
        self.assertEqual(json.dumps(self.c.exporter(), sort_keys=True), avant)
        suite = Carriere.importer(json.loads(avant))
        self.assertEqual(diagnostiquer(suite, **self.options), r)
        self.assertEqual(suite.vaisseau.fiches_amenagements, self.c.vaisseau.fiches_amenagements)
        self.assertEqual(OB.trouver(suite, self.ident)["nombre"], 2)

    def test_pile_choisie_sans_substitution_ni_acheminement_implicite(self):
        OB.poser(self.c, "ferraille", 3, self.autre)
        autre = next(p for p in OB.etat(self.c)["piles"] if tuple(p["case"]) == self.autre)
        r = self.lire(pile_id=autre["id"])
        self.assertEqual((r["source"], r["atelier"], r["a_acheminer_kg"]), (list(self.autre), list(self.atelier), 80))
        self.assertEqual((autre["nombre"], tuple(autre["case"])), (3, self.autre))
        for champs in (dict(charges_triees=3), dict(case_atelier=self.autre), dict(pile_id=-1)):
            with self.assertRaises(Interdit):
                self.lire(**champs)
        for champs in (dict(charges_triees=True), dict(pile_id=True), dict(charges_triees=0.5)):
            with self.assertRaises(ValueError):
                self.lire(**champs)
        pile = OB.trouver(self.c, self.ident)
        pile["etat"] = 0
        with self.assertRaises(Interdit):
            self.lire()
        OB.retirer(self.c, pile, 2)
        with self.assertRaises(Interdit):
            self.lire()

    def test_la_source_ne_libere_pas_sa_propre_place_sur_devis(self):
        self.assertIsNone(OB.refus(self.c, "ferraille", self.sec))
        OB.poser(self.c, "ferraille", OB.libre(self.c, self.sec, "ferraille"), self.sec)
        pile = next(p for p in OB.etat(self.c)["piles"] if tuple(p["case"]) == self.sec)
        avant = self.lire(pile_id=pile["id"])
        self.assertLess(avant["places_unites"]["composants"], 17)
        self.assertEqual((avant["lots"], avant["a_acheminer_kg"]), (0, 0))
        OB.retirer(self.c, pile, 1)
        apres = self.lire(pile_id=pile["id"])
        self.assertEqual((apres["lots"], apres["a_acheminer_kg"]), (1, 40))
        self.assertEqual(apres["places_unites"]["composants"], OB.libre(self.c, self.sec, "composants"))

    def test_deux_supports_reels_et_relecture_apres_avarie(self):
        self.assertEqual(self.lire()["lots"], 2)
        with self.assertRaises(Interdit):
            self.lire(case_chutes=list(self.sec))
        self.assertEqual(self.lire(case_chutes=None)["places_inconnues"], ["chutes_triees"])
        r = self.lire(case_chutes=self.atelier)
        self.assertIn("chutes_triees", r["refus_rangement"])
        self.assertEqual(r["lots"], 0)
        self.c.vaisseau.cases[self.sec]["equipement"]["etat"] = 0
        r = self.lire()
        self.assertIn("composants", r["refus_rangement"])
        self.assertEqual((r["lots"], r["heures"], r["kwh"]), (0, 0, 0))
        self.c.vaisseau.cases[self.atelier]["equipement"]["etat"] = 0
        with self.assertRaisesRegex(Interdit, "hors service"):
            self.lire()

    def test_savoir_droit_et_heures_ne_se_remplacent_pas(self):
        self.assertEqual(self.lire(interdit=True)["motifs_procede"], ["interdiction"])
        self.assertEqual(self.lire(heures=3, kwh=11)["manques_procede"], {"heures": 1, "kwh": 1})
        self.assertEqual(self.lire(charges_triees=0)["lots"], 0)
        self.c.bord.etats.pop("tri_alliages")
        with self.assertRaisesRegex(Interdit, "inconnu"):
            self.lire()

    def test_absence_de_magasin_et_retrait_sans_recreation(self):
        q = self.c.vie["quarts"]
        objets = q.pop("objets")
        with self.assertRaises(Interdit):
            self.lire()
        self.assertNotIn("objets", q)
        q["objets"] = objets
        amenagement.retirer(self.c, "presse_reprise")
        with self.assertRaisesRegex(Interdit, "installée"):
            self.lire()
        self.assertNotIn("presse_reprise", self.c.vaisseau.fiches_amenagements)
