"""Le lieu, la convention et la nouvelle vieillissent indépendamment du contrat."""

import json
import unittest
from copy import deepcopy
from random import Random
from unittest.mock import patch

from chantier import histoire as H
from chantier.carriere import Carriere
from societe import apprentissage as AP
from societe import enjeux as J
from societe import evenements as E
from societe import factions as F
from societe import habitats as B
from societe import origines as O
from societe import populations as G
from societe import reseau as R
from societe import volontes as V
from societe.catalogue import org
from tests.test_societe import mois


def reprendre(c):
    d = json.loads(json.dumps(c.exporter()))
    with patch.object(R, "origines", side_effect=AssertionError), patch.object(H, "nouveau", side_effect=AssertionError):
        return Carriere.importer(d)


class HistoireLocale(unittest.TestCase):
    def test_pallas_avant_le_relais_et_un_seul_depart(self):
        auteurs, accords = set(), set()
        for graine in ("parole", "fer", "x", "pallas"):
            c = Carriere(graine)
            m, s = c.monde, c.societe
            ancien = H.nouveau(graine)
            pallas, = [f for f in ancien["faits"] if f.get("lieu") == "Pallas" and f["type"] == "faux_message"]
            auteurs.add(pallas["f"])
            self.assertEqual((H.INCIDENT, 1312, "Pallas"), (pallas["mois"], pallas["morts"], pallas["lieu"]))
            self.assertEqual(m["faits"][:pallas["id"] + 1], ancien["faits"][:pallas["id"] + 1])
            self.assertEqual((m["mois"], s["debut"], c.mois(1)), (H.MOIS_DE_DEPART,) * 3)
            self.assertEqual((s["mois_techno"], c.bord.monde.mois), (0, 0))
            for a in O.contextes(s, m, debut=0, fin=m["mois"]):
                self.assertLessEqual(s["habitats"][a["habitat"]]["ne"], a["mois"])
                self.assertLessEqual(s["infras"][a["site"]]["ne"], a["mois"])
                self.assertTrue(all(i < a["fait"] for i in a["causes"]))
                accords.add(tuple(a["institutions"]))
        self.assertGreater(len(auteurs), 1)
        self.assertGreater(len(accords), 1)

    def test_acte_public_sans_temoin_invente_ni_reception_gratuite(self):
        m, s = R.origines("parole")
        self.assertEqual((m, s), R.origines("parole"))
        avant = deepcopy((m, s))
        accord, cours = O.contextes(s, m, debut=136, fin=137, region="Mars", habitat="h248", institution="serres")
        self.assertEqual(cours["causes"], [accord["fait"]])
        self.assertEqual(cours["signataires"], [])
        self.assertEqual(len(accord["signataires"]), 2)
        for p, o in zip(accord["signataires"], accord["institutions"]):
            self.assertEqual(s["ames"][p]["org"], o)
            self.assertTrue(any(f"[{accord['fait']}]" in t for _, t in s["ames"][p]["vecu"]))
        self.assertEqual(O.contextes(s, m, debut=0, fin=135, habitat="h248"), [])
        self.assertEqual(O.contextes(s, m, debut=136, fin=137, habitat="h248", region="Terre"), [])
        accord["signataires"].clear()
        self.assertEqual((m, s), avant)
        fait = H.fait(m, cours["fait"])
        self.assertIsNone(R.vu_du_bord(s, m, fait))
        nouvelle, = [n for n in s["nouvelles"] if n["fait"] == fait["id"]]
        self.assertEqual(set(nouvelle["recues"]), set(cours["institutions"]))
        self.assertEqual(nouvelle["mois"], cours["mois"])
        R._a_bord(s, m, org(s, fait["qui"]).lieu)
        self.assertEqual(R.vu_du_bord(s, m, fait)[0], cours["texte"])
        date, _, _, source = s["bord"][str(fait["id"])]
        self.assertEqual(date, m["mois"])
        self.assertIn(source, cours["institutions"])

    def test_succession_sans_reecriture_de_la_signature(self):
        c = Carriere("parole")
        acte, = O.contextes(c.societe, c.monde, debut=136, fin=136, habitat="h248")
        preuve = acte["signatures"][0]
        personne, o = preuve["personne"], preuve["institution"]
        self.assertEqual(preuve["nom"], c.societe["ames"][personne]["nom"])
        V.mourir(c.societe, c.monde, Random(42), personne, None)
        c = reprendre(c)
        self.assertNotIn(personne, c.societe["ames"])
        self.assertNotEqual(c.societe["orgs"][o]["dirigeant"], personne)
        lu, = O.contextes(c.societe, c.monde, debut=136, fin=136, habitat="h248")
        self.assertEqual(lu, acte)
        lu["signatures"][0].clear()
        self.assertEqual(H.fait(c.monde, acte["fait"])["signatures"][0], preuve)

    def test_convention_en_cours_travail_unique_et_formation_collective(self):
        m, s = R.origines("parole")
        h = "h267"
        y = s["habitats"][h]
        acte = H.fait(m, y["convention_ecole"])
        a, b = acte["qui"], acte["partenaire"]
        caisses = B.bourse(s, a), B.bourse(s, b)
        reserves = F.reserves(s, h)
        H.avancer(m)
        AP.avancer(s, m)
        fait = H.fait(m, y["convention_ecole"])
        self.assertEqual((fait["type"], fait["causes"]), ("apprentissage", [acte["id"]]))
        self.assertGreater(fait["apres"], fait["avant"])
        self.assertEqual(y["equipements"]["metiers"], fait["apres"])
        self.assertEqual((B.bourse(s, a), B.bourse(s, b)), (caisses[0] - fait["prix"], caisses[1] + fait["prix"]))
        for q, n in reserves.items():
            self.assertAlmostEqual(F.reserves(s, h)[q], n - fait["jours"].get(q, 0))
        apres = deepcopy((m, s))
        AP.avancer(s, m)
        self.assertEqual((m, s), apres)
        temoin = deepcopy(s)
        del temoin["habitats"][h]["convention_ecole"]
        G.poser(s, m)
        G.poser(temoin, m)
        self.assertGreater(y["peuple"]["education"], temoin["habitats"][h]["peuple"]["education"])
        self.assertGreater(F.production(s, h)["pièces"], F.production(temoin, h)["pièces"])

    def test_contrat_repris_ne_fabrique_rien_et_ne_remplace_pas_une_livraison(self):
        c = Carriere("pallas")
        c.recruter("machines")
        besoin = O.demande_reemploi(c.societe, c.monde, "h234")
        ref = besoin["occurrence"]
        numero = next(i for i, o in enumerate(c.offres(), 1) if o.get("occurrence") == ref)
        c.accepter(numero)
        c = reprendre(c)
        m, s = c.monde, c.societe
        self.assertEqual(c.choisie["occurrence"], ref)
        y = s["habitats"]["h234"]
        stock, outils = F.reserves(s, "h234"), deepcopy(y["equipements"])
        info = y["peuple"]["information"]
        # Frontière métier de l'inspection, sans prétendre avoir effectué le trajet.
        self.assertIsNone(E.resoudre_contrat(s, m, dict(c.choisie, besoin="reparer"), True))
        self.assertTrue(E.resoudre_contrat(s, m, c.choisie, True))
        self.assertGreater(y["peuple"]["information"], info)
        self.assertEqual((F.reserves(s, "h234"), y["equipements"]), (stock, outils))
        self.assertEqual(O.demande_reemploi(s, m, "h234"), besoin)
        d = reprendre(c)
        self.assertIsNone(E.resoudre_contrat(d.societe, d.monde, d.choisie, True))
        self.assertEqual(len(E.lire_occurrence(d.societe, d.monde, ref)["effets"]), 1)

    def test_penurie_et_perte_du_site(self):
        m, s = R.origines("x")
        h = "h247"
        y = s["habitats"][h]
        demande = O.demande_reemploi(s, m, h)
        ref = demande["occurrence"]
        stock, outils = F.reserves(s, h), deepcopy(y["equipements"])
        H.avancer(m)
        AP.avancer(s, m)
        self.assertEqual((stock, outils), (F.reserves(s, h), y["equipements"]))
        self.assertEqual(demande, O.demande_reemploi(s, m, h))
        s["infras"][demande["site"]]["etat"] = 0
        AP.avancer(s, m)
        E.actualiser(s, m)
        self.assertIsNone(O.demande_reemploi(s, m, h))
        self.assertEqual(E.lire_occurrence(s, m, ref)["etat"], "caduque")
        self.assertEqual(O.contextes(s, m, debut=m["mois"], fin=m["mois"], habitat=h)[-1]["causes"], [demande["fait"]])
        self.assertEqual((stock, outils), (F.reserves(s, h), y["equipements"]))

    def test_reapprovisionnement_du_lieu_sans_contrat_ni_debit_du_bord(self):
        c = Carriere("x")
        h = "h247"
        s, m = c.societe, c.monde
        besoin = O.demande_reemploi(s, m, h)
        # Apport témoin au stock local réel, en jours. Aucun lot industriel déduit.
        for q in (*F.VITALES, "pièces"):
            F.ravitailler(s, h, q, 60)
        H.avancer(m)
        AP.avancer(s, m)
        E.actualiser(s, m)
        self.assertIsNone(O.demande_reemploi(s, m, h))
        cours = H.fait(m, s["habitats"][h]["convention_ecole"])
        self.assertEqual((cours["type"], cours["causes"]), ("apprentissage", [besoin["fait"]]))
        ref = besoin["occurrence"]
        self.assertEqual(E.lire_occurrence(s, m, ref)["etat"], "caduque")
        ancien = {"occurrence": ref, "evenement": ref["cle"], "besoin": "inspecter", "camp": "pour"}
        self.assertIsNone(E.resoudre_contrat(s, m, ancien, True))
        self.assertEqual(c.credits, 1500)

    def test_outils_en_etat_ou_ecole_fermee_sans_demande_artificielle(self):
        m, s = R.origines("parole")
        y = s["habitats"]["h267"]
        del y["convention_ecole"]
        avant = len(m["faits"])
        etat = y["equipements"]["metiers"]
        y["equipements"]["metiers"] = 100
        AP._signer(s, m, y)
        y["equipements"]["metiers"] = etat
        y["pieces"]["ecole"] = 0
        AP._signer(s, m, y)
        self.assertNotIn("convention_ecole", y)
        self.assertEqual(len(m["faits"]), avant)

    def test_hors_selection_puis_hors_actualite_sans_navire_anonyme(self):
        m, s = R.origines("x")
        besoin = O.demande_reemploi(s, m, "h247")
        ref = besoin["occurrence"]
        for _ in range(161):
            B.fait(s, m, "discours", "Terre", "Débat au Conseil")
        self.assertNotIn(ref, [e["occurrence"] for e in E.en_cours(s, m)])
        J.avancer(s, m)
        lecture = E.lire_occurrence(s, m, ref)
        self.assertEqual((lecture["depuis"], lecture["limite"]), (besoin["mois"], besoin["mois"] + 11))
        while m["mois"] <= lecture["limite"]:
            H.avancer(m)
            J.avancer(s, m)
        archive = E.lire_occurrence(s, m, ref)
        self.assertEqual(archive["etat"], "caduque")
        self.assertEqual(archive["echeance"]["limite"], lecture["limite"])
        self.assertFalse(archive.get("effets"))
        self.assertEqual(O.demande_reemploi(s, m, "h247"), besoin)
        for _ in range(H.OUBLI + 1):
            H.avancer(m)
        accord, demande = O.contextes(s, m, debut=0, fin=141, habitat="h247")
        self.assertEqual(demande["causes"], [accord["fait"]])

    def test_sans_capitaine_et_reprise_en_cours_de_mois(self):
        c = Carriere("parole")
        m, t, s = c.monde, c.bord.monde, c.societe
        acte = s["habitats"]["h267"]["convention_ecole"]
        mois(m, t, s, lieu=None)
        cours = H.fait(m, s["habitats"]["h267"]["convention_ecole"])
        self.assertEqual((cours["type"], cours["causes"]), ("apprentissage", [acte]))
        self.assertEqual((m["mois"], t.mois, s["mois_techno"]), (s["debut"] + 1, 1, 1))
        continu, coupe = Carriere("parole"), Carriere("parole")
        continu.passer(H.MOIS)
        coupe.passer(10)
        coupe = reprendre(coupe)
        coupe.passer(H.MOIS - 10)
        self.assertEqual(continu.monde, coupe.monde)
        self.assertEqual(continu.societe, coupe.societe)
        self.assertEqual(coupe.societe, reprendre(coupe).societe)
