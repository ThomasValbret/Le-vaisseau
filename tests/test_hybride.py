"""La carrière et le moteur 3D partagent un seul état."""

import json
import math
import unittest
from copy import deepcopy
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import bord3d as B3
from chantier import cameras as CAM
from chantier import flotte as F
from chantier import objets_bord as OB
from chantier import pesanteur as PS
from chantier import plan3d as P3
from chantier import parois as PA
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier import repas as RP
from chantier import savoir as S
from chantier import contenu as C
from chantier import infirmerie as INF
from chantier import sante as SA
from chantier import vie as V
from chantier.capacites3d import facteur_regime, propulsion
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.spatial3d import G, Plan3D, Effort, dot, norme, pesanteur
from chantier.vaisseau import Interdit
from vaisseau.combat3d import Combat3D
from vaisseau.jeu import Jeu
from vaisseau.partie3d import la_parole
from vaisseau.partie_hybride import PartieHybride

from .aide import module_ancien_vaisseau, tenir_pupitre

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


def _fermer(sim, p, q):
    """Ferme le passage entre deux cases du volume. `libre` lit la face −d de p et la face +d de q."""
    from chantier.spatial3d import Surface
    d = tuple(q[i] - p[i] for i in range(3))
    for case, n in ((p, tuple(-x for x in d)), (q, d)):
        cell = sim.plan.cases[case]
        s = cell.surface(n)
        if s is None:
            cell.surfaces.append(Surface(n, "acier"))
        else:
            s.ouverture = False
            s.etat = 1000


class Liaison(unittest.TestCase):
    def test_le_depart_historique_reste_jouable(self):
        c = Carriere()
        self.assertEqual((c.vaisseau.etages, c.vaisseau.niveaux()), (1, 1))
        bilan = c.vaisseau.bilan(c.charge(), c.personnes())
        self.assertAlmostEqual(bilan["masse"], 860.9, places=1)
        comptes = {}
        for _, tuile in c.vaisseau.tuiles():
            comptes[tuile["type"]] = comptes.get(tuile["type"], 0) + 1
        self.assertEqual((comptes.get("cabine"), comptes.get("capteur"), comptes.get("soute")), (1, 1, 4))
        sim, _, _ = la_parole("banc")
        self.assertAlmostEqual(sim.vol.masse_seche, PA.masse_seche_banc(sim.plan, len(sim.plan.gens), 3000))
        avant = PR.masse(c)
        B3.ouvrir(c)
        self.assertAlmostEqual(PR.masse(c), avant, places=3)
        self.assertAlmostEqual(c.bord3d.vol.masse, avant * 1000, delta=1)
        self.assertGreater(avant, bilan["masse"])
        self.assertNotAlmostEqual(sim.vol.masse / 1000, 861, delta=1)

    def test_le_chantier_se_commande_sans_dessin(self):
        j = Jeu(accueil=False)
        j.c.credits = 10**5
        j.c.echelon = C.CHANTIER
        j._ligne({"ligne": "poser cloison 5,5"})
        self.assertTrue(j.c.travaux)
        self.assertIn("tuile", (j.console[-1] or "").lower())
        p = PartieHybride(j.c)
        texte = p.commande("retirer 5,5")
        self.assertIn("Démontage", texte)

    def test_une_paroi_se_commande_par_la_face(self):
        j = Jeu(accueil=False)
        j.c.credits = 10**5
        j.c.echelon = C.CHANTIER
        j._ligne({"ligne": "paroi changer 21,3 est coque aluminium"})
        self.assertTrue(j.c.travaux)
        self.assertIn("tuile", (j.console[-1] or "").lower())

    def test_la_parole_est_un_volume_et_l_equipage_y_est(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        self.assertGreaterEqual(B3.cases_habitables(c), 70)
        self.assertEqual(set(c.bord3d.plan.gens), set(c.vie["quarts"]["gens"]))
        p = Plan3D.importer(c.bord3d.plan.exporter())
        self.assertEqual(len(p.cases), len(c.bord3d.plan.cases))

    def test_un_seul_compteur_de_rations(self):
        c = Carriere()
        Q.activer(c)
        avant = OB.nombre(c, "rations")
        Q.avancer(c, 30, 1)
        self.assertEqual(OB.nombre(c, "rations"), avant)  # pas de repas dans ces 30 minutes du matin, ou le stock reste celui des piles
        self.assertAlmostEqual(c.bord3d.stock("rations"), float(OB.nombre(c, "rations")))
        faims = [c.vie["besoins"][n]["faim"] for n in c.equipage if n in c.vie.get("besoins", {})]
        if faims:
            for nom, v in c.bord3d.vies.items():
                if nom in c.vie.get("besoins", {}):
                    self.assertLess(v.faim, 0.2)  # le moteur 3D n'a pas avancé une seconde faim

    def test_une_sauvegarde_de_mode_jour_n_active_pas_les_quarts(self):
        c = Carriere("jour")
        self.assertNotIn("quarts", c.vie)
        d = json.loads(json.dumps(c.exporter()))
        self.assertNotIn("bord3d", d)
        self.assertNotIn("quarts", c.vie)
        q = Carriere.importer(d)
        self.assertNotIn("quarts", q.vie)
        self.assertIsNone(getattr(q, "bord3d", None))

    def test_une_sauvegarde_avec_volume_ne_change_pas_la_partie(self):
        c = Carriere("suite")
        Q.avancer(c, 5, 1)
        avant = json.dumps(c.exporter(), sort_keys=True)
        c.exporter()
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)

    def test_sauvegarde_reprend_le_meme_bord(self):
        c = Carriere("suite")
        Q.avancer(c, 5, 1)
        cases = {n: tuple(g.case) for n, g in c.bord3d.plan.gens.items()}
        propre = c.bord3d.vol.propre
        d = json.loads(json.dumps(c.exporter()))
        q = Carriere.importer(d)
        self.assertEqual({n: tuple(g.case) for n, g in q.bord3d.plan.gens.items()}, cases)
        self.assertAlmostEqual(q.bord3d.vol.propre, propre)
        self.assertTrue(q.bord3d.besoins_externes)

    def test_la_page_montre_le_bord_3d(self):
        j = Jeu(accueil=False)
        e = j.etat()
        self.assertIn("bord3d", e)
        # Le rôle est complet, mais une vue ne localise que les personnes vues.
        self.assertEqual(set(e["bord3d"]["gens"]), {g["nom"] for g in e["gens"] if g["vu"] is None})
        j.agir({"type": "temps", "n": 2})
        self.assertGreater(j.c.bord3d.vol.propre, 0)

    def test_la_page_reprend_le_bord_enregistre(self):
        j = Jeu(accueil=False)
        j.agir({"type": "temps", "n": 4})
        propre = j.c.bord3d.vol.propre
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "partie.json"
            fichier.write_text(json.dumps(j.c.exporter()), encoding="utf-8")
            repris = Jeu(str(fichier), accueil=False)
        self.assertAlmostEqual(repris.c.bord3d.vol.propre, propre)

    def test_un_feu_de_carriere_est_celui_du_volume(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        case = next(iter(c.vaisseau.cases))
        OB.allumer(c, case)
        B3.synchroniser(c)
        self.assertTrue(c.bord3d.feux)
        avant = dict(c.bord3d.feux)
        c.bord3d.avancer(30)
        self.assertEqual(set(c.bord3d.feux), set(avant))

    def test_la_coupe_par_defaut_montre_un_pont(self):
        c = Carriere()
        B3.ouvrir(c)
        angle, niveau = B3.coupe_du_pont(c.bord3d.plan)
        visibles = [cell for case, cell in c.bord3d.plan.cases.items() if case[{0: 0, 4: 2}[angle]] == niveau and cell.accessible]
        self.assertGreaterEqual(len(visibles), 40)
        plan, _ = P3.convertir(F.composer("aviso"), tours=0)
        tour = Plan3D.importer(plan)
        angle, niveau = B3.coupe_du_pont(tour)
        self.assertEqual(angle, 0)
        self.assertGreater(sum(1 for case, cell in tour.cases.items() if case[0] == niveau and cell.accessible), 20)

    def test_le_client_3d_lit_la_carriere(self):
        p = PartieHybride.nouvelle("parole")
        self.assertEqual(p.capitaine, p.c.capitaine["nom"])
        self.assertTrue(p.sim.plan.gens)
        texte = p.dossier(next(iter(p.c.equipage)))
        self.assertTrue(texte)

    def test_la_poussee_suit_l_axe_du_plan_sans_emballer_la_rotation(self):
        c = Carriere()
        Q.activer(c)
        Q.affecter(c, "Pavel", ["menage", "cuisine"])
        c.partir()
        Q.avancer(c, 10)
        sim = c.bord3d
        self.assertTrue(any(p.gaz > 0 for p in sim.vol.propulseurs))
        self.assertLess(norme(sim.vol.omega), 0.02)
        self.assertTrue(all(dot(p.axe, sim.plan.axe) > 0.9 for p in sim.vol.propulseurs))
        a = sim.vol.acceleration
        self.assertGreater(norme(a), 0.0)
        self.assertGreater(dot(a, sim.plan.axe), 0.5 * norme(a))
        self.assertEqual(sim.mode, "auto")
        dispo = B3.acceleration_disponible(c)
        self.assertGreater(dispo, 0.0)
        self.assertLessEqual(norme(a), dispo * 1.05)
        Q.avancer(c, 80)
        self.assertEqual(set(c.vie["quarts"]["faits"]), {"menage"})
        self.assertGreater(sim.vol.propre, 60)
        self.assertLess(norme(c.bord3d.vol.omega), 0.05)
        self.assertTrue(any(p.gaz > 0 for p in c.bord3d.vol.propulseurs))

    def test_les_portes_de_coursive_sont_ouvertes(self):
        c = Carriere()
        B3.ouvrir(c)
        portes = [case for case, cell in c.bord3d.plan.cases.items() if cell.type == "porte"]
        self.assertTrue(portes)
        self.assertTrue(all(c.bord3d.portes[case] for case in portes))
        sas = [case for case, cell in c.bord3d.plan.cases.items() if cell.type == "sas"]
        self.assertTrue(sas)
        self.assertFalse(any(c.bord3d.portes[case] for case in sas))

    def test_le_client_achete_et_sert_comme_la_carriere(self):
        p = PartieHybride.nouvelle("technos")
        with self.assertRaises(Interdit):
            p.promouvoir(True)
        offres = [k for k in S.offre(p.c.bord, p.c.lieu) if not p.c.technos[k] and p.c.rang >= S.rang(k)]
        if offres:
            techno = offres[0]
            licence = S.prix_licence(techno)
            if licence:
                p.c.credits = max(p.c.credits, licence)
            else:
                faction = C.LIEUX[p.c.lieu]["faction"]
                p.c.relations[faction] = max(p.c.relations[faction], S.prix(techno))
            p.acheter_technologie(techno)
            self.assertTrue(p.c.technos[techno])
        visibles = [f["id"] for f in p.technologies_visibles() if 0 < f["etat"] < C.COMPRIS and not f["etude"]]
        if visibles:
            p.etudier_technologie(visibles[0])
            self.assertIn(visibles[0], p.c.bord.file)
        p.regler_repas("personnel")
        self.assertEqual(RP.resume(p.c, 0)["mode"], "personnel")
        nom = next(iter(p.c.equipage))
        depart = tuple(p.c.vie["quarts"]["gens"][nom]["case"])
        plan = Q.Plan(p.c)
        cible = next(c for c in plan.sol if c != depart and plan.chemin(depart, [c]) is not None)
        case3d = p.c.cases3d.get(cible) or p.c.cases3d.get(tuple(cible)[:2])
        self.assertIsNotNone(case3d)
        p.deplacer(nom, case3d)
        self.assertEqual(p.c.vie["quarts"]["gens"][nom]["ordre"]["quoi"], "aller")

    def test_la_marche_suit_les_ouvertures_du_volume(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        plan = Q.Plan(c)
        depart = tuple(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        volume = {b for b in plan.voisines(depart) if b in plan.sol}
        self.assertTrue(volume)
        but = next(k for k in plan.sol if k != depart and plan.chemin(depart, [k]) is not None)
        route = plan.chemin(depart, [but])
        ici = depart
        for case in route:
            self.assertIn(case, plan.voisines(ici))
            ici = case
        self.assertEqual(ici, but)

    def test_un_passage_ferme_dans_le_volume_arrete_la_marche(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        plan = Q.Plan(c)
        depart = tuple(c.vie["quarts"]["gens"]["Tomas"]["case"])
        voisin = next(b for b in plan.voisines(depart) if b in plan.sol)
        _fermer(c.bord3d, B3.case_volume(c, depart), B3.case_volume(c, voisin))
        plan = Q.Plan(c)
        self.assertNotIn(voisin, plan.voisines(depart))
        self.assertNotEqual(plan.chemin(depart, [voisin]), [voisin])

    def test_le_feu_ne_gagne_que_par_une_ouverture_du_volume(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        plan = Q.Plan(c)
        case = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "cuisine")
        OB.allumer(c, case, 1000)
        for voisin in list(B3.pas_volume(c, case) or ()):
            _fermer(c.bord3d, B3.case_volume(c, case), B3.case_volume(c, voisin))
        avant = {tuple(f[:-1]) for f in OB.etat(c)["feux"]}
        for _ in range(30):
            OB.bruler(c, plan)
        apres = {tuple(f[:-1]) for f in OB.etat(c)["feux"]}
        self.assertEqual(apres, avant)

    def test_un_combat_reconstruit_le_volume(self):
        from vaisseau.campagne import appliquer, engager
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        combat = engager(c, "chasseur")
        while not combat.fin:
            combat.jouer()
        appliquer(c, combat)
        self.assertIsNotNone(c.bord3d)
        coques = [t["etat"] for _, t in c.vaisseau.tuiles() if t["type"] == "coque"]
        if combat.impacts:
            self.assertLess(min(coques), 1000)
            etats = [cell.etat for cell in c.bord3d.plan.cases.values()]
            self.assertLess(min(etats), 1000)

    def test_colmater_prend_un_composant_de_la_carriere(self):
        from chantier.spatial3d import add
        c = Carriere()
        Q.activer(c)
        p = PartieHybride(c)
        cible = None
        for case, cell in p.sim.plan.cases.items():
            if not cell.accessible:
                continue
            for s in cell.surfaces:
                q = add(case, s.normale)
                if s.ferme and (q not in p.sim.plan.cases or p.sim.plan.cases[q].type == "exterieur"):
                    cible = (case, s.normale)
                    break
            if cible:
                break
        self.assertIsNotNone(cible)
        p.sim.breche(*cible)
        avant = OB.nombre(c, "composants")
        p.colmater(*cible)
        self.assertEqual(OB.nombre(c, "composants"), avant, "un clic ne consomme ni ne répare")
        g, plan = c.vie["quarts"]["gens"][p.capitaine], Q.Plan(c)
        # Essai des gestes discrets : le trajet et la durée restent exécutés
        # par le même processeur d'ordres, sans faire varier la santé du témoin.
        plan.marcheur = p.capitaine
        for _ in range(240):
            if Q._executer(c, plan, p.capitaine, g, []):
                break
        self.assertGreaterEqual(_, 1, "le travail n'est pas instantané")
        self.assertGreaterEqual(p.sim.plan.cases[cible[0]].surface(cible[1]).etat, 300)
        self.assertEqual(OB.nombre(c, "composants"), avant - 1)
        self.assertAlmostEqual(c.bord3d.stock("composants"), float(OB.nombre(c, "composants")))

    def test_le_client_3d_joue_le_combat_de_la_carriere(self):
        p = PartieHybride.nouvelle("parole")
        p.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        p.avancer(60)
        self.assertIsNotNone(p.combat)
        self.assertIs(p.combat, p.c.activite_spatiale["calcul"])
        p.agir({"type": "bataille", "action": "rendre"})
        lignes = p.terminer_combat()
        self.assertTrue(lignes)
        self.assertIsNone(p.combat)
        self.assertIsNotNone(p.c.bord3d)

    def test_un_abordage_expose_le_volume_converti(self):
        from vaisseau.abordage import Abordage
        from vaisseau.jeu import vue_scene
        c = Carriere()
        a = Abordage(c.exporter(), "voler", 0, "essai")
        vue = vue_scene(a)
        self.assertGreater(vue["volume"]["cases"], 40)
        self.assertGreaterEqual(vue["volume"]["niveaux"], 1)
        self.assertIsNotNone(a.volume)
        depart = a.groupes[0]["lieu"]
        self.assertIsNotNone(a.chemin(depart, a.cible()))

    def test_une_porte_fermee_dans_le_volume_arrete_l_abordage(self):
        from vaisseau.abordage import Abordage
        c = Carriere()
        a = Abordage(c.exporter(), "voler", 0, "essai")
        depart = a.groupes[0]["lieu"]
        voisin = next(iter(a.voisins(depart)))
        sim = type("Volume", (), {"plan": a.volume})()
        autorises = {depart, voisin, None}
        cases = [a._case3d(k) for k, piece in a.ou.items() if piece in (depart, voisin)]
        cases += [a._case3d(porte) for porte, (x, y) in a.portes.items() if {x, y} == {depart, voisin}]
        for p in cases:
            if p is None or p not in a.volume.cases:
                continue
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if q not in a.volume.cases:
                    continue
                kk = a.cases_chantier.get(q)
                piece = a.ou.get(tuple(kk)) if kk is not None else None
                if piece in autorises or kk is None:
                    _fermer(sim, p, q)
        self.assertFalse(a._relie_volume(depart, voisin))
        self.assertNotIn(voisin, a.voisins(depart))

    def test_le_combat_3d_reprend_la_soute_de_la_carriere(self):
        p = PartieHybride(Carriere("trace"))  # calcul isolé pour mesurer les stocks
        p.c.choisie = p.c.mission_suivante()
        p.partir()
        p.engager_combat("chasseur")
        self.assertIsInstance(p.combat, Combat3D)
        self.assertIsNotNone(p.combat.pesee)
        self.assertGreaterEqual(p.combat.stocks["missiles"], 1)
        avant = OB.nombre(p.c, "composants")
        p.combat.rendre()
        p.terminer_combat()
        self.assertEqual(OB.nombre(p.c, "composants"), avant)

    def test_un_pas_vers_le_vide_demande_d_etre_deja_sans_air(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        plan = Q.Plan(c)
        depart = tuple(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        voisin = next(b for b in plan.voisines(depart) if b in plan.sol)
        q = B3.case_volume(c, voisin)
        c.bord3d.gaz[q] = (0.0, 0.0, 0.0)
        plan = Q.Plan(c)
        self.assertFalse(c.bord3d.respirable(q))
        self.assertTrue(c.bord3d.respirable(B3.case_volume(c, depart)))
        self.assertNotIn(voisin, plan.voisines(depart))

    def test_le_chemin_des_quarts_est_celui_du_volume(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        plan = Q.Plan(c)
        depart = tuple(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        but = next(k for k in plan.sol if k != depart and plan.chemin(depart, [k]) is not None)
        route = plan.chemin(depart, [but])
        brut = c.bord3d.chemin(B3.case_volume(c, depart), B3.case_volume(c, but), False, PS.bottes(c))
        self.assertTrue(brut)
        cases = []
        for p in brut[1:]:
            k = c.cases_chantier.get(tuple(p))
            if k is not None and (not cases or cases[-1] != k):
                cases.append(k)
        self.assertEqual(route, cases)
        self.assertFalse(PS.bottes(c))
        self.assertIsNotNone(plan.chemin(depart, [but]))

    def test_la_page_joue_le_combat_3d_avec_la_pesee(self):
        from vaisseau import campagne
        j = Jeu()
        tenir_pupitre(j.c, "manoeuvre")
        j._lancer(lambda lire, ecrire: campagne.rencontrer(j.c, "chasseur", lire, ecrire))
        self.assertIsInstance(j.b, Combat3D)
        self.assertIsNotNone(j.b.pesee)
        j.b.moteur, j.b.acc, j.b.demi_tour = 300, .3, 0
        for _ in range(6):
            if j.b.fin:
                break  # une fin réelle interdit de faire avancer un combat terminé
            if not j.b.pesee.capitaine_absent():
                j.b.forcer("manoeuvre", {"mode": "cap", "angle": 0, "poussee": 100})
            j.b.avancer(10)
        obtenue = j.b.acc_nous * 1000 / G
        self.assertGreater(obtenue, 0)
        self.assertLess(obtenue, j.b.pesee.limite)
        self.assertAlmostEqual(j.b.pesee.g, obtenue, places=3)

    def test_le_voyage_suit_la_carte_sans_changer_l_arrivee(self):
        from chantier import carte as CA
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        duree = c.mission["duree"]
        debut = list(c.vie["solaire"]["position"])
        c.jour += 2
        c.mission["jours"] += 2
        B3.synchroniser(c)
        self.assertEqual(c.mission["duree"], duree)
        B3.avancer(c, 2)
        self.assertNotEqual(c.vie["solaire"]["position"], debut)
        self.assertTrue(c.vie["solaire"].get("integre"))
        self.assertEqual(tuple(c.vie["solaire"]["position"]), tuple(c.bord3d.vol.position))
        self.assertEqual(tuple(c.vie["solaire"]["vitesse"]), tuple(c.bord3d.vol.vitesse))
        B3.avancer(c, 60)
        self.assertNotEqual(c.vie["solaire"]["position"], debut)

    def test_une_sauvegarde_ne_change_pas_la_partie(self):
        c = Carriere("jour")
        avant = json.dumps(c.exporter(), sort_keys=True)
        self.assertEqual(avant, json.dumps(c.exporter(), sort_keys=True))
        self.assertNotIn("quarts", c.vie)

    def test_une_reparation_ne_reinitialise_pas_le_vol(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        Q.avancer(c, 8, 1)
        propre = c.bord3d.vol.propre
        vitesse = tuple(c.bord3d.vol.vitesse)
        case = next(iter(c.vaisseau.cases))
        tuile = next((t for k, t in c.vaisseau.tuiles() if k == case), None)
        if tuile:
            tuile["etat"] = max(300, tuile["etat"] - 50)
        B3.reconstruire(c)
        self.assertAlmostEqual(c.bord3d.vol.propre, propre)
        self.assertEqual(tuple(c.bord3d.vol.vitesse), vitesse)

    def test_l_arrivee_attend_l_enveloppe(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        self.assertFalse(B3.peut_arriver(c))
        c.vie["quarts"]["voyage"]["jours"] = 0
        c.vie["quarts"]["voyage"]["fini"] = True
        from chantier import quarts as QQ
        QQ._jour(c)
        self.assertIsNotNone(c.mission)

    def test_une_case_sans_air_coupe_l_oxygene(self):
        from chantier import sante as SA
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        piles = OB.etat(c)["piles"]
        piles[:] = [p for p in piles if p["objet"] != "combinaison"]   # sans tenue d'EVA : avec, voir test_pieces.py
        nom = c.capitaine["nom"]
        for case in list(c.bord3d.gaz):
            c.bord3d.gaz[case] = (0.0, 0.0, 0.0)
        avant = c.vie["sante"]["gens"][nom]["oxygenation"]
        Q.avancer(c, 5, 1)
        corps = c.vie["sante"]["gens"][nom]
        self.assertLess(corps["oxygenation"], avant)
        self.assertFalse(corps["decede"])
        self.assertIn(nom, c.bord3d.plan.gens)
        self.assertFalse(c.bord3d.respirable(tuple(c.bord3d.plan.gens[nom].case)))
        self.assertEqual(SA.signes(c, nom)["etat"], "obnubile")
        Q.avancer(c, 3, 1)
        self.assertEqual(SA.signes(c, nom)["etat"], "inconscient")
        self.assertFalse(c.vie["sante"]["gens"][nom]["decede"])
        self.assertIn(nom, c.bord3d.plan.gens)
        Q.avancer(c, 12, 1)
        corps = c.vie["sante"]["gens"][nom]
        self.assertTrue(corps["decede"])
        self.assertEqual(corps["cause"], "anoxie cérébrale prolongée")
        self.assertTrue(corps.get("carriere"))
        self.assertNotIn(nom, c.bord3d.plan.gens)
        self.assertTrue(all(p.get("decede") for p in c.vie["sante"]["gens"].values()))
        self.assertEqual(c.capitaine["nom"], nom)
        self.assertFalse(c.equipage)
        self.assertFalse(any("prend le commandement" in texte for _, texte in c.journal))

    def test_le_lancement_sans_option_ouvre_la_carriere(self):
        # X-D35. Entrer par le lanceur commun, sans imposer l’orthographe
        # de l’appel au constructeur ni créer une partie de démonstration.
        from vaisseau import __main__ as entree, lancement
        with TemporaryDirectory() as dossier, patch.object(Path, "cwd", return_value=Path(dossier)), \
                patch.object(lancement, "dossier", return_value=Path(dossier)), \
                patch.object(lancement, "demander", return_value=("web", False)) as choisir, \
                patch("sys.argv", ["vaisseau"]), patch("vaisseau.serveur.lancer") as lancer:
            entree.main()
            choisir.assert_called_once_with()
            lancer.assert_called_once()
            jeu = lancer.call_args.kwargs["jeu"]
            self.assertIsInstance(jeu, Jeu)
            self.assertTrue(jeu.accueil)
            self.assertIsNone(jeu.c)
            self.assertTrue(lancer.call_args.kwargs["ouvrir"])
            self.assertNotIn("fichier", lancer.call_args.kwargs)
            self.assertFalse(list(Path(dossier).glob("*.json")))

    def test_l_air_3d_est_celui_du_volume(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        self.assertAlmostEqual(c.bord3d.stocks["air"], sum(c.bord3d.p(k) for k in c.bord3d.gaz) / 101325.0)
        self.assertEqual(c.bord3d.stocks["eau"], max(0.0, float(c.vaisseau.somme("eau") or 0)))

    def test_la_page_lit_les_etages_du_plan_de_carriere(self):
        from pathlib import Path
        texte = Path("vaisseau/jeu.js").read_text(encoding="utf-8")
        self.assertIn("planRecu.etages || 1", texte)
        self.assertIn("planRecu.tuiles.map(t => (t.z || 0) + 1)", texte)   # hors du chantier, on compte les étages bâtis
        self.assertIn('nomsEtages[i] || "étage"', texte)
        self.assertGreater(F.composer("aviso").etages, 1)
        self.assertEqual(F.composer("aviso").exporter()["etages"], F.composer("aviso").etages)

    def test_hqa_01_pas_d_arrivee_hors_enveloppe(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        self.assertFalse(B3.peut_arriver(c))
        for _, t in c.vaisseau.tuiles():
            if "poussee" in C.TUILES[t["type"]]:
                t["etat"] = 0
        B3.avancer(c, 120)
        self.assertFalse(B3.peut_arriver(c))
        self.assertLess(norme(c.bord3d.vol.acceleration), 1e-6)

    def test_hqa_03_l_air_ne_revient_pas_a_la_synchronisation(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        for case in list(c.bord3d.gaz):
            c.bord3d.gaz[case] = (0.0, 0.0, 0.0)
        B3.synchroniser(c)
        self.assertLess(c.bord3d.stocks["air"], 1.0)
        self.assertFalse(any(c.bord3d.respirable(k) for k in c.bord3d.gaz))

    def test_hqa_05_la_sauvegarde_garde_le_vol(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        Q.avancer(c, 5, 1)
        sauve = json.loads(json.dumps(c.exporter()))
        repris = Carriere.importer(sauve)
        self.assertEqual(tuple(repris.bord3d.vol.vitesse), tuple(c.bord3d.vol.vitesse))
        self.assertAlmostEqual(repris.bord3d.vol.propre, c.bord3d.vol.propre)
        self.assertEqual(repris.bord3d.gaz, c.bord3d.gaz)

    def test_hqa_08_un_drone_garde_ses_dommages(self):
        p = PartieHybride(Carriere())
        from objets.atelier import Plan as PlanDrone
        plan = PlanDrone("chassis_leger")
        for id_, case in (("tuyere_chimique", (1, 2)), ("reservoir_drone", (1, 1)), ("pile_drone", (0, 1)), ("cerveau_simple", (2, 1))):
            plan.poser(id_, case)
        brut = plan.exporter()
        brut["id"] = "d1"
        p.c.vie["quarts"]["atelier"] = {"drones": [brut]}
        p._preparer_drones()
        p.drones_3d["d1"]["coups"] = {"coque": 2}
        p.drones_3d["d1"]["reserve"] = 0.4
        p._preparer_drones()
        self.assertEqual(p.drones_3d["d1"]["coups"]["coque"], 2)
        self.assertEqual(p.drones_3d["d1"]["reserve"], 0.4)

    def test_hqa_09_un_drone_perdu_ne_revient_pas(self):
        p = PartieHybride(Carriere())
        p.c.vie["drones"] = {"d1": {"id": "d1", "plan": {"nom": "guet"}, "statut": "perdu", "reserve": 0.0, "coups": {}, "hangar": None, "travail": 0.0}}
        p.c.vie["quarts"]["atelier"] = {"drones": [{"id": "d1", "nom": "guet"}]}
        p._preparer_drones()
        self.assertEqual(p.drones_3d["d1"]["statut"], "perdu")
        self.assertFalse(p.drones_embarquables())

    def test_hqa_13_un_blesse_travaille_moins(self):
        c = Carriere()
        Q.activer(c)
        nom = next(iter(c.equipage))
        tache = next(iter(V.TACHES))
        avant = Q.allure(c, nom, tache)
        minute = c.vie["sante"]["gens"][nom]["minute"]
        SA.regler_oxygene(c, nom, 0, minute)
        SA.avancer(c, 40)
        apres = Q.allure(c, nom, tache)
        self.assertLess(apres, avant)
        self.assertLess(SA.capacites(c, nom)["respiration"], 1000)

    def test_hqa_15_exporter_n_ouvre_pas_le_bord(self):
        c = Carriere("jour")
        self.assertIsNone(getattr(c, "bord3d", None))
        avant = deepcopy(c.vie)
        sauve = c.exporter()
        self.assertIsNone(getattr(c, "bord3d", None))
        self.assertNotIn("bord3d", sauve)
        self.assertEqual(c.vie, avant)
        self.assertEqual(sauve["vie"]["solaire"], avant["solaire"])

    def test_hqa_16_un_pas_refuse_ne_decale_pas_les_quarts(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        minute = c.vie["quarts"]["minute"]
        def refuse(*_a, **_k):
            raise ValueError("pas impossible")
        c.bord3d.avancer = refuse
        with self.assertRaises(ValueError):
            Q.avancer(c, 3, 1)
        self.assertEqual(c.vie["quarts"]["minute"], minute)

    def test_hqa_18_lancement_sans_option(self):
        # HQA-18. Le choix de carrière passe par le même accueil en mode
        # mémorisé. Aucun ancien drapeau et aucun navigateur externe requis.
        import sys
        from unittest.mock import Mock
        from vaisseau import __main__ as entree, lancement
        qt = Mock()
        qt.lancer.return_value = 0
        with TemporaryDirectory() as dossier, patch.object(Path, "cwd", return_value=Path(dossier)), \
                patch.object(lancement, "dossier", return_value=Path(dossier)), \
                patch.object(lancement, "demander", side_effect=AssertionError), \
                patch("outils.lancer_qt.choisir_python", return_value=sys.executable), \
                patch.dict(sys.modules, {"vaisseau.bureau_qt": qt}), \
                patch("sys.argv", ["vaisseau"]), patch("vaisseau.serveur.lancer", side_effect=AssertionError):
            lancement.memoriser("bureau")
            self.assertEqual(entree.main(), 0)
            qt.lancer.assert_called_once()
            jeu = qt.lancer.call_args.args[0]
            self.assertIsInstance(jeu, Jeu)
            self.assertTrue(jeu.accueil)
            self.assertIsNone(jeu.c)
            self.assertFalse(list(Path(dossier).glob("*.json")))


class Penuries(unittest.TestCase):
    """Ce qui manque à bord affaiblit, puis tue. On est prévenu avant, et l'on peut agir."""

    def _partie(self):
        c = Carriere("trace")
        c.partir()
        Q.activer(c)
        B3.ouvrir(c)
        c.bord3d.alimenter()
        return c

    def _air(self, c, jours):
        for _ in range(int(jours * 24)):
            c.bord3d._air(3600.0)
        B3._oxygene(c)

    def _recycleur(self, c):
        return next((k, t) for k, t in c.vaisseau.tuiles() if t["type"] == "recycleur")

    def _arreter(self, c):
        self._recycleur(c)[1]["etat"] = 0
        for m in c.bord3d.machines.values():
            if m.fiche.get("air"):
                m.service = 0.0

    def test_un_recycleur_sain_vide_lentement_les_bouteilles(self):
        c = self._partie()
        case = next(iter(c.bord3d.plan.gens.values())).case
        avant, plein = c.bord3d.o2(case), c.bord3d.stock("oxygene")
        self.assertEqual(plein, B3.capacite_oxygene(c))
        self._air(c, 100)
        self.assertGreater(c.bord3d.o2(case), 0.95 * avant)
        self.assertLess(c.bord3d.stock("oxygene"), 0.7 * plein)
        self.assertGreater(c.bord3d.stock("oxygene"), 0)

    def test_sans_recycleur_on_faiblit_avant_de_mourir(self):
        c = self._partie()
        self._arreter(c)
        jours = B3.autonomie_air(c)
        self.assertLess(jours, 20)
        case = next(iter(c.bord3d.plan.gens.values())).case
        self._air(c, 0.6 * jours)
        self.assertTrue(0 < B3._souffle(c.bord3d, case) < 1000)
        self._air(c, 0.6 * jours)
        self.assertEqual(B3._souffle(c.bord3d, case), 0)

    def test_l_alerte_arrete_le_jeu_une_fois_par_palier(self):
        c = self._partie()
        c.mission["duree"] = 60
        self.assertEqual(Q._avertir(c), [])
        self._arreter(c)
        premiers = Q._avertir(c)
        self.assertTrue(any("L'air s'épuise" in e["texte"] and e["pause"] for e in premiers))
        self.assertEqual([e for e in Q._avertir(c) if "L'air s'épuise" in e["texte"]], [])
        self._air(c, B3.autonomie_air(c) - 2)
        self.assertTrue(any("L'air s'épuise" in e["texte"] for e in Q._avertir(c)))

    def test_la_reparation_de_route_rend_un_air_respirable(self):
        c = self._partie()
        _, t = self._recycleur(c)
        gens = len(c.bord3d._vivants())
        self.assertGreaterEqual(Q.remise("recycleur") / 1000 * C.TUILES["recycleur"]["air"], gens)
        self.assertLess(Q.FORTUNE / 1000 * C.TUILES["recycleur"]["air"], gens)

    def test_le_port_remplit_les_bouteilles_pas_la_route(self):
        c = self._partie()
        c.bord3d.stocks["oxygene"] = 5.0
        B3.renouveler_air(c)
        self.assertEqual(c.bord3d.stock("oxygene"), 5.0)
        c.mission = None
        B3.renouveler_air(c)
        self.assertEqual(c.bord3d.stock("oxygene"), B3.capacite_oxygene(c))

    def test_la_faim_affaiblit_puis_tue(self):
        c = self._partie()
        nom = next(iter(c.equipage))
        SA.nourrir(c, nom, 1.0)
        sain = SA.capacites(c, nom)["mobilite"]
        for _ in range(SA.JEUNE * 3 // 4):
            SA.nourrir(c, nom, 0.0)
        self.assertLess(SA.capacites(c, nom)["mobilite"], sain)
        self.assertFalse(SA._etat(c)["gens"][nom]["decede"])
        for _ in range(SA.JEUNE):
            SA.nourrir(c, nom, 0.0)
        self.assertTrue(SA._etat(c)["gens"][nom]["decede"])

    def test_a_court_d_ergols_on_garde_de_quoi_freiner(self):
        c = self._partie()
        Q.avancer(c, 600, 120)
        marge = B3.marge_freinage(c)
        self.assertGreater(marge, 1.3)
        self.assertGreater(B3.consigne_poussee(c), 0)
        vol = c.bord3d.vol
        vol.ergols = {k: v * 1.1 / marge for k, v in vol.ergols.items()}
        self.assertTrue(any("ergols baissent" in e["texte"] for e in Q._avertir(c)))
        vol.ergols = {k: v * 0.5 for k, v in vol.ergols.items()}
        self.assertTrue(any("passera au large" in e["texte"] for e in Q._avertir(c)))

    def test_une_date_sans_route_n_est_pas_une_panne_d_ergols(self):
        c = self._partie()
        Q.avancer(c, 600, 120)
        marge, vrai, vus = B3.marge_freinage(c), B3.TF.deux_poussees, []

        def une_fois(*a):
            vus.append(a)
            return (math.inf, math.inf, (0.0, 0.0, 0.0)) if len(vus) == 1 else vrai(*a)

        with patch.object(B3.TF, "deux_poussees", une_fois):
            self.assertGreater(B3.marge_freinage(c), 0.7 * marge)
        self.assertGreater(len(vus), 1)


class Pesanteur(unittest.TestCase):
    def _bord(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.bord3d.arreter()
        c.bord3d.vol.acceleration = (0.0, 0.0, 0.0)
        return c

    def _case(self, sim):
        return next(p for p, cell in sim.plan.cases.items() if cell.accessible and p in sim.gaz)

    def test_pas_de_bottes_au_depart(self):
        c = self._bord()
        self.assertFalse(c.technos["bottes_magnetiques"])
        self.assertFalse(PS.bottes(c))
        self.assertFalse(any(g.bottes for g in c.bord3d.plan.gens.values()))

    def test_apesanteur_sans_poussee(self):
        c = self._bord()
        case = self._case(c.bord3d)
        g = pesanteur(c.bord3d.vol, c.bord3d.plan.position(case), c.bord3d.plan.tambour)
        self.assertLess(norme(g), 0.02)

    def test_la_poussee_fait_la_pesanteur(self):
        c = self._bord()
        case = self._case(c.bord3d)
        c.bord3d.vol.acceleration = (0.4, 0.0, 0.0)
        g = pesanteur(c.bord3d.vol, c.bord3d.plan.position(case), c.bord3d.plan.tambour)
        self.assertGreater(norme(g), 0.3)

    def test_une_poignee_est_un_objet_installe(self):
        c = self._bord()
        prises = [o for cell in c.bord3d.plan.cases.values() for o in cell.objets if o.type == "guide_fils"]
        self.assertTrue(prises)
        case = self._case(c.bord3d)
        self.assertTrue(c.bord3d._prise(case) or any(o.type == "guide_fils" for o in c.bord3d.plan.cases[case].objets))

    def test_une_face_occupee_refuse_la_poignee(self):
        c = self._bord()
        case = next(p for p, cell in c.bord3d.plan.cases.items() if cell.accessible and cell.objets)
        face = c.bord3d.plan.cases[case].objets[0].face
        with self.assertRaises(ValueError):
            B3.poser_prise(c, case, face)

    def test_on_avance_sans_bottes(self):
        c = self._bord()
        cases = [p for p, cell in c.bord3d.plan.cases.items() if cell.accessible and p in c.bord3d.gaz]
        depart = cases[0]
        arrivee = next(q for q in cases[1:] if c.bord3d.chemin(depart, q, bottes=False))
        self.assertTrue(c.bord3d.chemin(depart, arrivee, bottes=False))

    def test_une_prise_change_le_cout(self):
        c = self._bord()
        case = next(p for p, cell in c.bord3d.plan.cases.items()
                    if cell.accessible and p in c.bord3d.gaz and c.bord3d._prise(p)
                    and not any(c.bord3d.plan.appui_naturel(p, s.normale, (0, 0, 0)) for s in cell.surfaces))
        avant = c.bord3d._cout_prise(case, bottes=False)
        for o in c.bord3d.plan.cases[case].objets:
            if o.type == "guide_fils":
                o.etat = 0
        self.assertGreater(c.bord3d._cout_prise(case, bottes=False), avant)
        autre = next(q for q, cell in c.bord3d.plan.cases.items() if cell.accessible and q in c.bord3d.gaz and q != case)
        self.assertTrue(c.bord3d.chemin(case, autre, bottes=False) or c.bord3d.chemin(autre, case, bottes=False))

    def test_une_mauvaise_prehension_ralentit(self):
        c = self._bord()
        case = next(p for p in c.bord3d.gaz if c.bord3d._prise(p))
        self.assertGreater(c.bord3d._cout_prise(case, prehension=200), c.bord3d._cout_prise(case, prehension=1000))

    def test_changer_la_poussee_ne_deplace_personne(self):
        c = self._bord()
        avant = {n: tuple(g.case) for n, g in c.bord3d.plan.gens.items()}
        c.bord3d.vol.acceleration = (0.3, 0.0, 0.0)
        self.assertEqual({n: tuple(g.case) for n, g in c.bord3d.plan.gens.items()}, avant)

    def test_les_poignees_survivent_a_la_sauvegarde(self):
        c = self._bord()
        n = sum(o.type == "guide_fils" for cell in c.bord3d.plan.cases.values() for o in cell.objets)
        repris = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(sum(o.type == "guide_fils" for cell in repris.bord3d.plan.cases.values() for o in cell.objets), n)

    def test_une_poignee_se_pose_et_se_retire_au_chantier(self):
        c = self._bord()
        chantier = next(k for k, p in c.cases3d.items()
                        if p in c.bord3d.plan.cases and c.bord3d.plan.cases[p].accessible
                        and any(s.ferme and s.etat >= 300 and all(tuple(o.face) != tuple(s.normale)
                                for o in c.bord3d.plan.cases[p].objets) for s in c.bord3d.plan.cases[p].surfaces))
        case = chantier if len(chantier) == 3 else (*chantier, 0)
        volume = c.cases3d[chantier]
        face = next(s.normale for s in c.bord3d.plan.cases[volume].surfaces
                    if s.ferme and s.etat >= 300 and all(tuple(o.face) != tuple(s.normale) for o in c.bord3d.plan.cases[volume].objets))
        nom = next(n for n, d in P3.PAROIS.items() if tuple(P3._Plan(c.vaisseau).direction(case, d)) == tuple(face))
        avant = sum(o.type == "guide_fils" for cell in c.bord3d.plan.cases.values() for o in cell.objets)
        composants = OB.nombre(c, "composants")
        c, texte, _ = executer(c, f"poignee poser {case[0]},{case[1]} {nom}")
        self.assertIn("Poignée posée", texte)
        self.assertEqual(sum(o.type == "guide_fils" for cell in c.bord3d.plan.cases.values() for o in cell.objets), avant + 1)
        self.assertEqual(OB.nombre(c, "composants"), composants - 1)
        c, texte, _ = executer(c, f"poignee retirer {case[0]},{case[1]} {nom}")
        self.assertIn("retirée", texte)
        self.assertEqual(sum(o.type == "guide_fils" for cell in c.bord3d.plan.cases.values() for o in cell.objets), avant)
        self.assertEqual(OB.nombre(c, "composants"), composants)
        self.assertFalse(PS.bottes(c))

    def test_un_pas_trop_cher_finit_par_passer(self):
        c = self._bord()
        plan = Q.Plan(c)
        nom = next(iter(c.vie["quarts"]["gens"]))
        g = c.vie["quarts"]["gens"][nom]
        plan.marcheur, plan.dt = nom, 1
        depart = tuple(g["case"])
        voisin = next(q for q in plan.voisines(depart) if q in plan.sol)
        # Sans poignée ni bottes, on se propulse d'une paroi à l'autre : le pas coûte plus d'une minute.
        cell = c.bord3d.plan.cases[B3.case_volume(c, voisin)]
        cell.objets = [o for o in cell.objets if o.type != "guide_fils"]
        g["chemin"], g["reste_marche"] = [list(voisin)], 0
        self.assertGreater(Q._cout_pas(plan, voisin), 2)
        self.assertFalse(Q._aller(plan, g, {voisin}, allure=1))
        self.assertEqual(tuple(g["case"]), depart)
        self.assertTrue(any(Q._aller(plan, g, {voisin}, allure=1) for _ in range(8)))
        self.assertEqual(tuple(g["case"]), voisin)

    def test_qui_respire_n_entre_pas_dans_le_vide(self):
        c = self._bord()
        plan = Q.Plan(c)
        g = next(iter(c.vie["quarts"]["gens"].values()))
        plan.dt, depart = 1, tuple(g["case"])
        voisin = next(q for q in plan.voisines(depart) if q in plan.sol)
        c.bord3d.gaz[B3.case_volume(c, voisin)] = (0.0, 0.0, 0.0)
        self.assertFalse(any(Q._aller(plan, g, {voisin}, allure=1) for _ in range(8)))
        self.assertEqual(tuple(g["case"]), depart)

    def test_une_reprise_ne_repose_pas_les_prises_retirees(self):
        c = self._bord()
        self.assertTrue(c.vie.get("prises_posees"))
        for cell in c.bord3d.plan.cases.values():
            cell.objets = [o for o in cell.objets if o.type != "guide_fils"]
        repris = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertFalse(any(o.type == "guide_fils" for cell in repris.bord3d.plan.cases.values() for o in cell.objets))
        B3.vue(repris)
        self.assertFalse(any(o.type == "guide_fils" for cell in repris.bord3d.plan.cases.values() for o in cell.objets))

    def test_l_equipage_rejoint_un_local_sans_bottes(self):
        c = self._bord()
        gens = list(c.bord3d.plan.gens.values())
        self.assertGreaterEqual(len(gens), 2)
        self.assertTrue(c.bord3d.chemin(gens[0].case, gens[1].case, bottes=False))

    def test_une_soute_vide_ne_se_remplit_pas(self):
        p = PartieHybride(Carriere("trace"))
        p.c.choisie = p.c.mission_suivante()
        p.partir()
        p.c.vie["munitions"] = {"missiles": 0, "antimissiles": 0, "soute": {}, "leurres": 0}
        p.engager_combat("chasseur")
        self.assertEqual(p.combat.stocks["missiles"], 0)
        self.assertEqual(p.combat.stocks["antimissiles"], 0)

    def test_la_cloture_du_combat_garde_le_vol(self):
        from vaisseau.campagne import appliquer, engager
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        propre = c.bord3d.vol.propre
        combat = engager(c, "chasseur")
        while not combat.fin:
            combat.jouer()
        appliquer(c, combat)
        self.assertAlmostEqual(c.bord3d.vol.propre, propre)

    def test_une_blessure_de_combat_est_un_seul_evenement(self):
        from vaisseau.campagne import _soigner
        c = Carriere("trace")
        Q.activer(c)
        nom = next(iter(c.equipage))
        _soigner(c, {nom: (220, False)}, "combat|1")
        lesions = list(c.vie["sante"]["gens"][nom]["lesions"])
        self.assertEqual(len(lesions), 1)
        _soigner(c, {nom: (220, False)}, "combat|1")
        self.assertEqual(len(c.vie["sante"]["gens"][nom]["lesions"]), 1)
        _soigner(c, {nom: (180, False)}, "combat|2")
        self.assertEqual(len(c.vie["sante"]["gens"][nom]["lesions"]), 2)
        INF.marquer(c, nom, 8)
        Q.avancer(c, 1, 1)
        INF.soigner(c, c.capitaine["nom"], nom, True)
        self.assertTrue(c.vie["sante"]["gens"][nom].get("analgesie") or lesions)

    def test_un_deces_de_combat_est_marque_une_fois(self):
        from vaisseau.campagne import _soigner
        c = Carriere("trace")
        Q.activer(c)
        nom = next(iter(c.equipage))
        _soigner(c, {nom: (1000, True)})
        self.assertNotIn(nom, c.equipage)
        self.assertTrue(c.vie["sante"]["gens"][nom]["decede"])
        _soigner(c, {nom: (1000, True)})
        self.assertNotIn(nom, c.equipage)

    def test_les_bottes_se_portent_personne_par_personne(self):
        c = self._bord()
        nom = next(iter(c.equipage))
        autre = next(n for n in c.equipage if n != nom)
        c.bord.etats["bottes_magnetiques"] = 2
        PS.equiper(c)
        self.assertFalse(PS.bottes(c))
        PS.fabriquer_bottes(c, 1)
        c.vie.setdefault("gravite", {})["bottes"] = True
        self.assertTrue(PS.bottes(c))
        self.assertFalse(PS.bottes_de(c, nom))
        PS.porter_bottes(c, nom, True)
        B3.synchroniser(c)
        self.assertTrue(c.bord3d.plan.gens[nom].bottes)
        self.assertFalse(c.bord3d.plan.gens[autre].bottes)

    def test_le_quart_lit_la_prehension(self):
        c = self._bord()
        nom = next(iter(c.equipage))
        vus = []
        vrai = c.bord3d.chemin

        def espion(a, b, urgence=False, bottes=False, prehension=1000):
            vus.append(prehension)
            return vrai(a, b, urgence, bottes, prehension)

        c.bord3d.chemin = espion
        minute = c.vie["sante"]["gens"][nom]["minute"]
        SA.traumatisme(c, nom, "main_gauche", "ecrasement", 900, "os", minute)
        SA.traumatisme(c, nom, "main_droite", "ecrasement", 900, "os", minute)
        plan = Q.Plan(c)
        depart = tuple(c.vie["quarts"]["gens"][nom]["case"])
        but = tuple(next(g["case"] for n, g in c.vie["quarts"]["gens"].items() if n != nom))
        plan.chemin(depart, [but], nom)
        self.assertTrue(vus)
        self.assertLess(min(vus), 1000)

    def test_le_combat_lit_les_competences_detaillees(self):
        from chantier.personnes import au_combat, de
        p = PartieHybride(Carriere("trace"))
        p.c.choisie = p.c.mission_suivante()
        p.partir()
        p.engager_combat("chasseur")
        nom = next(iter(p.c.equipage))
        fiche = de(p.c, nom)
        attendu = au_combat(fiche, "pilotage", int(fiche.get("competence", 150)) if fiche.get("specialite") == "navigation" else 150)
        from chantier import operateurs as OP
        self.assertIs(p.combat.p.c, p.c)
        lu = OP.competence(p.combat.p.c, nom, "pilotage")
        self.assertEqual(lu, attendu)

    def test_reparer_un_drone_consomme_et_ne_ressuscite_pas(self):
        from objets.atelier import Plan as PlanDrone
        p = PartieHybride(Carriere("trace"))
        plan = PlanDrone("chassis_leger")
        for id_, case in (("tuyere_chimique", (1, 2)), ("reservoir_drone", (1, 1)), ("pile_drone", (0, 1)), ("cerveau_simple", (2, 1))):
            plan.poser(id_, case)
        brut = plan.exporter()
        p.c.vie["quarts"]["atelier"] = {"drones": [{"id": "d1", "nom": "guet"}, {"id": "d2", "nom": "guet"}]}
        p.c.vie["drones"] = {
            "d1": {"id": "d1", "plan": brut, "statut": "bord", "reserve": 0.1, "coups": {"coque": 2}, "hangar": None, "travail": 0.0},
            "d2": {"id": "d2", "plan": brut, "statut": "perdu", "reserve": 0.0, "coups": {}, "hangar": None, "travail": 0.0},
        }
        plan_obj = PlanDrone.importer(brut)
        plan_obj.pieces[0]["etat"] = 200
        p.drones_3d["d1"]["plan"] = plan_obj.exporter()
        avant = OB.nombre(p.c, "composants")
        p.entretenir_drone("d1")
        self.assertEqual(p.drones_3d["d1"]["coups"], {})
        self.assertGreater(p.drones_3d["d1"]["reserve"], 0.1)
        self.assertLess(OB.nombre(p.c, "composants"), avant)
        self.assertTrue(all(piece["etat"] == 1000 for piece in PlanDrone.importer(p.drones_3d["d1"]["plan"]).pieces))
        with self.assertRaises(ValueError):
            p.entretenir_drone("d2")
        self.assertEqual(p.drones_3d["d2"]["statut"], "perdu")

    def test_une_tourelle_detruite_ne_revient_pas_du_catalogue(self):
        c = Carriere("trace")
        c.bord.etats["tir_rapproche"] = C.COMPRIS
        pose = None
        for x in range(c.vaisseau.largeur):
            for y in range(c.vaisseau.hauteur):
                try:
                    c.vaisseau.verifier_pose((x, y), "arme", "acier")
                except Interdit:
                    continue
                pose = (x, y)
                break
            if pose:
                break
        self.assertIsNotNone(pose)
        c.vaisseau.placer(pose, "arme", "acier")
        Q.activer(c)
        B3.ouvrir(c)
        armes = [m for m in c.bord3d.machines.values() if m.objet.type == "arme"]
        self.assertTrue(armes)
        for m in armes:
            m.objet.etat = 0
        for _, t in c.vaisseau.tuiles():
            if t["type"] == "arme":
                t["etat"] = 0
        combat = Combat3D(PartieHybride(c), "chasseur")
        self.assertEqual(len(combat.ids_montures), len(armes))
        self.assertTrue(all(c.bord3d.machines[u].objet.etat == 0 for u in combat.ids_montures))
        self.assertTrue(combat.montures)
        self.assertTrue(all(x["etat"] == 0 for x in combat.montures))

    def test_le_repos_ne_guérit_plus_a_cote_du_corps(self):
        c = Carriere("trace")
        Q.activer(c)
        nom = next(iter(c.equipage))
        INF.marquer(c, nom, 6)
        self.assertTrue(INF.malade(c, nom))
        c.equipage[nom]["repos"] = c.jour
        self.assertTrue(INF.malade(c, nom))
        self.assertGreater(SA.vivant(SA.corps(c, nom)), 20)

    def test_une_commande_de_carriere_passe_par_la_vue(self):
        p = PartieHybride.nouvelle("trace")
        CAM.recevoir_notice(p.c, "Rapport transmis au capitaine", "Maud", "de vive voix")
        p.c.noter("Événement interne au solveur")
        texte = p.commande("journal")
        self.assertIn("Rapport transmis au capitaine", texte)
        self.assertNotIn("Événement interne au solveur", texte)
        self.assertIn("Aucun compte rendu reçu", p.commande("etat"))

    def test_une_reparation_ne_change_pas_la_geometrie(self):
        c = self._bord()
        cases = set(c.bord3d.plan.cases)
        propre = c.bord3d.vol.propre
        for _, t in c.vaisseau.tuiles():
            if t["etat"] > 400:
                t["etat"] = 400
                break
        B3.actualiser(c)
        self.assertEqual(set(c.bord3d.plan.cases), cases)
        self.assertAlmostEqual(c.bord3d.vol.propre, propre)

    def test_une_lecture_n_ouvre_pas_le_volume(self):
        c = Carriere("jour")
        self.assertIsNone(B3.vue(c))
        self.assertIsNone(getattr(c, "bord3d", None))
        self.assertEqual(B3.cases_habitables(c), 0)

    def test_la_vue_ne_montre_que_les_gens_connus(self):
        c = self._bord()
        capitaine = c.capitaine["nom"]
        autre = next(n for n in c.bord3d.plan.gens if n != capitaine)
        vue = B3.vue(c, {capitaine})
        self.assertIn(capitaine, vue["gens"])
        self.assertNotIn(autre, vue["gens"])
        self.assertEqual(set(B3.vue(c)["gens"]), set(c.bord3d.plan.gens))

    def test_la_page_ne_montre_pas_le_repos_actuel_hors_de_vue(self):
        j = Jeu(accueil=False)
        vu = {g["nom"]: g for g in j.etat()["gens"]}
        vues, _, _ = CAM.regard(j.c)
        cache = next(n for n in j.c.vie["quarts"]["gens"] if n != j.c.capitaine["nom"])
        loin = next(k for k in j.c.vaisseau.cases if k not in vues)
        repos_vu = vu[cache]["repos"]
        j.c.vie["quarts"]["gens"][cache]["case"] = list(loin)
        volume = B3.case_volume(j.c, loin)
        if volume is not None and cache in j.c.bord3d.plan.gens:
            j.c.bord3d.plan.gens[cache].case = tuple(volume)
        INF.marquer(j.c, cache, repos_vu + 6)
        fiche = next(g for g in j.etat()["gens"] if g["nom"] == cache)
        self.assertIsNotNone(fiche["vu"])
        self.assertEqual(fiche["repos"], repos_vu)
        self.assertIn("Hors de vue", fiche["fait"])
        self.assertGreater(INF.jours(j.c, cache), repos_vu)

    def test_la_vue_ne_compte_que_les_feux_vus(self):
        c = self._bord()
        cases = list(c.bord3d.plan.cases)
        c.bord3d.feux[tuple(cases[0])] = 1.0
        c.bord3d.feux[tuple(cases[1])] = 1.0
        self.assertEqual(B3.vue(c, set(c.bord3d.plan.gens), {tuple(cases[0])})["feux"], 1)
        self.assertEqual(B3.vue(c)["feux"], 2)
        page = Jeu(accueil=False)
        page.c = c
        vu = CAM.suivre(c)
        vues = {tuple(p) for case in (*vu["cases"], *vu["formes"]) if (p := B3.case_volume(c, case)) is not None}
        bord = page._bord()["bord3d"]
        self.assertEqual(bord["feux"], sum(tuple(case) in vues for case in c.bord3d.feux))
        self.assertLessEqual(set(bord["gens"]), set(c.bord3d.plan.gens))

    def test_un_equipement_remplace_change_le_volume(self):
        c = self._bord()
        case = next(k for k, d in c.vaisseau.cases.items() if d.get("equipement") and d["equipement"]["type"] == "capteur")
        volume = B3.case_volume(c, case)
        self.assertTrue(any(m.objet.type == "capteur" for m in c.bord3d.machines.values() if tuple(m.case) == tuple(volume)))
        propre = c.bord3d.vol.propre
        c.vaisseau.cases[case]["equipement"]["type"] = "couchette"
        B3.actualiser(c)
        volume = B3.case_volume(c, case)
        types = {m.objet.type for m in c.bord3d.machines.values() if tuple(m.case) == tuple(volume)}
        self.assertNotIn("capteur", types)
        self.assertIn("couchette", types)
        self.assertAlmostEqual(c.bord3d.vol.propre, propre)

    def test_la_poussee_solaire_ne_depasse_pas_celle_obtenue(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.avancer(c, 2)
        obtenue = norme(c.bord3d.vol.acceleration)
        avant = list(c.vie["solaire"]["vitesse"])
        avant_vol = tuple(c.bord3d.vol.vitesse)
        B3.avancer(c, 1)
        delta = norme(B3.sub(tuple(c.vie["solaire"]["vitesse"]), tuple(avant)))
        delta_vol = norme(B3.sub(tuple(c.bord3d.vol.vitesse), avant_vol))
        self.assertAlmostEqual(delta, delta_vol, places=6)
        self.assertEqual(tuple(c.vie["solaire"]["vitesse"]), tuple(c.bord3d.vol.vitesse))
        self.assertEqual(tuple(c.vie["solaire"]["position"]), tuple(c.bord3d.vol.position))
        self.assertLessEqual(delta, B3.acceleration_disponible(c) * 60 + 1e-3)
        self.assertGreaterEqual(obtenue, 0.0)

    def test_la_croisiere_demande_l_allocateur_commun(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        dispo = B3.acceleration_disponible(c)
        self.assertGreater(dispo, 0.0)
        self.assertEqual(len(c.bord3d.vol.propulseurs), sum(1 for _, t in c.vaisseau.tuiles() if t["type"] == "moteur"))
        B3.avancer(c, 4)
        obtenue = norme(c.bord3d.vol.acceleration)
        self.assertGreater(obtenue, 0.0)
        self.assertLessEqual(obtenue, dispo * 1.05)
        self.assertLess(norme(c.bord3d.vol.omega), 0.05)
        self.assertEqual(c.bord3d.mode, "auto")

    def test_le_lancement_n_ouvre_pas_l_exercice_texte(self):
        import subprocess
        import sys
        aide = subprocess.run([sys.executable, "-m", "vaisseau", "--help"], capture_output=True, text=True, check=True)
        self.assertNotIn("--texte", aide.stdout)
        self.assertIn("--partie", aide.stdout)
        self.assertIn("--client {web,bureau}", aide.stdout)

    def test_reprendre_la_main_ne_reactive_pas_la_delegation(self):
        p = PartieHybride(Carriere("trace"))
        p.c.choisie = p.c.mission_suivante()
        p.liberer()
        p.navigation(False)
        # La demande est transmise puis exécutée au poste, pas au clic.
        for _ in range(30):
            Q.avancer(p.c, 1)
            if B3.delegation_navigation(p.c) is None:
                break
        self.assertIsNone(B3.delegation_navigation(p.c))
        B3.avancer(p.c, 2)
        self.assertLess(norme(p.c.bord3d.vol.acceleration), 1e-6)
        self.assertIsNone(B3.delegation_navigation(p.c))

    def test_une_inconscience_n_est_pas_un_deces(self):
        from vaisseau.campagne import _soigner
        c = Carriere("trace")
        Q.activer(c)
        nom = next(iter(c.equipage))
        minute = c.vie["sante"]["gens"][nom]["minute"]
        SA.regler_oxygene(c, nom, 0, minute)
        SA.avancer(c, 6)
        self.assertLess(SA.capacites(c, nom)["conscience"], 1000)
        self.assertFalse(c.vie["sante"]["gens"][nom]["decede"])
        _soigner(c, {nom: (120, False)}, "combat|inconscient")
        self.assertIn(nom, c.equipage)
        self.assertFalse(c.vie["sante"]["gens"][nom]["decede"])

    def test_le_capitaine_blesse_au_combat_garde_une_lesion(self):
        from vaisseau.campagne import _soigner
        c = Carriere("trace")
        Q.activer(c)
        nom = c.capitaine["nom"]
        self.assertNotIn(nom, c.equipage)
        _soigner(c, {nom: (220, False)}, "combat|capitaine")
        self.assertEqual(c.capitaine["nom"], nom)
        self.assertEqual(len(c.vie["sante"]["gens"][nom]["lesions"]), 1)
        _soigner(c, {nom: (220, False)}, "combat|capitaine")
        self.assertEqual(len(c.vie["sante"]["gens"][nom]["lesions"]), 1)

    def test_le_combat_avance_l_horloge_et_lit_la_poussee_restante(self):
        from vaisseau.campagne import appliquer
        p = PartieHybride(Carriere("trace"))
        p.c.choisie = p.c.mission_suivante()
        p.partir()
        minute = p.c.vie["sante"]["gens"][p.c.capitaine["nom"]]["minute"]
        quart = p.c.vie["quarts"]["minute"]
        p.engager_combat("chasseur")
        avant = p.combat.acc
        self.assertGreater(avant, 0)
        for machine in p.sim.machines.values():
            if machine.objet.type == "moteur":
                machine.objet.etat = 0
        p.sim.alimenter()
        p.combat._relire()
        self.assertLess(p.combat.acc, avant)
        while p.combat.t < 60 and not p.combat.fin:
            p.combat.avancer(1)
            if p.combat.pause and not p.combat.fin:
                for proposition in list(p.combat.propositions):
                    p.combat.valider(proposition["id"])
        minutes = p.combat.t // 60
        self.assertGreaterEqual(minutes, 1)
        self.assertEqual(p.c.vie["sante"]["gens"][p.c.capitaine["nom"]]["minute"], minute + minutes)
        self.assertEqual(p.c.vie["quarts"]["minute"], (quart + minutes) % 1440)
        corps = p.c.vie["sante"]["gens"][p.c.capitaine["nom"]]
        self.assertEqual(corps["sommeil"]["dernier"], minute + minutes)
        p.combat.fin = p.combat.fin or "croisement"
        appliquer(p.c, p.combat)
        self.assertEqual(p.c.vie["sante"]["gens"][p.c.capitaine["nom"]]["minute"], minute + minutes)

    def test_un_deces_physiologique_quitte_la_carriere(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        nom = next(iter(c.equipage))
        minute = c.vie["sante"]["gens"][nom]["minute"]
        SA.regler_oxygene(c, nom, 0, minute)
        SA.avancer(c, 90)
        self.assertTrue(c.vie["sante"]["gens"][nom]["decede"])
        Q.avancer(c, 1, 1)
        self.assertNotIn(nom, c.equipage)
        self.assertTrue(c.vie["sante"]["gens"][nom].get("carriere"))
        Q.avancer(c, 1, 1)
        self.assertNotIn(nom, c.equipage)

    def test_une_porte_fermee_arrete_le_pas_memorise(self):
        c = self._bord()
        plan = Q.Plan(c)
        nom = next(iter(c.vie["quarts"]["gens"]))
        g = c.vie["quarts"]["gens"][nom]
        ici = tuple(g["case"])
        but = next(k for k in plan.sol if k != ici and plan.chemin(ici, {k}, nom))
        route = plan.chemin(ici, {but}, nom)
        self.assertTrue(route)
        depart = B3.case_volume(c, ici)
        arrivee = B3.case_volume(c, route[0])
        _fermer(c.bord3d, depart, arrivee)
        g["chemin"] = [list(k) for k in route]
        Q._aller(plan, g, {but})
        self.assertNotIn(list(route[0]), g["trace"][:1])
        self.assertNotEqual(g["trace"][:1], [list(route[0])])

    def test_une_prise_change_la_duree_du_trajet(self):
        c = self._bord()
        plan = Q.Plan(c)
        nom = next(iter(c.vie["quarts"]["gens"]))
        g = c.vie["quarts"]["gens"][nom]
        plan.marcheur = nom
        case = next(p for p in c.bord3d.gaz if c.bord3d._prise(p))
        chantier = c.cases_chantier[tuple(case)]
        avec = Q._cout_pas(plan, chantier)
        depart = tuple(g["case"])
        but = max((k for k in plan.sol if plan.chemin(depart, {k}, nom)), key=lambda k: len(plan.chemin(depart, {k}, nom)))

        def minutes():
            g["case"] = list(depart)
            g["chemin"] = []
            g["trace"] = []
            n = 0
            while tuple(g["case"]) != but and n < 80:
                Q._aller(plan, g, {but})
                n += 1
            self.assertEqual(tuple(g["case"]), but)
            return n

        duree_avec = minutes()
        for cell in c.bord3d.plan.cases.values():
            for o in cell.objets:
                if o.type == "guide_fils":
                    o.etat = 0
        self.assertGreater(Q._cout_pas(plan, chantier), avec)
        self.assertGreater(minutes(), duree_avec)

    def test_une_manoeuvre_de_combat_pousse_le_volume(self):
        p = PartieHybride(Carriere("trace"))
        p.c.choisie = p.c.mission_suivante()
        p.liberer()
        croisiere = B3.acceleration_disponible(p.c)
        tenir_pupitre(p.c, "manoeuvre")
        p.engager_combat("chasseur")
        avant = tuple(p.sim.vol.vitesse)
        p.combat.forcer("manoeuvre", {"mode": "cap", "angle": 0, "poussee": 100})
        pointe = 0.0
        for _ in range(8):
            p.combat.avancer(1)
            pointe = max(pointe, norme(p.sim.vol.acceleration), p.combat.acc_nous * 1000)
        self.assertNotEqual(tuple(p.sim.vol.vitesse), avant)
        self.assertGreater(pointe, 0)
        self.assertGreater(pointe, croisiere)
        self.assertAlmostEqual(p.sim.facteur_poussee, 30.0)
        self.assertEqual(facteur_regime({"poussee": 20, "ejection": 10000, "carburant": "fusion", "regime": 30}, 30), 30)
        self.assertEqual(facteur_regime({"poussee": 20, "ejection": 10000, "carburant": "fusion"}, 30), 1)
        self.assertEqual(facteur_regime({"jet": 2500, "ejection": 4.4, "carburant": "liquide"}, 30), 1)
        self.assertEqual(facteur_regime({"lateral": 40}, 30), 1)
        fusion = next(x for x in p.sim.vol.propulseurs if p.sim.machines[x.source].fiche.get("poussee"))
        self.assertAlmostEqual(fusion.poussee, 20000.0 * 30, places=3)
        from vaisseau import campagne
        p.combat.fin = p.combat.fin or "croisement"
        campagne.appliquer(p.c, p.combat)
        self.assertAlmostEqual(p.c.bord3d.facteur_poussee, 1.0)
        self.assertAlmostEqual(p.c.bord3d.vol.propulseurs[0].poussee, 20000.0, places=3)

    def test_deux_drones_du_meme_nom_restent_distincts(self):
        from objets.atelier import Plan as PlanDrone
        j = Jeu()
        j.c.credits = 99999
        for x in __import__("objets.catalogue", fromlist=["OBJETS"]).OBJETS.values():
            pass
        a = lambda faire, **k: j.agir({"type": "atelier", "faire": faire, **k})
        from objets.catalogue import OBJETS
        from vaisseau.escadrille import MODELES
        for x in OBJETS.values():
            if x.id in MODELES["garde"][1]:
                j.c.bord.etats.update(dict.fromkeys((g[0] for g in x.requis), 2))
        self.assertIsNone(a("modele", id="garde")["refus"])
        self.assertIsNone(a("nommer", nom="Dogue")["refus"])
        soute = next(t for _, t in j.c.vaisseau.tuiles() if t["type"] == "soute")
        soute["type"] = "hangar"
        self.assertIsNone(a("construire")["refus"])
        self.assertIsNone(a("construire")["refus"])
        drones = j.c.vie["quarts"]["atelier"]["drones"]
        self.assertEqual(len(drones), 2)
        self.assertEqual(drones[0]["nom"], drones[1]["nom"])
        self.assertNotEqual(drones[0]["id"], drones[1]["id"])
        p = PartieHybride(j.c)
        self.assertEqual(set(p.drones_3d), {drones[0]["id"], drones[1]["id"]})
        perdu = drones[1]["id"]
        p.drones_3d[perdu]["statut"] = "perdu"
        garde = drones[0]["id"]
        plan = PlanDrone.importer(p.drones_3d[garde]["plan"])
        plan.pieces[0]["etat"] = 200
        p.drones_3d[garde]["plan"] = plan.exporter()
        p.drones_3d[garde]["plan"]["id"] = garde
        p.drones_3d[garde]["reserve"] = 0.2
        sauve = json.loads(json.dumps(p.c.exporter()))
        repris = PartieHybride(Carriere.importer(sauve))
        self.assertEqual(repris.drones_3d[perdu]["statut"], "perdu")
        repris.entretenir_drone(garde)
        self.assertGreater(repris.drones_3d[garde]["reserve"], 0.2)
        self.assertEqual(repris.drones_3d[perdu]["statut"], "perdu")

    def test_le_premier_voyage_atteint_l_enveloppe(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        self.assertEqual((c.choisie["de"], c.choisie["vers"]), ("Terre", "Lune"))
        c.partir()
        B3.synchroniser(c)
        for _ in range(12):
            if not c.mission or c.etape() or B3.peut_arriver(c):
                break
            Q.avancer(c, 1440, 30)
        self.assertTrue(c.mission)
        self.assertTrue(B3.peut_arriver(c))
        for _ in range(8):
            if c.etape() or not c.mission:
                break
            Q.avancer(c, 1440, 30)
        etape = c.etape()
        self.assertIsNotNone(etape)
        self.assertEqual(etape["moment"], "arrivee")
        c.choisir(1)
        self.assertEqual(c.lieu, "Lune")
        self.assertIsNone(c.mission)

    def test_les_modes_de_navigation_changent_la_consigne(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        c.mission["duree"] = 3   # le plan laisse un jour de plus que le vol le plus rapide
        c.mission["jours"] = 2
        solaire = c.vie["solaire"]
        port, vport = B3._port(c, "Lune", float(solaire["jour0"]) + solaire["secondes"] / 86400.0)
        solaire["position"] = [port[0] + 1.0e9, port[1], port[2]]
        solaire["vitesse"] = [vport[0] - 2000.0, vport[1], vport[2]]
        solaire.pop("arrivee", None)   # le pilote refait sa route depuis cette place
        c.vie.setdefault("navigation", {})["delegation"] = "rapide"
        rapide = B3.consigne_poussee(c)
        tot = solaire["arrivee"]
        c.vie["navigation"]["delegation"] = "economique"
        B3.consigne_poussee(c)
        c.vie["navigation"]["delegation"] = None
        self.assertGreater(rapide, 0.002)
        self.assertGreater(solaire["arrivee"], tot + 43200)   # il prend son temps pour brûler moins
        self.assertEqual(B3.consigne_poussee(c), 0.0)
        B3.avancer(c, 1)
        self.assertLess(norme(c.bord3d.vol.acceleration), 1e-6)

    def test_le_freinage_commence_avant_la_distance_optimiste(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        solaire = c.vie["solaire"]
        port, vport = B3._port(c, "Lune", float(solaire["jour0"]) + solaire["secondes"] / 86400.0)
        # 55 000 km et 2 km/s : à pleine poussée on s'arrêterait en 25 000 km, mais on ne freine pas à pleine poussée.
        solaire["position"] = [port[0] + 5.5e7, port[1], port[2]]
        solaire["vitesse"] = [vport[0] - 2000.0, vport[1], vport[2]]
        solaire.pop("arrivee", None)   # le pilote refait sa route depuis cette place
        solaire["vol_solaire"] = True
        c.bord3d.vol.position = tuple(solaire["position"])
        c.bord3d.vol._vitesse(tuple(solaire["vitesse"]))
        direction = B3.direction_poussee(c)
        self.assertIsNotNone(direction)
        # Le port est vers les x décroissants : freiner, c'est pousser vers les x croissants.
        self.assertGreater(direction[0], 0.0)
        self.assertGreater(B3.consigne_poussee(c), 0.002)
        self.assertGreater(solaire["position"][0] - port[0], 0.0)

    def test_l_approche_terminale_entre_dans_l_enveloppe(self):
        c = Carriere("trace")
        Q.activer(c)
        B3.ouvrir(c)
        c.choisie = c.mission_suivante()
        c.partir()
        B3.synchroniser(c)
        solaire = c.vie["solaire"]
        port, vport = B3._port(c, "Lune", float(solaire["jour0"]) + solaire["secondes"] / 86400.0)
        # Même ordre de grandeur que le relevé où l'ancienne consigne oscillait hors enveloppe.
        solaire["position"] = [port[0] + 5590.0, port[1], port[2]]
        solaire["vitesse"] = [vport[0] + 0.7, vport[1] + 0.7, vport[2]]
        solaire.pop("arrivee", None)
        solaire["vol_solaire"] = True
        c.bord3d.vol.position = tuple(solaire["position"])
        c.bord3d.vol._vitesse(tuple(solaire["vitesse"]))
        self.assertFalse(B3.peut_arriver(c))
        for _ in range(36):
            if B3.peut_arriver(c) or c.etape():
                break
            Q.avancer(c, 10, 30)
        etat = B3._rendez_vous(c)
        self.assertIsNotNone(etat)
        self.assertLessEqual(etat[0], 1000.0)
        self.assertLessEqual(etat[1], 2.0)
        self.assertTrue(B3.peut_arriver(c))

    def test_deux_fiches_de_propulseur_passent_par_le_meme_lecteur(self):
        fusion = propulsion(C.TUILES["moteur"])
        chimique = propulsion(C.TUILES["moteur_chimique"])
        self.assertEqual(fusion["champ"], "poussee")
        self.assertEqual(chimique["champ"], "jet")
        self.assertTrue(fusion["complet"] and chimique["complet"])
        self.assertAlmostEqual(fusion["force"], C.TUILES["moteur"]["poussee"])
        self.assertAlmostEqual(chimique["force"], C.TUILES["moteur_chimique"]["jet"])
        incomplete = propulsion(C.TUILES["tuyeres_liquides"])
        self.assertEqual(incomplete["champ"], "lateral")
        self.assertFalse(incomplete["complet"])

    def test_la_pesanteur_se_lit_au_meme_endroit(self):
        c = Carriere()
        B3.ouvrir(c)
        case = next(p for p, cell in c.bord3d.plan.cases.items() if cell.accessible)
        point = c.bord3d.plan.position(case)
        c.bord3d.vol.acceleration = (0.0, 0.0, 0.0)
        repos = pesanteur(c.bord3d.vol, point, c.bord3d.plan.tambour)
        c.bord3d.vol.acceleration = (0.3, 0.0, 0.0)
        pousse = pesanteur(c.bord3d.vol, point, c.bord3d.plan.tambour)
        self.assertLess(norme(repos), 0.02)
        self.assertGreater(norme(pousse), 0.2)
        self.assertAlmostEqual(pousse[0], -0.3, places=5)

    def test_un_effort_declare_survit_a_la_synchronisation(self):
        c = self._bord()
        c.bord3d.poser_effort(Effort("voile", (2.0, 0.0, 0.0), (0.0, 400.0, 0.0), "essai"))
        B3.synchroniser(c)
        self.assertTrue(any(e.source == "essai" for e in c.bord3d.vol.efforts))
        force, couple = c.bord3d.vol.resultante()
        self.assertGreater(force[1], 300)
        self.assertNotEqual(couple, (0.0, 0.0, 0.0))
        case = self._case(c.bord3d)
        c.bord3d.vol.acceleration = tuple(force[i] / c.bord3d.vol.masse for i in range(3))
        g = pesanteur(c.bord3d.vol, c.bord3d.plan.position(case), c.bord3d.plan.tambour)
        self.assertGreater(norme(g), 0)


class ConversionToujours(unittest.TestCase):
    def test_le_moteur_lit_la_conversion_des_etages(self):
        plan, jets = P3.convertir(F.composer("croiseur"), tours=0)
        p = Plan3D.importer(plan)
        zs = {c[2] for c in p.cases}
        xs = {c[0] for c in p.cases}
        self.assertTrue(len(xs) > 1 or len(zs) > 1)
        self.assertTrue(jets)
