"""Cas de conservation sur un plan d'essai avec des équipements du catalogue."""

import unittest
from unittest.mock import patch

from chantier import objets_bord, quarts
from chantier.carriere import Carriere
from chantier.contenu import TUILES
from chantier.rangements import froid
from chantier.vaisseau import Vaisseau
from objets.physique import abime, physique

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


CONGELATEUR, SECOURS, PHARMACIE = (8, 6), (9, 6), (11, 6)
VIVRES = physique("viande")
REACTIFS = physique("kit_reactifs_froids")
PANSEMENTS = physique("boite_pansements")


class ChaineDuFroid(unittest.TestCase):
    def setUp(self):
        # Le raccord à la pose n'est pas nécessaire pour éprouver ce plan.
        essais = dict(TUILES["medical"], energie=-1, chaleur=1)
        catalogue = {k: TUILES.get(k, essais) for k in froid.LOCAUX}
        self.enterContext(patch.dict(TUILES, catalogue))
        self.bord = Vaisseau.depart()
        self.bord.placer(CONGELATEUR, "congelateur", "acier")
        self.bord.placer(SECOURS, "congelateur", "acier")
        self.bord.placer(PHARMACIE, "armoire_froide_medicale", "acier")

    def refus(self, objet, case):
        return froid.motif(self.bord, objet, case, froid.type_sur(self.bord, case))

    def places(self, objet, case, stock=()):
        return froid.capacite(self.bord, objet, case, froid.type_sur(self.bord, case), stock)

    def test_le_froid_depuis_les_fiches_du_catalogue(self):
        self.assertIsNone(self.refus(VIVRES, CONGELATEUR))
        self.assertIsNone(self.refus(REACTIFS, PHARMACIE))
        self.assertIn("catégorie", self.refus(REACTIFS, CONGELATEUR))
        self.assertIn("catégorie", self.refus(VIVRES, PHARMACIE))
        self.assertIn("confinement", self.refus(physique("cartouche_diagnostic_volatile"), PHARMACIE))
        self.assertIsNone(froid.type_sur(self.bord, (16, 7)))

    def test_le_congelateur_ne_remplace_pas_le_refrigerateur(self):
        self.assertIn("réfrigération", self.refus(physique("portion_fraiche"), CONGELATEUR))

    def test_chaque_support_compte_sa_masse_et_son_volume(self):
        self.assertEqual(self.places(VIVRES, CONGELATEUR), 6)  # 60 kg, 110 L
        self.assertEqual(self.places(REACTIFS, PHARMACIE), 25)  # 30 kg, 50 L
        self.assertEqual(self.places(PANSEMENTS, PHARMACIE), 15)  # 40 kg, 60 L
        self.assertEqual(self.places(REACTIFS, PHARMACIE, [(25, REACTIFS), (9, PANSEMENTS)]), 0)
        self.assertEqual(self.places(PANSEMENTS, PHARMACIE, [(25, REACTIFS), (9, PANSEMENTS)]), 6)

    def test_les_lots_occupent_ensemble_la_case(self):
        self.assertEqual(self.places(REACTIFS, PHARMACIE, [(375, PANSEMENTS)]), 0)

    def test_soute_ordinaire_gardee_pour_les_stocks_ordinaires(self):
        self.assertTrue(froid.exige_support(VIVRES))
        self.assertTrue(froid.exige_support(REACTIFS))
        self.assertFalse(froid.exige_support(PANSEMENTS))
        self.assertFalse(froid.exige_support(physique("rations")))

    def test_avarie_et_transfert_vers_un_congelateur_disponible(self):
        self.bord.frapper(CONGELATEUR, 3000)
        self.assertIn("hors service", self.refus(VIVRES, CONGELATEUR))
        self.assertEqual(self.places(VIVRES, CONGELATEUR), 0)
        self.assertEqual(self.places(VIVRES, SECOURS, [(6, VIVRES)]), 0)
        self.assertEqual(self.places(VIVRES, SECOURS, [(5, VIVRES)]), 1)
        etat = abime(VIVRES, 1000, 1, conserve=self.refus(VIVRES, CONGELATEUR) is None)
        self.assertGreater(etat, 0)
        self.assertLess(etat, 1000)
        self.assertEqual(abime(VIVRES, etat, 2, conserve=self.refus(VIVRES, SECOURS) is None), etat)

    def test_coupure_electrique_et_casier_sec(self):
        for _, tuile in self.bord.tuiles():
            if tuile["type"] == "reacteur":
                tuile["etat"] = 0
        self.assertIn("Alimentation", self.refus(VIVRES, CONGELATEUR))
        self.assertIn("réfrigération", self.refus(REACTIFS, PHARMACIE))
        self.assertIsNone(self.refus(PANSEMENTS, PHARMACIE))
        self.assertEqual(abime(PANSEMENTS, 1000, 1, conserve=self.refus(PANSEMENTS, PHARMACIE) is None), 1000)

    def test_le_cycle_de_bord_utilise_le_meme_etat_de_conservation(self):
        c = Carriere()
        c.vaisseau = self.bord
        quarts.activer(c)
        objets_bord.poser(c, "viande", 2, CONGELATEUR)
        objets_bord.poser(c, "boite_pansements", 2, PHARMACIE)
        viande = next(p for p in objets_bord.etat(c)["piles"] if p["objet"] == "viande")
        bandages = next(p for p in objets_bord.etat(c)["piles"] if p["objet"] == "boite_pansements")
        range_usuel = objets_bord.range_

        def est_conserve(c, pile):
            case = tuple(pile["case"])
            tuile = froid.type_sur(c.vaisseau, case)
            if tuile is None:
                return range_usuel(c, pile)
            return froid.motif(c.vaisseau, physique(pile["objet"]), case, tuile) is None

        self.bord.frapper(CONGELATEUR, 3000)
        # Le futur raccord ne fournit que la décision, nuit() applique l'usure.
        with patch.object(objets_bord, "range_", side_effect=est_conserve):
            objets_bord.nuit(c, quarts.Plan(c))
            self.assertEqual(viande["etat"], abime(VIVRES, 1000, 1, conserve=False))
            self.assertEqual(bandages["etat"], 1000)
            n = objets_bord.retirer(c, viande, 2)
            objets_bord.poser(c, "viande", n, SECOURS, viande["etat"])
            objets_bord.nuit(c, quarts.Plan(c))
        transfert = next(p for p in objets_bord.etat(c)["piles"] if p["objet"] == "viande")
        self.assertEqual(transfert["case"], list(SECOURS))
        self.assertEqual(transfert["etat"], viande["etat"])
        self.assertEqual(transfert["nombre"], 2)

    def test_breche_du_compartiment(self):
        self.bord.frapper((10, 8), 1800)
        self.assertIn("pressurisé", self.refus(VIVRES, CONGELATEUR))
        self.assertIn("pressurisé", self.refus(PANSEMENTS, PHARMACIE))
