"""Vérifie les règles hors partie, avec les propriétés attendues de physique(id)."""

import unittest
from dataclasses import replace

from chantier.rangements import Emplacement, peut_ranger, rangements_possibles
from chantier.vaisseau import Vaisseau

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


PANSEMENTS = {"categorie": "medicament", "conservation": "ambiant", "masse": 1, "litres": 4}
REACTIFS = dict(PANSEMENTS, conservation="froid")
CARTOUCHE = dict(REACTIFS, danger="toxique", fixations=("berceau",))
REPAS = dict(PANSEMENTS, categorie="vivres")

INFIRMERIE = (8, 7)
CUISINE = (12, 7)
SOUTE = (16, 7)
PHARMACIE = Emplacement("pharmacie_bord", "armoire_froide_medicale")
CONFINEMENT = Emplacement("local_volatils", "armoire_froide_confinee")


class Rangement(unittest.TestCase):
    def setUp(self):
        self.bord = Vaisseau.depart()

    def test_pansements_a_l_infirmerie_ou_en_soute(self):
        self.assertIsNone(peut_ranger(self.bord, PANSEMENTS, INFIRMERIE))
        self.assertIsNone(peut_ranger(self.bord, PANSEMENTS, SOUTE))
        self.assertIn("catégorie", peut_ranger(self.bord, PANSEMENTS, CUISINE))

    def test_repas_dans_la_cuisine_ou_en_soute(self):
        self.assertIsNone(peut_ranger(self.bord, REPAS, CUISINE))
        self.assertIsNone(peut_ranger(self.bord, REPAS, SOUTE))
        self.assertIn("catégorie", peut_ranger(self.bord, REPAS, INFIRMERIE))

    def test_soins_au_froid_et_hors_de_la_soute_ordinaire(self):
        self.assertIsNone(peut_ranger(self.bord, REACTIFS, INFIRMERIE, emplacement=PHARMACIE))
        self.assertIn("réfrigération", peut_ranger(self.bord, REACTIFS, INFIRMERIE))
        self.assertIn("soute", peut_ranger(self.bord, REACTIFS, SOUTE))
        simulation = Emplacement("tuile:soute", "armoire_froide_medicale")
        self.assertIn("soute", peut_ranger(self.bord, REACTIFS, SOUTE, emplacement=simulation))

    def test_une_armoire_medicale_ne_va_pas_en_cuisine(self):
        froid_cuisine = replace(PHARMACIE, piece="tuile:cuisine")
        self.assertIn("autre type", peut_ranger(self.bord, dict(REPAS, conservation="froid"), CUISINE,
                                               emplacement=froid_cuisine))

    def test_confinement_et_froid_sont_cumulatifs(self):
        self.assertIn("confinement", peut_ranger(self.bord, CARTOUCHE, INFIRMERIE, emplacement=PHARMACIE))
        self.assertIsNone(peut_ranger(self.bord, CARTOUCHE, INFIRMERIE, emplacement=CONFINEMENT))
        froid_perdu = replace(CONFINEMENT, conditions_perdues=frozenset({"froid"}))
        self.assertIn("réfrigération", peut_ranger(self.bord, CARTOUCHE, INFIRMERIE, emplacement=froid_perdu))
        fuite = replace(CONFINEMENT, conditions_perdues=frozenset({"toxique"}))
        self.assertIn("danger", peut_ranger(self.bord, CARTOUCHE, INFIRMERIE, emplacement=fuite))

    def test_explosif_classe_comme_tel_meme_sans_indication_de_danger(self):
        objet = dict(PANSEMENTS, categorie="explosif")
        self.assertIn("magasin dédié", peut_ranger(self.bord, objet, SOUTE))
        coffre = Emplacement("magasin_explosifs", "coffre_explosifs")
        self.assertIsNone(peut_ranger(self.bord, objet, SOUTE, emplacement=coffre))

    def test_support_arrime_charge_et_volume_disponibles(self):
        rack = Emplacement("tuile:soute", "rack_arrimage")
        pompe = {"categorie": "machine", "conservation": "ambiant", "masse": 45, "litres": 70,
                 "fixations": ["sangle"]}
        self.assertIsNone(peut_ranger(self.bord, pompe, SOUTE, emplacement=rack))
        casier = replace(rack, support="casier_arrime")
        self.assertIn("retenu", peut_ranger(self.bord, pompe, SOUTE, emplacement=casier))
        self.assertIn("fixé", peut_ranger(self.bord, pompe, SOUTE, emplacement=replace(rack, fixe=False)))
        self.assertIn("charge", peut_ranger(self.bord, pompe, SOUTE, emplacement=replace(rack, masse_occupee_kg=456)))
        self.assertIn("volume", peut_ranger(self.bord, pompe, SOUTE, emplacement=replace(rack, volume_occupe_l=531)))

    def test_sec_en_soute_avec_rangement_approprie(self):
        objet = dict(PANSEMENTS, conservation="sec")
        self.assertIsNone(peut_ranger(self.bord, objet, SOUTE))
        casier = Emplacement("tuile:soute", "casier_arrime")
        self.assertIn("sec", peut_ranger(self.bord, objet, SOUTE, emplacement=casier))

    def test_avarie_et_depressurisation(self):
        self.bord.cases[INFIRMERIE]["equipement"]["etat"] = 299
        self.assertIn("hors service", peut_ranger(self.bord, PANSEMENTS, INFIRMERIE))
        self.bord.cases[INFIRMERIE]["equipement"]["etat"] = 1000
        self.bord.frapper((10, 8), 1800)
        self.assertIn("pressurisé", peut_ranger(self.bord, PANSEMENTS, INFIRMERIE))
        self.assertIsNone(peut_ranger(self.bord, PANSEMENTS, SOUTE))

    def test_pas_de_pose_sur_une_surface_libre(self):
        self.assertIn("Aucun support", peut_ranger(self.bord, PANSEMENTS, (9, 7)))
        self.assertIn("pont utilisable", peut_ranger(self.bord, PANSEMENTS, (3, 3), emplacement=PHARMACIE))

    def test_priorite_aux_locaux_adaptes_et_aux_rangements_simples(self):
        emplacements = {
            SOUTE: Emplacement("tuile:soute", "rack_arrimage"),
            (9, 7): Emplacement("tuile:medical", "casier_sec"),
            CUISINE: Emplacement("tuile:cuisine", "casier_arrime"),
            INFIRMERIE: Emplacement("tuile:medical", "casier_arrime"),
        }
        self.assertEqual(rangements_possibles(self.bord, PANSEMENTS, emplacements), [INFIRMERIE, (9, 7), SOUTE])
        self.assertEqual(rangements_possibles(self.bord, REACTIFS, emplacements), [])

    def test_absence_de_proprietes_et_dimensions_invalides(self):
        self.assertIn("Aucune propriété", peut_ranger(self.bord, None, SOUTE))
        for masse in (None, float("nan"), -1):
            self.assertIn("masses", peut_ranger(self.bord, dict(PANSEMENTS, masse=masse), SOUTE))
