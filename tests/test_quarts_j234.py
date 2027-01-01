"""Répartition de bord au moment de la délégation, indépendamment de la mission."""
import json
import unittest
from unittest.mock import patch

from chantier import infirmerie, operateurs, quarts as Q, sante, service, vie
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit


def export(c):
    return json.dumps(c.exporter(), ensure_ascii=False)


class Repartition(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("parole")

    def navigation(self):
        c = self.c
        Q.activer(c)
        c.vie["priorites"] = dict.fromkeys(vie.TACHES, "arret")
        c.vie["priorites"].update(trajectoire="haute", pilotage="normale")
        c.vie["retards"]["trajectoire"] = 60
        # Séquelle stable, sans repos imposé. Le calcul demande plus de cognition
        # que le pilotage. Garder les heures disponibles pour ce second geste.
        sante.corps(c, "Solène")["cerveau"]["regions"]["prefrontal"] = 600
        self.assertFalse(infirmerie.malade(c, "Solène"))
        self.assertGreater(service.heures(c, "Solène"), 0)
        self.assertEqual(Q.allure(c, "Solène", "trajectoire"), 0)
        self.assertGreater(Q.allure(c, "Solène", "pilotage"), 0)

    def test_autre_titulaire_sans_perdre_les_heures_du_premier(self):
        self.navigation()
        c = self.c
        avant = export(c)
        proposition = Q.proposer(c)
        self.assertTrue(export(c) == avant)
        self.assertIn("pilotage", proposition["Solène"])
        titulaires = [n for n, taches in proposition.items() if "trajectoire" in taches]
        self.assertTrue(titulaires)
        self.assertNotIn("Solène", titulaires)
        for n in titulaires:
            self.assertGreater(Q.allure(c, n, "trajectoire"), 0)
        self.assertEqual(Q.restant(c, "trajectoire"), vie.besoins(c)["trajectoire"])

    def test_besoin_sans_titulaire_reste_decouvert(self):
        self.navigation()
        c = self.c
        for n in c.equipage:
            sante.corps(c, n)["cerveau"]["regions"]["prefrontal"] = 600
        Q.accepter(c)
        ligne = next(t for t in Q.tableau(c) if t["tache"] == "trajectoire")
        self.assertEqual(ligne["qui"], [])
        self.assertGreater(ligne["besoin"], 0)
        self.assertEqual(ligne["fait"], 0)
        self.assertEqual(ligne["retard"], 60)
        self.assertIn("pilotage", c.vie["quarts"]["gens"]["Solène"]["taches"])

    def test_ne_pas_compter_les_heures_indisponibles(self):
        c = self.c
        Q.activer(c)
        self.assertGreater(Q.allure(c, "Solène", "trajectoire"), 0)
        with patch.object(service, "heures", return_value=0):
            self.assertFalse(any(Q.proposer(c).values()))
        self.assertTrue(any(Q.proposer(c).values()))

    def test_consignes_recues_et_travail_reel_si_aptitude_perdue_en_chemin(self):
        c = self.c
        Q.activer(c)
        c.partir()
        c.vie["priorites"] = dict.fromkeys(vie.TACHES, "arret")
        c.vie["priorites"]["trajectoire"] = "haute"
        for n in c.equipage:
            if n != "Lin":
                sante.corps(c, n)["cerveau"]["regions"]["prefrontal"] = 600
        for _, tuile in c.vaisseau.tuiles():
            if tuile["type"] == "transmissions":
                tuile["etat"] = 0
        plan = Q.Plan(c)
        gens = c.vie["quarts"]["gens"]
        chef = tuple(gens[c.capitaine["nom"]]["case"])
        loin = next(k for k in sorted(plan.ilot(chef)) if plan.piece.get(k) != plan.piece.get(chef))
        gens["Lin"]["case"] = list(loin)
        moyen, delai = Q.canal(c, "Lin", plan)
        self.assertEqual(moyen, "messager")
        self.assertGreater(delai, 0)

        def route():
            return next(t for t in Q.tableau(c) if t["tache"] == "trajectoire")

        self.assertGreater(Q.allure(c, "Lin", "trajectoire"), 0)
        Q.accepter(c)
        Q.avancer(c, delai - 1)
        self.assertEqual(route()["qui"], [])
        sante.corps(c, "Lin")["cerveau"]["regions"]["prefrontal"] = 600
        c = Carriere.importer(c.exporter())
        self.assertGreater(operateurs.capacite(c, "Lin"), 0)
        self.assertEqual(Q.allure(c, "Lin", "trajectoire"), 0)
        Q.avancer(c, 1)
        self.assertEqual(route()["qui"], ["Lin"])
        Q.avancer(c, 37, 5)
        self.assertEqual(Q.moment(c, "Lin"), "travailler")
        self.assertEqual(route()["fait"], 0)
        self.assertEqual(Q.restant(c, "trajectoire"), vie.besoins(c)["trajectoire"])
        self.assertNotIn("a fini son travail", c.vie["quarts"]["gens"]["Lin"]["fait"])

        # Une variation médicale privée ne change pas le tableau. La consigne
        # reçue reste valable et le geste redevient possible sans nouvel ordre.
        avant = Q.tableau(c)
        sante.corps(c, "Lin")["cerveau"]["regions"]["prefrontal"] = 0
        self.assertGreater(Q.allure(c, "Lin", "trajectoire"), 0)
        self.assertEqual(Q.tableau(c), avant)
        Q.avancer(c, 30, 5)
        self.assertGreater(route()["fait"], 0)

    def test_deux_refus_sans_effet_puis_reception_unique_et_reprise(self):
        c = self.c
        Q.activer(c)
        dernier = next(reversed(c.equipage))
        p = sante.corps(c, dernier)
        avant = p["o2_cellulaire"]
        p["o2_cellulaire"] = 0
        self.assertEqual(operateurs.capacite(c, dernier), 0)
        # Une lecture de capacité peut compléter une ancienne fiche. Même cette
        # migration ne doit pas être publiée par une répartition refusée.
        sante.corps(c, "Maud").pop("stress")
        initial = export(c)
        for _ in range(2):
            with self.assertRaisesRegex(Interdit, "recevoir la répartition") as refus:
                Q.accepter(c)
            self.assertNotIn(dernier, str(refus.exception))
            self.assertTrue(export(c) == initial)
        p["o2_cellulaire"] = avant
        debut = len(c.vie.get("journal_recu", []))
        Q.accepter(c)
        recus = c.vie["journal_recu"][debut:]
        self.assertCountEqual([r["source"] for r in recus], list(c.equipage) * 2)
        repris = Carriere.importer(c.exporter())
        Q.activer(repris)
        self.assertEqual(repris.vie["journal_recu"][debut:], recus)
        self.assertEqual(repris.vie["quarts"]["gens"], c.vie["quarts"]["gens"])

    def test_canal_indisponible_ne_declenche_pas_la_prise_de_service(self):
        c = self.c
        self.assertFalse(Q.actif(c))
        c.vie["consignes_quart"] = [{"auteur": c.capitaine["nom"], "noms": ["Maud", "Lin"],
                                    "ensemble": False, "jour": c.jour}]
        initial = export(c)
        self.assertTrue(any(Q.proposer(c).values()))
        self.assertTrue(export(c) == initial)
        with patch.object(Q, "verifier_canal", side_effect=Interdit("injoignable")):
            with self.assertRaisesRegex(Interdit, "injoignable"):
                Q.accepter(c)
        self.assertTrue(export(c) == initial)

    def test_derniere_tache_inconnue_aucun_envoi_meme_differe(self):
        c = self.c
        Q.activer(c)
        proposition = Q.proposer(c)
        proposition[next(reversed(c.equipage))].append("inconnue")
        initial = export(c)
        with patch.object(Q, "proposer", return_value=proposition), \
                patch.object(Q, "verifier_canal", return_value=("messager", 5)):
            with self.assertRaisesRegex(Interdit, "Travail inconnu"):
                Q.accepter(c)
        self.assertTrue(export(c) == initial)

    def test_le_messager_ne_vaut_pas_reception_et_recontrole_la_capacite(self):
        c = self.c
        Q.activer(c)
        with patch.object(Q, "verifier_canal", return_value=("messager", 5)):
            Q.accepter(c)
        repris = Carriere.importer(c.exporter())
        g = repris.vie["quarts"]["gens"]["Maud"]
        self.assertFalse(g["taches"])
        self.assertFalse(g.get("fixe"))
        self.assertEqual([m["ordre"]["action"] for m in g["messages"]], ["affecter", "horaire"])
        sante.corps(repris, "Maud")["o2_cellulaire"] = 0
        for m in g["messages"]:
            self.assertEqual(m["dans"], 5)
            with self.assertRaises(Interdit):
                Q._recevoir(repris, "Maud", m["ordre"], False)
        self.assertFalse(g["taches"])
        self.assertFalse(g.get("fixe"))
