"""Les étapes que le commandant ordonne, et les routes que l'on établit pour y passer. Voir navigation.py."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import navigation as NAV
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.spatial3d import norme, sub
from chantier.vaisseau import Interdit
from societe import sillages as SI
from tests.aide import officiers, quitter_la_planete

JOUR = 86400.0


def vers(cas, lieu, **plus):
    """Une partie qui attend à la Lune un ordre pour ce port."""
    c = officiers(Carriere("a"))
    c.lieu = "Lune"
    m = {**c.mission_suivante(), "de": "Lune", "vers": lieu, "etapes": [], **plus}
    quoi = patch.object(type(c), "mission_suivante", lambda _: m)
    quoi.start()
    cas.addCleanup(quoi.stop)
    return c


class Auteur(unittest.TestCase):
    def test_l_officier_d_abord_puis_le_commandant_et_son_pilote(self):
        c = officiers(Carriere("a"))
        nom, finesse = NAV.auteur(c)
        self.assertIn("Solène, officier de navigation", nom)
        c.postes["navigation"] = None
        nom, moins = NAV.auteur(c)
        self.assertIn("avec Solène au pilotage et l'IA de bord", nom)
        self.assertLessEqual(moins, finesse)
        c.equipage.pop("Solène")
        self.assertIn("seul avec l'IA de bord", NAV.auteur(c)[0])


class Ordres(unittest.TestCase):
    def setUp(self):
        self.c = officiers(Carriere("a"))

    def test_une_etape_se_donne_par_son_astre_ou_par_un_point(self):
        c = self.c
        NAV.commande(c, ["etape", "Vénus", "jours", "10"])
        NAV.commande(c, ["etape", "1,2", "200", "-0,05"])
        a, b = NAV.ordres(c)
        self.assertEqual((a["astre"], a["jours"]), ("venus", 10))
        self.assertGreaterEqual(a["loin"], 6e8)   # là où l'attraction de Vénus cède à celle du Soleil
        self.assertAlmostEqual(norme(b["place"][:2]) / TF.UA, 1.2)
        self.assertAlmostEqual(b["place"][2] / TF.UA, -0.05)
        NAV.commande(c, ["retirer", "1"])
        self.assertEqual(NAV.ordres(c), [b])
        NAV.commande(c, ["effacer"])
        self.assertEqual(NAV.ordres(c), [])

    def test_ce_qui_n_a_pas_de_sens_se_refuse(self):
        for mots in (["Vénus", "1000"], ["Lune"], ["Atlantide"], ["0,1", "0"], ["1", "x"], ["1", "nan"], ["1", "0", "jours", "900"], ["1"]):
            with self.assertRaises(Interdit, msg=mots):
                NAV.commande(self.c, ["etape", *mots])
        for _ in range(NAV.ETAPES_MAX):
            NAV.ordonner(self.c, NAV.point(1.1, 30))
        with self.assertRaises(Interdit):
            NAV.ordonner(self.c, NAV.point(1.1, 30))

    def test_les_etapes_ne_changent_pas_les_ordres_recus(self):
        """La route est l'affaire du commandant : l'ONU propose toujours la même mission."""
        avant = self.c.mission_suivante()
        NAV.ordonner(self.c, NAV.point(3, 180))
        self.assertEqual(self.c.mission_suivante(), avant)

    def test_une_route_impossible_se_dit_et_ne_part_pas(self):
        c = self.c
        NAV.ordonner(c, NAV.point(3, 180))
        p = c.plan(c.mission_suivante())
        self.assertIn("par les étapes ordonnées", p["refus"])
        self.assertGreater(p["jours"], 0)
        self.assertTrue(all(x["refus"] for x in NAV.vue(c)["routes"]))
        with self.assertRaises(Interdit):
            c.partir()
        NAV.effacer(c)
        self.assertIsNone(c.plan(c.mission_suivante())["refus"])


class Calcul(unittest.TestCase):
    """La Parole telle qu'elle est, vers Mars, par un point choisi."""

    def setUp(self):
        self.c = vers(self, "Mars")
        self.droit = PR.plan(self.c, self.c.mission_suivante())
        NAV.ordonner(self.c, NAV.point(1.2, 200))
        self.p = self.c.plan(self.c.mission_suivante())

    def test_la_route_passe_par_le_point(self):
        p = self.p
        self.assertIsNone(p["refus"])
        (e,) = p["etapes"]
        self.assertLess(norme(sub(tuple(e["position"]), tuple(NAV.ordres(self.c)[0]["place"]))), 0.01 * TF.UA)
        self.assertTrue(0 < e["quand"] < p["jours"] * JOUR)
        self.assertLess(e["quand"], e["ensuite"])

    def test_durees_et_gaz_restent_dans_les_reserves(self):
        p = self.p
        self.assertLessEqual(p["jours"], self.c.autonomie(self.c.mission_suivante()))
        self.assertLessEqual(p["tonnes"]["gaz"], PR.caracteristiques(self.c, p["moteur"])["tonnes"])
        self.assertNotEqual(p["jours"], self.droit["jours"])

    def test_les_zones_defendues_se_montrent_sans_rien_interdire(self):
        c, m = self.c, self.c.mission_suivante()
        c.societe["sillages"] = {"interdit": {z: {"depuis": 2100, "cause": None} for z in (*SI.MONDES, SI.ENTRE)}, "derogation": None}
        self.assertEqual(NAV.proscrit(c, m, self.p), "")   # le plasma n'a rien d'une explosion
        p = {**self.p, "moteur": "explosions"}
        self.assertIn("PROSCRIT", NAV.proscrit(c, m, p))
        loin = [{**e, "position": list(B3._port(c, "Terre", c.jour + e["quand"] / JOUR)[0])} for e in p["etapes"]]
        self.assertNotIn("Terre", NAV.proscrit(c, m, p))
        self.assertIn("Terre", NAV.proscrit(c, m, {**p, "etapes": loin}))

    def test_la_page_et_la_carte_la_montrent(self):
        x = NAV.vue(self.c)
        self.assertEqual(len(x["etapes"]), 1)
        self.assertEqual(sum(r["choisie"] for r in x["routes"]), 1)
        self.assertTrue(x["routes"][0]["passages"])
        (r,) = NAV.reperes(self.c)
        self.assertAlmostEqual((r["x"] ** 2 + r["y"] ** 2) ** 0.5, 1.2, delta=0.02)
        json.dumps(x)
        self.assertIn("jour", NAV.ecran(self.c))
        self.assertIn("écran route", executer(self.c, "vol")[1])

    def test_prendre_une_route_puis_partir(self):
        c = self.c
        cle = next(r["cle"] for r in NAV.vue(c)["routes"] if not r["refus"])
        NAV.commande(c, ["prendre", *cle.split()])
        Q.activer(c)
        c.partir()
        self.assertEqual(f"{c.mission['plan']['moteur']} {c.mission['plan']['allure']}", cle)
        self.assertEqual(NAV.reperes(c)[0]["nom"], NAV.ordres(c)[0]["nom"])
        self.assertEqual(Carriere.importer(json.loads(json.dumps(c.exporter()))).vie["route"], json.loads(json.dumps(c.vie["route"])))


class MoteurFort(unittest.TestCase):
    """Un moteur cent fois plus fort : chaque tronçon se fait en deux poussées, et l'on peut enchaîner les étapes."""

    def setUp(self):
        self.c, vraies = vers(self, "Mars"), PR.caracteristiques
        quoi = patch.object(PR, "caracteristiques", lambda *a, **k: (x := vraies(*a, **k)) | {"poussee": x["poussee"] * 100})
        quoi.start()
        self.addCleanup(quoi.stop)

    def test_deux_etapes_et_un_sejour(self):
        c = self.c
        NAV.ordonner(c, NAV.pres(c, "Terre", 2.5e6, 5))
        NAV.ordonner(c, NAV.point(1.2, 200))
        p = c.plan(c.mission_suivante())
        self.assertIsNone(p["refus"])
        a, b = p["etapes"]
        self.assertEqual((a["sejour"], b["sejour"]), (5, 0))
        self.assertLess(a["quand"] + 5 * JOUR, b["quand"])
        self.assertIn("séjour", [x["nom"] for t in p["vol"] for x in t["phases"]])
        terre = B3._port(c, "Terre", c.jour + a["quand"] / JOUR)[1]   # à l'arrêt, on accompagne la planète
        self.assertLess(norme(sub(tuple(a["vitesse"]), tuple(terre))), 300)
        self.assertGreater(a["apres"], b["apres"])


class EnVol(unittest.TestCase):
    """Le pilote reçoit ses étapes, et l'on peut encore en changer en route."""

    @classmethod
    def setUpClass(cls):
        c = vers(SimpleNamespace(addCleanup=cls.addClassCleanup), "Mars")
        Q.activer(c)
        c.partir()
        B3.ouvrir(c)
        quitter_la_planete(c)
        B3.avancer(c, 1440)
        cls.parti = json.dumps(c.exporter())

    def setUp(self):
        self.c = Carriere.importer(json.loads(self.parti))
        B3.ouvrir(self.c)

    def test_une_etape_ordonnee_en_vol_puis_oubliee(self):
        c = self.c
        NAV.ordonner(c, NAV.point(1.2, 200))
        self.assertNotIn("passage", c.vie["solaire"])   # rien ne change tant que l'on n'a pas choisi
        x = NAV.vue(c)
        cle = next(r["cle"] for r in x["routes"] if not r["refus"])
        NAV.prendre(c, cle)
        self.assertTrue(NAV.vue(c)["prise"])
        B3.avancer(c, 60)
        s = c.vie["solaire"]
        self.assertTrue(s["passage"]["etape"])
        self.assertNotIn("engager", s)
        self.assertAlmostEqual(s["arrivee"], s["passage"]["quand"], delta=20 * JOUR)
        NAV.effacer(c)
        self.assertEqual(NAV.ordres(c), [])
        self.assertNotIn("passage", c.vie["solaire"])

    def test_un_moteur_affaibli_se_compte_tel_qu_il_est(self):
        """Des réacteurs mal entretenus : la route établie en vol ne compte pas sur la poussée de la fiche."""
        c = self.c
        plein = NAV.droit(c, c.mission["contenu"])
        for _, t in c.vaisseau.tuiles():
            if "reacteur" in t["type"]:
                t["etat"] = 600
        B3.avancer(c, 30)   # le temps que les machines ressentent le manque de courant
        p = NAV.droit(c, c.mission["contenu"])
        self.assertLess(p["acceleration"], 0.9 * plein["acceleration"])   # un jet plus lent rattrape une partie de la poussée perdue
        self.assertGreater(p["jours"], plein["jours"])

    def test_pres_d_une_planete_on_ne_change_pas_de_route(self):
        self.c.vie["solaire"]["plongee"] = {"lieu": "Mars"}
        with self.assertRaises(Interdit):
            NAV.ordonner(self.c, NAV.point(1.2, 200))


if __name__ == "__main__":
    unittest.main()
