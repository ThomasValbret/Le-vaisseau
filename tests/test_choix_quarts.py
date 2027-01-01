"""Délégation pendant une alerte de carrière, de la décision à la réception."""
import json
import unittest
from unittest.mock import patch

from chantier import horloge, quarts, sante, vie
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu


class Delegation(unittest.TestCase):
    def setUp(self):
        self.jeu = Jeu(graine="parole")
        c = self.jeu.c
        c.postes["second"] = "Pavel"
        c.partir()
        for nom in ("Jun", "Nour", "Lin"):
            c.equipage[nom]["confiance"] = 50
        c.vie["retards"]["trajectoire"] = vie.ALERTE
        self.assertTrue(c.gronder(3, "route"))
        self.numero = next(i for i, (choix, _) in enumerate(c.choix(), 1)
                           if choix["effets"].get("apaiser") == "quarts")

    def test_refus_sans_ordre_ni_effet_puis_delegation_unique(self):
        j, c = self.jeu, self.jeu.c
        demande = {"type": "ligne", "ligne": str(self.numero)}
        dernier = next(reversed(c.equipage))
        corps = sante.corps(c, dernier)
        oxygene = corps["o2_cellulaire"]
        corps["o2_cellulaire"] = 0
        initial = j.etat()
        avant = json.dumps(c.exporter())
        with self.assertRaises(Interdit):
            c.choisir(self.numero)
        self.assertTrue(json.dumps(c.exporter()) == avant)
        for _ in range(2):
            r = j.agir(demande)
            self.assertTrue(r["refus"])
            self.assertNotIn(dernier, r["refus"])
            self.assertEqual(r["decision"], initial["decision"])
            self.assertEqual(r["console"], initial["console"])
            self.assertTrue(json.dumps(c.exporter()) == avant)

        corps["o2_cellulaire"] = oxygene
        proposition = quarts.proposer(c)
        confiance = {n: p["confiance"] for n, p in c.equipage.items()}
        journal = len(c.journal)
        debut = len(c.vie.get("journal_recu", ()))
        etape = c.mission["etape"]
        accepter = quarts.accepter

        def observer(bord):
            self.assertEqual(len(bord.journal), journal)
            self.assertEqual({n: p["confiance"] for n, p in bord.equipage.items()}, confiance)
            accepter(bord)

        with patch.object(quarts, "accepter", side_effect=observer) as appel:
            r = j.agir(demande)
            self.assertIsNone(r["refus"])
            appel.assert_called_once_with(c)
        self.assertEqual(c.mission["etape"], etape + 1)
        self.assertEqual(horloge.instant(c), initial["instant"])
        self.assertEqual(len(c.journal), journal + 1)
        for n, taches in proposition.items():
            self.assertEqual(c.vie["quarts"]["gens"][n]["taches"], taches)
            self.assertEqual(c.equipage[n]["confiance"], min(1000, confiance[n] + 20))
        recus = [x["source"] for x in c.vie["journal_recu"][debut:] if x["type"] == "ordre"]
        self.assertCountEqual(recus, list(c.equipage) * 2)
        relu = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertIsNone(relu.etape())
        with self.assertRaises(Interdit):
            relu.choisir(self.numero)
        self.assertEqual(relu.journal, c.journal)
        self.assertEqual(relu.vie["journal_recu"], c.vie["journal_recu"])

    def test_un_autre_choix_reste_possible_apres_refus(self):
        c = self.jeu.c
        sante.corps(c, "Lin")["o2_cellulaire"] = 0
        with self.assertRaises(Interdit):
            c.choisir(self.numero)
        autre = next(i for i, (choix, _) in enumerate(c.choix(), 1)
                     if choix["effets"].get("apaiser") == "ecouter")
        with patch.object(quarts, "accepter", wraps=quarts.accepter) as appel:
            c.choisir(autre)
            appel.assert_not_called()
        self.assertEqual(c.allegeance["ecoutes"], 1)
        self.assertIsNone(c.etape())
