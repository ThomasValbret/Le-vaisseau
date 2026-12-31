"""Recette S7 à exécuter explicitement sur l'arbre de jeu à qualifier.

Les injections de santé, de date et de rencontre préparent des états limites.
Les assertions interrogent le contrôleur, ses sauvegardes et les registres
existants sur des pas réels. Les échecs signalent les écarts encore à traiter.
"""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chantier import histoire as HI, horloge as H, leurres as L, quarts as Q, registre_spatial as RS, sante as SA
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul
from tests import test_collisions_tirs_directs as CT
from tests import test_tirs_directs_monde as TD
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def en_vol():
    partie = PartieHybride.nouvelle()
    partie.partir()
    return Jeu(carriere=partie.c)


def constater_deces(c, noms):
    for nom in noms:
        SA.declarer_deces(c, nom, "décès injecté pour la recette S7")
    Q._constater_deces(c)
    Q.accorder_effectif(c)


def bord_sans_survivants(c):
    constater_deces(c, (c.capitaine["nom"], *c.equipage))


def incapacite(c, nom):
    corps = SA.corps(c, nom)
    corps.update(oxygenation=210, o2_cellulaire=210)
    return SA.signes(c, nom)["etat"]


def fin_de_mois(c):
    # Préparer la dernière seconde du mois, sans dérouler trente jours.
    c.jour = HI.MOIS
    c.vie["quarts"]["minute"] = 1439
    c.vie["horloge"]["seconde"] = 59


class ContinuiteS7(unittest.TestCase):
    def avance(self, jeu, secondes):
        avant = H.instant(jeu.c)
        resultat = jeu.avancer_secondes(secondes)
        self.assertIsNone(resultat["refus"])
        self.assertEqual(H.instant(jeu.c), avant + secondes, resultat["evenements"])
        return resultat

    def test_absence_sans_succession_avance_et_conserve_le_vol(self):
        jeu = en_vol()
        c = jeu.c
        nom = c.capitaine["nom"]
        leurre = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        bord_sans_survivants(c)
        avant = deepcopy(c.mission)
        position = list(leurre["p"])
        self.assertIsNone(c.successeur())
        self.assertNotIn(nom, c.vie["quarts"]["gens"])
        self.avance(jeu, 1)
        self.assertEqual(leurre["instant"], H.instant(c))
        self.assertNotEqual(leurre["p"], position)
        self.assertEqual(c.mission, avant)

    def test_ordres_et_choix_refuses_sans_titulaire(self):
        jeu = en_vol()
        c = jeu.c
        bord_sans_survivants(c)
        # Instantané de décision d'arrivée, isolé du trajet qui y mène.
        c.vie["quarts"]["voyage"] = None
        self.assertIsNotNone(c.etape())
        for ligne in ("branlebas sonner", "1"):
            with self.subTest(ligne=ligne):
                avant = deepcopy(c.exporter())
                self.assertIsNotNone(jeu.agir({"type": "ligne", "ligne": ligne})["refus"])
                self.assertEqual(c.exporter(), avant)

    def test_inconscience_vivante_interdit_un_nouvel_ordre(self):
        jeu = en_vol()
        c = jeu.c
        nom = c.capitaine["nom"]
        self.assertEqual(incapacite(c, nom), "inconscient")
        self.assertFalse(SA.corps(c, nom)["decede"])
        self.assertIn(nom, c.vie["quarts"]["gens"])
        resultat = jeu.agir({"type": "ligne", "ligne": "branlebas sonner"})
        self.assertIsNotNone(resultat["refus"])
        self.assertEqual(c.capitaine["nom"], nom)
        self.assertFalse(c.anciens)

    def test_inconscience_vivante_la_physique_continue(self):
        jeu = en_vol()
        c = jeu.c
        nom = c.capitaine["nom"]
        leurre = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        self.assertEqual(incapacite(c, nom), "inconscient")
        position = list(leurre["p"])
        self.avance(jeu, 1)
        self.assertFalse(SA.corps(c, nom)["decede"])
        self.assertEqual(c.capitaine["nom"], nom)
        self.assertNotEqual(leurre["p"], position)

    def test_succession_survivant_deja_a_bord(self):
        jeu = en_vol()
        c = jeu.c
        nom, successeur = c.capitaine["nom"], c.successeur()
        self.assertIn(successeur, c.equipage)
        corps = SA.corps(c, successeur)
        case = c.vie["quarts"]["gens"][successeur]["case"]
        acteurs = set(c.vie["quarts"]["gens"])
        constater_deces(c, (nom,))
        self.assertEqual(c.capitaine["nom"], successeur)
        self.assertIs(SA.corps(c, successeur), corps)
        self.assertEqual(c.vie["quarts"]["gens"][successeur]["case"], case)
        self.assertEqual(set(c.vie["quarts"]["gens"]), acteurs - {nom})
        self.assertEqual(len([a for a in c.anciens if a["nom"] == nom]), 1)
        self.avance(jeu, 1)

    def test_seul_candidat_inconscient_ne_peut_commander(self):
        jeu = en_vol()
        c = jeu.c
        nom, seul = c.capitaine["nom"], c.successeur()
        self.assertEqual(incapacite(c, seul), "inconscient")
        constater_deces(c, (nom, *(n for n in c.equipage if n != seul)))
        self.assertIsNotNone(jeu.agir({"type": "ligne", "ligne": "branlebas sonner"})["refus"])
        self.assertIn(seul, c.vie["quarts"]["gens"])
        self.assertFalse(SA.corps(c, seul)["decede"])

    def test_decision_en_attente_survit_au_pas_et_a_la_reprise(self):
        jeu = en_vol()
        c = jeu.c
        c.vie["quarts"]["voyage"] = None
        bord_sans_survivants(c)
        decision = deepcopy(c.etape())
        self.assertIsNotNone(decision)
        bilan = c.acte, c.courriers, c.credits, list(c.drapeaux)
        leurre = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "s7.json"
            self.assertIsNone(jeu.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
            reprise = Jeu(fichier)
            self.assertEqual(H.instant(reprise.c), H.instant(c))
            self.avance(reprise, 1)
        self.assertEqual(reprise.c.etape()["texte"], decision["texte"])
        self.assertEqual((reprise.c.acte, reprise.c.courriers, reprise.c.credits, reprise.c.drapeaux), bilan)
        en_vol_a_la_reprise = RS.projectiles(reprise.c)[leurre["id"]]
        self.assertEqual(en_vol_a_la_reprise["instant"], H.instant(reprise.c))
        self.assertNotEqual(en_vol_a_la_reprise["p"], leurre["p"])

    def test_impact_entre_tiers_avec_capitaine_disparu(self):
        fixtures = TD.TirsDirectsMonde()
        initial, bataille, cible = fixtures.partie()
        c = initial.c
        position, vitesse = RS.etat_cible(c, "bord", H.instant(c))
        axe = bataille.ancrage.repere.ex
        origine, _ = CT.CollisionsDirectes().tiers(c, cible, add(position, mul(axe, 2500)), vitesse)
        projectile = fixtures.emettre(c, origine["id"], cible["id"])
        # Reprise d'un état mondial hors du calcul local, avec le tir inscrit.
        jeu = Jeu(carriere=Carriere.importer(c.exporter(avec_activite=False)))
        c = jeu.c
        traces = deepcopy(c.societe["coques"][cible["coque"]].get("traces", {}))
        bord_sans_survivants(c)
        tir = RS.projectiles(c)[projectile["id"]]
        self.avance(jeu, 1)
        self.assertNotIn(tir["id"], RS.projectiles(c))
        self.assertEqual(tir["terminal"]["cible"], cible["id"])
        self.assertNotEqual(c.societe["coques"][cible["coque"]].get("traces", {}), traces)

    def test_mois_de_societe_et_mission_non_resolue(self):
        jeu = en_vol()
        c = jeu.c
        fin_de_mois(c)
        mois = c.monde["mois"]
        drapeaux = list(c.drapeaux)
        m = c.mission
        stocks = deepcopy(c.societe["stocks"])
        bord_sans_survivants(c)
        self.avance(jeu, 1)
        self.assertEqual(c.monde["mois"], mois + 1)
        self.assertNotEqual(c.societe["stocks"], stocks)
        self.assertIs(c.mission, m)
        self.assertEqual(c.drapeaux, drapeaux)

    def test_echeance_de_tiers_malgre_mission_en_attente(self):
        jeu = en_vol()
        c = jeu.c
        c.vie["quarts"]["voyage"] = None
        fin_de_mois(c)
        bord_sans_survivants(c)
        # Préparer l'échéance réelle d'une situation indépendante générée.
        id_ = "colere|Ceinture"
        attendue = c.societe["enjeux"]["attendues"][id_]
        attendue["limite"] = c.monde["mois"]
        controle = Jeu(carriere=Carriere.importer(c.exporter()))
        self.avance(controle, 1)
        self.assertIn(id_, controle.c.societe["regles"],
                      "le même événement doit échoir sans la réservation de la mission")
        c.mission["contenu"]["evenement"] = id_
        self.avance(jeu, 1)
        self.assertIn(id_, c.societe["regles"])
        self.assertIsNotNone(c.etape())


if __name__ == "__main__":
    unittest.main()
