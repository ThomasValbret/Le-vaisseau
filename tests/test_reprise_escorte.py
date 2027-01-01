"""Garde le scénario d'identification de Claude lors de l'intégration santé."""
import unittest

from vaisseau.jeu import Jeu
from vaisseau.scenarios import SCENARIOS


class EscorteSansOmniscience(unittest.TestCase):
    def ouvrir(self):
        jeu = Jeu(accueil=True)
        etat = jeu.agir({
            "type": "partie", "faire": "scenario",
            "scenario": "escorte", "graine": "parole",
        })
        self.assertIsNone(etat["refus"])
        return jeu

    def test_le_briefing_ne_donne_pas_le_metier_des_inconnus(self):
        texte = SCENARIOS["escorte"]["texte"].casefold()
        for metier in ("chasseur", "marchand"):
            with self.subTest(metier=metier):
                self.assertNotIn(metier, texte)

    def test_la_preparation_conserve_la_connaissance_et_les_accompagnants(self):
        jeu = self.ouvrir()
        rencontre = jeu.c.vie["quarts"]["rencontre"]
        self.assertEqual(rencontre[2], {
            "allies": ("escorteur", "escorteur"),
            "neutres": ("marchand",),
            "su": "poursuivant",
        })

    def test_le_vrai_combat_ne_revele_pas_l_identite_du_poursuivant(self):
        jeu = self.ouvrir()
        etat = jeu.agir({"type": "temps", "n": 1})
        self.assertIsNone(etat["refus"])
        self.assertEqual(etat["mode"], "bataille")
        adversaire = next(x for x in etat["bataille"]["adverses"] if x["vise"])
        self.assertEqual(adversaire["avis"], "presume_hostile")
        self.assertEqual(adversaire["nom"], f"contact {adversaire['id']}")
        self.assertNotIn(jeu.b.lui["nom"], "\n".join(etat["console"]))
        # Les escortes annoncées restent connues ; le passant n'est pas révélé.
        autres = [x for x in etat["bataille"]["adverses"] if not x["vise"]]
        self.assertEqual(sum(x["avis"] == "ami" for x in autres), 2)
        self.assertEqual(sum(x["avis"] == "inconnu" for x in autres), 1)
        self.assertIsNone(etat["medical"]["source"])
