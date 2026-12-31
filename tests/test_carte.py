import json
import unittest
from math import atan2, cos, degrees, dist, hypot, pi, radians, sin
from time import perf_counter

from chantier import carte as CA
from chantier import histoire as H
from chantier.carriere import Carriere
from chantier.interface import executer
from societe import catalogue as K
from societe import habitats as B
from societe import ephemerides as E
from societe import navires as N
from societe import orbites as R
from societe.systeme import generer


class Orbites(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("carte")
        self.s = self.c.societe

    def test_les_ports_sont_ou_le_reste_du_monde_les_croit(self):
        for mois in (120, 133.4):
            for a, b in (("Terre", "Mars"), ("Vénus", "Ceinture"), ("Terre", "Lune")):
                self.assertAlmostEqual(R.distance(self.s, a, b, mois), K.distance(a, b, mois), places=2)
        self.assertEqual(R.distance(self.s, "Mars", "Mars", 120), 0)

    def test_la_route_dessinee_est_celle_que_l_on_suit(self):
        for n in N.en_route(self.s, R.mois_du_jour(self.s, self.c.jour))[:20]:
            for derive in (0, 0.6, 1):
                route = {**n, "derive": derive}
                points = R.dessiner(route, 8)
                self.assertEqual(len(points), 9)
                for i, p in enumerate(points):
                    self.assertLess(dist(p, R.suivre(route, n["depart"] + i * (n["arrivee"] - n["depart"]) / 8)), 2e-4)

    def test_chaque_astre_garde_son_orbite(self):
        corps = generer(self.s["graine"])
        for k, x in corps.items():
            o, autour = R.orbite(x), R.parent(k)
            for mois in (0, 120.5, 997):
                p = R.position(self.s, k, mois)
                r = dist(p, R.position(self.s, autour, mois)) if autour else hypot(*p)
                self.assertLessEqual(o["a"] * (1 - o["e"]) * 0.999, r, k)
                self.assertGreaterEqual(o["a"] * (1 + o["e"]) * 1.001, r, k)
        self.assertTrue(all(corps[k].genre == "lune" for k in R.LUNES))
        self.assertEqual(set(R.LUNES), {k for k, x in corps.items() if x.genre == "lune"})
        self.assertLess(set(E.ORBITES), set(corps))

    def test_les_astres_sont_a_leur_vraie_place(self):
        """Des rendez-vous que tout le monde a vus dans le ciel, et la place de la Terre et de Mars en 2155, retrouvée par un autre calcul."""
        def vu(jour, a, b, depuis="soleil"):
            mois = E.mois(jour)
            p, q = (R.position(self.s, x, mois) for x in (a, b))
            o = (0, 0, 0) if depuis == "soleil" else R.position(self.s, depuis, mois)
            return abs((degrees(atan2(p[1] - o[1], p[0] - o[0]) - atan2(q[1] - o[1], q[0] - o[0])) + 180) % 360 - 180)
        self.assertLess(vu(2456084.56, "venus", "terre"), 0.5)  # Vénus passe devant le Soleil, 6 juin 2012
        self.assertLess(vu(2458326.7, "mars", "terre"), 0.5)  # Mars à l'opposé du Soleil, 27 juillet 2018
        self.assertLess(vu(2459205.2, "jupiter", "saturne", "terre"), 1)  # Jupiter et Saturne côte à côte, 21 décembre 2020
        lune, terre = (R.position(self.s, x, E.mois(2457987.27)) for x in ("lune", "terre"))
        self.assertLess(sum(a * b for a, b in zip(terre, (x - y for x, y in zip(lune, terre)))) / hypot(*terre) / dist(lune, terre), -0.98)  # éclipse de Soleil, 21 août 2017
        mois = E.mois(2508158)  # 1er janvier 2155
        for k, degres in {"terre": 98.6, "mars": 144.9}.items():
            x, y, _ = R.position(self.s, k, mois)
            self.assertAlmostEqual(degrees(atan2(y, x)), degres, delta=0.2)

    def test_les_orbites_sont_inclinees(self):
        corps = generer(self.s["graine"])
        for k, degres in {"terre": 0, "mars": 1.85, "ceres": 10.59, "pallas": 34.8, "pluton": 17.16}.items():
            o = R.orbite(corps[k])
            self.assertAlmostEqual(o["i"], radians(degres), places=2)
            hauteurs, bouts = zip(*((p[2], hypot(*p)) for p in (R.position(self.s, k, 12 * o["periode"] * j / 200) for j in range(200))))
            self.assertAlmostEqual(max(abs(z) / r for z, r in zip(hauteurs, bouts)), sin(radians(degres)), places=2)  # une moitié au nord, l'autre au sud
        self.assertTrue(all(0 <= R.orbite(x)["i"] <= pi for x in corps.values()))

    def test_les_elements_suffisent_a_retrouver_la_place(self):
        """L'écran trace les orbites avec ces nombres : ils doivent dire la même chose que position()."""
        corps = generer(self.s["graine"])
        for k in ("mars", "pallas", "eris", "io", "triton"):
            o, p = R.orbite(corps[k]), R.position(self.s, k, 133.3)
            if R.parent(k):
                p = [a - b for a, b in zip(p, R.position(self.s, R.parent(k), 133.3))]
            normale = sin(o["i"]) * sin(o["noeud"]), -sin(o["i"]) * cos(o["noeud"]), cos(o["i"])
            self.assertAlmostEqual(sum(a * b for a, b in zip(p, normale)) / hypot(*p), 0, places=6)
            axe = E.incliner(cos(o["angle"]), sin(o["angle"]), o["i"], o["noeud"])
            v = sum(a * b for a, b in zip(p, axe)) / hypot(*p)
            self.assertAlmostEqual(hypot(*p), o["a"] * (1 - o["e"] ** 2) / (1 + o["e"] * v), places=5)

    def test_la_carte_a_trois_axes(self):
        x = CA.carte(self.c)
        for y in (*x["astres"], *x["habitats"], *x["ports"], *x["navires"], x["bord"]):
            self.assertIn("z", y)
        self.assertTrue(all(len(p) == 3 for n in x["navires"] for p in n["trace"]))
        self.assertGreater(max(abs(y["z"]) for y in x["astres"]), 1)
        droit, courbe = R.tracer((1, 0, 0.2), (-1, 0, -0.2))
        self.assertGreater(droit, 2.03)
        self.assertGreater(min(hypot(*R.sur(courbe, i / 40)) for i in range(41)), 0.27)

    def test_une_route_d_avant_n_a_que_deux_axes(self):
        n = {"trace": [[1, 0], [1, 1], [0, 1]], "elans": [[0, 0.1], [0.1, 0]], "depart": 120, "arrivee": 122}
        self.assertEqual(len(R.suivre(n, 121)), 3)
        self.assertEqual({p[2] for p in R.dessiner(n)}, {0})

    def test_rien_ne_saute_d_un_jour_a_l_autre(self):
        for k in generer(self.s["graine"]):
            a, b, d = (R.position(self.s, k, R.mois_du_jour(self.s, j)) for j in (30, 31, 30.999999))
            self.assertLess(dist(b, d), 1e-5, k)
            self.assertLess(dist(a, b), 0.06, k)
        self.assertAlmostEqual(R.jour_du_mois(self.s, R.mois_du_jour(self.s, 77.25)), 77.25)

    def test_le_rendez_vous_tombe_juste(self):
        for mois in range(120, 150, 3):
            for de, vers in (("Terre", "Mars"), ("Mars", "Vénus"), ("Terre", "Ceinture"), ("Lune", "titan")):
                v = R.rendez_vous(self.s, de, vers, mois, K.jours)
                self.assertLess(dist(v["trace"][2], R.position(self.s, vers, v["arrivee"])), 0.005)
                self.assertAlmostEqual(v["jours"], K.jours(v["ua"]), delta=0.1)
                self.assertGreater(min(hypot(*R.sur(v["trace"], i / 40)) for i in range(41)), 0.27)
        v = R.rendez_vous(self.s, "Terre", "Mars", 120, lambda ua: None)
        self.assertEqual((v["jours"], v["arrivee"]), (None, None))
        self.assertAlmostEqual(v["ua"], R.distance(self.s, "Terre", "Mars", 120))

    def test_on_accelere_puis_on_freine(self):
        for derive in (0, 0.5, 0.9, 1):
            v = [R.avancee(i / 20, derive) for i in range(21)]
            self.assertEqual(v, sorted(v))
            self.assertAlmostEqual(v[0], 0)
            self.assertAlmostEqual(v[10], 0.5)
            self.assertAlmostEqual(v[20], 1)
        self.assertLess(R.avancee(0.1), 0.03)


class Carte(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("carte")
        self.s = self.c.societe

    def _vus(self):
        """Notre navire tel qu'on le voit, sans les navettes et les rondes des lignes courtes."""
        return [n for n in CA.carte(self.c)["navires"] if n["id"] == "x"]

    def _navire(self, **plus):
        n = {"id": "x", "nom": "X", "genre": "cargo", "proprio": next(iter(self.s["orgs"])), "de": "Mars", "vers": "Ceinture", "depart": H.MOIS_DE_DEPART - 1.0, "arrivee": H.MOIS_DE_DEPART + 2.0, "charge": None, "clandestin": False}
        n |= plus
        n["trace"] = [list(p) for p in R.tracer(R.position(self.s, n["de"], n["depart"]), R.position(self.s, n["vers"], n["arrivee"]))[1]]
        n["elans"] = [R.vitesse(self.s, n["de"], n["depart"]), R.vitesse(self.s, n["vers"], n["arrivee"])]
        self.s["navires"] = [n]
        return n

    def test_elle_ne_change_rien_et_se_transmet(self):
        avant = json.dumps(self.c.exporter())
        x = CA.carte(self.c, 0.5)
        CA.ecran(self.c)
        self.assertEqual(json.loads(json.dumps(x)), json.loads(json.dumps(CA.carte(self.c, 0.5))))
        self.assertEqual(avant, json.dumps(self.c.exporter()))
        debut = perf_counter()
        for i in range(10):
            CA.carte(self.c, i)
        self.assertLess(perf_counter() - debut, 0.5)
        self.assertIn("NAVIRES CONNUS", executer(self.c, "carte")[1])

    def test_les_secrets_n_y_sont_pas(self):
        k = next(iter(self.s["habitats"]))
        self.s["habitats"][k]["secret"] = True
        self.assertNotIn(k, [h["id"] for h in CA.carte(self.c)["habitats"]])
        self.assertEqual(len(CA.carte(self.c)["habitats"]), len(B.escales(self.s)))
        for a in CA.carte(self.c)["astres"]:
            self.assertEqual(a["gisements"], self.s["astres"][a["id"]]["annonce"])

    def test_une_patrouille_ne_se_montre_que_de_pres(self):
        n = self._navire(genre="patrouille")
        self.assertEqual(self._vus(), [])
        self.c.contacts[n["proprio"]] = 40
        self.assertEqual(self._vus(), [])
        n["trace"], n["elans"] = [list(R.position(self.s, "Terre", H.MOIS_DE_DEPART))] * 3, [[0, 0, 0], [0, 0, 0]]
        self.assertEqual((self._vus()[0]["vu"], self._vus()[0]["genre"]), ("capteurs", "inconnu"))

    def test_un_contrebandier_ment(self):
        n = self._navire(clandestin=True, annonce="Vénus")
        vu = self._vus()[0]
        self.assertEqual((vu["vers"], vu["douteux"], vu["vu"]), ("Vénus", False, "transpondeur"))
        self.assertNotIn("clandestin", vu)
        n["trace"], n["elans"] = [list(R.position(self.s, "Terre", H.MOIS_DE_DEPART))] * 3, [[0, 0, 0], [0, 0, 0]]
        vu = self._vus()[0]
        self.assertEqual((vu["vers"], vu["douteux"], vu["vu"]), ("Vénus", True, "capteurs"))
        self.assertIn("écart au trajet annoncé", CA.ecran(self.c))

    def test_franchise_privee_sans_effet_sur_le_transpondeur_affiche(self):
        n = self._navire()
        avant = self._vus()
        self.assertEqual(avant[0]["vu"], "transpondeur")
        pays = self.s["orgs"][n["proprio"]]
        pays["franchise"] = 0 if pays["franchise"] else 100
        self.assertEqual(self._vus(), avant)

    def test_le_monde_reste_peuple_de_navires(self):
        self.assertGreater(len(N.en_route(self.s, H.MOIS_DE_DEPART)), 15)
        self.c.passer(200)
        mois = self.c.monde["mois"]
        self.assertTrue(10 < len(self.s["navires"]) < 400)
        self.assertTrue(all(n["arrivee"] > mois for n in self.s["navires"]))
        self.assertEqual(len({n["id"] for n in self.s["navires"]}), len(self.s["navires"]))
        genres = {n["genre"] for n in self.s["navires"]}
        self.assertLess({"cargo", "passagers"}, genres | {"exil"})

    def _suivre(self, contenu, duree=40):
        self.c.mission = {"contenu": {"titre": "?", "etapes": [], **contenu}, "etape": 0, "duree": duree, "jours": 0, "plan": {"derive": 0.5}}
        debut, points = self.c.jour, []
        for j in range(duree + 1):
            self.c.jour, self.c.mission["jours"] = debut + j, j
            points += [CA.notre_position(self.c, d / 4) for d in range(4)]
        fin = R.position(self.s, contenu["vers"], R.mois_du_jour(self.s, debut + duree))
        self.assertLess(dist(points[0], R.position(self.s, contenu["de"], R.mois_du_jour(self.s, debut))), 1e-9)
        self.assertLess(dist(points[4 * duree], fin), 1e-9)
        return points

    def test_notre_vaisseau_va_d_un_port_a_l_autre(self):
        points = self._suivre({"de": "Terre", "vers": "Mars"})
        self.assertLess(max(dist(a, b) for a, b in zip(points, points[1:])), 0.03)
        self.assertAlmostEqual(dist(points[0], points[1]) * 4 * CA.KM_S, 30, delta=4)  # on quitte la Terre à la vitesse de la Terre
        b = CA.carte(self.c)["bord"]
        self.assertEqual((b["port"], b["de"], b["vers"], len(b["trace"])), (None, "Terre", "Mars", 25))

    def test_une_etape_et_une_escorte(self):
        h = next(h for h in B.escales(self.s) if h["region"] == "Mars")
        self._suivre({"de": "Terre", "vers": "Vénus", "etape": {"id": h["id"], "nom": h["nom"]}, "troncons": [1.0, 1.5]})
        self.assertEqual(len(CA.route(self.c)), 2)
        points = self._suivre({"de": "Terre", "vers": "Terre", "ua": 30})
        self.assertAlmostEqual(max(hypot(*p) for p in points), 31, delta=1)

    def test_a_quai_on_suit_son_port(self):
        b = CA.carte(self.c)["bord"]
        self.assertEqual((b["port"], b["trace"]), ("Terre", []))
        self.assertAlmostEqual(b["vitesse"], 30, delta=1)
        self.assertTrue(CA.carte(self.c)["date"].endswith(H.date(H.MOIS_DE_DEPART)))


if __name__ == "__main__":
    unittest.main()
