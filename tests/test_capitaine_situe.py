"""Connaissances et gestes du capitaine : pas d'accès implicite au réel.

Les tests de refus de canal simulent l'absence de trajet au niveau du solveur.
Les interventions testent la file réelle et ses gestes, sans inventer un autre
vaisseau ou modifier les coefficients de santé pour faciliter la recette.
"""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import cameras as CAM, quarts as Q, branle_bas as BR
from chantier import bord3d as B3, objets_bord as OB, horloge as HOR
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class CapitaineSitue(unittest.TestCase):
    def carriere(self, volume=False):
        c = Carriere("cameras")
        Q.activer(c)
        if volume:
            B3.ouvrir(c)
        return c

    def invisible(self, c, nom):
        c.vaisseau.cameras = []
        vus, formes, _ = CAM.regard(c)
        case = next(k for k in sorted(Q.Plan(c).sol) if k not in vus | formes)
        c.vie["quarts"]["gens"][nom]["case"] = list(case)
        return case

    def sans_liaison(self, c, nom):
        self.invisible(c, nom)
        for _, tuile in c.vaisseau.tuiles():
            if tuile["type"] == "transmissions":
                tuile["etat"] = 0
        plan = Q.Plan(c)
        chef = tuple(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        case = next(k for k in sorted(plan.sol) if plan.piece.get(k) != plan.piece.get(chef))
        c.vie["quarts"]["gens"][nom]["case"] = list(case)
        return plan

    def test_le_roster_ne_donne_pas_une_position_initiale(self):
        c = self.carriere()
        self.invisible(c, "Maud")
        self.assertIn("Maud", c.equipage)
        image = CAM.suivre(c)["gens"]["Maud"]
        self.assertIsNotNone(image, "le rôle ne doit pas faire passer une personne cachée pour visible")
        self.assertIsNone(image["case"])

    def test_une_image_est_une_copie_et_non_une_file_vivante(self):
        c = self.carriere()
        g = c.vie["quarts"]["gens"]["Maud"]
        g["ordre"] = {"quoi": "repos", "reste": 480}
        CAM.retenir(c, "Maud")
        self.invisible(c, "Maud")
        g["ordre"]["reste"] = 17
        self.assertEqual(CAM.suivre(c)["gens"]["Maud"]["ordre"]["reste"], 480)

    def test_la_page_ne_revele_pas_un_ordre_autonome_hors_de_vue(self):
        j = Jeu(graine="cameras")
        CAM.retenir(j.c, "Maud")
        self.invisible(j.c, "Maud")
        avant = next(g for g in j.etat()["gens"] if g["nom"] == "Maud")
        g = j.c.vie["quarts"]["gens"]["Maud"]
        g["ordre"] = {"quoi": "inspecter", "case": [99, 99], "reste": 1}
        g["file"] = [{"quoi": "reparer", "case": [98, 98]}]
        apres = next(g for g in j.etat()["gens"] if g["nom"] == "Maud")
        for cle in ("ordre", "file", "en_chemin", "case", "moment"):
            self.assertEqual(avant[cle], apres[cle], cle)

    def test_la_page_accepte_une_position_jamais_observee(self):
        j = Jeu(graine="cameras")
        self.invisible(j.c, "Maud")
        j.c.vie["vues"].pop("Maud", None)
        g = next(g for g in j.etat()["gens"] if g["nom"] == "Maud")
        self.assertIsNone(g["case"])
        self.assertEqual(g["fait"], "Position et activité non observées.")

    def test_succession_ne_transmet_pas_une_image_privee(self):
        c = self.carriere()
        CAM.retenir(c, "Maud")
        c.succeder("Nour", "passation de test")
        Q.activer(c)
        self.invisible(c, "Maud")
        image = CAM.suivre(c)["gens"]["Maud"]
        self.assertIsNotNone(image, "le rôle ne doit pas faire passer une personne cachée pour visible")
        self.assertIsNone(image["case"])

    def test_pas_de_messager_sans_passage(self):
        c = self.carriere()
        plan = self.sans_liaison(c, "Maud")
        with patch.object(plan, "chemin", return_value=None):
            self.assertEqual(Q.canal(c, "Maud", plan), ("injoignable", None))

    def test_un_ordre_injoignable_ne_remplace_pas_la_file(self):
        c = self.carriere()
        self.sans_liaison(c, "Maud")
        avant = deepcopy(c.vie["quarts"]["gens"]["Maud"])
        with patch.object(Q.Plan, "chemin", return_value=None):
            with self.assertRaises(Interdit):
                Q.ordonner(c, "Maud", {"quoi": "repos"})
        self.assertEqual(c.vie["quarts"]["gens"]["Maud"], avant)

    def test_l_alerte_n_est_pas_recue_par_un_isole(self):
        c = self.carriere()
        self.sans_liaison(c, "Maud")
        with patch.object(Q.Plan, "chemin", return_value=None):
            BR.sonner(c)
        g = c.vie["quarts"]["gens"]["Maud"]
        self.assertFalse(any(m["ordre"]["quoi"] == "poste" for m in g["messages"]))
        self.assertFalse((g["ordre"] or {}).get("quoi") == "poste")

    def test_un_message_attend_si_le_passage_a_ete_coupe(self):
        c = self.carriere()
        self.sans_liaison(c, "Maud")
        g = c.vie["quarts"]["gens"]["Maud"]
        with patch.object(Q.Plan, "chemin", return_value=[tuple(g["case"])]):
            Q.ordonner(c, "Maud", {"quoi": "repos"})
        g["messages"][0]["dans"] = 1
        with patch.object(Q.Plan, "chemin", return_value=None):
            Q.avancer(c, 1)
        self.assertEqual(len(g["messages"]), 1)
        self.assertNotEqual((g["ordre"] or {}).get("quoi"), "repos")

    def test_les_services_ne_rapportent_pas_le_reel_sans_temoin(self):
        p = PartieHybride(self.carriere(volume=True))
        avant = p.rapports_services()["machines"]
        p.sim.fuites[(999, 999, 999)] = 999
        p.sim.feux[(998, 998, 998)] = 500
        self.assertEqual(p.rapports_services()["machines"], avant)
        self.assertIsNone(avant["source"])

    def test_le_rapport_arrive_apres_l_entretien_pas_au_clic(self):
        p = PartieHybride(self.carriere(volume=True))
        avant = HOR.instant(p.c)
        p.demander_rapport("machines", "Maud")
        self.assertNotIn("machines", p.c.vie.get("rapports_bord", {}))
        for _ in range(45):
            Q.avancer(p.c, 1)
            if "machines" in p.c.vie.get("rapports_bord", {}):
                break
        r = CAM.rapport_bord(p.c, "machines")
        self.assertEqual(r["source"], "Maud")
        self.assertGreaterEqual(r["date"] - avant, (Q.DUREES["parler"] - 1) * 60)
        self.assertGreater(len(r["observations"]), 0)
        self.assertLess(len(r["observations"]), len(p.c.vaisseau.cases))

    def test_on_ne_transmet_pas_un_rapport_de_vive_voix_a_distance(self):
        c = self.carriere()
        self.sans_liaison(c, "Maud")
        with self.assertRaises(Interdit):
            CAM.transmettre_rapport(c, "Maud", "machines")

    def test_rapport_date_sauvegarde_et_sans_actualisation_a_la_lecture(self):
        c = self.carriere()
        CAM.transmettre_rapport(c, "Maud", "machines")
        enregistre = deepcopy(c.vie["rapports_bord"]["machines"])
        # Nouvelle réalité hors de la conversation : aucune réécriture du reçu.
        OB.etat(c)["feux"] = [[99, 99, 200]]
        c.vie["quarts"]["minute"] += 1
        avant = deepcopy(c.exporter())
        r = CAM.rapport_bord(c, "machines")
        self.assertEqual(c.exporter(), avant)
        self.assertEqual(r["statut"], "daté")
        self.assertEqual(c.vie["rapports_bord"]["machines"], enregistre)
        repris = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(CAM.rapport_bord(repris, "machines"), r)

    def test_un_autre_vaisseau_n_herite_pas_des_observations(self):
        from chantier import flotte as F
        c = self.carriere()
        CAM.retenir(c, "Maud")
        CAM.transmettre_rapport(c, "Maud", "machines")
        rapport = deepcopy(c.vie["rapports_bord"]["machines"])
        # Autre coque du même modèle, préparée à quai sans cadeau en jeu.
        modele = c.modele
        c.quais.append({"modele": modele, "lieu": c.lieu, "propriete": "bord",
                        "installees": sorted(c.bord.installees), "vaisseau": c.vaisseau.exporter()})
        F.embarquer(c, modele)
        self.assertNotIn("observations_bord", c.vie)
        self.assertNotIn("vues", c.vie)
        self.assertIsNone(CAM.rapport_bord(c, "machines")["source"])
        self.assertEqual(c.vie["archives_rapports_bord"][-1]["rapports"]["machines"], rapport)

    def test_successeur_ne_recoit_pas_automatiquement_les_rapports(self):
        c = self.carriere()
        CAM.transmettre_rapport(c, "Maud", "machines")
        c.succeder("Nour", "passation de test")
        self.assertIsNone(CAM.rapport_bord(c, "machines")["source"])

    def test_les_profils_publics_ne_donnent_pas_les_scores_caches(self):
        p = PartieHybride(self.carriere(volume=True))
        self.assertIn("appreciation", p.profils["Maud"])
        self.assertNotIn("competence", p.profils["Maud"])

    def test_la_porte_attend_le_deplacement_de_son_operateur(self):
        p = PartieHybride(self.carriere(volume=True))
        porte = next(k for k, ouverte in p.sim.portes.items() if ouverte)
        avant = p.sim.portes[porte]
        p.porte(porte, False)
        self.assertEqual(p.sim.portes[porte], avant)
        ordre = p.c.vie["quarts"]["gens"][p.capitaine]["ordre"]
        self.assertEqual(ordre["quoi"], "porte")
        for _ in range(40):
            Q.avancer(p.c, 1)
            if not p.sim.portes[porte]:
                break
        self.assertFalse(p.sim.portes[porte])
        plan = Q.Plan(p.c)
        self.assertIn(tuple(p.c.vie["quarts"]["gens"][p.capitaine]["case"]), plan.pres(tuple(ordre["case"])))

    def test_la_projection_publique_ne_donne_pas_le_diagnostic_brut(self):
        j = Jeu(graine="cameras")
        b = j.etat()["bord3d"]
        self.assertIsNone(b["fuites"])
        self.assertIsNone(b["energie"])
        self.assertEqual(b["stocks_index"], {})
        self.assertTrue(all(g["pression"] is None for g in b["gens"].values()))

    def test_api_et_facade_demandent_le_meme_entretien(self):
        a, b = Jeu(graine="cameras"), Jeu(graine="cameras")
        e = a.agir({"type": "homme", "action": "rapport", "service": "machines", "nom": "Maud"})
        self.assertIsNone(e["refus"])
        PartieHybride(b.c, jeu=b).demander_rapport("machines", "Maud")
        self.assertEqual(a.c.vie["quarts"]["gens"]["Maud"]["ordre"], b.c.vie["quarts"]["gens"]["Maud"]["ordre"])
        self.assertIsNone(e["rapports_bord"]["machines"]["source"])

    def breche(self, p):
        from chantier.spatial3d import AXES, add, mul
        for case, cell in p.sim.plan.cases.items():
            if not cell.accessible:
                continue
            for n in AXES:
                voisin = add(case, mul(n, -1))
                if cell.surface(n) and (voisin not in p.sim.plan.cases or p.sim.plan.cases[voisin].type in ("coque", "exterieur")):
                    p.sim.breche(case, n)
                    return case, n
        self.fail("Le vrai plan de départ doit avoir une enveloppe")

    def test_colmatage_preserve_les_pieces_et_attend_un_travail_reel(self):
        p = PartieHybride(self.carriere(volume=True))
        case, face = self.breche(p)
        avant = OB.nombre(p.c, "composants")
        p.colmater(case, face)
        self.assertEqual(OB.nombre(p.c, "composants"), avant)
        self.assertEqual(p.sim.plan.cases[case].surface(face).etat, 0)
        g, plan = p.c.vie["quarts"]["gens"][p.capitaine], Q.Plan(p.c)
        plan.marcheur = p.capitaine
        for minute in range(300):
            if Q._executer(p.c, plan, p.capitaine, g, []):
                break
        self.assertGreater(minute, 1)
        self.assertEqual(p.sim.plan.cases[case].surface(face).etat, 1000)
        self.assertEqual(OB.nombre(p.c, "composants"), avant - 1)
        self.assertIsNone(g["porte"])
        self.assertIn(tuple(g["case"]), plan.pres(tuple(g["ordre"]["case"])))

    def test_un_colmatage_sans_composant_accessible_ne_repare_rien(self):
        p = PartieHybride(self.carriere(volume=True))
        case, face = self.breche(p)
        p.colmater(case, face)
        avant = OB.nombre(p.c, "composants")
        g, plan = p.c.vie["quarts"]["gens"][p.capitaine], Q.Plan(p.c)
        plan.marcheur = p.capitaine
        with patch.object(plan, "chemin", return_value=None):
            self.assertTrue(Q._executer(p.c, plan, p.capitaine, g, []))
        self.assertEqual(p.sim.plan.cases[case].surface(face).etat, 0)
        self.assertEqual(OB.nombre(p.c, "composants"), avant)

    def test_l_affectation_non_entendue_n_interrompt_pas_l_isole(self):
        c = self.carriere()
        self.sans_liaison(c, "Maud")
        with patch.object(Q.Plan, "chemin", return_value=None):
            BR.sonner(c)
            Q.avancer(c, 1)
        self.assertFalse(BR.recu(c, "Maud"))
        self.assertFalse((c.vie["quarts"]["gens"]["Maud"]["ordre"] or {}).get("quoi") == "poste")


if __name__ == "__main__":
    unittest.main()
