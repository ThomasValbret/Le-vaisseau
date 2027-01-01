"""Ce qui compte, et les missions qui en naissent : python3 -m unittest tests.test_enjeux"""
import json
import unittest

from chantier import demandes as DE
from chantier import histoire as H
from chantier import horloge as HOR
from chantier import intendance as INT
from chantier import quarts as Q
from chantier import sante as SA
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import executer
from societe import enjeux as J
from societe import evenements as E
from vaisseau.partie_hybride import PartieHybride


class Enjeux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Carriere(7)
        cls.c.credits = 90000
        cls.c.passer(500)
        cls.s, cls.m = cls.c.societe, cls.c.monde

    def test_les_sujets_viennent_de_ce_qui_se_passe(self):
        liste = J.principaux(self.s, self.m)
        self.assertGreaterEqual(len(liste), 4)
        self.assertEqual([x["force"] for x in liste], sorted((x["force"] for x in liste), reverse=True))
        ids = {e["id"] for e in E.en_cours(self.s, self.m)}
        self.assertTrue(all(x["pire"]["id"] in ids for x in liste))
        for suivi in self.s["enjeux"]["attendues"].values():
            lecture = E.lire_occurrence(self.s, self.m, suivi["occurrence"])
            self.assertEqual((lecture["etat"], lecture["limite"]), ("active", suivi["limite"]))

    def test_un_sujet_nourri_monte_puis_s_oublie(self):
        c = Carriere(7)
        s, m = c.societe, c.monde
        e = {"type": "raid", "lieu": "Mars", "gravite": 90}
        s["enjeux"]["sujets"] = {}
        forces = []
        for evenements in ([e],) * 3 + ((),) * 9:
            J._mesurer(s, m, evenements)
            forces.append(s["enjeux"]["sujets"].get("guerre|Mars", {"force": 0})["force"])
        self.assertLess(forces[0], forces[2])
        self.assertEqual(forces[-1], 0)

    def test_presque_toutes_les_missions_viennent_du_monde(self):
        du_monde = total = 0
        c = Carriere(8)
        for lieu in ("Terre", "Mars", "Lune", "Ceinture", "Vénus"):
            c.lieu, c.credits = lieu, 50000
            c.passer(90)
            for m in T.offres(c):
                total += 1
                du_monde += "raison" in m
                if "raison" in m:
                    self.assertIn(m["raison"], m["ordre"])
                    self.assertNotEqual(m["vers"], lieu)
                    self.assertGreater(m["jour_limite"], c.jour)
        self.assertGreater(total, 12)
        self.assertGreater(du_monde / total, 0.85)

    def test_lire_les_offres_ne_change_rien(self):
        avant = json.dumps(self.c.exporter())
        DE.besoins_du_monde(self.c)
        executer(self.c, "enjeux")
        executer(self.c, "enjeux Mars")
        self.assertEqual(json.dumps(self.c.exporter()), avant)

    def test_livrer_ou_non_change_les_stocks(self):
        for reussie in (True, False):
            c = Carriere(7)
            s = c.societe
            q = next(iter(s["stocks"]["Mars"]))
            s["stocks"]["Mars"][q] = 10
            e = next(e for e in E.en_cours(s, c.monde, "Mars") if e["type"] == "penurie" and e["ressource"] == q)
            DE.issue_mission(c, {"raison": e["texte"], "evenement": e["id"], "occurrence": e["occurrence"],
                                 "besoin": "livrer", "camp": "pour", "vers": "Mars"}, reussie)
            self.assertEqual(s["stocks"]["Mars"][q] > 10, reussie)
            self.assertEqual(e["id"] in [x["id"] for x in E.en_cours(s, c.monde)], not reussie)

    def test_se_parler_eloigne_la_guerre(self):
        c = Carriere(7)
        c.monde["hostilite"]["Mars|ONU"] = 85
        e = next(e for e in E.en_cours(c.societe, c.monde) if e["id"] == "tension|Mars|ONU")
        E.resoudre(c.societe, c.monde, e["id"], "negocier", True)
        self.assertLess(c.monde["hostilite"]["Mars|ONU"], 80)

    def test_ancienne_reservation_ne_reporte_pas_l_echeance(self):
        c = Carriere(7)
        s, m = c.societe, c.monde
        id_, a = next(iter(s["enjeux"]["attendues"].items()))
        a["limite"] = m["mois"] - 1
        s["enjeux"]["pris"] = id_
        J.avancer(s, m)
        self.assertNotIn(id_, s["enjeux"]["attendues"])
        self.assertEqual(s["regles"][id_], m["mois"])

    def test_chaque_sorte_de_mission_a_une_cause_possible(self):
        utiles = {k for l in DE.TYPES.values() for k, _ in l}
        self.assertEqual(utiles, {k for k, t in T.TYPES.items() if "quete" not in t})

    def test_une_mission_du_monde_se_joue_jusqu_au_bout(self):
        for graine in range(40):
            c = Carriere(graine)
            n = next((n for n, m in enumerate(c.offres(), 1) if "raison" in m and not T.obstacles(c, m)), None)
            if n:
                break
        c.credits = 50000
        c.accepter(n)
        c.partir()
        while c.mission:
            for i in range(1, 6):
                try:
                    c.choisir(i)
                    break
                except Exception:
                    continue
        self.assertTrue(any("ce qu'on avait promis" in t or "sans vous" in t for _, t in c.journal))


class EcheancesEnjeux(unittest.TestCase):
    evenement = "pirates|o51"

    def preparer_echeance(self, c, evenement=None):
        evenement = evenement or self.evenement
        c.jour = H.MOIS
        if "quarts" in c.vie:
            # Reconstituer la frontière de minuit sans rejouer le mois de santé.
            c.vie["quarts"]["minute"] = 0
            for nom in (c.capitaine["nom"], *c.equipage):
                SA.corps(c, nom)["minute"] = INT.minute(c) + INT.JOUR - 1
        c.societe["enjeux"]["attendues"][evenement]["limite"] = c.monde["mois"]

    def constater_echeance(self, c, evenement=None):
        evenement = evenement or self.evenement
        mois = c.monde["mois"]
        c._un_jour()
        self.assertEqual(c.monde["mois"], mois + 1)
        self.assertEqual(c.societe["regles"][evenement], mois + 1)
        self.assertNotIn(evenement, c.societe["enjeux"]["attendues"])
        self.assertNotIn(evenement, {e["id"] for e in E.en_cours(c.societe, c.monde)})

    def offre(self, c):
        return next(i for i, m in enumerate(c.offres(), 1) if m.get("evenement") == self.evenement)

    def vol(self):
        partie = PartieHybride.nouvelle()
        partie.c.accepter(self.offre(partie.c))
        partie.partir()
        return partie.c

    def test_echeance_mission_offerte_ou_acceptee_au_port(self):
        for acceptee in (False, True):
            with self.subTest(acceptee=acceptee):
                c = PartieHybride.nouvelle().c
                numero = self.offre(c)
                if acceptee:
                    c.accepter(numero)
                contrat = c.choisie
                self.preparer_echeance(c)
                self.constater_echeance(c)
                self.assertIsNone(c.mission)
                self.assertIs(c.choisie, contrat)
                self.assertNotIn(self.evenement, {m.get("evenement") for m in c.offres()})

    def test_decision_pendante_avec_titulaire_apte(self):
        c = self.vol()
        c.vie["quarts"]["voyage"] = None
        etape, drapeaux = c.etape(), list(c.drapeaux)
        self.assertIsNotNone(etape)
        self.assertNotEqual(SA.signes(c, c.capitaine["nom"])["etat"], "inconscient")
        self.preparer_echeance(c)
        self.constater_echeance(c)
        self.assertIs(c.etape(), etape)
        self.assertEqual(c.drapeaux, drapeaux)

    def test_inconscience_et_reprise_ne_retennent_pas_l_echeance(self):
        c = self.vol()
        c.vie["quarts"]["voyage"] = None
        self.preparer_echeance(c)
        nom = c.capitaine["nom"]
        SA.corps(c, nom).update(oxygenation=201, o2_cellulaire=201)
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(SA.signes(c, nom)["etat"], "inconscient")
        etape, drapeaux = c.etape(), list(c.drapeaux)
        self.constater_echeance(c)
        self.assertEqual(SA.signes(c, nom)["etat"], "inconscient")
        self.assertIs(c.etape(), etape)
        self.assertEqual(c.drapeaux, drapeaux)

    def test_quarts_nisolent_pas_une_decision_sans_titulaire_apte(self):
        c = self.vol()
        c.vie["quarts"]["voyage"] = None
        etape = c.etape()
        self.assertIsNotNone(etape)
        instant = HOR.instant(c)
        evenements = Q.avancer_secondes(c, 1)
        self.assertTrue(any(e["type"] == "decision" and e["pause"] for e in evenements))
        self.assertEqual(HOR.instant(c), instant)

        corps = SA.corps(c, c.capitaine["nom"])
        corps.update(oxygenation=201, o2_cellulaire=201)
        evenements = Q.avancer_secondes(c, 1)
        self.assertFalse(any(e["type"] == "decision" and e["pause"] for e in evenements))
        self.assertEqual(HOR.instant(c), instant + 1)
        self.assertIs(c.etape(), etape)

    def test_echeance_en_vol_avec_ou_sans_delegation_apres_deces(self):
        c = self.vol()
        Q.avancer_secondes(c, 1)
        self.preparer_echeance(c)
        for nom in (c.capitaine["nom"], *c.equipage):
            SA.declarer_deces(c, nom, "décès injecté pour la recette")
        Q._constater_deces(c)
        Q.accorder_effectif(c)
        self.assertFalse(c.vie["quarts"]["gens"])
        self.assertGreater(c.vie["solaire"]["secondes"], 0)
        self.assertIn("arrivee", c.vie["solaire"])
        sans_delegation = Carriere.importer(json.loads(json.dumps(c.exporter())))
        sans_delegation.vie.setdefault("navigation", {})["delegation"] = None
        for carriere in (c, sans_delegation):
            with self.subTest(delegation=carriere is c):
                voyage = carriere.vie["quarts"]["voyage"]
                self.assertTrue(voyage)
                self.constater_echeance(carriere)
                self.assertIs(carriere.vie["quarts"]["voyage"], voyage)
                self.assertEqual(carriere.mission["contenu"]["evenement"], self.evenement)
                self.assertIsNone(E.resoudre(carriere.societe, carriere.monde, self.evenement, "proteger", True))

    def test_parcours_historique_par_jours(self):
        c = Carriere("parole")
        c.partir()
        self.assertIsNotNone(c.mission)
        self.assertNotIn("quarts", c.vie)
        evenement = "colere|Ceinture"
        c.mission["contenu"]["evenement"] = evenement
        self.preparer_echeance(c, evenement)
        self.constater_echeance(c, evenement)


if __name__ == "__main__":
    unittest.main()
