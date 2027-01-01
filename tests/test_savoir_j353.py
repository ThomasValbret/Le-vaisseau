"""Une image disponible au bord n'est pas nécessairement une observation du capitaine."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chantier import cameras as CAM, horloge as H, identifiants as IDS
from chantier import objets_bord as OB, quarts as Q, sante as SA
from vaisseau.jeu import Jeu


def savoir(c):
    return deepcopy({k: c.vie[k] for k in ("inventaire_vu", "piles_vues", "vues", "capitaine_vues")})


def pile_visible(c):
    cases = CAM.regard(c)[0]
    return next(p for p in OB.etat(c)["piles"] if p["objet"] == "composants"
                and tuple(p["case"]) in cases and str(p["id"]) in c.vie["inventaire_vu"]["piles"])


class SavoirJ353(unittest.TestCase):
    def test_deux_reprises_sans_equipage_conservent_le_dernier_savoir(self):
        jeu = Jeu(graine="cameras")
        c = jeu.c
        pile = pile_visible(c)
        CAM.recevoir_notice(c, "Dernier compte rendu", "Maud", "de vive voix")
        avant = savoir(c)
        self.assertTrue(avant["vues"])
        for nom in [*c.equipage, c.capitaine["nom"]]:
            SA.declarer_deces(c, nom, "essai")
        Q.accorder_effectif(c)
        self.assertFalse(c.vie["quarts"]["gens"])
        pile["nombre"] -= 1
        self.assertIn(tuple(pile["case"]), CAM.regard(c)[0])
        instant = H.instant(c)
        self.assertEqual(jeu.avancer_secondes(7)["instant"], instant + 7)
        journal = deepcopy(c.vie["journal_recu"])
        with TemporaryDirectory() as dossier:
            fichier = str(Path(dossier) / "bord.json")
            for _ in range(2):
                # La première confirmation survient après l'écriture du fichier.
                # Une deuxième sauvegarde révèle une fausse réception persistée.
                for _ in range(2):
                    self.assertIsNone(jeu.agir({"type": "sauver", "fichier": fichier})["refus"])
                    self.assertEqual(jeu.c.vie["journal_recu"], journal)
                jeu = Jeu(accueil=True, choisir_monde=True)
                vue = jeu.agir({"type": "partie", "faire": "reprendre", "fichier": fichier})
                self.assertIsNone(vue["refus"])
                self.assertEqual(savoir(jeu.c), avant)
                self.assertEqual(jeu.c.vie["journal_recu"], journal)
                for _ in range(2):
                    vue = jeu.etat()
                    self.assertEqual(vue["instant"], instant + 7)
                    self.assertEqual(vue["objets"]["piles"], list(avant["inventaire_vu"]["piles"].values()))
                    self.assertFalse(any(t["etat_connu"] for t in vue["plan"]["tuiles"]))
                    self.assertEqual(jeu.c.vie["journal_recu"], journal)
                    self.assertEqual(savoir(jeu.c), avant)

    def test_un_temoin_vivant_ne_met_pas_a_jour_la_memoire_du_mort(self):
        c = Jeu(graine="cameras").c
        avant = savoir(c)
        capitaine = c.capitaine["nom"]
        SA.declarer_deces(c, capitaine, "essai")
        Q.accorder_effectif(c)
        nom = next(iter(c.equipage))
        CAM.observer_bord(c, nom)
        observations = c.vie["observations_bord"][nom]
        self.assertTrue(observations)
        self.assertTrue(all(o["observateur_id"] == IDS.personne(c, nom)
                            and o["date"] == H.instant(c) for o in observations.values()))
        case = next(iter(CAM.regard(c)[0]))
        self.assertFalse(CAM.evenements_connus(c, [{"texte": "étincelle", "case": case}]))
        self.assertFalse(CAM.evenements_connus(c, [{"texte": "étincelle", "case": case, "qui": nom}]))
        self.assertFalse(CAM.evenements_connus(c, [{"texte": "arrivée", "type": "arrivee"}]))
        self.assertFalse(CAM.suivre(c)["cases"])
        self.assertEqual(savoir(c), avant)

    def test_sans_vision_on_peut_encore_entendre_un_temoin(self):
        c = Jeu(graine="cameras").c
        capitaine = c.capitaine["nom"]
        SA.corps(c, capitaine)["maturation"] = {"vision": 0}
        gens = c.vie["quarts"]["gens"]
        case = gens["Maud"]["case"] = list(gens[capitaine]["case"])
        self.assertFalse(CAM.suivre(c)["cases"])
        recu, = CAM.evenements_connus(c, [{"texte": "étincelle", "case": case, "qui": "Maud"}])
        self.assertEqual((recu["source"], recu["canal"]), ("Maud", "de vive voix"))
        self.assertEqual(CAM.journal_recu(c)[-1]["texte"], "étincelle")

    def test_sans_observation_les_images_restent_personnelles(self):
        c = Jeu(graine="cameras").c
        SA.corps(c, c.capitaine["nom"])["hors_bord"] = True
        nom = next(iter(c.equipage))
        self.assertIsNotNone(CAM.suivre(c)["gens"][nom]["case"])
        self.assertTrue(CAM.piles_connues(c))
        # Images et piles d'un prédécesseur, sans transmission.
        c.vie["capitaine_vues"] = c.vie["inventaire_vu"]["capitaine_id"] = "autre-personne"
        avant = savoir(c)
        vu = CAM.suivre(c)
        self.assertIsNone(vu["gens"][nom]["case"])
        self.assertFalse(vu["piles"])
        self.assertFalse(CAM.piles_connues(c))
        self.assertEqual(savoir(c), avant)

    def test_un_capitaine_vivant_peut_observer_un_changement(self):
        jeu = Jeu(graine="cameras")
        c = jeu.c
        pile = pile_visible(c)
        cle = str(pile["id"])
        avant = deepcopy(c.vie["inventaire_vu"]["piles"][cle])
        pile["nombre"] -= 1
        self.assertEqual(c.vie["inventaire_vu"]["piles"][cle], avant)
        instant = H.instant(c)
        vue = jeu.avancer_secondes(7)
        apres = next(p for p in vue["objets"]["piles"] if p["id"] == pile["id"])
        self.assertEqual((apres["nombre"], apres["date"], apres["source"]),
                         (avant["nombre"] - 1, instant + 7, "vue"))
        self.assertTrue(any(t["etat_connu"] for t in vue["plan"]["tuiles"]))

    def test_sans_perception_ni_image_fraiche_ni_corps_recree(self):
        c = Jeu(graine="cameras").c
        nom = c.capitaine["nom"]
        corps = SA.corps(c, nom)
        avant = savoir(c)
        pile_visible(c)["nombre"] -= 1
        for etat in ("hors_bord", "inconscient", "sans_vision", "sans_corps"):
            with self.subTest(etat=etat):
                corps["hors_bord"] = etat == "hors_bord"
                corps["maturation"] = {"inconscient": {"conscience": 0.1},
                                       "sans_vision": {"vision": 0}}.get(etat, {})
                if etat == "inconscient":
                    self.assertEqual(SA.signes(c, nom)["etat"], "inconscient")
                    self.assertGreater(SA.capacites(c, nom)["conscience"], 0)
                    journal = CAM.journal_recu(c)
                    CAM.recevoir_notice(c, "Réponse", "Commandement", "dialogue")
                    self.assertEqual(CAM.journal_recu(c), journal)
                if etat == "sans_corps":
                    del c.vie["sante"]["gens"][nom]
                self.assertFalse(CAM.suivre(c)["cases"])
                CAM.observer_bord(c, nom)
                self.assertNotIn(nom, c.vie.get("observations_bord", {}))
                self.assertEqual(savoir(c), avant)
        self.assertIsNone(SA.corps(c, nom))
