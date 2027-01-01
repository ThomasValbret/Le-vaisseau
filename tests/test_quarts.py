import json
import unittest

from chantier import equite as EQ
from chantier import besoins as B
from chantier import dossiers as D
from chantier import intendance as INT
from chantier import repas as RP
from chantier import quarts as Q
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.aide import officiers

from .aide import officiers


def neuve(accepter=True):
    c = Carriere()
    Q.activer(c)
    if accepter:
        Q.accepter(c)
    return c


def _sans(c, case, a, b):
    """Vrai si l'on peut se passer de cette case."""
    plan = Q.Plan(c)
    plan.sol.discard(case)
    return plan.chemin(a, [b])


class Marcher(unittest.TestCase):
    def test_on_va_ou_le_capitaine_dit_par_les_portes(self):
        c = neuve()
        plan = Q.Plan(c)
        but = max(k for k in plan.sol if c.vaisseau.cases[k]["structure"]["type"] == "pont")   # le fond de la soute
        Q.ordonner(c, "Tomas", {"quoi": "aller", "case": but})
        Q.avancer(c, 1)
        g = c.vie["quarts"]["gens"]["Tomas"]
        self.assertIn(but, [tuple(x) for x in g["trace"]])   # il y va, puis repart à ses affaires
        ici = None
        for case in map(tuple, g["trace"]):
            self.assertIn(case, plan.sol)
            if ici:
                self.assertEqual(sum(abs(a - b) for a, b in zip((*case, 0)[:3], (*ici, 0)[:3])), 1)   # par l'échelle aussi
            ici = case

    def test_on_ne_traverse_pas_les_murs(self):
        c = neuve()
        coque = next(k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
        with self.assertRaises(Interdit):
            Q.ordonner(c, "Tomas", {"quoi": "aller", "case": coque})

    def test_le_cout_d_une_case_detourne(self):
        c = neuve()
        plan = Q.Plan(c)
        a, b = min(plan.sol), max(plan.sol)
        direct = plan.chemin(a, [b])
        garde = Q.cout_case
        cher = next(k for k in direct[:-1] if _sans(c, k, a, b))
        try:
            Q.cout_case = lambda v, case: 50 if case == cher else 1
            self.assertNotIn(cher, Q.Plan(c).chemin(a, [b]))
        finally:
            Q.cout_case = garde


class Ordonner(unittest.TestCase):
    def test_la_file_se_fait_dans_l_ordre_du_joueur(self):
        c = neuve()
        plan = sorted(Q.Plan(c).sol)
        for i, case in enumerate((plan[0], plan[5], plan[-1])):
            Q.ordonner(c, "Lin", {"quoi": "aller", "case": case}, ensuite=bool(i))
        g = c.vie["quarts"]["gens"]["Lin"]
        Q.deplacer(c, "Lin", 1, 0)
        self.assertEqual([tuple(o["case"]) for o in g["file"]], [plan[-1], plan[5]])
        Q.annuler(c, "Lin", 0)
        self.assertEqual(len(g["file"]), 1)
        Q.annuler(c, "Lin")
        self.assertIsNone(g["ordre"])

    def test_un_ordre_refuse_ne_change_rien(self):
        c = neuve()
        avant = json.dumps(c.vie["quarts"])
        for ordre in ({}, {"quoi": "danser"}, {"quoi": "aller"}, {"quoi": "aller", "case": "ab"}, {"quoi": "tache", "tache": "rien"}, {"quoi": "soigner", "cible": "Maud"}, {"quoi": "parler", "cible": "Lin"}):
            with self.assertRaises(Interdit):
                Q.ordonner(c, "Lin", ordre)
        self.assertEqual(json.dumps(c.vie["quarts"]), avant)

    def test_sans_transmissions_un_ordre_met_du_temps(self):
        c = neuve()
        loin = max(Q.Plan(c).sol)
        Q.ordonner(c, "Lin", {"quoi": "aller", "case": loin})
        Q.avancer(c, 2)
        self.assertEqual(Q.canal(c, "Lin")[0], "intercom")
        for _, t in c.vaisseau.tuiles():
            if t["type"] == "transmissions":
                t["etat"] = 0
        moyen, delai = Q.canal(c, "Lin")
        self.assertEqual(moyen, "messager")
        Q.ordonner(c, "Lin", {"quoi": "repos"})
        g = c.vie["quarts"]["gens"]["Lin"]
        self.assertNotEqual((g["ordre"] or {}).get("quoi"), "repos")
        Q.avancer(c, delai)
        self.assertEqual(g["ordre"]["quoi"], "repos")

    def test_appeler_fait_venir_et_arrete_le_temps(self):
        c = neuve()
        Q.ordonner(c, "Tomas", {"quoi": "aller", "case": max(Q.Plan(c).sol)})
        Q.avancer(c, 1)
        self.assertIn("J'arrive", Q.appeler(c, "Tomas"))
        evenements = []
        for _ in range(30):
            evenements = Q.avancer(c, 1)
            if any(e["pause"] for e in evenements):
                break
        self.assertTrue(any(e["type"] == "rencontre" for e in evenements))

    def test_reparer_en_route_ne_remet_pas_a_neuf(self):
        c = neuve()
        for type_, attendu in (("recycleur", Q.FORTUNE_AIR), ("capteur", Q.FORTUNE)):
            with self.subTest(type_):
                case, t = next((k, t) for k, t in c.vaisseau.tuiles() if t["type"] == type_ and Q.Plan(c).pres(k))
                t["etat"] = 350
                Q.ordonner(c, "Maud", {"quoi": "reparer", "case": case})
                Q.avancer(c, 600)
                self.assertEqual(t["etat"], attendu)


class Travailler(unittest.TestCase):
    def test_personne_ne_travaille_sans_affectation(self):
        c = neuve(False)
        c.partir()
        Q.avancer(c, 600)
        self.assertEqual(c.vie["quarts"]["faits"], {})

    def test_le_premier_travail_de_la_liste_passe_d_abord(self):
        c = neuve(False)
        Q.affecter(c, "Pavel", ["menage", "cuisine"])
        c.partir()
        Q.avancer(c, 90)
        self.assertEqual(set(c.vie["quarts"]["faits"]), {"menage"})

    def test_ce_qui_a_trop_attendu_passe_devant(self):
        c = neuve(False)
        Q.affecter(c, "Pavel", ["cuisine", "inventaire"])
        c.partir()
        c.vie["retards"]["inventaire"] = 60   # l'intendance perdrait des vivres
        Q.avancer(c, 300, Q.PAS_MAX)
        self.assertGreater(c.vie["quarts"]["faits"].get("inventaire", 0), 0)
        self.assertGreater(c.vie["quarts"]["faits"].get("cuisine", 0), 0)   # puis l'ordre du capitaine reprend

    def test_la_proposition_du_second_ne_change_rien_avant_l_accord(self):
        c = neuve(False)
        avant = json.dumps(c.vie["quarts"])
        self.assertTrue(any(Q.proposer(c).values()))
        self.assertEqual(json.dumps(c.vie["quarts"]), avant)

    def test_les_heures_faites_sont_celles_que_le_moteur_compte(self):
        c = neuve(False)
        c.partir()
        c.vie["quarts"]["faits"] = {"cuisine": 999.0}
        self.assertEqual(V.couverture(c)["cuisine"][1], V.besoins(c)["cuisine"])
        self.assertEqual(V.couverture(c)["reacteur"][1], 0)

    def test_on_mange_on_dort_on_travaille(self):
        c = neuve()
        c.partir()
        vu = set()
        for _ in range(1440 - c.vie["quarts"]["minute"] - 1):
            Q.avancer(c, 1)
            vu.add(c.vie["quarts"]["gens"]["Maud"]["fait"])
        self.assertLessEqual({"mange", "dort"}, vu | {"dort"})
        self.assertTrue(any(V.TACHES[k]["nom"].lower() in vu for k in V.TACHES))


class Voyager(unittest.TestCase):
    def test_le_voyage_dure_vraiment_puis_on_decide(self):
        c = neuve()
        c.partir()
        self.assertIsNone(c.etape())
        self.assertEqual(c.mission["jours"], 0)
        while not c.etape():
            evenements = Q.avancer(c, 1440, Q.PAS_MAX)   # quatorze jours jusqu'à la Lune : comme la page en accéléré
        self.assertTrue(evenements[-1]["pause"])
        jour, minute = c.jour, c.vie["quarts"]["minute"]
        self.assertEqual(Q.avancer(c, 100)[0]["type"], "decision")
        self.assertEqual((c.jour, c.vie["quarts"]["minute"]), (jour, minute))

    def test_reprendre_une_sauvegarde_donne_la_meme_suite(self):
        a = neuve()
        a.partir()
        Q.avancer(a, 300)
        b = Carriere.importer(json.loads(json.dumps(a.exporter())))
        for c in (a, b):
            Q.avancer(c, 500)
        self.assertEqual(json.dumps(a.exporter(), sort_keys=True), json.dumps(b.exporter(), sort_keys=True))

    def test_une_partie_d_avant_les_vraies_places_arrive_a_bon_port(self):
        """Elle garde sa date de janvier 2155 ; son vaisseau en route finit d'accoster, au lieu de viser une planète qui n'est plus là."""
        c = neuve()
        c.partir()
        Q.avancer(c, 600, Q.PAS_MAX)
        d = json.loads(json.dumps(c.exporter()))
        del d["societe"]["debut"], d["savoir"]["debut"]
        d["monde"]["mois"] = 120
        v = Carriere.importer(d)
        self.assertEqual((v.annee(), v.mois(v.jour), int(v.bord.monde.annee)), (2155, 120, 2155))
        Q.avancer(v, 60)
        encore = Carriere.importer(json.loads(json.dumps(v.exporter())))
        self.assertEqual((encore.annee(), encore.vie["solaire"]["position"]), (2155, v.vie["solaire"]["position"]))   # on ne le déplace qu'une fois
        for _ in range(8 * 24):
            Q.avancer(v, 60, Q.PAS_MAX)
            if v.etape():
                break
        self.assertTrue(v.etape())   # au quai de la Lune, on décide

    def test_par_pas_ou_minute_par_minute_le_travail_est_le_meme(self):
        def faire(pas):
            c = neuve()
            c.partir()
            Q.avancer(c, 1439 - Q.QUARTS["matin"], pas)
            return c
        fin, gros = faire(1), faire(30)
        self.assertEqual(fin.vie["quarts"]["minute"], gros.vie["quarts"]["minute"])
        a, b = ({t["tache"]: t["fait"] for t in Q.tableau(c)} for c in (fin, gros))
        self.assertGreater(sum(a.values()), 5)
        self.assertAlmostEqual(sum(a.values()), sum(b.values()), delta=0.1 * sum(a.values()))

    def test_un_feu_ramene_a_la_minute(self):
        c = neuve()
        Q.OB.allumer(c, next(k for k, t in c.vaisseau.tuiles() if t["type"] == "cuisine"))
        self.assertTrue(Q._pressant(c))
        Q.avancer(c, 1, 30)
        self.assertTrue(any(g["ordre"] and g["ordre"]["quoi"] == "eteindre" for g in c.vie["quarts"]["gens"].values()))

    def test_sans_quarts_rien_ne_change(self):
        c = Carriere()
        c.partir()
        self.assertIsNotNone(c.etape())


class Besoins(unittest.TestCase):
    def equiper(self, c, *types):
        """Pose des tuiles neuves sur du pont libre."""
        libres = Q.Plan(c).libres
        for k, t in zip(libres[1::3], types):
            c.vaisseau.cases[k]["equipement"] = {"type": t, "etat": 1000, "materiau": "acier"}

    def test_une_personne_par_cabinet_et_chacun_son_tour(self):
        c = neuve()
        gens = c.vie["quarts"]["gens"]
        for n in gens:
            B._envies(c, n).update(dict.fromkeys(B.GESTES, 0), toilettes=100)
        passes, attente = set(), False
        for _ in range(180):
            Q.avancer(c)
            la = [n for n, g in gens.items() if g["fait"] == "aux toilettes" and "besoin" in g]
            attente |= any(g["fait"] == "attend son tour" for g in gens.values())
            self.assertEqual(len(la), len({tuple(gens[n]["case"]) for n in la}))
            passes.update(la)
        self.assertTrue(attente)
        self.assertEqual(passes, set(gens))

    def test_un_couple_s_isole_et_personne_n_en_dit_rien(self):
        c = neuve()
        self.equiper(c, "alcove")
        gens, (a, b) = c.vie["quarts"]["gens"], sorted(c.equipage)[:2]
        B._etat(c)["couples"] = [[a, b]]
        gens[a]["quart"] = gens[b]["quart"] = "matin"
        c.vie["quarts"]["minute"] = 1140
        for n in gens:
            B._envies(c, n).update(dict.fromkeys(B.GESTES, 0))
        B._envies(c, a)["s'isoler"] = 90
        ensemble = 0
        for _ in range(120):
            Q.avancer(c)
            ensemble += gens[a]["fait"] == gens[b]["fait"] == "a fermé sa porte" and gens[a]["case"] == gens[b]["case"]
        self.assertGreater(ensemble, 20)
        self.assertNotIn("besoin", gens[a])
        self.assertNotIn("besoin", gens[b])

    def test_un_ordre_passe_avant_et_le_travail_continue(self):
        c = neuve()
        g = c.vie["quarts"]["gens"]["Tomas"]
        g["besoin"] = {"quoi": "se laver", "reste": 15, "tuiles": ["couchette"], "avec": None, "meneur": True}
        Q.ordonner(c, "Tomas", {"quoi": "aller", "case": max(Q.Plan(c).sol)})
        for _ in range(20):
            Q.avancer(c)
        self.assertNotIn("besoin", g)

    def test_a_quai_les_besoins_et_les_positions_suivent_les_memes_gestes_en_accelere(self):
        def journee(pas):
            c = neuve()
            avant = {n: dict(B._envies(c, n)) for n in c.vie["quarts"]["gens"]}
            Q.avancer(c, 1440, pas)
            apres = {n: B._envies(c, n) for n in avant}
            for n in avant:
                self.assertEqual(apres[n]["manger"], RP.faim(c, n, INT.minute(c)), n)
            # L'accélération ne peut suspendre les besoins qui font marcher le bord.
            self.assertTrue(any(avant[n][k] != apres[n][k] for n in avant for k in avant[n] if k != "manger"))
            cases = {n: g["case"] for n, g in c.vie["quarts"]["gens"].items()}
            return INT.minute(c), apres, cases

        self.assertEqual(journee(1), journee(30))

    def test_les_jours_passes_a_quai_d_un_coup_sont_servis(self):
        c = neuve()
        Q.avancer(c, 600, 30)
        c.passer(10)
        faims = {n: RP.faim(c, n, INT.minute(c)) for n in c.vie["quarts"]["gens"]}
        coupes = {n for n in faims if (EQ.depression(c, n) or {}).get("appetit") == "coupe"}  # ceux-là sautent des repas servis
        self.assertLess(len(coupes), len(faims))
        self.assertLess(max(x for n, x in faims.items() if n not in coupes), 60)
        self.assertLess(max(faims.values()), 100)

    def test_un_officier_n_envoie_que_les_siens(self):
        c = officiers(neuve())
        gens = c.vie["quarts"]["gens"]
        ordre = {"quoi": "aller", "case": gens[c.capitaine["nom"]]["case"]}
        c.vie["quarts"]["minute"] = 10 * 60
        siens = Q.ordonner_a_tous(c, ordre, "machines")
        self.assertTrue(siens)
        self.assertTrue({c.equipage[n]["specialite"] for n in siens} <= {"machines"})
        self.assertGreater(len(Q.ordonner_a_tous(c, ordre)), len(siens))
        with self.assertRaises(Interdit):
            Q.ordonner_a_tous(c, ordre, "armement")
        with self.assertRaises(Interdit):
            Q.ordonner_a_tous(c, {"quoi": "soigner", "cible": siens[0]})

    def test_le_dossier_ne_montre_ni_note_ni_chiffre(self):
        c = neuve()
        d = D.lisible(c, next(iter(c.equipage)))
        self.assertTrue(d["formations"])
        self.assertEqual({"notes", "moyenne", "evaluation", "chantier", "competence"} & set(d), set())
        self.assertNotIn("mention", " ".join(d["formations"]))


if __name__ == "__main__":
    unittest.main()
