"""Nouvelles définitions lues par les capacités déjà connues, sur la carrière hybride."""

import unittest

from chantier import bord3d as B3
from chantier import capacites3d as CAP
from chantier import contenu as C
from chantier import parois as PA
from chantier import plan3d as P3
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.spatial3d import Cellule, Objet, Plan3D, Surface
from chantier.vaisseau import decaler, recette
from vaisseau.combat3d import Combat3D
from vaisseau.partie_hybride import PartieHybride

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


def _ouvrir():
    c = Carriere()
    B3.ouvrir(c)
    return c


def _face_libre(cell):
    occupees = {tuple(o.face) for o in cell.objets}
    return next(s.normale for s in cell.surfaces if s.ferme and s.etat >= 300 and tuple(s.normale) not in occupees)


def _case_est_libre(c):
    for case in c.vaisseau.cases:
        voisin = decaler(case, 1, 0, 0) if len(case) == 3 else (case[0] + 1, case[1])
        if voisin not in c.vaisseau.cases:
            return case[:2] if len(case) == 3 else case
    raise AssertionError("Aucune case libre à l'est")


def _poser_cloison(c):
    c.credits = 10**6
    c.echelon = C.CHANTIER
    case = _case_est_libre(c)
    c, texte, _ = executer(c, f"paroi poser {case[0]},{case[1]} est cloison aluminium")
    if "Aucun travail" not in texte:
        c, texte, _ = executer(c, "finir")
    return c, texte


class Extensibilite(unittest.TestCase):
    def test_un_propulseur_nouveau_suit_ses_proprietes(self):
        c = _ouvrir()
        sim = c.bord3d
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible and any(
            (q not in sim.plan.cases or sim.plan.cases[q].type == "exterieur") for q in (tuple(k[i] + n[i] for i in range(3)) for n in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))))
        cell = sim.plan.cases[case]
        face = next(s.normale for s in cell.surfaces if s.ferme and (
            tuple(case[i] - s.normale[i] for i in range(3)) not in sim.plan.cases
            or sim.plan.cases[tuple(case[i] - s.normale[i] for i in range(3))].type == "exterieur"))
        objet = Objet("Tuyère d'essai", face, 0, "arrime", "extension", 20, capacites={
            "lieu": "exterieur", "vide": True, "poussee": 12, "ejection": 80, "carburant": "fusion", "axe": list(face)})
        avant = len(sim.vol.propulseurs)
        sim.poser(case, objet)
        self.assertEqual(len(sim.vol.propulseurs), avant + 1)
        jet = next(p for p in sim.vol.propulseurs if p.source == objet.uid)
        self.assertAlmostEqual(jet.poussee, 12000)
        self.assertEqual(jet.carburant, "fusion")

    def test_un_materiau_nouveau_change_masse_et_resistance(self):
        C.MATERIAUX["essai_leger"] = {"nom": "Essai léger", "densite": 1.0, "resistance": 100, "conduction": 1.0, "prix": 1, "niveau": 1, "techno": None}
        try:
            leger = PA.fiche("coque", "essai_leger")
            acier = PA.fiche("coque", "acier")
            self.assertLess(leger["masse"], acier["masse"])
            self.assertLess(leger["resistance"], acier["resistance"])
            self.assertEqual(leger["tonnes"], recette("coque", "essai_leger")[0])
        finally:
            C.MATERIAUX.pop("essai_leger", None)

    def test_une_paroi_nouvelle_pese_et_ferme_une_fois(self):
        p = Plan3D()
        p.cases[(0, 0, 0)] = Cellule(surfaces=[Surface((-1, 0, 0), "aluminium", sorte="cloison")])
        p.cases[(1, 0, 0)] = Cellule(surfaces=[Surface((1, 0, 0), "aluminium", sorte="cloison")])
        PA.unifier_parois(p)
        self.assertEqual(len(PA.surfaces_uniques(p)), 1)
        self.assertEqual(p.cases[(0, 0, 0)].surfaces[0].paroi, p.cases[(1, 0, 0)].surfaces[0].paroi)
        masse = PA.masse_structure_kg(p)
        self.assertAlmostEqual(masse, 2 * PA.masse_tuile_kg("pont", "acier") + PA.masse_paroi_kg("cloison", "aluminium"))
        self.assertTrue(PA.fiche("cloison", "aluminium")["etanche"])
        self.assertTrue(p.cases[(0, 0, 0)].surface((-1, 0, 0)).ferme)
        c = Carriere()
        avant = PA.masse_carriere_t(c)
        c, texte = _poser_cloison(c)
        self.assertNotIn("interdit", texte.lower())
        self.assertGreater(PA.masse_carriere_t(c), avant)
        apres = PA.masse_carriere_t(c)
        B3.ouvrir(c)
        self.assertAlmostEqual(PA.masse_carriere_t(c), apres, places=3)

    def test_un_maintien_nouveau_change_le_pas(self):
        c = _ouvrir()
        sim = c.bord3d
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible)
        for cell in sim.plan.cases.values():
            cell.objets = [o for o in cell.objets if not CAP.maintien(o)]
        self.assertFalse(sim._prise(case))
        cell = sim.plan.cases[case]
        cell.objets.append(Objet("Rail d'essai", _face_libre(cell), 0, "arrime", "extension", 8, capacites={"maintien": 1}))
        self.assertTrue(sim._prise(case))

    def test_un_refroidissement_nouveau_entre_dans_le_bilan(self):
        c = _ouvrir()
        sim = c.bord3d
        sim.alimenter()
        avant = sim.reseau["evacuation"]
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible)
        cell = sim.plan.cases[case]
        face = next(s.normale for s in cell.surfaces if s.ferme and (
            tuple(case[i] - s.normale[i] for i in range(3)) not in sim.plan.cases
            or sim.plan.cases[tuple(case[i] - s.normale[i] for i in range(3))].type == "exterieur"))
        sim.poser(case, Objet("Panneau froid", face, 0, "arrime", "extension", 10, capacites={
            "lieu": "exterieur", "vide": True, "evacue": 17}))
        sim.alimenter()
        self.assertGreaterEqual(sim.reseau["evacuation"], avant + 17 - 1e-6)

    def test_un_equipement_a_deux_capacites_sert_les_deux(self):
        c = _ouvrir()
        sim = c.bord3d
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible)
        cell = sim.plan.cases[case]
        objet = Objet("Bloc mixte", _face_libre(cell), 0, "arrime", "extension", 12, capacites={
            "evacue": 9, "services": {"faim": 1}})
        sim.plan.poser(case, objet)
        sim.reconcilier()
        sim.alimenter()
        fiche = sim.machines[objet.uid].fiche
        self.assertEqual(fiche.get("evacue"), 9)
        self.assertEqual(fiche.get("services", {}).get("faim"), 1)
        self.assertGreaterEqual(sim.reseau["evacuation"], 9)

    def test_une_technologie_ne_s_applique_qu_une_fois(self):
        c = _ouvrir()
        radiateur = next(m for m in c.bord3d.machines.values() if m.fiche.get("evacue"))
        base = radiateur.fiche["evacue"]
        effets = {"evacue": 10}
        une = CAP.fiche(radiateur.objet, effets)["evacue"]
        deux = CAP.fiche(radiateur.objet, effets)["evacue"]
        self.assertAlmostEqual(une, base * 1.1)
        self.assertAlmostEqual(deux, une)
        c.bord3d.appliquer_technologies(effets)
        relu = next(m for m in c.bord3d.machines.values() if m.uid == radiateur.uid)
        self.assertAlmostEqual(relu.fiche["evacue"], une)
        c.bord3d.appliquer_technologies(effets)
        encore = next(m for m in c.bord3d.machines.values() if m.uid == radiateur.uid)
        self.assertAlmostEqual(encore.fiche["evacue"], une)
        moteur = next(m for m in c.bord3d.machines.values() if m.fiche.get("poussee"))
        poussee = moteur.fiche["poussee"]
        chantier = c.vaisseau.facteur("moteur", "poussee")
        volume = CAP.fiche(moteur.objet, {"poussee": 10})["poussee"]
        self.assertAlmostEqual(volume, poussee * 1.1)
        c.bord3d.appliquer_technologies({"poussee": 10})
        relu = next(m for m in c.bord3d.machines.values() if m.uid == moteur.uid)
        self.assertAlmostEqual(relu.fiche["poussee"], poussee * 1.1)
        self.assertAlmostEqual(c.vaisseau.facteur("moteur", "poussee"), chantier)

    def test_deux_compositions_suivent_les_memes_lois(self):
        a = _ouvrir()
        b = Carriere("autre")
        B3.ouvrir(b)
        a.bord3d.alimenter()
        b.bord3d.alimenter()
        self.assertIn("evacuation", a.bord3d.reseau)
        self.assertIn("evacuation", b.bord3d.reseau)
        self.assertEqual(type(a.bord3d.vol), type(b.bord3d.vol))
        self.assertGreater(a.bord3d.vol.masse, 0)
        self.assertGreater(b.bord3d.vol.masse, 0)

    def test_changer_le_nom_ne_change_pas_la_physique(self):
        c = _ouvrir()
        radiateur = next(m for m in c.bord3d.machines.values() if m.fiche.get("evacue"))
        avant = radiateur.fiche["evacue"]
        radiateur.objet.nom = "Dissipateur renommé"
        radiateur.objet.capacites = {**radiateur.objet.capacites, "evacue": avant}
        radiateur.objet.type = "extension"
        c.bord3d.reconcilier()
        relu = next(m for m in c.bord3d.machines.values() if m.uid == radiateur.uid)
        self.assertAlmostEqual(relu.fiche["evacue"], avant)

    def test_le_meme_objet_est_reconnu_partout(self):
        c = _ouvrir()
        self.assertTrue(c.connue("radiateur"))
        self.assertEqual(C.TUILES["radiateur"]["evacue"], 50)
        self.assertGreater(c.vaisseau.bilan(c.charge(), c.personnes())["evacuation"], 0)
        self.assertTrue(any(m.fiche.get("evacue") for m in c.bord3d.machines.values()))
        self.assertAlmostEqual(PR.masse(c), PA.masse_carriere_t(c), places=1)
        self.assertEqual(C.TUILES["moteur"]["regime"], 30)
        self.assertEqual(CAP.facteur_regime(CAP.fiche(next(m.objet for m in c.bord3d.machines.values() if m.fiche.get("poussee"))), 30), 30)
        p = PartieHybride(c)
        p.c.choisie = p.c.mission_suivante()
        p.liberer()
        combat = Combat3D(p, "chasseur")
        self.assertTrue(combat.ids_radiateurs)
        self.assertTrue(any(CAP.porte(p.sim.machines[u].fiche, "detection", p.sim.machines[u].objet.type, ("capteur",))
                            for u in (m.uid for m in p.sim.machines.values())))

    def test_deux_chemins_de_construction_lisent_la_meme_physique(self):
        a = Carriere()
        b = Carriere()
        a.credits = b.credits = 10**6
        a.echelon = b.echelon = C.CHANTIER
        case = _case_est_libre(a)
        a, _ = _poser_cloison(a)
        b.poser("cloison", [decaler(case, 1, 0, 0)], "aluminium")
        b.passer(b.estimer())
        self.assertAlmostEqual(PA.masse_carriere_t(a), PA.masse_carriere_t(b), places=3)
        B3.ouvrir(a)
        B3.ouvrir(b)
        self.assertAlmostEqual(PA.masse_carriere_t(a), PA.masse_carriere_t(b), places=3)
        plan_a, _ = P3.convertir(a.vaisseau)
        plan_b, _ = P3.convertir(b.vaisseau)
        self.assertEqual(
            sum(len(c["surfaces"]) for c in plan_a["cases"]),
            sum(len(c["surfaces"]) for c in plan_b["cases"]),
        )
        for plan in (plan_a, plan_b):
            for cellule in plan["cases"]:
                if cellule["type"] not in PA.HABITABLES:
                    continue
                for surface in cellule["surfaces"]:
                    voisin = tuple(cellule["case"][i] - surface["normale"][i] for i in range(3))
                    autre = next((c for c in plan["cases"] if tuple(c["case"]) == voisin), None)
                    if autre is None or autre["type"] == "exterieur":
                        self.assertTrue(surface.get("ferme", not surface.get("ouverture")), surface)
        champs = ("evacue", "detection", "arme", "poussee", "pilote", "bouclier")
        def capacites(sim):
            return sorted(tuple(0 if m.fiche.get(k) is None else m.fiche.get(k) for k in champs) for m in sim.machines.values())
        self.assertEqual(capacites(a.bord3d), capacites(b.bord3d))

    def test_un_objet_multifonction_ne_compte_masse_et_cout_qu_une_fois(self):
        c = _ouvrir()
        sim = c.bord3d
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible)
        cell = sim.plan.cases[case]
        objet = Objet("Bloc mixte", _face_libre(cell), 0, "arrime", "extension", 12, capacites={
            "evacue": 9, "services": {"faim": 1}, "energie": -3})
        avant = PA.masse_structure_kg(sim.plan)
        sim.alimenter()
        demande = sim.reseau["demande"]
        sim.plan.poser(case, objet)
        self.assertAlmostEqual(PA.masse_structure_kg(sim.plan), avant + 12)
        self.assertEqual(objet.prix, 0)
        sim.reconcilier()
        sim.alimenter()
        fiche = sim.machines[objet.uid].fiche
        self.assertEqual(fiche.get("evacue"), 9)
        self.assertEqual(fiche.get("services", {}).get("faim"), 1)
        self.assertEqual(sum(1 for m in sim.machines.values() if m.uid == objet.uid), 1)
        self.assertAlmostEqual(sim.reseau["demande"], demande + 3)

    def test_une_famille_nouvelle_est_lue_par_la_fiche(self):
        C.TUILES["jet_essai"] = {
            "symbole": "j", "nom": "Jet d'essai", "lieu": "exterieur", "volume": 0.4, "composants": 2, "heures": 8,
            "niveau": 1, "jet": 40, "ejection": 8, "carburant": "liquide", "famille": "chimique",
            "materiaux": ("acier",), "couche": "equipement",
        }
        try:
            c = Carriere()
            c.credits = 10**6
            c.echelon = C.CHANTIER
            cible = next(
                (x, y)
                for case, d in c.vaisseau.cases.items()
                if (d.get("structure") or {}).get("type") == "coque"
                for x, y in ((case[0] + 1, case[1]), (case[0] - 1, case[1]), (case[0], case[1] + 1), (case[0], case[1] - 1))
                if (x, y) not in c.vaisseau.cases and 0 <= x < c.vaisseau.largeur and 0 <= y < c.vaisseau.hauteur
            )
            c.poser("jet_essai", [cible], "acier", face="est")
            c.passer(c.estimer())
            self.assertIn("chimique", PR.moteurs(c.vaisseau))
            self.assertGreater(PR.caracteristiques(c, "chimique")["poussee"], 0)
        finally:
            C.TUILES.pop("jet_essai", None)

    def test_un_plancher_historique_ne_paie_pas_la_coque(self):
        c = Carriere()
        from chantier.plan3d import convertir
        plan_d, _ = convertir(c.vaisseau)
        plan = Plan3D.importer(plan_d)
        PA.unifier_parois(plan)
        sols = 0
        for case, cell in plan.cases.items():
            if cell.type != "pont":
                continue
            sol = PA.sol_de(plan, case)
            surface = cell.surface(sol)
            if surface is None or surface.sorte != "coque":
                continue
            sols += 1
            self.assertFalse(PA._representee_par_case(plan, case, surface))
        self.assertGreater(sols, 0)
        mig = PA.migrer_materiel(c)
        pesees = [p for p in mig["parois"] if p["sorte"] == "coque" and p["masse_kg"] > 0]
        self.assertGreaterEqual(len(pesees), sols)

    def test_des_ergols_vides_ne_reviennent_pas(self):
        c = Carriere()
        c.vie.setdefault("reserves", {})["ergols"] = {}
        self.assertEqual(PA.ergols_presents_t(c), {})
        c.vie["reserves"]["ergols"] = {"fusion": 0.0}
        self.assertEqual(PA.ergols_presents_t(c)["fusion"], 0.0)
        self.assertAlmostEqual(PA.masse_carriere_t(c), PA.masse_seche_carriere_t(c), places=6)

    def test_une_liste_de_prises_vide_ne_recree_pas_la_masse(self):
        c = Carriere()
        c.vie["prises"] = []
        c.vie["prises_posees"] = True
        mig = PA.migrer_materiel(c)
        self.assertEqual(mig["prises_kg"], 0.0)
        avant = dict(c.vie)
        masse = PA.masse_carriere_t(c)
        self.assertEqual(c.vie.get("migration_materielle"), avant.get("migration_materielle"))
        self.assertGreater(masse, 0)
        c.vie["prises"] = [{"case": [0, 0, 0], "face": [0, 0, 1], "etat": 0}]
        c._masse_seche = None
        c._migration_lue = None
        self.assertEqual(PA.migrer_materiel(c)["prises_kg"], 0.0)

    def test_le_regime_declare_gouverne_la_consommation(self):
        c = _ouvrir()
        moteur = next(m for m in c.bord3d.machines.values() if m.fiche.get("poussee"))
        limites = CAP.limites_regime(moteur.fiche, "combat")
        self.assertIsNotNone(limites)
        self.assertEqual(limites["consommation"], 30)
        jet = next(p for p in c.bord3d.vol.propulseurs if p.source == moteur.uid)
        jet.regler(1.0, jet.axe)
        route = jet.debit()
        poussee_route = jet.poussee
        c.bord3d.facteur_poussee = 30
        c.bord3d.reconcilier()
        jet = next(p for p in c.bord3d.vol.propulseurs if p.source == moteur.uid)
        jet.regler(1.0, jet.axe)
        self.assertAlmostEqual(jet.poussee, poussee_route * 30, places=3)
        self.assertAlmostEqual(jet.debit(), route * 30, places=6)
        self.assertAlmostEqual(limites["chaleur"], moteur.fiche["chaleur"] * 30)

    def _pousser(self, facteur):
        c = _ouvrir()
        sim = c.bord3d
        sim.facteur_poussee = facteur
        sim.reconcilier()
        moteur = next(m for m in sim.machines.values() if m.fiche.get("poussee"))
        sim.mode = "manuel"
        sim.commandes = {p.source: (1.0, p.axe) for p in sim.vol.propulseurs}
        etat = moteur.objet.etat
        chaleur = sim.chaleur
        ergols = sim.vol.ergols.get("fusion", 0.0)
        sim.avancer(1.0, tableau=False)
        moteur = sim.machines[moteur.uid]
        return {
            "chaleur": sim.chaleur - chaleur,
            "usure": etat - moteur.objet.etat,
            "ergols": ergols - sim.vol.ergols.get("fusion", 0.0),
            "limites": CAP.limites_regime(moteur.fiche, "combat" if facteur > 1 else "route"),
        }

    def test_le_regime_declare_gouverne_chaleur_usure_et_ergols(self):
        route = self._pousser(1)
        combat = self._pousser(30)
        self.assertGreater(combat["ergols"], route["ergols"] * 10)
        self.assertGreater(combat["chaleur"], route["chaleur"])
        self.assertEqual(route["usure"], 0.0)
        self.assertGreater(combat["usure"], 0.0)
        self.assertEqual(combat["limites"]["usure"], 30.0)

    def test_la_duree_declaree_coupe_la_poussee(self):
        c = _ouvrir()
        sim = c.bord3d
        moteur = next(m for m in sim.machines.values() if m.fiche.get("poussee"))
        regimes = {nom: dict(vals) for nom, vals in moteur.fiche["regimes"].items()}
        regimes["route"]["duree"] = 0.0001
        moteur.fiche["regimes"] = regimes
        moteur.objet.capacites = dict(moteur.objet.capacites or {})
        moteur.objet.capacites["regimes"] = regimes
        sim.mode = "manuel"
        sim.commandes = {p.source: (1.0, p.axe) for p in sim.vol.propulseurs}
        self.assertEqual(sim._consignes()[moteur.uid][0], 1.0)
        sim.brules[moteur.uid] = 1.0
        self.assertEqual(sim._consignes()[moteur.uid][0], 0.0)

    def test_la_puissance_declaree_borne_une_tuyere_de_reseau(self):
        c = _ouvrir()
        sim = c.bord3d
        case = next(k for k, cell in sim.plan.cases.items() if cell.accessible)
        cell = sim.plan.cases[case]
        face = _face_libre(cell)
        objet = Objet("Tuyère de réseau", face, 0, "arrime", "tuyeres_electriques", 8, capacites={
            "lieu": "exterieur", "vide": True, "lateral": 2, "ejection": 30, "carburant": "fusion",
            "axe": list(face), "source": "reseau", "energie": -4})
        sim.poser(case, objet)
        sim.alimenter()
        sim.mode = "manuel"
        sim.commandes = {p.source: (1.0, p.axe) for p in sim.vol.propulseurs}
        self.assertEqual(sim.machines[objet.uid].fiche.get("source"), "reseau")
        self.assertEqual(sim._consignes()[objet.uid][0], 1.0)
        sim.reseau["reste"] = 0.0
        sim.reseau["dediee"] = 0.0
        self.assertEqual(sim._consignes()[objet.uid][0], 0.0)
