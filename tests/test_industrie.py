"""Reprise des métaux à l'atelier. Aucun débit ou événement dans un devis."""
import json
import unittest
from copy import deepcopy
from math import prod
from unittest.mock import patch

from chantier import amenagement, objets_bord
from chantier.carriere import Carriere
from objets.catalogue import OBJETS, accessibles, fabricables
from objets.industrie import REPRISE, fiche, prevoir_bord, prevoir_habitat
from objets.physique import physique
from societe.pieces import EQUIPEMENTS
from technologies import partie
from technologies.bord import COMPRISE
from technologies.catalogue import TECHNOS
from technologies.monde import Monde
from vaisseau.jeu import Jeu


SAVOIRS = {"metrologie_fine", "usinage"}
MOYENS = dict(ferraille=1, kwh=10, heures=2)


class Fabrication(unittest.TestCase):
    def setUp(self):
        self.h = {"id": "habitat", "pieces": {"fabrique": 1}, "equipements": {"tour": 100}}

    def test_un_tiers_outille_sans_capitaine(self):
        avant = deepcopy(self.h)
        r = prevoir_habitat(self.h, SAVOIRS, **MOYENS)
        self.assertEqual(self.h, avant)
        self.assertEqual(r, json.loads(json.dumps(r)))
        self.assertEqual((r["entrees"], r["sorties"], r["residus_kg"]), ({"ferraille": 1}, {"composants": 16}, 8))
        self.assertEqual((r["heures"], r["kwh"], r["motifs"], r["manques"]), (2, 10, [], {}))
        self.assertEqual(r, prevoir_habitat(self.h, SAVOIRS, **MOYENS))

    def test_chaque_empechement_a_son_motif(self):
        for motif, ouverture in (("interdiction", {"interdit": True}), ("ferraille", {"ferraille": 0}),
                                ("heures", {"heures": 1}), ("kwh", {"kwh": 9})):
            with self.subTest(motif=motif):
                r = prevoir_habitat(self.h, SAVOIRS, **(MOYENS | ouverture))
                self.assertEqual(r["motifs"], [motif])
                self.assertEqual((r["lots"], r["heures"], r["kwh"], r["residus_kg"], r["sorties"]["composants"]), (0, 0, 0, 0, 0))
        self.h["pieces"]["fabrique"] = 0
        self.h["equipements"]["tour"] = 0
        r = prevoir_habitat(self.h, {"usinage"}, **MOYENS)
        self.assertEqual(set(r["motifs"]), {"support", "hors_service", "savoir"})
        self.assertEqual(r["manques"]["technologies"], [["metrologie_fine"]])

    def test_etat_puissance_et_nombre_de_charges(self):
        self.h["equipements"]["tour"] = 50
        r = prevoir_habitat(self.h, SAVOIRS, **MOYENS)
        self.assertEqual(r["manques"], {"kwh": 4, "heures": 2})
        for f, e, t in ((7, 200, 80), (20, 98, 80), (20, 200, 28)):
            r = prevoir_habitat(self.h, SAVOIRS, ferraille=f, kwh=e, heures=t)
            self.assertEqual((r["lots"], r["kwh"], r["heures"]), (7, 98, 28))
            self.assertAlmostEqual(r["cycle"]["puissance_kw"] * r["heures"], r["kwh"])
        self.assertEqual(prevoir_habitat(self.h, SAVOIRS, ferraille=100, kwh=1400, heures=400)["lots"], 100)

    def test_variantes_conservent_la_masse_et_les_supports(self):
        self.assertEqual(EQUIPEMENTS["tour"].piece, fiche("tour")["support"])
        for k in REPRISE:
            f = fiche(k)
            self.assertEqual(prod(f["dimensions_cm"]) / 1000, physique(k).litres)
            self.assertEqual(f["prix_cr"], OBJETS[k].prix)
            self.assertTrue(f["heures"] and f["matieres"] and f["composants"] and f["usure_jours"])
        self.h["equipements"]["presse_quartier"] = 100
        for machine, n in (("tour", 16), ("presse_quartier", 18)):
            r = prevoir_habitat(self.h, TECHNOS, machine=machine, **MOYENS)
            self.assertEqual(r["sorties"]["composants"], n)
            self.assertEqual(n * physique("composants").masse + r["residus_kg"], physique("ferraille").masse)
        with self.assertRaises(ValueError):
            prevoir_habitat(self.h, TECHNOS, machine="presse_reprise", **MOYENS)

    def test_un_indice_ou_une_limite_non_finie_ne_donne_pas_de_matiere(self):
        for param in (dict(ferraille=True), dict(ferraille=1.2), dict(ferraille=-2),
                      dict(kwh=float("nan")), dict(heures=float("inf")), dict(heures=-1)):
            with self.assertRaises(ValueError):
                prevoir_habitat(self.h, SAVOIRS, **(MOYENS | param))
        self.h["stocks"] = {"métaux": 140}
        self.assertEqual(prevoir_habitat(self.h, SAVOIRS, **(MOYENS | {"ferraille": 0}))["lots"], 0)

    def test_de_la_recherche_a_la_diffusion(self):
        m = Monde(partie.Arbre("parole"))
        self.assertNotIn("presse_quartier", fabricables(m, "Mars"))
        self.assertEqual(m.chance("matricage_froid"), 0)
        for k in ("tri_alliages", "matricage_froid"):
            self.assertGreater(m.chance(k), 0)
            m.decouvrir(k, "Mars")
        self.assertIn("presse_quartier", fabricables(m, "Mars"))
        self.assertNotIn("presse_quartier", fabricables(m, "Terre"))
        m.avancer(60)
        self.assertIn("presse_quartier", fabricables(m, "Terre"))

    def test_les_extensions_n_ont_pas_reecrit_les_tirages(self):
        avant = {k: t for k, t in TECHNOS.items() if not t.extension}
        for graine in ("parole", 0, "atelier"):
            with patch.object(partie, "TECHNOS", avant), patch.object(partie, "ORDRE", [k for k in partie.ORDRE if k in avant]):
                a = partie.Arbre(graine)
            b = partie.Arbre(graine)
            for cle in ("connues_2155", "revelations", "filiere", "rythme", "en_retard"):
                self.assertEqual(getattr(a, cle), getattr(b, cle))
            for cle in ("requis", "aides", "heures", "detours", "technos"):
                self.assertEqual(getattr(a, cle), {k: v for k, v in getattr(b, cle).items() if k in avant})
            for cle in ("impasses", "fermees"):
                self.assertEqual(getattr(a, cle), getattr(b, cle).intersection(avant))

    def test_bord_et_habitat_reels_apres_reprise(self):
        c = Jeu(graine="parole").c
        c.credits = 100000
        for k in ("tri_alliages", "matricage_froid"):
            c.bord._savoir(k, COMPRISE, ["Maud"])
        self.assertEqual(accessibles(c.bord)["presse_reprise"], "fabriquer")
        opc = dict(ferraille=1, kwh=12, heures=4)
        self.assertIn("hors_service", prevoir_bord(c, **(opc | {"ferraille": 0}))["motifs"])
        amenagement.installer(c, "presse_reprise")
        self.assertLess(c.credits, 100000)
        case = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "atelier")
        objets_bord.poser(c, "ferraille", 1, case)
        with self.assertRaises(ValueError):
            prevoir_bord(c, **(opc | {"ferraille": 2}))
        sauvegarde = json.loads(json.dumps(c.exporter()))
        h = next(x for x in c.societe["habitats"].values() if x["equipements"].get("tour") and x["pieces"].get("fabrique"))
        r = prevoir_habitat(h, SAVOIRS, ferraille=1, kwh=100, heures=100)
        self.assertEqual(r["lots"], 1)
        b = prevoir_bord(c, **opc)
        self.assertEqual((b["sorties"]["composants"], b["residus_kg"]), (17, 6))
        self.assertEqual(json.loads(json.dumps(c.exporter())), sauvegarde)
        suite = Carriere.importer(sauvegarde)
        self.assertEqual(prevoir_bord(suite, **opc), b)
        self.assertEqual(prevoir_habitat(suite.societe["habitats"][h["id"]], SAVOIRS, ferraille=1, kwh=100, heures=100), r)
        for _, tuile in suite.vaisseau.tuiles():
            if tuile["type"] == "atelier":
                tuile["etat"] = 0
        self.assertIn("support", prevoir_bord(suite, **opc)["motifs"])
