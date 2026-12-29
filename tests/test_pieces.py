"""Le catalogue des pièces, et ce qu'il change à bord : chaleur, courant, blindage, tenues d'EVA."""
import json
import unittest

from chantier import bord3d as B3
from chantier import climat as CLI
from chantier import contenu as C
from chantier import courant as CR
from chantier import objets_bord as OB
from chantier import parois as PA
from chantier import pieces as PI
from chantier import quarts as Q
from chantier import tenues as TN
from chantier import vues as VU
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, Vaisseau
from fiches import equilibre as EQ
from fiches import fiche as FI
from chantier import armurerie as AM
from chantier import interface as IF
from chantier import tenues as TN
from chantier import sante as SANTE
from chantier import traumatismes as TR
from objets import armes as A
from objets.catalogue import OBJETS
from societe import arsenal as W
from societe import catalogue as ST
from vaisseau import campagne as K
from vaisseau import scenario as S
from vaisseau.arsenal import EXPANSION, eclatement
from vaisseau.combat3d import Combat3D
from vaisseau.espace import _effets
from vaisseau.partie_hybride import PartieHybride
from vaisseau.sauvegarde import est_du_module


def carriere():
    c = Carriere()
    Q.activer(c)
    B3.ouvrir(c)
    B3.synchroniser(c)
    return c


def tuile(c, type_):
    return next((k, t) for k, t in c.vaisseau.tuiles() if t["type"] == type_)


def casser(c, *types):
    for _, t in c.vaisseau.tuiles():
        if t["type"] in types:
            t["etat"] = 0
    c.vie["sources"] = None      # ces essais ne regardent pas la surtension
    B3.projeter_degats(c)


def attendre(c, heures):
    """Le bord physique et la température, sans les quarts."""
    for _ in range(round(heures * 12)):
        c.bord3d.avancer(300, tableau=False)
        CLI.avancer(c, 300)
    return CLI.temperatures(c)


class Catalogue(unittest.TestCase):
    def test_chaque_piece_a_sa_fiche_complete(self):
        for type_, t in C.TUILES.items():
            for materiau in t["materiaux"]:
                with self.subTest(type_=type_, materiau=materiau):
                    self.assertEqual(PI.fiche(type_, materiau).verifier(), [])
        for bloc in ("structure", "equipement"):
            self.assertEqual(set(PI.TEXTE[bloc]), {k for k, t in C.TUILES.items() if t["couche"] == bloc})
        self.assertEqual(set(PI.MATIERES), set(C.MATERIAUX))
        for materiau in C.MATERIAUX:
            self.assertEqual(PI.blindage(materiau, 50).verifier(), [])
        self.assertEqual(PI.objet("combinaison").verifier(), [])

    def test_une_seule_masse(self):
        v = Vaisseau.depart()
        self.assertAlmostEqual(sum(PI.exemplaire(t).masse for _, t in v.tuiles()) / 1000, v.masse(), places=1)

    def test_l_exemplaire_garde_son_histoire_et_pas_le_modele(self):
        v = Vaisseau.depart()
        case, t = next((k, t) for k, t in v.tuiles() if t["type"] == "radiateur")
        avant = PI.fiche("radiateur", t["materiau"]).evacue
        t["modifs"] = [FI.modification("bidouillage", {"evacue": 10, "tenue": -20}, "Maud", 3)]
        self.assertAlmostEqual(PI.exemplaire(t).evacue, avant * 1.1)
        self.assertAlmostEqual(PI.fiche("radiateur", t["materiau"]).evacue, avant)
        self.assertEqual(PI.version(t), 2)
        relu = Vaisseau.importer(json.loads(json.dumps(v.exporter())))
        self.assertEqual(relu.cases[case]["equipement"]["modifs"], t["modifs"])
        copie = v.copie()
        copie.cases[case]["equipement"]["modifs"][0]["effets"]["evacue"] = 50
        self.assertEqual(t["modifs"][0]["effets"]["evacue"], 10)

    def test_une_voie_inconnue_est_refusee(self):
        with self.assertRaises(ValueError):
            FI.modification("magie", {"evacue": 10})


class Parois(unittest.TestCase):
    def test_l_epaisseur_et_les_plaques_comptent(self):
        nu = {"type": "coque", "materiau": "acier"}
        def perte(t):
            return PI.encaisser(600, t, lambda m: C.MATERIAUX[m]["resistance"])
        self.assertAlmostEqual(perte(nu), 300)                                    # une coque d'acier encaisse comme avant
        self.assertGreater(perte({"type": "cloison", "materiau": "acier"}), perte(nu))
        fine, epaisse = (perte({**nu, "blindage": {"materiau": "acier", "mm": mm}}) for mm in (50, 200))
        self.assertGreater(perte(nu), fine)
        self.assertGreater(fine, epaisse)
        self.assertLess(PI.paroi({"type": "coque", "materiau": "regolithe"}), PI.paroi(nu))   # le régolithe isole

    def test_blinder_au_chantier(self):
        c = carriere()
        c.allegeance["statut"], c.credits = "corsaire", 10**6
        c.stock["acier"] = 0
        case = next(k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
        avant, masse, vol = c.credits, c.vaisseau.masse(), PA.masse_carriere_t(c)
        with self.assertRaises(Interdit):
            c.blinder([case], "acier", 5000)
        c.blinder([case], "acier", 100)
        self.assertLess(c.credits, avant)
        self.assertEqual(c.annuler(), 1)
        self.assertAlmostEqual(c.stock["acier"], 3.14)
        c.blinder([case], "acier", 100)
        self.assertEqual(c.stock["acier"], 0)
        while c.travaux:
            c.passer(1)
        self.assertEqual(c.vaisseau.cases[case]["structure"]["blindage"], {"materiau": "acier", "mm": 100})
        self.assertAlmostEqual(c.vaisseau.masse() - masse, 3.14)
        self.assertGreater(PA.masse_carriere_t(c), vol)
        self.assertEqual(c.bord3d.plan.cases[B3.case_volume(c, case)].blindage_kg, 3140)
        c.blinder([case], "acier", 0)
        while c.travaux:
            c.passer(1)
        self.assertNotIn("blindage", c.vaisseau.cases[case]["structure"])
        self.assertAlmostEqual(c.vaisseau.masse(), masse)

    def test_la_coque_protege_ce_qu_elle_couvre(self):
        c = carriere()
        v = c.vaisseau
        ici, coque = tuile(c, "coque")
        self.assertEqual(coque["materiau"], PI.COQUE_NUE[0])
        self.assertEqual(v.protection(ici), 0)                    # la coque de départ sert de référence : rien ne change
        coque["blindage"] = {"materiau": "acier", "mm": 50}
        fine = v.protection(ici)
        coque["blindage"]["mm"] = 200
        epaisse = v.protection(ici)
        self.assertLess(0, fine)
        self.assertLess(fine, epaisse)
        coque["etat"] = 0
        self.assertEqual(v.protection(ici), 0)                    # une paroi percée ne protège plus
        coque.update(etat=1000, materiau="acier")
        del coque["blindage"]
        self.assertGreater(v.protection(ici), 0)

    def test_les_plaques_devant_la_machine_comptent_en_combat(self):
        c = carriere()
        v = c.vaisseau
        b = Combat3D(PartieHybride(c), "chasseur")
        self.assertEqual({m: b._paroi(m) for m in S.MODULES}, dict.fromkeys(S.MODULES, 0))
        portes = {ou for k, t in v.tuiles() if est_du_module(t["type"], "infirmerie") for ou in v.entrees(k)}
        for ou in portes:
            v.cases[ou]["structure"]["blindage"] = {"materiau": "acier", "mm": 100}
        n = b._paroi("infirmerie")
        self.assertGreater(n, 100)
        dites = [ligne for _, ligne in b.journal if ligne.startswith("Coque renforcée (Infirmerie)")]
        b._paroi("infirmerie")
        self.assertEqual(len(dites), 1)
        self.assertEqual([ligne for _, ligne in b.journal if ligne.startswith("Coque renforcée (Infirmerie)")], dites)
        recus = [_effets("percant", 100, 0, 0, blindage, 10)["modules"] for blindage in (0, n)]
        self.assertGreater(*recus)

    def test_la_fiche_dit_ce_que_la_coque_couvre(self):
        c = carriere()
        v = c.vaisseau
        reacteur = next(k for k, t in v.tuiles() if est_du_module(t["type"], "reacteur"))
        self.assertIn("Derrière : réacteur", IF.ecran_fiche(c, v.entrees(reacteur)[0]))
        vitaux = {t for t in C.TUILES if any(est_du_module(t, m) for m in S.MODULES)}
        self.assertEqual(set(PI.VITAUX), vitaux)                  # la fiche et le combat parlent des mêmes machines


class Blessures(unittest.TestCase):
    """L'arme, le point d'explosion et la paroi décident de ce que le corps reçoit."""
    def test_le_choc_depend_de_la_vitesse_et_de_l_instant(self):
        self.assertEqual(eclatement(45, 0), (1.0, 45, 0))
        parts = [eclatement(45, ms)[0] for ms in (1, 4, 8)]
        self.assertEqual(parts, sorted(parts, reverse=True))       # plus tôt elle part, plus le nuage s'étale
        self.assertLess(parts[2], .2)
        self.assertEqual(eclatement(45, -.1)[0], 0)                # trop tard : les éclats s'éloignent avec le missile
        part, choc, _ = eclatement(1, -.1)                         # à faible vitesse, ils reviennent, mais moins vite
        self.assertGreater(part, 0)
        self.assertLess(choc, EXPANSION)

    def test_chaque_arme_a_sa_blessure(self):
        for famille in A.TIRS + ("missile", "percant", "tete_laser", "eclats", None):
            partie, mecanisme, profondeur = K._atteinte(famille, 400, "essai")
            self.assertIn(mecanisme, SANTE.MECANISMES)
            self.assertIn(profondeur, SANTE.ANATOMIE[partie]["couches"])
        self.assertEqual(K._atteinte("missile", 400, "essai"), ("thorax", "contondant", "muscle"))
        self.assertEqual({K._atteinte(f, 400, "essai")[1] for f in ("eclats", "laser", "muons")}, {"perforant", "brulure", "irradiation"})
        self.assertGreater(len({K._atteinte("eclats", 400, i)[0] for i in range(40)}), 4)

    def test_un_plein_fouet_tue_et_un_souffle_affaibli_non(self):
        b = Combat3D(PartieHybride(carriere()), "chasseur")
        b._reussit = lambda chance, quoi, *a: quoi in ("blesse", "plein_fouet")
        b._degats_annexes("essai", famille="missile", module="infirmerie")
        # Le mort ne reste pas dans un tableau tactique de points de vie :
        # le registre anatomique conserve son décès, et le rôle du bord l'exclut.
        c = b.carriere.c
        morts = [n for n, corps in c.vie["sante"]["gens"].items() if corps.get("decede")]
        self.assertTrue(morts)
        for nom in morts:
            self.assertNotIn(nom, b.p.vivants())
            self.assertNotIn(nom, c.equipage)
            self.assertNotIn(nom, c.vie["quarts"]["gens"])
        c = carriere()
        nom = next(iter(c.equipage))
        for i, famille in enumerate(("missile", "eclats")):
            K._soigner(c, {nom: (200, False)}, f"essai{i}", famille)
        SANTE.avancer(c, 24 * 60)
        self.assertFalse(c.vie["sante"]["gens"][nom]["decede"])

    def test_la_doublure_retient_des_eclats_et_isole(self):
        nue = {"type": "coque", "materiau": "aluminium", "etat": 1000}
        plaque = {**nue, "blindage": {"materiau": "acier", "mm": 100}}
        self.assertEqual(PI.arrete_eclats(nue), 0)
        self.assertTrue(0 < PI.arrete_eclats({**plaque, "etat": 400}) < PI.arrete_eclats(plaque) < 1000)
        self.assertLess(PI.paroi(plaque), PI.paroi(nue) / 1.5)
        b = Combat3D(PartieHybride(carriere()), "chasseur")
        b._doublure = lambda module: 1000
        def lesions():
            return {n: len(corps["lesions"]) for n, corps in b.carriere.c.vie["sante"]["gens"].items()}
        avant = lesions()
        b._reussit = lambda chance, quoi, *a: quoi == "blesse" or quoi == "doublure" and chance == 1000
        b._degats_annexes("essai", famille="eclats", module="infirmerie")
        self.assertEqual(lesions(), avant)
        b._degats_annexes("essai", famille="missile", module="infirmerie")          # le souffle, lui, passe
        self.assertGreater(sum(lesions().values()), sum(avant.values()))

    def test_un_soin_court_n_abrege_pas_le_pansement(self):
        c = carriere()
        nom = next(iter(c.equipage))
        K._soigner(c, {nom: (400, False)}, "essai", "eclats")
        corps = c.vie["sante"]["gens"][nom]
        lesion = corps["lesions"][0]
        # Un pansement exige un soin effectif ; une blessure ne le crée pas.
        self.assertEqual(lesion["compression"]["jusqua"], 0)
        SANTE.traiter(c, nom, lesion["id"], "compression", corps["minute"], duree=24 * 60)
        fin = lesion["compression"]["jusqua"]
        self.assertGreater(fin, corps["minute"])
        SANTE.traiter(c, nom, lesion["id"], "compression", corps["minute"], duree=30)
        self.assertEqual(lesion["compression"]["jusqua"], fin)

    def test_les_armes_chimiques_et_biologiques(self):
        self.assertEqual(set(W.REGIMES) - set(A.REGIMES), set())
        for regime, famille in (("chimique", "toxique"), ("biologique", "contagion")):
            with self.subTest(regime=regime):
                self.assertIn(famille, A.FAMILLES)
                self.assertEqual(A.FAMILLES[famille]["vise"], "equipage")
                charge = OBJETS[AM.PREMIERE[regime]]
                self.assertEqual(charge.details["politique"], regime)
                self.assertEqual(A.manque(charge.id, sues=(), titres=()), A.manque(charge.id, sues=(), titres=(regime,)) + [f"Aucun titre pour : {A.REGIMES[regime]}."])
        c = carriere()
        gens = [*c.equipage][:2]
        for nom, famille in zip(gens, ("toxique", "contagion")):
            K._soigner(c, {nom: (600, False)}, f"essai{famille}", famille)
        empoisonne, malade = (c.vie["sante"]["gens"][n] for n in gens)
        self.assertEqual(empoisonne["expositions"][0]["substance"], TR.POISON[0])
        self.assertEqual(malade["infections"][0]["agent"], TR.PATHOGENE[0])
        self.assertEqual(malade["lesions"], [])                       # un pathogène ne blesse pas
        SANTE.avancer(c, 4 * 60)
        self.assertLess(empoisonne["oxygenation"], 900)
        self.assertFalse(empoisonne["decede"] or malade["decede"])

    def test_une_tenue_d_eva_protege_du_poison(self):
        c = carriere()
        nom = next(iter(c.equipage))
        TN.etat(c)["portees"][nom] = 300.0
        K._soigner(c, {nom: (600, False)}, "essai", "toxique")
        self.assertEqual(c.vie["sante"]["gens"][nom]["expositions"], [])

    def test_la_ceinture_en_detient(self):
        s = carriere().societe
        detenteurs = {g: W.detenteurs(s, g, publics=False) for g in W.REPANDUS}
        self.assertTrue(all(detenteurs.values()), detenteurs)
        for g, siens in detenteurs.items():
            with self.subTest(regime=g):
                self.assertTrue(all(ST.org(s, o).lieu == "Ceinture" for o in siens))
                self.assertLess(len(W.detenteurs(s, g)), len(siens))   # la plupart s'en cachent


class Chaleur(unittest.TestCase):
    def test_un_local_va_vers_son_equilibre_quel_que_soit_le_pas(self):
        locaux = {"a": EQ.Local(1e6, 4.0, {"b": 50.0}), "b": EQ.Local(1e6, 0.0, {"a": 50.0})}
        t = {"a": 20.0, "b": 20.0}
        fin = EQ.pas(locaux, t, {"b": 500.0}, 1e7, 0.03)[0]
        self.assertTrue(all(-273 < x < 400 for x in fin.values()))
        court = EQ.regime(locaux, {"b": 500.0}, 0.03, heures=12, dt=60)
        long = EQ.regime(locaux, {"b": 500.0}, 0.03, heures=12, dt=1800)
        self.assertAlmostEqual(court["b"], long["b"], delta=0.5)

    def test_le_bord_sain_reste_tempere(self):
        c = carriere()
        t = attendre(c, 6)
        self.assertTrue(all(18 < x < 25 for x in t.values()), t)
        self.assertEqual(CLI.rapporter(c), [])
        self.assertEqual(CLI.gene(c), 0)

    def test_sans_reacteur_le_bord_se_refroidit(self):
        c = carriere()
        casser(c, "reacteur")
        self.assertLess(min(attendre(c, 72).values()), 18)

    def test_sans_radiateur_le_bord_surchauffe_et_les_tuiles_s_usent(self):
        c = carriere()
        casser(c, "radiateur")
        t = attendre(c, 6)
        self.assertGreater(c.bord3d.chaleur, 100)
        self.assertGreater(max(t.values()), 28)
        _, reacteur = tuile(c, "reacteur")
        B3._rendre_usure(c)
        self.assertLess(reacteur["etat"], 1000)

    def test_l_equipage_le_dit_une_fois_et_sans_chiffre(self):
        c = carriere()
        lieux = CLI._lieux(c)
        nom, g = next((n, g) for n, g in c.vie["quarts"]["gens"].items() if n != c.capitaine["nom"])
        CLI.etat(c)["t"] = {k: 21.0 for k in lieux.cases} | {lieux.ou[tuple(g["case"])]: 1.0}
        (texte, qui, grave), = CLI.rapporter(c)
        self.assertTrue(grave)
        self.assertIn("gèle", texte)
        self.assertNotIn("°", texte)
        self.assertIn(qui, c.equipage)
        self.assertEqual(CLI.rapporter(c), [])
        CLI.etat(c)["t"] = dict.fromkeys(lieux.cases, 21.0)
        CLI.rapporter(c)
        CLI.etat(c)["t"][lieux.ou[tuple(g["case"])]] = 45.0
        self.assertIn("four", CLI.rapporter(c)[0][0])

    def test_une_machine_gelee_rend_moins(self):
        c = carriere()
        lieux = CLI._lieux(c)
        case, _ = tuile(c, "recycleur")
        t = dict.fromkeys(lieux.cases, 21.0) | {lieux.ou[case]: -10.0}
        CLI._freiner(c, lieux, t)
        c.bord3d.alimenter()
        m = next(m for m in c.bord3d.machines.values() if c.cases_chantier.get(tuple(m.case)) == case and m.objet.type == "recycleur")
        self.assertAlmostEqual(m.service, 0.5)

    def test_les_vues_restent_au_chantier(self):
        c = carriere()
        self.assertTrue(VU.vue(c, "thermique")["cases"])
        d = VU.vue(c, "electrique")
        self.assertTrue(any(x["n"] > 0 for x in d["cases"]) and any(x["n"] < 0 for x in d["cases"]))
        c.mission = {"jours": 0}
        for quoi in VU.NOMS:
            with self.assertRaises(Interdit):
                VU.vue(c, quoi)


class Courant(unittest.TestCase):
    def test_les_batteries_tiennent_puis_s_eteignent(self):
        c = carriere()
        case = next(k for k, d in sorted(c.vaisseau.cases.items()) if d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"])
        c.vaisseau.placer(case, "batteries", "acier")
        B3.synchroniser(c)
        sim = c.bord3d
        attendre(c, 1)
        self.assertAlmostEqual(sim.charge, 120, delta=1)
        casser(c, "reacteur")
        attendre(c, 0.5)
        self.assertAlmostEqual(sim.reseau["servie"], sim.reseau["demande"], delta=1)
        self.assertLess(sim.charge, 100)
        attendre(c, 2)
        self.assertEqual(sim.charge, 0)
        self.assertEqual(sim.reseau["servie"], 0)

    def test_la_centrale_des_moteurs_depanne_le_bord(self):
        c = carriere()
        case, t = tuile(c, "reacteur")
        c.vaisseau.placer(case, "centrale", "acier")
        for _, x in c.vaisseau.tuiles():
            if x["type"] == "reacteur":
                x["etat"] = 0
        B3.synchroniser(c)
        c.bord3d.alimenter()
        self.assertGreater(c.bord3d.reseau["servie"], 0)
        self.assertGreater(c.bord3d.reseau["prete"], 0)

    def test_une_source_qui_lache_abime_ses_voisines(self):
        c = carriere()
        ici, t = tuile(c, "reacteur")
        piece = next(cases for cases, _ in c.vaisseau.compartiments() if ici in cases)
        autre = next((k for k in sorted(piece) if not c.vaisseau.cases[k]["equipement"]), None) or next(k for k in sorted(piece) if k != ici)
        c.vaisseau.placer(autre, "atelier", "acier")
        CR.surveiller(c)
        self.assertEqual(CR.surveiller(c), [])
        t["etat"] = 0
        self.assertIn("atelier", CR.surveiller(c))
        self.assertLess(c.vaisseau.cases[autre]["equipement"]["etat"], 1000)
        self.assertEqual(CR.surveiller(c), [])


class Tenues(unittest.TestCase):
    def setUp(self):
        self.c = carriere()
        self.gens = self.c.vie["quarts"]["gens"]

    def test_le_bord_de_depart_en_a_quatre(self):
        self.assertEqual(OB.nombre(self.c, "combinaison"), 4)

    def test_quatre_personnes_tiennent_huit_heures(self):
        c = self.c
        TN.commande(c, ["abord", c.capitaine["nom"]])
        c.bord3d.stocks["oxygene"] = 0.0     # rien pour les recharger
        mortel = dict.fromkeys(self.gens, 0)
        porte = TN.avancer(c, 1, mortel)
        self.assertEqual(len(porte), 4)
        self.assertIn(c.capitaine["nom"], porte)
        self.assertEqual(c.bord3d.en_tenue, frozenset(porte))
        for _ in range(7):
            self.assertEqual(set(TN.avancer(c, 60, mortel)), set(porte))
        for _ in range(3):
            fin = TN.avancer(c, 60, mortel)
        self.assertEqual(fin, {})

    def test_dans_le_vide_seuls_les_plus_proches_survivent(self):
        c = self.c
        self.gens["Maud"]["case"] = list(tuile(c, "vestiaire")[0])
        self.gens["Lin"]["case"] = list(tuile(c, "pilotage")[0])
        c.bord3d.gaz = dict.fromkeys(c.bord3d.gaz, (0.0, 0.0, 0.0))
        Q.avancer(c, 25, 1)
        vivants = {n for n, p in c.vie["sante"]["gens"].items() if not p["decede"]}
        self.assertIn("Maud", vivants)
        self.assertNotIn("Lin", vivants)
        self.assertLessEqual(len(vivants), 4)
        self.assertEqual(vivants, set(TN.portees(c)))

    def test_on_les_quitte_dans_un_air_sain_et_elles_se_rechargent(self):
        c = self.c
        TN.avancer(c, 1, dict.fromkeys(self.gens, 0))
        TN.avancer(c, 120, dict.fromkeys(self.gens, 0))
        avant = c.bord3d.stock("oxygene")
        self.assertEqual(TN.avancer(c, 10, dict.fromkeys(self.gens, 1000)), {})
        self.assertLess(c.bord3d.stock("oxygene"), avant)
        TN.avancer(c, 240, dict.fromkeys(self.gens, 1000))
        self.assertNotIn("tenues", c.vie)

    def test_qui_en_porte_une_ne_respire_pas_l_air_du_bord(self):
        sim = self.c.bord3d
        case = next(iter(sim.plan.gens.values())).case
        sim.stocks["oxygene"] = 0.0
        sim.en_tenue = frozenset(sim.plan.gens)
        for m in sim.machines.values():
            if m.fiche.get("air"):
                m.objet.actif = False
        avant = sim.co2(case)
        sim.avancer(3600, tableau=False)
        self.assertEqual(sim.co2(case), avant)


if __name__ == "__main__":
    unittest.main()
