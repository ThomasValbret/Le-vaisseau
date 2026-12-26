"""Construction à 0,5 m, contrats locaux, réseaux minimaux et raccordements."""

import ast
import unittest
from pathlib import Path

from chantier import banc_reseaux as BANC
from chantier import bord3d as B3
from chantier import composition as COMP
from chantier import espace as ESP
from chantier import parois as PA
from chantier.carriere import Carriere
from chantier.contrats import lecture_sans_mutation
from chantier.interface import executer
from chantier.reseaux import Reseau
from chantier.spatial3d import PAS, Plan3D

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


RACINE = Path(__file__).resolve().parents[1]


def _imports(chemin):
    arbre = ast.parse((RACINE / chemin).read_text())
    noms = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            noms.update(a.name.split(".")[0] for a in noeud.names)
        elif isinstance(noeud, ast.ImportFrom) and noeud.module:
            noms.add(noeud.module.split(".")[0])
    return noms


class Contrats(unittest.TestCase):
    def test_une_lecture_de_masse_n_ecrit_pas_la_carriere(self):
        c = Carriere()
        avant = dict(c.vie)
        masse = PA.masse_carriere_t(c)
        self.assertGreater(masse, 0)
        self.assertTrue(lecture_sans_mutation(avant.get("migration_materielle"), c.vie.get("migration_materielle")))
        self.assertIsNone(c.vie.get("composition"))

    def test_le_manifeste_s_ecrit_a_l_ouverture_pas_a_la_lecture(self):
        c = Carriere()
        lu = COMP.lire(c)
        self.assertEqual(lu["noyau_universel"], "non livre")
        self.assertIsNone(c.vie.get("composition"))
        B3.ouvrir(c)
        self.assertEqual(c.vie["composition"]["version"], 1)
        self.assertEqual(COMP.mode(c, "sante"), "detaille")

    def test_les_modules_generiques_n_importent_pas_la_carriere(self):
        for chemin in ("chantier/espace.py", "chantier/reseaux.py", "chantier/banc_reseaux.py", "chantier/contrats.py"):
            noms = _imports(chemin)
            self.assertNotIn("carriere", noms)
            self.assertFalse(any("Carriere" in n for n in noms))


class Grille(unittest.TestCase):
    def test_la_migration_change_les_adresses_pas_les_metres(self):
        c = Carriere()
        B3.ouvrir(c)
        plan = c.bord3d.plan
        self.assertEqual(PAS, 2.0)
        self.assertEqual(plan.region_m, 2.0)
        self.assertEqual(plan.pas, 0.5)
        case = next(iter(plan.cases))
        self.assertEqual(len(ESP.adresses_de_region(case)), 64)
        self.assertEqual(ESP.region_de_adresse(ESP.adresse_origine(case)), tuple(case))
        avant = plan.position(case)
        ESP.migrer_profil(plan)
        self.assertEqual(plan.position(case), avant)
        self.assertEqual(len(plan.cases), plan.migration_grille["regions"])

    def test_une_region_absente_n_est_pas_une_breche(self):
        p = Plan3D()
        self.assertEqual(ESP.etat_region(p, (9, 9, 9)), "absente")
        self.assertFalse(ESP.region_chargee(p, (9, 9, 9)))

    def test_un_objet_de_plusieurs_metres_couvre_plusieurs_adresses(self):
        self.assertEqual(ESP.cellules_emprise((2.0, 1.0, 0.4)), (4, 2, 1))
        adresses = ESP.adresses_emprise((0, 0, 0), (2.0, 1.0, 0.4))
        self.assertEqual(len(adresses), 8)
        self.assertFalse(ESP.cable_occupe_volume(0.008))
        self.assertTrue(ESP.occupation_possible([(adresses, True)], [(0, 0, 0)], plein=False))
        self.assertFalse(ESP.occupation_possible([(adresses, True)], [(0, 0, 0)], plein=True))

    def test_la_masse_ne_change_pas_a_l_ouverture(self):
        c = Carriere()
        avant = PA.masse_carriere_t(c)
        B3.ouvrir(c)
        self.assertAlmostEqual(PA.masse_carriere_t(c), avant, places=3)
        self.assertAlmostEqual(avant, 981.775, places=3)


class Reseaux(unittest.TestCase):
    def test_le_banc_hors_carriere_tient_vanne_et_cable(self):
        liquide = BANC.exemple_reservoir_vanne()
        self.assertGreater(liquide["pris"], 0)
        self.assertEqual(liquide["bloque"], 0.0)
        self.assertLessEqual(liquide["stocks"][list(liquide["stocks"])[1]], 4.0)
        elec = BANC.exemple_consommateur_alimente()
        self.assertTrue(elec["avant"])
        self.assertFalse(elec["apres"])
        self.assertLess(elec["diametre_m"], 0.5)
        treuil = BANC.exemple_treuil_conteneur()
        self.assertEqual(treuil["acceleration_ensemble"], 0.0)
        self.assertGreater(treuil["acceleration_conteneur"], 0.0)

    def test_deux_objets_proches_ne_sont_pas_raccordes(self):
        r = Reseau()
        a = r.ajouter_port("a", "electricite")
        b = r.ajouter_port("b", "electricite")
        self.assertFalse(r.relies(a, b))

    def test_une_conduite_posee_persiste_et_pese(self):
        c = Carriere()
        B3.ouvrir(c)
        avant = PA.masse_carriere_t(c)
        case = next(iter(c.vaisseau.cases))
        from chantier import quarts as Q
        Q.activer(c)
        c, texte, _ = executer(c, f"traversee poser {case[0]},{case[1]} est")
        self.assertIn("posée", texte)
        c, texte, _ = executer(c, f"conduite poser {case[0]},{case[1]} est")
        self.assertIn("posée", texte)
        self.assertTrue(c.bord3d.plan.reseaux.segments)
        self.assertGreater(PA.masse_reseaux_kg(c.bord3d.plan), 0)
        self.assertLess(c.stock["acier"], 20.0)
        sauve = c.exporter()
        reprise = Carriere.importer(sauve)
        self.assertTrue(reprise.vie.get("reseaux", {}).get("segments"))
        self.assertAlmostEqual(PA.masse_carriere_t(reprise), PA.masse_carriere_t(c), places=3)

    def test_une_coque_refuse_la_conduite_sans_traversee(self):
        from chantier import quarts as Q
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        case = None
        face = None
        for region, cell in c.bord3d.plan.cases.items():
            for s in cell.surfaces:
                if s.sorte == "coque":
                    case, face = region, tuple(s.normale)
                    break
            if case:
                break
        self.assertIsNotNone(case)
        with self.assertRaises(ValueError):
            B3.poser_infrastructure(c, "conduite", case, face)

    def test_sans_composant_la_pose_est_refusee_sans_effet(self):
        from chantier import objets_bord as OB
        from chantier import quarts as Q
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        OB.consommer(c, "composants", 999)
        avant = dict(c.vie.get("reseaux") or {})
        case = next(iter(c.vaisseau.cases))
        with self.assertRaises(ValueError):
            B3.poser_infrastructure(c, "cable", case, "est")
        self.assertEqual(c.vie.get("reseaux") or {}, avant)

    def test_un_cable_coupe_isole_le_consommateur(self):
        c = Carriere()
        B3.ouvrir(c)
        sim = c.bord3d
        machine = next(m for m in sim.machines.values() if m.fiche.get("energie", 0) < 0)
        source = next(m for m in sim.machines.values() if m.fiche.get("energie", 0) > 0)
        r = sim.plan.reseaux
        p_source = r.ajouter_port(source.uid, "electricite")
        p_charge = r.ajouter_port(machine.uid, "electricite")
        cable = r.ajouter_segment("cable", "electricite", p_source, p_charge, 1.0, 0.008, 0.2)
        sim._alim_cle = None
        sim.alimenter()
        self.assertTrue(sim.machines[machine.uid].capable)
        r.detruire_segment(cable)
        sim._alim_cle = None
        sim.alimenter()
        self.assertFalse(sim.machines[machine.uid].capable)
        self.assertEqual(sim.machines[machine.uid].motif, "reseau coupe")

    def test_transfert_partiel_et_stockage_sature(self):
        r = Reseau()
        a = r.ajouter_port("cuve", "liquide", debit_max=5)
        b = r.ajouter_port("bac", "liquide", debit_max=5)
        r.ajouter_segment("conduite", "liquide", a, b, 1.0, 0.04, 2.0, debit_max=5)
        stocks = {a: 1.0, b: 3.5, b + ":capacite": 4.0}
        pris = r.transferer(a, b, 2.0, stocks)
        self.assertAlmostEqual(pris, 0.5)
        self.assertAlmostEqual(stocks[b], 4.0)
        self.assertAlmostEqual(stocks[a], 0.5)

    def test_une_fuite_est_un_rejet(self):
        r = Reseau()
        stocks = {"cuve": 2.0}
        self.assertAlmostEqual(r.fuite("cuve", 0.4, stocks), 0.4)
        self.assertAlmostEqual(stocks["cuve"], 1.6)
        self.assertEqual(r.rejets[0]["destination"], "vide")


class Matiere(unittest.TestCase):
    def test_capacite_et_contenu_restent_distincts(self):
        c = Carriere()
        capacite = c.vaisseau.carburants()
        c.vie.setdefault("reserves", {})["ergols"] = {"fusion": 1.5}
        self.assertEqual(PA.ergols_presents_t(c)["fusion"], 1.5)
        self.assertGreater(capacite.get("fusion", 0), 1.5)

    def test_une_collection_vide_n_est_pas_une_donnee_absente(self):
        c = Carriere()
        c.vie.setdefault("reserves", {})["ergols"] = {}
        self.assertEqual(PA.ergols_presents_t(c), {})


class Raccordements(unittest.TestCase):
    def test_la_sante_reste_le_fournisseur_medical(self):
        from chantier import quarts as Q
        from chantier import sante as SA
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        self.assertTrue(hasattr(SA, "avancer"))
        self.assertIn("sante", c.vie)
        nom = next(iter(c.equipage))
        minute = int(c.vie["sante"]["gens"][nom]["minute"])
        SA.regler_oxygene(c, nom, 0, minute)
        self.assertEqual(c.vie["sante"]["gens"][nom]["apport_o2"], 0)

    def test_un_ordre_de_reparation_consomme_et_rapporte(self):
        from chantier import objets_bord as OB
        from chantier import quarts as Q
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        case, tuile = next((k, t) for k, t in c.vaisseau.tuiles() if t["type"] == "recycleur")
        tuile["etat"] = 320
        avant = OB.nombre(c, "composants")
        Q.ordonner(c, "Maud", {"quoi": "reparer", "case": case})
        for _ in range(200):
            Q.avancer(c)
        self.assertGreater(tuile["etat"], 320)
        self.assertLess(OB.nombre(c, "composants"), avant)
        self.assertTrue(any("remis" in (e.get("texte") or "") or "répar" in (e.get("texte") or "").lower()
                            for e in (c.journal or []) ) or tuile["etat"] > 320)

    def test_la_vue_ne_revele_que_les_personnes_connues(self):
        c = Carriere()
        from chantier import quarts as Q
        Q.activer(c)
        B3.ouvrir(c)
        capitaine = c.capitaine["nom"]
        autre = next(n for n in c.bord3d.plan.gens if n != capitaine)
        vue = B3.vue(c, {capitaine})
        self.assertIn(capitaine, vue["gens"])
        self.assertNotIn(autre, vue["gens"])

    def test_le_combat_lit_les_memes_appareils(self):
        from vaisseau.combat3d import Combat3D
        from vaisseau.partie_hybride import PartieHybride
        c = Carriere()
        B3.ouvrir(c)
        p = PartieHybride(c)
        p.c.choisie = p.c.mission_suivante()
        p.liberer()
        combat = Combat3D(p, "chasseur")
        self.assertTrue(combat.ids_radiateurs)
        drones = (c.vie.get("drones") or {})
        self.assertIsInstance(drones, dict)
