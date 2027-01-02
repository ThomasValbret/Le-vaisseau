"""Place des composants et des chutes avant tout mouvement de biens."""
import json
import unittest
from copy import deepcopy

from objets.industrie import prevoir_habitat, prevoir_rangement
from objets.physique import physique

SAVOIRS = {"usinage", "metrologie_fine", "matricage_froid", "tri_alliages"}


def ranger(d, pieces, chutes):
    return prevoir_rangement(d, place_composants_l=pieces, place_residus_l=chutes)


class Rangement(unittest.TestCase):
    def setUp(self):
        self.h = {"id": "h", "proprio": "tiers", "pieces": {"fabrique": 1},
                  "equipements": {"tour": 100, "presse_quartier": 100}}

    def devis(self, nombre=1, **options):
        return prevoir_habitat(self.h, SAVOIRS, ferraille=nombre, kwh=100, heures=20, **options)

    def test_le_tiers_a_les_deux_places_sans_prendre_celle_de_la_charge(self):
        d = self.devis()
        avant = deepcopy(d)
        r = ranger(d, 48, 8)
        self.assertEqual(r["volumes_l"], {"composants": 48, "chutes_triees": 8})
        self.assertEqual(r["sorties"], {"composants": 16, "chutes_triees": 8})
        self.assertEqual(d, avant)
        self.assertEqual(r, ranger(json.loads(json.dumps(d)), 48, 8))
        self.assertEqual(ranger(d, 18, 8)["lots"], 0)  # 30 L encore occupés

    def test_deux_destinations_distinctes_et_une_penurie_qui_dure(self):
        d = self.devis()
        for places, manque in (((56, 0), {"chutes_triees": 8}), ((47.99, 100), {"composants": 0.01})):
            for _ in range(3):
                r = ranger(d, *places)
                self.assertEqual(r["manques_l"], manque)
                self.assertEqual((r["lots"], r["entrees"]["ferraille"], sum(r["sorties"].values())), (0, 0, 0))

    def test_reduire_le_devis_par_charges_entieres(self):
        d = self.devis(5, machine="presse_quartier")
        r = ranger(d, 200, 8)
        self.assertEqual((r["lots"], r["lots_sans_place"]), (2, 3))
        self.assertEqual(r["volumes_l"], {"composants": 108, "chutes_triees": 8})
        self.assertEqual(sum(physique(k).masse * n for k, n in r["sorties"].items()),
                         r["entrees"]["ferraille"] * physique("ferraille").masse)

    def test_aucun_droit_ni_savoir_ne_se_deduit_du_volume(self):
        r = ranger(self.devis(interdit=True), 120, 60)
        self.assertEqual((r["lots"], r["motifs_procede"]), (0, ["interdiction"]))
        d = prevoir_habitat(self.h, (), ferraille=1, kwh=100, heures=20)
        self.assertEqual(ranger(d, 120, 60)["motifs_procede"], ["savoir"])

    def test_place_inconnue_et_quantites_invalides(self):
        d = self.devis()
        r = ranger(d, 48, None)
        self.assertEqual((r["lots"], r["places_inconnues"], r["manques_l"]), (0, ["chutes_triees"], {}))
        for valeur in (float("inf"), float("nan"), -1, True):
            with self.assertRaises(ValueError):
                ranger(d, valeur, 8)
        d["cycle"]["residus_kg"] = 7
        with self.assertRaisesRegex(ValueError, "masse"):
            ranger(d, 48, 8)
