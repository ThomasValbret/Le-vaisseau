"""Contre-épreuve du temps, des ordres et de la sauvegarde en vacance."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import horloge, identifiants, leurres, quarts, sante, temoignages
from tests.aide import officiers
from vaisseau.approche import Pourparlers, parlementer
from vaisseau.jeu import Jeu
from vaisseau.terminal import demander


class DialogueEtVacance(unittest.TestCase):
    def test_le_dialogue_ne_retient_ni_le_temps_ni_les_projections_privees(self):
        jeu = Jeu()
        carriere = officiers(jeu.c)
        self.assertIsNone(demander(jeu, "partir")["refus"])
        capitaine = carriere.capitaine["nom"]
        titulaire = identifiants.personne(carriere)
        gens = carriere.vie["quarts"]["gens"]
        gens["Awa"]["case"] = list(gens[capitaine]["case"])
        minute = sante.corps(carriere, "Lin")["minute"]
        lesion = sante.traumatisme(carriere, "Lin", "bras_gauche", "tranchant", 500, "muscle", minute)
        sante.diagnostiquer(carriere, "Lin", lesion["id"], minute, competence=1000,
                            materiel=1000, soignant="Awa")
        sante.consentir(carriere, "Lin", "commandement")
        self.assertIsNone(jeu.agir({"type": "medical", "action": "rapport"})["refus"])
        recu, = temoignages.rapports_recus(carriere, "medical")
        requete = {"type": "archives", "service": "medical", "a": 1, "capitaine": capitaine}
        piece = jeu.agir(requete)["archives"]["selection"]
        self.assertEqual(piece["source"], "Awa")

        pourparlers = Pourparlers(carriere.exporter())
        jeu._lancer(lambda lire, ecrire: parlementer(pourparlers, lire, ecrire))
        self.addCleanup(lambda: jeu._repondre("rompre") if jeu.fil else None)
        fil = jeu.fil
        leurre = leurres.lancer(carriere, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        debut = horloge.instant(carriere)
        premier = demander(jeu, "temps 5")
        self.assertIsNone(premier["refus"], premier["refus"])
        self.assertEqual(horloge.instant(carriere), debut + 5)
        self.assertEqual(premier["mode"], "scene")
        self.assertIs(jeu.fil, fil)
        self.assertEqual((pourparlers.tours, pourparlers.dits), (0, []))

        for nom in (capitaine, *carriere.equipage):
            sante.declarer_deces(carriere, nom, "Vacance de recette")
        quarts._constater_deces(carriere)
        quarts.accorder_effectif(carriere)
        self.assertFalse(jeu.commandement_disponible)
        self.assertFalse(carriere.equipage)
        self.assertEqual(identifiants.personne(carriere), titulaire)
        etat = jeu.etat()
        self.assertIsNone(etat.get("archives"))
        self.assertIsNone(etat.get("medical"))
        self.assertIsNone(jeu._archives_vue)
        self.assertIn("indisponible", jeu.agir(requete)["refus"])
        self.assertIn("indisponible", demander(jeu, "promettre")["refus"])
        position = tuple(leurre["p"])
        self.assertIsNone(demander(jeu, "temps 7")["refus"])
        self.assertEqual((horloge.instant(carriere), leurre["instant"]), (debut + 12, debut + 12))
        self.assertNotEqual(tuple(leurre["p"]), position)
        self.assertEqual((pourparlers.tours, pourparlers.dits), (0, []))
        self.assertIs(jeu.fil, fil)

        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "vacance.json"
            tentative = demander(jeu, f"sauver {fichier}")
            self.assertFalse(tentative["sauvegarde_disponible"])
            self.assertIn("dialogue", tentative["refus"])
            self.assertFalse(fichier.exists())
            # Le banc libère le fil. Aucun ordre n'est transmis par un client au nom du titulaire.
            jeu._repondre("rompre")
            self.assertIsNone(demander(jeu, f"sauver {fichier}")["refus"])
            reprise = Jeu(fichier)
            self.assertEqual(horloge.instant(reprise.c), debut + 12)
            self.assertFalse(reprise.commandement_disponible)
            self.assertIsNone(reprise.etat()["archives"])
            self.assertIsNone(reprise.etat()["medical"])
            self.assertIn("indisponible", reprise.agir(requete)["refus"])
            self.assertEqual(temoignages.rapports_recus(reprise.c, "medical"), [recu])
            self.assertIsNone(demander(reprise, "temps 1")["refus"])
            self.assertEqual(horloge.instant(reprise.c), debut + 13)


if __name__ == "__main__":
    unittest.main(verbosity=2)
