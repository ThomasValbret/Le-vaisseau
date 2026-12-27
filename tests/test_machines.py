"""Énergie, équipe, agencement et usure des moteurs ; changer de vol en route ; distances réelles."""
import json
import unittest

from chantier import contenu as C
from chantier import machines as M
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import orbites as O

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises

MARS = {"de": "Terre", "vers": "Mars"}


def cases(c, type_):
    return [p for p, t in c.vaisseau.tuiles() if t["type"] == type_]


def en_vol(c, jours=0, vers="Ceinture", choix=("fusion", "derive")):
    c.voler(*choix)
    m = {"de": "Terre", "vers": vers, "etapes": []}
    p = c.plan(m)
    c.mission = {"contenu": m, "etape": -1, "jours": 0, "duree": p["jours"], "plan": p}
    c._route(jours)
    return p


class Machines(unittest.TestCase):
    def test_chaque_moteur_a_sa_fiche(self):
        for k, t in C.TUILES.items():
            if t.keys() & {"poussee", "jet", "lateral"}:
                self.assertIn(t["source"], M.SOURCES, k)
                self.assertLessEqual({"servants", "angle", "resistance", "usure", "rayonnement"}, t.keys(), k)
                self.assertEqual("chambre" in t, t["source"] == "chambre", k)
            if t.get("source") == "reseau" and "jet" in t:  # la puissance du jet vient bien du réacteur, au rendement près
                self.assertAlmostEqual(t["jet"] * t["ejection"] / 2 / M.MW / -t["energie"], 0.6, delta=0.05, msg=k)
        for k in ("moteur_chimique", "propulseur_solide"):
            self.assertEqual(C.TUILES[k]["servants"], 0)

    def test_l_energie_vient_de_quelque_part(self):
        c = Carriere(3)
        for x in (50, 53):
            c.vaisseau.placer((x, 50), "moteur_magnetoplasma", "acier")
        seul = PR.caracteristiques(c, "magnetoplasma")
        self.assertLess(seul["energie"], 1)
        self.assertIn("énergie", " ".join(M.avis(c)))
        self.assertFalse(any("Énergie" in x for x in c.vaisseau.problemes()))  # il prend ce qui reste
        c.vaisseau.placer((60, 50), "centrale", "acier")
        self.assertEqual(PR.caracteristiques(c, "magnetoplasma")["energie"], 1)
        c.vaisseau.placer((60, 50), "pont", "acier")
        c.vaisseau.cases[60, 50]["equipement"] = None
        c.vaisseau.cases[cases(c, "reacteur")[0]]["equipement"]["etat"] = 0
        self.assertLess(PR.caracteristiques(c, "magnetoplasma")["poussee"], seul["poussee"])
        for i in range(3):
            c.vaisseau.placer((70 + 2 * i, 50), "lance_missiles", "acier")
        self.assertLessEqual(PR.caracteristiques(c, "fusion", True)["energie"], PR.caracteristiques(c, "fusion")["energie"])

    def test_une_chambre_dediee(self):
        c = Carriere(3)
        c.vaisseau.placer((50, 50), "moteur_antimatiere", "titane")
        self.assertIn("cœur à antimatière", next(p for p in PR.plans(c, MARS) if p["moteur"] == "antimatiere")["refus"])
        c.vaisseau.placer((60, 50), "coeur_antimatiere", "titane")
        self.assertGreater(PR.caracteristiques(c, "antimatiere")["poussee"], 0)

    def test_un_poste_vide_se_sent(self):
        c = Carriere(3)
        avant = PR.caracteristiques(c, "fusion")
        for p in c.equipage.values():
            if p["specialite"] == "machines":
                p["repos"] = 99
        apres = PR.caracteristiques(c, "fusion")
        self.assertLess(apres["poussee"], avant["poussee"])
        self.assertLess(apres["ejection"], avant["ejection"])
        self.assertGreater(apres["allumage"], avant["allumage"])

    def test_l_agencement(self):
        c = Carriere(3)
        v = c.vaisseau
        moteurs = sorted(cases(c, "moteur"), key=lambda p: p[1])
        self.assertEqual({M.position(v, p) for p in moteurs}, {"poupe"})
        plein = PR.caracteristiques(c, "fusion")["poussee"]
        for p in moteurs[:2]:  # il ne reste que ceux d'un bord
            v.cases[p]["equipement"]["etat"] = 0
        self.assertLess(PR.caracteristiques(c, "fusion")["poussee"], plein / 2)
        self.assertTrue(any("centrée" in x for x in M.avis(c)))
        v.placer((moteurs[-1][0] + 1, moteurs[-1][1]), "radiateur", "acier")
        self.assertTrue(any("bouche" in x for x in M.avis(c)))
        x = min(x for (x, y), d in v.cases.items() if d["structure"] and y == moteurs[0][1])
        v.placer((x - 1, moteurs[0][1]), "moteur", "acier")
        self.assertEqual(M.position(v, (x - 1, moteurs[0][1])), "proue")
        self.assertGreater(PR.caracteristiques(c, "fusion")["freinage"], 0)

    def test_tourner(self):
        c = Carriere(3)
        avant = M.retournement(c.vaisseau, 800)
        c.vaisseau.placer((50, 50), "tuyeres_liquides", "acier")
        self.assertLess(M.retournement(c.vaisseau, 800), avant)

    def test_un_reservoir_creve(self):
        v = Carriere(3).vaisseau
        v.placer((50, 50), "reservoir_liquide", "acier")
        v.placer((51, 50), "reservoir_liquide", "acier")
        v.placer((52, 50), "atelier", "acier")
        self.assertEqual(M.exploser(v, [(50, 50)]), 0)
        v.cases[50, 50]["equipement"]["etat"] = 500
        v.cases[51, 50]["equipement"]["etat"] = 700
        self.assertEqual(M.exploser(v, [(50, 50)]), 2)
        self.assertLess(v.cases[52, 50]["equipement"]["etat"], 1000)


class EnRoute(unittest.TestCase):
    def test_la_vitesse_acquise_ne_s_efface_pas(self):
        c = Carriere(3)
        p = en_vol(c, 20)
        avant = PR.situer(c.mission["plan"], PR.instant(c))
        carburant = PR.reste(c)["fusion"]
        q = c.virer("fusion", "continue")
        apres = PR.situer(q, PR.instant(c))
        self.assertAlmostEqual(apres["vitesse"], avant["vitesse"], delta=2)
        self.assertAlmostEqual(apres["reste"], avant["reste"], delta=0.03)
        self.assertAlmostEqual(PR.reste(c)["fusion"], carburant, delta=0.3)
        self.assertLess(q["jours"], p["jours"])
        self.assertEqual(c.mission["duree"], q["jours"])
        self.assertAlmostEqual(sum(x["jours"] for x in PR.phases(q)), q["jours"], places=3)
        c._route(5)
        self.assertLess(PR.reste(c)["fusion"], carburant)
        json.dumps(c.mission["plan"])
        self.assertIn("km/s", executer(c, "vol")[1])

    def test_trop_tard_pour_freiner(self):
        c = Carriere(3)
        p = en_vol(c)
        c.vaisseau.placer((50, 50), "moteur_magnetoplasma", "acier")
        c.mission["jours"] = round(p["jours"] * 0.7)
        with self.assertRaisesRegex(Interdit, "trop tard"):
            c.virer("magnetoplasma", "continue")
        with self.assertRaises(Interdit):
            c.virer("photonique", "continue")

    def test_le_carburant_et_l_emetteur_comptent(self):
        c = Carriere(3)
        en_vol(c, 25)
        c.vaisseau.placer((50, 50), "voile_laser", "acier")
        self.assertIn("hors de portée", next(s for s in PR.suites(c) if s["moteur"] == "voile_laser")["refus"])
        c.mission["brule"] = {"fusion": 55}
        self.assertTrue(all("ergols" in s["refus"] for s in PR.suites(c) if s["moteur"] == "fusion" and s["allure"] == "continue"))

    def test_une_panne_retarde_l_arrivee(self):
        for jour, perdus in ((20, 2), (45, 3), (20, 4)):
            c = Carriere(3)
            p = en_vol(c, jour)
            for q in cases(c, "moteur")[:perdus]:
                c.vaisseau.cases[q]["equipement"]["etat"] = 0
            c._route(1)
            self.assertGreaterEqual(c.mission["duree"], p["jours"], (jour, perdus))
            self.assertTrue(any("poussée en moins" in t for _, t in c.journal))
            c._route(max(0, c.mission["duree"] - c.mission["jours"]))
            self.assertGreaterEqual(c.mission["jours"], p["jours"])

    def test_le_jeu_en_tuiles_suit_la_nouvelle_duree(self):
        c = Carriere(3)
        p = en_vol(c, 20)
        c.vie["quarts"] = {"voyage": {"jours": p["jours"] - 20, "fini": True}}
        q = c.virer("fusion", "continue")
        self.assertEqual(c.vie["quarts"]["voyage"]["jours"], q["jours"] - 20)

    def test_les_avancees_theoriques(self):
        c = Carriere(3)
        v = c.vaisseau
        avant, cote = PR.caracteristiques(c, "fusion"), PR.translation(c)
        self.assertEqual(avant["freinage"], 0)
        v.effets.update({"agencement.inversion": 0.5, "agencement.relais_direct": 1, "agencement.orientable": 1})
        apres = PR.caracteristiques(c, "fusion")
        self.assertEqual(apres["freinage"], apres["poussee"])
        self.assertEqual(apres["allumage"], 0)
        self.assertGreater(PR.translation(c), cote)
        self.assertEqual(M.equilibre(v, [((5, 0), 10)]), 1)

    def test_deux_moteurs_ensemble(self):
        c = Carriere(3)
        for x, t in enumerate(("moteur_chimique", "reservoir_liquide", "moteur_hall", "reservoir_gaz")):
            c.vaisseau.placer((50 + 3 * x, 50), t, "acier")
        seul = PR.utile(c, 0.05, False)[0]
        c.vaisseau.effets["agencement.ensemble"] = 1
        self.assertGreater(PR.utile(c, 0.05, False)[0], seul)

    def test_les_technologies_touchent_chaque_champ(self):
        c = Carriere(3)
        avant = M.equipe(c, {"moteur"})[0]
        c.vaisseau.effets["moteur.servants"] = -50
        self.assertAlmostEqual(M.equipe(c, {"moteur"})[0], avant / 2)

    def test_les_moteurs_s_usent(self):
        c = Carriere(3)
        en_vol(c, 40, choix=("fusion", "continue"))
        etats = [c.vaisseau.cases[p]["equipement"]["etat"] for p in cases(c, "moteur")]
        self.assertGreater(min(etats), 980)
        self.assertLess(sum(etats), 1000 * len(etats))


class Distances(unittest.TestCase):
    def test_la_date_change_le_voyage(self):
        c = Carriere(3)
        c.vaisseau.placer((60, 60), "soute", "acier")
        ua = []
        for jour in range(1, 800, 50):
            c.jour = jour
            ua.append(c.plan(MARS)["ua"])
        self.assertLess(min(ua), 0.8)
        self.assertGreater(max(ua), 2)
        c.jour = 1
        self.assertLess(c.plan({"de": "Terre", "vers": "Lune"})["ua"], 0.01)  # la Lune suit la Terre : on ne court pas après elle
        self.assertEqual(PR.prochain_depart(c, MARS), 0)  # la fusion part n'importe quand
        self.assertTrue(20 < PR.meilleur_depart(c, MARS) < 150)  # la partie commence quand la route de Mars vient de s'ouvrir
        self.assertEqual(c.jour, 1)

    def test_la_position_avance_toujours(self):
        c = Carriere(3)
        for p in PR.plans(c, MARS):
            faits = [PR.situer(p, p["jours"] * i / 20)["fait"] for i in range(21)]
            self.assertEqual(faits, sorted(faits))
            self.assertAlmostEqual(faits[-1], 1, places=6)
