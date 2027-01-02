"""Fondations, scissions et changements de tutelle à effectif libre."""

import json
import unittest
from copy import deepcopy
from random import Random
from unittest.mock import patch

from chantier import histoire as H
from chantier.carriere import Carriere
from societe import ames as A
from societe import communautes as C
from societe import enjeux as J
from societe import evenements as E
from societe import factions as F
from societe import habitats as B
from societe import origines as O
from societe import reseau as R
from societe import volontes as V
from societe.catalogue import LIEUX, au, org
from tests.test_societe import mois


def reprendre(c):
    donnees = json.loads(json.dumps(c.exporter()))
    with patch.object(H, "nouveau", side_effect=AssertionError), patch.object(R, "origines", side_effect=AssertionError):
        return Carriere.importer(donnees)


def developper(c):
    # Peupler le témoin au-delà des deux anciens quotas, sans simuler les fondations.
    r = Random(53)
    while len(c.societe["orgs"]) <= 130:
        V.naissance(c.societe, c.monde, r, "laboratoire", "Mars", None, None)


class Transmission(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("pallas")
        self.s, self.m = self.c.societe, self.c.monde
        self.r = Random(7)

    def actes(self, **filtres):
        return O.institutions(self.s, self.m, debut=0, fin=self.m["mois"], **filtres)

    def test_le_patronyme_de_la_succession_survit_aux_homonymes(self):
        o = next(iter(self.s["orgs"]))
        with patch.object(A, "PRENOMS", ("Unique",)):
            ids = [A.naitre(self.s, self.m["mois"], o, self.r, famille="Famille") for _ in range(3)]
        noms = {self.s["ames"][i]["nom"] for i in ids}
        self.assertEqual(len(noms), 3)
        self.assertTrue(all(nom.endswith(" Famille") for nom in noms))

    def test_ni_attribution_retroactive_ni_divulgation(self):
        s, m = self.s, self.m
        B.fait(s, m, "independance", "Terre", "Ancienne autonomie", habitat="h234")
        B.fait(s, m, "creation", "Terre", "Fondation clandestine", institution="test", secret=True)
        avant = deepcopy((s, m))
        self.assertEqual(self.actes(), [])
        self.assertEqual((s, m), avant)

    def test_le_manque_local_mobilise_une_personne_de_metier(self):
        developper(self.c)
        s, m = self.s, self.m
        lieu = next(l for l in LIEUX if not any(org(s, o).genre == "banque" for o in au(s, l)))
        o = V.naissance(s, m, self.r, "corporation", lieu, None, None)
        p = A.naitre(s, m["mois"], o, self.r, "industriel")
        x = s["ames"][p]
        x["fortune"] = 20
        self.assertIsNone(V._relever(s, m, self.r, p, "s'enrichir"))
        x["fortune"] = 40
        self.assertIsNone(V._relever(s, m, self.r, p, "découvrir"))
        self.assertIsNone(V._relever(s, m, self.r, s["orgs"][o]["dirigeant"], "s'enrichir"))
        pop = s["population"][lieu]
        s["population"][lieu] = 0
        self.assertIsNone(V._relever(s, m, self.r, p, "s'enrichir"))
        s["population"][lieu] = pop
        avant = s["naissances"]
        banque = V._relever(s, m, self.r, p, "s'enrichir")
        self.assertEqual(s["naissances"], avant + 1)
        self.assertEqual((org(s, banque).genre, x["org"], s["orgs"][banque]["dirigeant"]), ("banque", banque, p))
        acte, = self.actes(dirigeant=p)
        self.assertEqual((acte["origine"], acte["service"]), (o, "banque"))
        self.assertEqual(x["fortune"] + B.bourse(s, banque) + H.fait(m, acte["fait"])["frais"], 40)
        q = A.naitre(s, m["mois"], o, self.r, "industriel")
        s["ames"][q]["fortune"] = 60
        self.assertIsNone(V._relever(s, m, self.r, q, "s'enrichir"))
        # L'absence de manque ne bloque pas pour autant une entreprise concurrente.
        s["ames"][q]["valeurs"] = {k: -v for k, v in s["orgs"][o]["culture"].items()}
        V._suivre(s, m, Random(31), None, q, "protéger les gens")
        self.assertNotEqual(s["ames"][q]["org"], o)
        self.assertEqual(org(s, s["ames"][q]["org"]).genre, "corporation")

    def test_scission_succession_puis_absorption_sans_recrire_la_fondation(self):
        developper(self.c)
        s, m = self.s, self.m
        o = V.naissance(s, m, self.r, "laboratoire", "Mars", None, None)
        p = A.naitre(s, m["mois"], o, self.r, "scientifique")
        s["ames"][p]["fortune"] = 9.5
        e = s["orgs"][o]
        e["cohesion"] = 21
        e["culture"] = dict(s["ames"][e["dirigeant"]]["valeurs"])
        V._se_rassembler(s, m, Random(1), o)
        neuf = s["ames"][p]["org"]
        self.assertNotEqual(neuf, o)
        self.assertEqual((B.bourse(s, o), B.bourse(s, neuf), B.bourse(s, p)), (25, 9.5, 0))
        ancien, = self.actes(institution=o)
        self.assertEqual((ancien["type"], ancien["dirigeant"], ancien["institution"]), ("scission", p, neuf))
        i = B.poser(s, "laboratoire", "mars", neuf, m["mois"])
        V.mourir(s, m, self.r, p, None)
        self.assertNotEqual(s["orgs"][neuf]["dirigeant"], p)
        V.dissoudre(s, m, self.r, neuf, repreneur=o)
        c = reprendre(self.c)
        self.assertEqual(c.societe["infras"][i]["proprio"], o)
        self.assertNotIn(neuf, c.societe["orgs"])
        naissance, fin = O.institutions(c.societe, c.monde, debut=0, fin=m["mois"], institution=neuf)
        self.assertEqual(naissance, ancien)
        self.assertEqual((fin["repreneur"], fin["fondation"]), (o, ancien["fait"]))
        self.assertNotIn(ancien["fait"], H.fait(c.monde, fin["fait"])["causes"])
        self.assertNotEqual(neuf, V.naissance(c.societe, c.monde, self.r, "laboratoire", "Mars", None, None))

    def test_un_petit_effectif_ne_fabrique_pas_un_organisme(self):
        s, m = self.s, self.m
        for o in list(s["orgs"]):
            if len(s["orgs"]) < 85:
                break
            if not V.intouchable(s, o):
                V.dissoudre(s, m, self.r, o)
        self.assertLess(len(s["orgs"]), 85)
        # Sans initiative ni revendication locale, le seul décompte ne finance rien.
        avant = set(s["orgs"])
        with patch.object(V, "_vouloir"):
            for _ in range(24):
                H.avancer(m)
                V.mois_des_organismes(s, m, self.r)
        self.assertEqual(set(s["orgs"]), avant)

    def test_la_communaute_a_besoin_de_personnes_et_d_une_place(self):
        developper(self.c)
        s, m = self.s, self.m
        pop = s["population"]["Terre"]
        s["population"]["Terre"] = 0
        avant = deepcopy((s, m))
        self.assertIsNone(C.fonder(s, m, self.r, "bouddhistes"))
        self.assertEqual((s, m), avant)
        s["population"]["Terre"] = pop
        with patch.object(B, "occupes", return_value=10**9):
            self.assertIsNone(C.fonder(s, m, self.r, "bouddhistes"))
        total = sum(s["population"].values())
        with patch.object(C, "PAR_AN", 12):
            C.avancer(s, m, self.r)
        acte, = self.actes()
        self.assertEqual(acte["type"], "communaute")
        self.assertEqual(s["habitats"][acte["habitat"]]["proprio"], acte["institution"])
        self.assertAlmostEqual(total, sum(s["population"].values()))

    def test_autonomie_sans_population_ou_habitat_clandestin(self):
        s, m = self.s, self.m
        y = s["habitats"]["h234"]
        for situation in ({"population": 0}, {"secret": True}, {"etat": 0}, {"autonomie": 65}):
            copie = deepcopy(s)
            copie["habitats"][y["id"]].update({"autonomie": 100} | situation)
            avant = deepcopy((copie, m))
            V.independance(copie, m, self.r, y["id"])
            self.assertEqual((copie, m), avant)

    def test_la_commune_ne_reprend_pas_le_contrat_de_l_ancienne_ecole(self):
        c, s, m, h = self.c, self.s, self.m, "h234"
        developper(c)
        c.recruter("machines")
        y = s["habitats"][h]
        demande = O.demande_reemploi(s, m, h)
        ref = demande["occurrence"]
        c.accepter(next(i for i, o in enumerate(c.offres(), 1) if o.get("occurrence") == ref))
        outils, reserves, proprietaire = deepcopy(y["equipements"]), F.reserves(s, h), y["proprio"]
        y["autonomie"] = 100
        V.independance(s, m, self.r, h)
        J.avancer(s, m)
        acte, = self.actes(habitat=h)
        self.assertEqual((acte["origine"], acte["institution"]), (proprietaire, F.tutelle(s, h)))
        self.assertEqual((outils, reserves), (y["equipements"], F.reserves(s, h)))
        self.assertNotIn("convention_ecole", y)
        retrait = O.contextes(s, m, debut=0, fin=m["mois"], habitat=h)[-1]
        self.assertEqual(retrait["causes"], [demande["fait"], acte["fait"]])
        d = reprendre(c)
        s, m = d.societe, d.monde
        self.assertEqual(E.lire_occurrence(s, m, ref)["etat"], "caduque")
        avant = deepcopy(d.exporter())
        self.assertIsNone(E.resoudre_contrat(s, m, d.choisie, True))
        self.assertEqual(d.exporter(), avant)
        politique = E.lire_occurrence(s, m, acte["occurrence"])["evenement"]
        self.assertEqual((politique["pour"], politique["contre"]), (acte["institution"], proprietaire))
        self.assertIn("negocier", politique["besoins"])
        V.dissoudre(s, m, self.r, acte["institution"], repreneur=proprietaire)
        J.avancer(s, m)
        self.assertEqual(E.lire_occurrence(s, m, acte["occurrence"])["etat"], "caduque")

    def test_la_decision_locale_survit_hors_affichage_sans_reponse_ni_navire(self):
        s, m = self.s, self.m
        y = s["habitats"]["h234"]
        y["autonomie"] = 100
        V.independance(s, m, self.r, y["id"])
        for _ in range(161):
            B.fait(s, m, "discours", "Mars", "Débat")
        J.avancer(s, m)
        acte, = self.actes(habitat=y["id"])
        ref = acte["occurrence"]
        self.assertNotIn(ref, [a["occurrence"] for a in E.en_cours(s, m)])
        debut = E.lire_occurrence(s, m, ref)
        self.assertEqual(debut["limite"], debut["evenement"]["fin"] - 1)
        while m["mois"] <= debut["limite"]:
            H.avancer(m)
            J.avancer(s, m)
        fin = E.lire_occurrence(s, m, ref)
        self.assertEqual(fin["etat"], "caduque")
        self.assertFalse(fin.get("effets"))
        self.assertEqual(fin["echeance"]["limite"], debut["limite"])
        self.assertEqual(self.actes(habitat=y["id"]), [acte])

    def test_seule_la_partie_concernee_recoit_le_benefice_une_fois(self):
        s, m = self.s, self.m
        s["habitats"]["h234"]["autonomie"] = 100
        V.independance(s, m, self.r, "h234")
        J.avancer(s, m)
        acte, = self.actes(habitat="h234")
        ref = acte["occurrence"]
        caisse = E.lire_occurrence(s, m, {"cle": "dette|" + acte["institution"], "numero": 1})
        self.assertNotIn("créanciers", caisse["evenement"]["texte"])
        contrat = {"occurrence": ref, "evenement": ref["cle"], "camp": "pour", "besoin": "negocier"}
        avant = deepcopy((s, m))
        for modification in ({"camp": "tiers"}, {"besoin": "saboter"}, {"camp": "contre", "besoin": "livrer"}):
            self.assertIsNone(E.resoudre_contrat(s, m, contrat | modification, True))
        self.assertEqual((s, m), avant)
        self.assertTrue(E.resoudre_contrat(s, m, contrat, True))
        d = reprendre(self.c)
        s, m = d.societe, d.monde
        self.assertIsNone(E.resoudre_contrat(s, m, contrat | {"effet_occurrence_applique": False}, True))
        effet, = E.lire_occurrence(s, m, ref)["effets"]
        self.assertEqual((effet["beneficiaire"], effet["autre"]), (acte["institution"], acte["origine"]))

    def test_meme_mois_sans_joueur_en_continu_et_apres_reprise(self):
        c = self.c
        developper(c)
        c.societe["habitats"]["h234"]["autonomie"] = 100
        d = reprendre(c)
        for partie in (c, d):
            mois(partie.monde, partie.bord.monde, partie.societe, lieu=None)
        acte, = self.actes(habitat="h234")
        self.assertEqual(acte["type"], "independance")
        self.assertEqual((d.monde, d.societe), (c.monde, c.societe))
        e = reprendre(d)
        self.assertEqual((d.monde, d.societe), (e.monde, e.societe))
