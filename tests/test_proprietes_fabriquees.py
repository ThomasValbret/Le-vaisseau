"""OW-010 · aides compatibles, plans et exemplaires du hangar."""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from chantier import amenagement
from chantier.carriere import Carriere
from objets import tenue
from objets.atelier import Plan, Interdit, modele
from objets.catalogue import OBJETS, defense, rendement
from technologies.bord import Bord, COMPRISE, UTILISEE
from technologies.catalogue import TECHNOS
from technologies.monde import Monde
from technologies.partie import Arbre
from vaisseau import campagne, escadrille
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def connaitre(bord, plan):
    for ident in (plan.chassis, *(p["id"] for p in plan.pieces)):
        for choix in OBJETS[ident].requis:
            bord._savoir(choix[0], COMPRISE, ["Maud"])


def piece(plan, ident):
    return next(p for p in plan.pieces if p["id"] == ident)


def mesures(plan):
    drone = plan.drone()
    return plan.bilan(), tenue.tenues(plan), drone.total, drone.profil(), plan.armes()


class Proprietes(unittest.TestCase):
    def test_sixieme_gain_sur_la_seule_propriete_visee(self):
        o = OBJETS["reacteur_drone"]
        aides = o.proprietes["energie"]
        cinq, six = aides[:5], aides[:6]
        self.assertEqual(o.version(six), 7)
        self.assertEqual(o.version(six, "energie"), 7)
        self.assertGreater(o.ameliorees(six)["energie"], o.ameliorees(cinq)["energie"])
        for champ in ("autonomie", "masse", "chaleur", "prises"):
            self.assertEqual(o.ameliorees(six)[champ], o.ameliorees(cinq)[champ])
        self.assertEqual(o.ameliorees(six), o.ameliorees((*reversed(six), *six, "interferometrie")))
        self.assertEqual(tenue.resistance(o.id, six), tenue.resistance(o.id))
        self.assertAlmostEqual(rendement(1), 0.08)
        self.assertLess(rendement(7) - rendement(6), rendement(2) - rendement(1))
        self.assertLessEqual(rendement(10000), 1)

    def test_extension_sans_eviction_ni_confusion_de_proprietes(self):
        o = OBJETS["reacteur_drone"]
        aides = (*o.aides, "turbine_ceramique")
        autre = replace(o, aides=aides, proprietes={**o.proprietes, "energie": aides})
        self.assertGreater(autre.ameliorees(aides)["energie"], o.ameliorees(aides)["energie"])
        self.assertEqual(autre.ameliorees(aides)["autonomie"], o.ameliorees(aides)["autonomie"])
        self.assertEqual(autre.version(aides, "masse"), 1)
        self.assertEqual(autre.ameliorees(o.aides), o.ameliorees(o.aides))

    def test_tenue_structurelle_et_modele_du_jet(self):
        o = OBJETS["chassis_leger"]
        self.assertGreater(tenue.resistance(o.id, {"coque_sandwich"}), tenue.resistance(o.id))
        self.assertEqual(o.ameliorees({"coque_sandwich"})["charge"], o.valeurs["charge"])
        moteur = OBJETS["tuyere_chimique"]
        self.assertEqual(moteur.version(moteur.aides, "poussee"), 1)
        self.assertEqual(tenue.resistance(moteur.id, moteur.aides), tenue.resistance(moteur.id))
        self.assertEqual(moteur.ameliorees({"coque_sandwich"}), moteur.ameliorees(()))
        self.assertTrue(all(n <= 950 for n in defense("silence", TECHNOS)["efficacite"].values()))

    def test_six_aides_de_tenue_sans_bonus_au_blindage(self):
        o = OBJETS["chassis_leger"]
        aides = ("coque_alveolee", "coque_sandwich", "coque_raidie", "coque_tendue", "double_coque", "structures_treillis")
        temoin = replace(o, aides=aides, proprietes={"tenue_g": aides})
        with patch.dict(OBJETS, {o.id: temoin}):
            self.assertGreater(tenue.resistance(o.id, aides), tenue.resistance(o.id, aides[:-1]))
            self.assertEqual(temoin.ameliorees(aides), o.valeurs)

    def test_un_plan_importe_ne_fournit_pas_les_moyens_de_fabrication(self):
        b = Bord(Monde(Arbre("parole")))
        p = modele("garde", {"supercondensateurs"})
        connaitre(b, p)
        b.etats.pop("supercondensateurs", None)
        exemplaire = p.fabriquer(b)
        pile = piece(exemplaire, "pile_drone")
        self.assertEqual(exemplaire.valeurs(pile)["energie"], OBJETS["pile_drone"].valeurs["energie"])
        self.assertNotIn("supercondensateurs", exemplaire.sues)
        exemplaire.forger("nanotubes", pile["cases"][0])
        b.etats.pop("nanotubes", None)
        with self.assertRaisesRegex(Interdit, "matériau inconnu"):
            exemplaire.fabriquer(b)

    def test_reprise_des_emports_et_des_valeurs_apres_evolution_du_catalogue(self):
        b = Bord(Monde(Arbre("parole")))
        for k in TECHNOS:
            b._savoir(k, COMPRISE, ["Maud"])
        for nom in ("ligne", "porteur", "brute"):
            with self.subTest(nom=nom):
                p = modele(nom, OBJETS["reacteur_drone"].aides).fabriquer(b)
                avant = mesures(p)
                d = json.loads(json.dumps(p.exporter()))
                with patch.dict(OBJETS["reacteur_drone"].valeurs, energie=1), \
                     patch.dict(OBJETS["canon_rail"].valeurs, degats=1), \
                     patch.dict(OBJETS["canon_ponctuel"].valeurs, missile=1), \
                     patch.dict(OBJETS["moteur_poudre"].valeurs, masse=5000), \
                     patch.dict(OBJETS["pile_drone"].valeurs, masse=5000):
                    q = Plan.importer(d)
                    self.assertEqual(q.exporter(), d)
                    self.assertEqual(mesures(q), avant)
                    emports = [x for piece_ in q.pieces for x in piece_["emports"]]
                    self.assertEqual(len(emports), {"ligne": 4, "porteur": 3, "brute": 0}[nom])
                    self.assertTrue(all(x.fabrication for x in emports))
                piece(q, "reacteur_drone")["fabrication"]["valeurs"]["energie"] = 0
                self.assertEqual(mesures(p), avant)
                self.assertEqual(mesures(Plan.importer(d)), avant)


class Reprise(unittest.TestCase):
    def test_salle_posee_ne_change_qu_apres_demontage_et_nouvelle_installation(self):
        j = Jeu(graine=3)
        c, k = j.c, "garde_manger"
        c.credits = 100000
        amenagement.installer(c, k)
        avant = amenagement.effets(c)
        affiche = j._amenagements()["bord"]
        ancien = c.exporter()
        ancien["vaisseau"].pop("fiches_amenagements")
        for t in OBJETS[k].aides:
            c.bord._savoir(t, COMPRISE, ["Maud"])
        self.assertEqual(j._amenagements()["bord"], affiche)
        suite = Carriere.importer(c.exporter())
        self.assertEqual(amenagement.effets(suite), avant)
        self.assertEqual(suite.vaisseau.fiches_amenagements, c.vaisseau.fiches_amenagements)
        amenagement.retirer(suite, k)
        self.assertNotIn(k, suite.vaisseau.fiches_amenagements)
        amenagement.installer(suite, k)
        self.assertGreater(amenagement.effets(suite)["rations"], avant["rations"])
        self.assertEqual(set(suite.vaisseau.fiches_amenagements[k]["sources"]["rations"]), set(OBJETS[k].aides))
        reprise = Carriere.importer(ancien)
        for t in OBJETS[k].aides:
            reprise.bord._savoir(t, COMPRISE, ["Maud"])
        self.assertEqual(amenagement.effets(reprise), avant)

    def test_deux_fabrications_payees_meme_matiere_et_reprise_sur_disque(self):
        j = Jeu(graine="parole")
        c = j.c
        c.credits = 100000
        dessin = j.plan = modele("garde")
        connaitre(c.bord, dessin)
        for k in ("pile_drone", "yeux_optiques"):
            dessin.forger("acier", piece(dessin, k)["cases"][0])
        prix = dessin.prix
        c.credits = prix - 1
        sequence = c.vie.get("drone_seq")
        self.assertIn("crédits", j.agir({"type": "atelier", "faire": "construire"})["refus"])
        self.assertEqual(c.vie.get("drone_seq"), sequence)
        self.assertEqual(c.credits, prix - 1)
        c.credits = 100000
        avant = c.credits
        self.assertIsNone(j.agir({"type": "atelier", "faire": "construire"}).get("refus"))
        premier = c.vie["quarts"]["atelier"]["drones"][-1]
        ancien = Plan.importer(premier)
        initial = mesures(ancien)
        self.assertEqual(c.credits, avant - prix)
        self.assertIsNone(dessin.fabrication)
        rangs = [f"gen_acier_resistance_{i}" for i in range(1, 4)]
        conduction = "gen_acier_conduction_1"
        for k in (*rangs, conduction):
            c.bord._savoir(k, UTILISEE if k == rangs[-1] else COMPRISE, ["Maud"])
        c.bord.installer(conduction, a_quai=True)
        self.assertEqual(mesures(dessin.fabriquer(c.bord)), initial)
        for k in rangs:
            c.bord.installer(k, a_quai=True)
        partie = PartieHybride(c)
        second = partie.construire_plan(dessin, "Seconde série", "Maud")
        self.assertEqual(c.credits, avant - 2 * prix)
        self.assertNotEqual(premier["id"], second["id"])
        neuf = Plan.importer(second)
        for k in ("pile_drone", "yeux_optiques"):
            f = piece(neuf, k)["fabrication"]
            self.assertEqual(f["procedes"], rangs)
            self.assertEqual(f["resistance"], c.bord.effets()["acier.resistance"])
            self.assertGreater(f["base_g"], piece(ancien, k)["fabrication"]["base_g"])
            i = neuf.actives.index(piece(neuf, k))
            self.assertGreater(tenue.tenues(neuf)[i], tenue.tenues(ancien)[i])
        self.assertEqual(piece(neuf, "cerveau_simple")["fabrication"], piece(ancien, "cerveau_simple")["fabrication"])
        self.assertEqual(mesures(Plan.importer(premier)), initial)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "atelier.json"
            partie.sauver(fichier)
            with patch.dict(tenue.MATERIAUX, acier=(2.0, 1.0, None)), patch.dict(OBJETS["pile_drone"].valeurs, energie=1), \
                 patch.dict(OBJETS["cerveau_simple"].valeurs, ia=0):
                suite = PartieHybride.charger(fichier)
                for brut, temoin in ((premier, ancien), (second, neuf)):
                    plan = suite.drones_3d[brut["id"]]["plan"]
                    self.assertEqual(plan, brut)
                    self.assertTrue(escadrille.pense(Plan.importer(plan)))
                    self.assertEqual(mesures(Plan.importer(plan)), mesures(temoin))
                self.assertEqual(suite.c.credits, avant - 2 * prix)
                self.assertEqual(len(suite.drones_3d), 2)
                self.assertEqual(mesures(Plan.importer(suite.drones_3d[premier["id"]]["plan"])), initial)
        pile = piece(ancien, "pile_drone")
        i = ancien.actives.index(pile)
        pile["etat"] = 500
        self.assertLess(tenue.tenues(ancien)[i], initial[1][i])

    def test_import_v1_sans_amelioration_retroactive_ni_doublon_au_retour(self):
        ancien = modele("brute", OBJETS["reacteur_drone"].aides).exporter()
        ancien.update(version=1, id="dr-1")
        ancien.pop("fabrication")
        for p in ancien["pieces"]:
            p.pop("fabrication")
        plan = Plan.importer(ancien)
        self.assertEqual(plan.valeurs(piece(plan, "reacteur_drone"))["energie"], 1260)
        self.assertEqual(campagne._plan_sans_id(ancien), plan.exporter())
        c = Jeu(graine="parole").c
        c.vie["quarts"]["atelier"] = {"plans": {}, "drones": [ancien]}
        combat = SimpleNamespace(depart={"drones": 1}, flotte=[plan], numero=lambda p: 0)
        campagne._drones_rentres(c, combat)
        rentres = c.vie["quarts"]["atelier"]["drones"]
        self.assertEqual([x["id"] for x in rentres], ["dr-1"])
        with patch.dict(OBJETS["reacteur_drone"].valeurs, energie=1):
            repris = Plan.importer(rentres[0])
            self.assertEqual(repris.valeurs(piece(repris, "reacteur_drone"))["energie"], 1260)
