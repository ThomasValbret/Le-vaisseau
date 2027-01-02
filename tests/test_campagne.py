import json
import unittest
from unittest.mock import patch

from chantier import acceleration as AC, approches, branle_bas as BR, convoitises, quarts as Q, renseignement, travaux, sante as SA
from chantier.carriere import Carriere
from chantier.spatial3d import G
from chantier.interface import ecran_etape
from vaisseau import campagne
from vaisseau.campagne import appliquer, engager, objectif, tour
from vaisseau.jeu import Jeu
from vaisseau.moteur import OrdreInvalide
from vaisseau.objectifs import OBJECTIFS

from .aide import officiers


def carriere(tuiles=(), graine="trace"):
    c = Carriere(graine)
    libres = [k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"]]
    for case, t in zip(libres, tuiles):
        c.vaisseau.placer(case, t, "acier")
    return c


def etats(c, type_):
    return [t["etat"] for _, t in c.vaisseau.tuiles() if t["type"] == type_]


def subir(c, adversaire="chasseur"):
    combat = engager(c, adversaire)
    while not combat.fin:
        combat.jouer()
    return combat


class Traces(unittest.TestCase):
    def test_un_combat_subi_marque_le_vaisseau_et_se_sauvegarde(self):
        c = carriere(graine="trace 4")        # aucun coup n'y tombe sur la paroi d'un poste, ce qui l'abîmerait en plus du module
        fatigue = c.vie["fatigue"]
        combat = subir(c)
        appliquer(c, combat)
        for module, type_ in campagne.TUILE_DU_MODULE.items():
            self.assertEqual({t["etat"] for _, t in c.vaisseau.tuiles() if campagne.est_du_module(t["type"], module)}, {combat.p.modules[module]}, type_)
        self.assertGreater(combat.impacts, 0)
        self.assertLess(min(etats(c, "coque")), 1000)
        self.assertGreater(c.vie["fatigue"], fatigue)
        self.assertIn("Combat contre un chasseur", c.journal[-1][1])
        copie = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(copie.exporter(), c.exporter())

    def test_blesses_et_morts(self):
        c = officiers(carriere())
        combat = engager(c, "chasseur")
        uid = {q["nom"]: u for u, q in combat.p.equipage.items()}
        combat.p.equipage[uid["Jun"]]["sante"], combat.p.equipage[uid["Nour"]]["sante"] = 500, 0
        confiance = c.equipage["Maud"]["confiance"]
        combat.rendre()
        lignes = appliquer(c, combat)
        self.assertIn(c.equipage["Jun"]["repos"] - c.jour, range(1, 12))  # dix jours avec un médecin, moins selon le matériel
        self.assertNotIn("Nour", c.equipage)
        self.assertTrue(any("Nour" in l and "mort" in l for l in lignes))
        self.assertLess(c.equipage["Maud"]["confiance"], confiance)

    def test_les_drones_perdus_manquent_au_combat_suivant(self):
        c = carriere(["hangar"])              # un second, avec celui du bord
        for perdus, reste in ((1, 3), (2, 1), (1, 0)):
            combat = engager(c, "corsaire")
            self.assertEqual(combat.drones, reste + perdus)
            combat.drones -= perdus
            combat.rendre()
            appliquer(c, combat)
            self.assertEqual(engager(c, "corsaire").drones, reste)

    def test_reddition_et_naufrage(self):
        c = carriere()
        c.credits = 100
        combat = engager(c, "corsaire")
        combat.rendre()
        stock = dict(c.stock)
        lignes = appliquer(c, combat)
        self.assertEqual((c.credits, c.stock), (100, stock))
        self.assertNotIn("marchandises", str(lignes))
        combat = engager(c, "corsaire")
        combat.p.modules.update(reacteur=0, passerelle=0)
        combat._juger()
        self.assertEqual(combat.fin, "perdu")
        appliquer(c, combat)
        self.assertGreaterEqual(min(etats(c, "reacteur") + etats(c, "pilotage")), 300)

    def test_un_combat_sans_coup_ne_laisse_rien(self):
        c = carriere()
        combat = engager(c, "corsaire")
        combat._finir("treve", "")
        avant = c.vaisseau.exporter()
        self.assertEqual(appliquer(c, combat), ["Aucun dégât."])
        self.assertEqual(c.vaisseau.exporter(), avant)


def attendu(c, connu=False):
    """Quelqu'un du registre vient de nous joindre : ce qu'écrit chantier/approches.py."""
    id_ = min(k for k, q in c.societe["coques"].items() if q["metier"] == "rodeur" and not q.get("fin"))
    c.vie["rencontre"] = {"coque": id_, "autres": [], "surprise": False, "connu": connu, "sorte": "proie", "raison": "il veut le fret urgent que nous portons", "geometrie": {"distance": 60_000.0, "vitesse": 20.0}}
    return c


class Rencontres(unittest.TestCase):
    def test_la_boucle_enchaine_depart_combat_et_suite(self):
        c, ecrans = attendu(carriere()), []
        reponses = iter(["quitter", "danser", "fin", "rendre"])
        c, continuer = tour(c, "partir", lambda _: next(reponses), ecrans.append)
        texte = "\n".join(ecrans)
        self.assertTrue(continuer)
        for phrase in ("un vaisseau coupe votre trajectoire", "vaisseau inconnu", "Personne ne le sait", "On ne quitte pas un combat", "CE QUI RESTE", "Départ de"):
            self.assertIn(phrase, texte)
        ecrans.clear()                                   # il est passé : pas de second combat
        tour(c, "partir", None, ecrans.append)
        tour(c, "", None, ecrans.append)
        self.assertNotIn("trajectoire", "\n".join(ecrans))

    def test_reconnu_il_a_un_nom_mais_garde_ses_raisons(self):
        c, ecrans = attendu(carriere(), connu=True), []
        reponses = iter(["rendre"])
        tour(c, "partir", lambda _: next(reponses), ecrans.append)
        texte = "\n".join(ecrans)
        self.assertNotIn("vaisseau inconnu", texte)
        self.assertNotIn("fret urgent que nous portons", texte)
        self.assertIn("Personne ne le sait", texte)

    def test_fin_de_saisie_pendant_un_combat(self):
        def coupe(_):
            raise EOFError
        c, _ = tour(attendu(carriere()), "partir", coupe, lambda _: None)
        self.assertTrue(any("Combat contre" in t for _, t in c.journal))



class Accelerations(unittest.TestCase):
    """Ce que l'accélération fait aux gens et au vaisseau pendant un combat."""

    def setUp(self):
        self.j = Jeu()
        self.c = self.j.c
        BR.sonner(self.c)
        for _ in range(20):
            Q.avancer(self.c, 1)
            if {"tir", "manoeuvre"} <= BR.occupants(self.c).keys():
                break
        self.assertTrue({"tir", "manoeuvre"} <= BR.occupants(self.c).keys())
        self.j._lancer(lambda lire, ecrire: campagne.rencontrer(self.c, "chasseur", lire, ecrire))
        self.b = self.j.b
        self.b.moteur, self.b.acc, self.b.demi_tour = 300, .3, 0  # demande de poussée supérieure à la limite

    def exposer(self, g, secondes):
        """Injecte une mesure d'accélération physique pour isoler ses conséquences.
        Pas de modification d'un état de corps ou d'un module du combat.
        """
        self.c.bord3d.vol.acceleration = (0., 0., g * G)
        AC.avancer_bord(self.c, secondes)
        Q.accorder_effectif(self.c)

    def pousser(self, secondes):
        for _ in range(secondes // 10):
            if not self.b.fin and not self.b.pesee.capitaine_absent():
                self.b.forcer("manoeuvre", {"mode": "cap", "angle": 0, "poussee": 100})
            self.b.avancer(10)

    def valider(self, n):
        for g in range(1, n + 1):
            self.b.autoriser(g)

    def test_l_ia_retient_les_moteurs_a_sa_limite(self):
        self.pousser(60)
        obtenue = self.b.acc_nous * 1000 / G
        self.assertLessEqual(obtenue, self.b.pesee.limite + 1e-6)
        self.assertAlmostEqual(self.b.pesee.g, obtenue, places=3)
        self.assertFalse([n for n, s in self.b.pesee.stades.items() if s["rang"] >= 4])

    def test_chaque_g_demande_un_accord(self):
        r = self.j.agir({"type": "bataille", "action": "autoriser", "g": 3})
        self.assertIn("à la fois", r["refus"])
        for faux in (None, -1, 1.5, True, "2"):
            self.assertTrue(self.j.agir({"type": "bataille", "action": "autoriser", "g": faux})["refus"], faux)
        r = self.j.agir({"type": "bataille", "action": "autoriser", "g": 1})
        self.assertFalse(r["refus"])
        self.assertEqual(r["bataille"]["pesee"]["plus"], 1)
        self.assertTrue(r["bataille"]["pesee"]["prochain"]["gens"])     # avant d'aller plus loin, on sait qui ne tiendra pas

    def test_un_capitaine_evanoui_ne_commande_plus(self):
        self.valider(6)
        self.exposer(self.b.pesee.limite + self.b.pesee.plus, 5)
        self.assertTrue(self.b.pesee.capitaine_absent())
        self.assertEqual(self.b.pesee.plus, 0)
        with self.assertRaises(OrdreInvalide):
            self.b.forcer("manoeuvre", {"poussee": 100})
        with self.assertRaises(OrdreInvalide):
            self.b.autoriser(1)

    def test_qui_faiblit_tient_moins_bien_son_poste(self):
        avant = self.b.aisance("tir")
        self.assertGreater(avant, 0)
        self.valider(3)
        self.exposer(self.b.pesee.limite + self.b.pesee.plus, 5)
        self.assertLess(self.b.aisance("tir"), avant)

    def test_la_structure_cede_et_la_carriere_le_garde_une_seule_fois(self):
        self.valider(9)
        g = self.b.pesee.limite + self.b.pesee.plus
        etats = lambda: {(k, t["type"]): t["etat"] for k, t in self.c.vaisseau.tuiles()}
        avant = etats()
        # Le calcul porte sur la structure réelle. Le cas de charge est testé
        # directement, sans substituer un tableau de modules à cette structure.
        self.exposer(g, 15)
        self.exposer(g, 180)
        reste = etats()
        self.assertNotEqual(reste, avant)
        self.b.fin = "croisement"
        campagne.appliquer(self.c, self.b)
        self.assertEqual(etats(), reste)

    def test_les_morts_du_combat_le_sont_pour_de_bon(self):
        nom = next(iter(self.c.equipage))
        # Exposition extrême imposée à un corps réel déjà au stade critique.
        self.c.vie["corps_g"] = {nom: {"u": 100., "pire": 7}}
        # Le stade mortel doit être franchi durant l'exposition, pas lors du bilan.
        self.c.vie["corps_g"][nom]["pire"] = 6
        self.exposer(10, 1)
        self.assertTrue(SA.corps(self.c, nom)["decede"])
        self.assertNotIn(nom, self.c.equipage)
        self.assertNotIn(nom, self.c.vie["quarts"]["gens"])
        self.assertNotIn(nom, self.c.vie["corps_g"])
        self.b.fin = "croisement"
        campagne.appliquer(self.c, self.b)
        self.assertNotIn(nom, self.c.equipage)


class Missions(unittest.TestCase):
    def en_route(self, type_, niveau=None):
        """Un vaisseau armé, au moment du choix de cette mission."""
        c = carriere(["antimissile", "arme", "hangar"])
        c.rang = travaux.TYPES[type_]["grade"]
        with patch("chantier.travaux.version", lambda cle, t, cadre: t), patch("chantier.travaux.niveau", lambda *_: travaux.TYPES[type_]["grade"] if niveau is None else niveau), \
                patch("chantier.travaux.force", lambda c, n, onu: n):
            offre = travaux._offre(c, type_, "garantie")
        offre["vers"] = "Lune"   # le combat ne dépend pas du port, et un long voyage amènerait ses propres crises
        c.choisie = offre
        c.empechements = lambda: []
        with patch("chantier.vie.etape", lambda c: None), patch("chantier.allegeance.etape", lambda c: None):
            c, _ = tour(c, "partir", None, lambda _: None)
        self.assertEqual(c.etape()["texte"], travaux.TYPES[type_]["texte"])
        return c

    def regler(self, c, numero, fin, **etat):
        """Joue le choix, avec un combat dont l'issue est imposée."""
        def bref(combat, *_, **__):
            for k, v in etat.items():
                setattr(combat, k, v)
            combat._finir(fin, "")
            vus.append(combat)
        vus, fiche = [], c.mission
        with patch.object(campagne, "jouer_combat", bref):
            tour(c, str(numero), None, lambda _: None)
        return vus, fiche

    def test_chaque_choix_de_combat_a_son_objectif(self):
        cles = {x["combat"] for t in travaux.TYPES.values() for x in t["choix"] if "combat" in x}
        cles |= {x["combat"] for scenes in (*renseignement.SCENES.values(), (renseignement.PATROUILLE,), convoitises.SCENES.values()) for _, choix in scenes for x in choix if "combat" in x}
        self.assertEqual(cles - {"assaut", "abordage", "interception"}, set(OBJECTIFS))  # ces trois-là ont leur propre jeu
        for t in travaux.TYPES.values():
            if any("combat" in x for x in t["choix"]):
                self.assertTrue(any("combat" not in x and "exige" not in x for x in t["choix"]), "on peut éviter le combat")

    def test_l_issue_decide_de_la_paie_et_de_l_eclat(self):
        for type_, numero, fin, etat, manque, eclat in (
                ("convoi", 1, "detruit", {}, 0, True), ("convoi", 1, "croisement", {"cargos": 3}, 0.2, False),
                ("convoi", 2, "croisement", {"cargos": 1}, 0.6, False), ("convoi", 2, "reddition", {}, 0.8, False),
                ("piraterie", 1, "treve", {}, 0, True), ("piraterie", 1, "detruit", {}, 0, False), ("piraterie", 1, "croisement", {}, 0.5, False),
                ("blocus", 1, "croisement", {}, 0, True), ("blocus", 1, "croisement", {"tirs": 1}, 0.3, False), ("blocus", 1, "perdu", {}, 0.9, False),
                ("blocus", 2, "croisement", {"ennemi": 400}, 0, True), ("blocus", 2, "croisement", {"ennemi": 900}, 0.4, False)):
            with self.subTest(type_=type_, numero=numero, fin=fin, **etat):
                vus, fiche = self.regler(self.en_route(type_), numero, fin, **etat)
                self.assertEqual(len(vus), 1)
                self.assertEqual((fiche["manque"], bool(fiche.get("eclat"))), (manque, eclat))

    def test_un_blocus_franchi_en_epave_ne_compte_pas(self):
        c = self.en_route("blocus")
        for _, t in c.vaisseau.tuiles():
            if t["type"] in campagne.TUILE_DU_MODULE.values():
                t["etat"] = 500
        self.assertEqual(self.regler(c, 1, "croisement")[1]["manque"], 0.6)

    def test_le_choix_tient_meme_si_l_arme_est_arrachee(self):
        c = self.en_route("piraterie")

        def arrache(combat, *_, **__):
            for _, t in c.vaisseau.tuiles():
                if t["type"] == "arme":
                    t["etat"] = 0
            combat._finir("treve", "")
        with patch.object(campagne, "jouer_combat", arrache):
            tour(c, "1", None, lambda _: None)
        self.assertIsNone(c.mission)

    def test_les_autres_choix_et_les_choix_impossibles_ne_se_battent_pas(self):
        c = self.en_route("convoi")
        self.assertIsNone(objectif(c, "3"))
        self.assertIsNone(objectif(c, "9"))
        self.assertIsNone(objectif(c, "etat"))
        self.assertTrue(objectif(c, "1"))
        for _, t in c.vaisseau.tuiles():
            if t["type"] == "antimissile":
                t["etat"] = 0
        self.assertIsNone(objectif(c, "1"))

    def test_un_seul_combat_par_trajet_et_l_ecran_l_annonce(self):
        c = self.en_route("convoi")
        self.assertTrue(approches.prevue(c.mission["contenu"]))
        self.assertEqual(ecran_etape(c).count("[combat]"), 2)

    def test_le_niveau_renforce_l_adversaire(self):
        forces = [self.regler(self.en_route("convoi", n), 1, "detruit")[0][0].defense() for n in (1, 2, 3)]
        self.assertEqual(forces, sorted(set(forces)))

    def test_combat_joue_jusqu_au_bout_puis_sauvegarde(self):
        c, ecrans = self.en_route("convoi"), []
        saisies = iter(["fin"] * 12)
        c, _ = tour(c, "2", lambda _: next(saisies), ecrans.append)
        texte = "\n".join(ecrans)
        for attendu in ("Un missile sur cinq", "Cargos à protéger", "CE QUI RESTE", "Arrivée"):
            self.assertIn(attendu, texte)
        self.assertEqual(Carriere.importer(json.loads(json.dumps(c.exporter()))).exporter(), c.exporter())


if __name__ == "__main__":
    unittest.main()
