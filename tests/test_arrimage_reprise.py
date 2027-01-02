"""De la découverte du conditionnement à la livraison de chutes à bord."""
import json
import unittest
from unittest.mock import patch

from chantier import amenagement, contenu, objets_bord as OB, pieces, quarts, rangements
from chantier.carriere import Carriere
from chantier.reprise_metaux import diagnostiquer
from chantier.vaisseau import Interdit, recette
from objets.catalogue import fabricables
from objets.physique import CASE
from technologies.bord import COMPRISE
from technologies.monde import Monde
from technologies.partie import Arbre
from vaisseau.jeu import Jeu


PROCEDE = "conditionnement_reprise"
MOBILIER = ("ratelier_reprise", "benne_chutes")


class Conditionnement(unittest.TestCase):
    def test_decouverte_locale_et_diffusion(self):
        monde = Monde(Arbre("parole"))
        self.assertEqual(monde.chance(PROCEDE), 0)
        monde.decouvrir("tri_alliages", "Mars")
        self.assertGreater(monde.chance(PROCEDE), 0)
        self.assertTrue(set(MOBILIER).isdisjoint(fabricables(monde, "Mars")))
        monde.decouvrir(PROCEDE, "Mars")
        self.assertTrue(set(MOBILIER).issubset(fabricables(monde, "Mars")))
        self.assertTrue(set(MOBILIER).isdisjoint(fabricables(monde, "Terre")))
        monde.avancer(60)
        self.assertTrue(set(MOBILIER).issubset(fabricables(monde, "Terre")))

    def test_coherence_des_modeles_a_vide(self):
        for type_ in MOBILIER:
            f = pieces.fiche(type_, "acier")
            self.assertEqual(f.masse, 1000 * recette(type_, "acier")[0])
            objet = OB.fiche(type_)
            self.assertEqual((f.masse, 1000 * f.volume), (objet.masse, objet.litres))
            self.assertLess(pieces.fiche(type_, "aluminium").masse, f.masse)


class Arrimage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Jeu(graine="parole").c
        c.credits, c.relations["ONU"], c.echelon = 100000, 100, contenu.CHANTIER
        for ident in ("tri_alliages", "matricage_froid"):
            c.bord._savoir(ident, COMPRISE, ["Maud"])
        amenagement.installer(c, "presse_reprise")
        plan = quarts.Plan(c)
        occupees = {tuple(p["case"]) for p in OB.etat(c)["piles"]}
        cls.ratelier, cls.benne = [k for k in plan.libres if k in plan.air and k not in occupees][:2]
        cls.atelier = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "atelier")
        cls.avant = json.dumps(c.exporter())
        c.bord._savoir(PROCEDE, COMPRISE, ["Maud"])
        for type_, case in zip(MOBILIER, (cls.ratelier, cls.benne)):
            c.poser(type_, [case], "acier")
        cls.commande = json.dumps(c.exporter())
        c.passer(2)
        cls.tuiles = [c.vaisseau.cases[k]["equipement"].copy() for k in (cls.ratelier, cls.benne)]
        cls.fin = json.dumps(c.exporter())

    def setUp(self):
        self.c = Carriere.importer(json.loads(self.fin))

    def test_savoir_matiere_delai_et_identite_a_la_reprise(self):
        avant = Carriere.importer(json.loads(self.avant))
        with self.assertRaisesRegex(Interdit, "inconnue"):
            avant.poser(MOBILIER[0], [self.ratelier], "acier")
        commande = Carriere.importer(json.loads(self.commande))
        self.assertAlmostEqual(avant.stock["acier"] - commande.stock["acier"], 0.549)
        self.assertEqual([t["type"] for t in commande.travaux], list(MOBILIER))
        self.assertTrue(all(t["reste"] > 0 for t in commande.travaux))
        for k, type_, initiale in zip((self.ratelier, self.benne), MOBILIER, self.tuiles):
            self.assertFalse(commande.vaisseau.cases[k].get("equipement"))
            t = self.c.vaisseau.cases[k]["equipement"]
            self.assertEqual((t["type"], t["materiau"]), (type_, "acier"))
            self.assertEqual(t, initiale)
        self.assertNotEqual(self.tuiles[0]["composant_id"], self.tuiles[1]["composant_id"])

    def test_un_seul_chemin_de_pose_et_des_destinations_effectives(self):
        c = self.c
        self.assertTrue(set(MOBILIER).isdisjoint(amenagement.catalogue(c)))
        for type_ in MOBILIER:
            with self.assertRaises(Interdit):
                amenagement.installer(c, type_)
        plan = quarts.Plan(c)
        for objet, attendues in (("chutes_triees", {self.ratelier, self.benne}),
                                 ("ferraille", {self.ratelier}), ("composants", {self.ratelier}),
                                 ("dechets", set())):
            meubles = {self.ratelier, self.benne}
            direct = {k for k in meubles if not rangements.peut_ranger(c.vaisseau, OB.fiche(objet), k)}
            self.assertEqual(direct, attendues)
            self.assertEqual(meubles.intersection(OB.places(c, plan, objet)), attendues)
        self.assertTrue(any(t["type"] == "soute" and not OB.refus(c, "composants", k)
                            for k, t in c.vaisseau.tuiles()))

    def test_separation_poids_volume_et_avarie(self):
        c = self.c
        with patch.object(c.vaisseau, "bilan", side_effect=AssertionError):
            for objet, n in (("ferraille", 4), ("composants", 70), ("chutes_triees", 32)):
                self.assertEqual(OB.libre(c, self.ratelier, objet), n)
                OB.poser(c, objet, n, self.ratelier)
                self.assertIn("plein", OB.refus(c, objet, self.ratelier))
            self.assertEqual(OB.libre(c, self.benne, "chutes_triees"), 400)
        for objet in ("medicaments", "dechets", "sang"):
            self.assertTrue(OB.refus(c, objet, self.ratelier))
        for objet in ("composants", "ferraille", "dechets"):
            self.assertTrue(OB.refus(c, objet, self.benne))
        c.vaisseau.cases[self.benne]["equipement"]["etat"] = 0
        self.assertEqual(OB.libre(c, self.benne, "chutes_triees"), 0)
        c.vaisseau.cases[self.ratelier]["structure"]["etat"] = 0
        self.assertIn("pont", OB.refus(c, "composants", self.ratelier))
        self.assertIn("chutes_triees", {p["objet"] for p in OB.etat(c)["piles"]})

    def devis(self, bac):
        pile = next(p for p in OB.etat(self.c)["piles"] if tuple(p["case"]) == self.ratelier
                    and p["objet"] == "ferraille")
        return diagnostiquer(self.c, pile_id=pile["id"], charges_triees=4, case_atelier=self.atelier,
                             case_composants=self.ratelier, case_chutes=list(bac), kwh=48, heures=16,
                             interdit=False)

    def test_devis_sans_reservation_et_benne_de_debordement(self):
        OB.poser(self.c, "ferraille", 4, self.ratelier)
        avant = json.dumps(self.c.exporter(), sort_keys=True)
        d = self.devis(self.ratelier)
        self.assertEqual(d["sorties"], {"composants": 68, "chutes_triees": 24})
        self.assertEqual((d["a_acheminer_kg"], d["heures"], d["kwh"]), (160, 16, 48))
        self.assertEqual(json.dumps(self.c.exporter(), sort_keys=True), avant)
        OB.poser(self.c, "chutes_triees", 26, self.ratelier)
        self.assertEqual(self.devis(self.ratelier)["lots"], 1)
        self.assertEqual(self.devis(self.benne)["lots"], 4)
        self.c.vaisseau.cases[self.ratelier]["equipement"]["etat"] = 0
        self.assertEqual(self.devis(self.ratelier)["lots"], 0)

    def test_la_case_commune_ne_fournit_pas_deux_fois_son_volume(self):
        # Une pile encombrait déjà le pont avant la pose du meuble.
        OB.poser(self.c, "ferraille", 4, self.ratelier)
        libre = CASE - 4 * OB.fiche("ferraille").litres
        n = (libre - 52) // OB.fiche("tissus").litres
        OB.poser(self.c, "tissus", int(n), self.ratelier)
        d = self.devis(self.ratelier)
        self.assertEqual(d["places_unites"]["composants"], 17)
        self.assertGreaterEqual(d["places_unites"]["chutes_triees"], 6)
        self.assertEqual((d["lots"], d["manques_l"]), (0, {"case": 5}))
        self.assertEqual(self.devis(self.benne)["lots"], 1)

    def test_transfert_avec_reprise_pendant_le_portage(self):
        c = self.c
        OB.poser(c, "chutes_triees", 6, self.ratelier)
        pile = OB.etat(c)["piles"][-1]
        quarts.ordonner(c, "Lin", {"quoi": "ranger", "pile": pile["id"], "case": self.benne})
        for _ in range(60):
            quarts.avancer(c)
            if (c.vie["quarts"]["gens"]["Lin"]["ordre"] or {}).get("charge"):
                break
        self.assertTrue(c.vie["quarts"]["gens"]["Lin"]["ordre"]["charge"])
        self.assertEqual(OB.libre(c, self.benne, "chutes_triees"), 400)
        suite = Carriere.importer(json.loads(json.dumps(c.exporter())))
        for _ in range(60):
            quarts.avancer(suite)
            if OB.libre(suite, self.benne, "chutes_triees") < 400:
                break
        self.assertEqual([(tuple(p["case"]), p["nombre"]) for p in OB.etat(suite)["piles"]
                          if p["objet"] == "chutes_triees"], [(self.benne, 6)])
