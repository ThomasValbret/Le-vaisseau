"""Cas du catalogue pour le vivarium, la cuve et le coffre blindé."""

import unittest
from unittest.mock import patch

from chantier.contenu import TUILES
from chantier.rangements import Emplacement, froid, peut_ranger, specialises
from chantier.vaisseau import Vaisseau
from objets.catalogue import OBJETS
from objets.physique import abime, physique

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


VIVARIUM, CUVE, COFFRE = (8, 6), (9, 6), (11, 6)
JARDIN = physique("jardin")
HYDROGENE = physique("hydrogene")
COMBUSTIBLE = physique("combustible")


class SupportsSpecialises(unittest.TestCase):
    def setUp(self):
        installations = {
            "vivarium": dict(TUILES["medical"], energie=-1),
            "cuve_cryogenique": dict(TUILES["medical"], energie=-1),
            "coffre_blinde": dict(TUILES["medical"], energie=0),
        }
        # Définitions du plan d'essai, avant la pose de ces tuiles dans le chantier.
        self.enterContext(patch.dict(TUILES, {k: TUILES.get(k, t) for k, t in installations.items()}))
        self.bord = Vaisseau.depart()
        for case, tuile in zip((VIVARIUM, CUVE, COFFRE), installations):
            self.bord.placer(case, tuile, "acier")

    def refus(self, objet, case, **options):
        tuile = specialises.type_sur(self.bord, case)
        return specialises.motif(self.bord, objet, case, tuile, **options)

    def places(self, objet, case, stock=(), **options):
        tuile = specialises.type_sur(self.bord, case)
        return specialises.capacite(self.bord, objet, case, tuile, stock, **options)

    def test_les_supports_reprennent_les_locaux_du_catalogue(self):
        for tuile, (local, _) in specialises.LOCAUX.items():
            with self.subTest(tuile=tuile):
                self.assertEqual(OBJETS[tuile].type, "materiel")
                self.assertEqual(OBJETS[tuile].details["dans"], local.removeprefix("tuile:"))

    def test_vivarium_compatible_avec_le_jardin(self):
        self.assertIsNone(self.refus(JARDIN, VIVARIUM))
        self.assertEqual(self.places(JARDIN, VIVARIUM), 6)
        self.assertEqual(self.places(JARDIN, VIVARIUM, [(5, JARDIN)]), 1)
        self.assertIn("réfrigération", self.refus(physique("graines"), VIVARIUM))
        self.assertIn("catégorie", self.refus(physique("rations"), VIVARIUM))

    def test_cuve_reservee_aux_ergols_cryogeniques(self):
        self.assertIsNone(self.refus(HYDROGENE, CUVE))
        self.assertEqual(self.places(HYDROGENE, CUVE), 1)
        self.assertEqual(self.places(HYDROGENE, CUVE, [(1, HYDROGENE)]), 0)
        self.assertIn("cuve cryogénique", peut_ranger(self.bord, HYDROGENE, (16, 7)))
        self.assertIn("magasin dédié", self.refus(physique("oxygene"), CUVE))
        self.assertIn("magasin dédié", self.refus(physique("antimatiere"), CUVE))
        emplacement = Emplacement("garde_manger", "cuve_cryogenique")
        self.assertIsNotNone(peut_ranger(self.bord, HYDROGENE, CUVE, emplacement=emplacement))

    def test_le_coffre_accueille_des_pieces_radioactives_arrimees(self):
        self.assertIsNone(self.refus(COMBUSTIBLE, COFFRE))
        self.assertIsNone(self.refus(physique("pile_isotope"), COFFRE))
        self.assertEqual(self.places(COMBUSTIBLE, COFFRE), 5)
        self.assertEqual(self.places(COMBUSTIBLE, COFFRE, [(1, physique("pile_isotope"))]), 4)
        self.assertIn("charge", self.refus(physique("catalyseur_antiprotons"), COFFRE))
        self.assertIn("coffre blindé", peut_ranger(self.bord, COMBUSTIBLE, (16, 7)))
        self.assertIn("magasin dédié", self.refus(physique("antimatiere"), COFFRE))

    def test_bilan_electrique_reutilisable_sans_recalcul_pendant_le_tri(self):
        with patch.object(self.bord, "bilan", wraps=self.bord.bilan) as bilan:
            sous_tension = specialises.reseau_disponible(self.bord)
            self.assertTrue(sous_tension)
            self.assertEqual(self.places(JARDIN, VIVARIUM, sous_tension=sous_tension), 6)
            self.assertEqual(self.places(HYDROGENE, CUVE, sous_tension=sous_tension), 1)
            self.assertEqual(self.places(COMBUSTIBLE, COFFRE, sous_tension=sous_tension), 5)
            bilan.assert_called_once_with()

    def test_coupure_electrique_et_blindage_passif(self):
        for _, tuile in self.bord.tuiles():
            if tuile["type"] == "reacteur":
                tuile["etat"] = 0
        self.assertIn("Alimentation", self.refus(JARDIN, VIVARIUM))
        self.assertIn("cryogénie", self.refus(HYDROGENE, CUVE))
        self.assertEqual(self.places(JARDIN, VIVARIUM), 0)
        self.assertGreater(self.places(COMBUSTIBLE, COFFRE), 0)
        etat = abime(JARDIN, 1000, 1, conserve=self.refus(JARDIN, VIVARIUM) is None)
        self.assertLess(etat, 1000)
        self.assertEqual(abime(COMBUSTIBLE, 1000, 1, conserve=self.refus(COMBUSTIBLE, COFFRE) is None), 1000)

    def test_coffre_en_panne_mecanique_ou_hors_pression(self):
        self.bord.frapper(COFFRE, 3000)
        self.assertIn("hors service", self.refus(COMBUSTIBLE, COFFRE))
        self.bord.placer(COFFRE, "coffre_blinde", "acier")
        self.bord.frapper((10, 8), 1800)
        self.assertIn("pressurisé", self.refus(COMBUSTIBLE, COFFRE))
        self.assertEqual(self.places(JARDIN, VIVARIUM), 0)

    def test_le_local_du_coffre_ne_change_pas_les_autres_armoires(self):
        outil = dict(physique("outils"), categorie="piece", danger="toxique", fixations=("berceau",))
        emplacement = Emplacement("local_volatils", "armoire_confinee")
        self.assertIn("catégorie", peut_ranger(self.bord, outil, COFFRE, emplacement=emplacement))

    def test_ancienne_interface_limitee_au_froid(self):
        self.assertIsNone(froid.type_sur(self.bord, CUVE))
        self.assertNotIn("cuve_cryogenique", froid.LOCAUX)
        self.assertEqual(specialises.type_sur(self.bord, CUVE), "cuve_cryogenique")
