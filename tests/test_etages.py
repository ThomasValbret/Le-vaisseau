"""Les vaisseaux à plusieurs étages : la coque, la circulation, la pesanteur, les montages."""
import json
import unittest

from chantier import acceleration as AC
from chantier import contenu as C
from chantier import flotte as F
from chantier import machines as MA
from chantier import pesanteur as PS
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit, Vaisseau, etage
from vaisseau.abordage import Abordage
from vaisseau.campagne import _frapper

from .aide import ancien_vaisseau, chantier_libre


def a_bord(modele):
    c = Carriere(3)
    c.vaisseau, c.modele = F.composer(modele), modele
    c._actualiser()
    return c


class Coques(unittest.TestCase):
    def test_une_tour_tient_l_air_et_se_parcourt(self):
        v = F.composer("aviso")
        self.assertGreater(v.niveaux(), 2)
        self.assertEqual(v.axe, [0, 0, 1])
        self.assertEqual((v.inaccessibles(), [e for _, e in v.compartiments() if not e]), (set(), []))
        self.assertEqual(len(Q.Plan(a_bord("aviso")).ilot(next(iter(Q.Plan(a_bord("aviso")).sol)))), len(Q.Plan(a_bord("aviso")).sol))

    def test_une_coque_couchee_reste_sur_un_etage(self):
        v = F.composer("cargo")
        self.assertEqual((v.niveaux(), v.axe, v.tambours), (1, [-1, 0, 0], []))

    def test_une_ancienne_partie_garde_son_vaisseau(self):
        ancien_vaisseau(self)
        d = Vaisseau.depart().exporter()
        self.assertEqual((d["etages"], d["axe"]), (1, [-1, 0, 0]))
        self.assertFalse(any("z" in t for t in d["tuiles"]))
        c = Carriere(3)
        self.assertEqual(Carriere.importer(json.loads(json.dumps(c.exporter()))).vaisseau.exporter(), d)

    def test_chaque_echelle_montre_ou_elle_debouche(self):
        vus = 0
        for v in (Carriere(3).vaisseau, *(F.composer(m) for m in F.MODELES)):
            tuiles = [t for t in v.exporter()["tuiles"] if t["couche"] == "structure"]
            echelles = {(t["x"], t["y"], t.get("z", 0) + 1) for t in tuiles if t["type"] == "echelle"}
            self.assertEqual({(t["x"], t["y"], t.get("z", 0)) for t in tuiles if t.get("trappe")}, echelles)
            self.assertFalse([c for c in echelles if v.cases[c]["equipement"]])   # rien ne la cache
            vus += bool(echelles)
        self.assertGreater(vus, 25)

    def test_les_etages_se_gardent_dans_la_sauvegarde(self):
        v = F.composer("ishtar")
        self.assertTrue(v.tambours)
        d = json.loads(json.dumps(v.exporter()))
        self.assertEqual(Vaisseau.importer(d).exporter(), v.exporter())

    def test_sans_tuyere_orientable_il_faut_des_retrofusees(self):
        v = F.composer("cargo")
        o = MA.orientation(v)
        self.assertTrue(o["retrofusees"])
        self.assertEqual({t["angle_max"] for t in o["tuyeres"]}, {0.0})
        for c, t in list(v.tuiles()):
            if "lateral" in C.TUILES[t["type"]]:
                v.retirer(c)
        self.assertEqual(MA.retournement(v, 100), float("inf"))
        c = a_bord("cargo")
        c.vaisseau = v
        self.assertIn("Tuyères fixes", " ".join(MA.avis(c)))


class Pesanteur(unittest.TestCase):
    def test_le_tambour_pese_et_se_replie_sous_poussee(self):
        v = F.composer("ishtar")
        t = v.tambours[0]
        case = (5, 5, t["etages"][0])
        self.assertEqual(PS.regime(v, case, 0), "tambour")
        self.assertAlmostEqual(PS.bas(v, case, 0)[2], -t["g"])
        self.assertEqual(PS.regime(v, case, 0.3), "poussee")
        self.assertEqual(PS.regime(v, case, 2), "forte")
        PS.regler(v, 0)
        self.assertEqual(PS.regime(v, case, 0), "apesanteur")
        self.assertIsNone(PS.bas(v, case, 0))

    def test_le_capitaine_regle_la_rotation(self):
        c = a_bord("ishtar")
        self.assertIn("arrêté", executer(c, "pesanteur 0")[1])
        self.assertIn("tours par minute", executer(c, "pesanteur 3")[1])
        self.assertIn("De 0 à 4", executer(c, "pesanteur 9")[1])

    def test_flotter_longtemps_affaiblit(self):
        c = a_bord("cargo")
        nom = next(iter(c.equipage))
        avant = AC.constitution(c, nom, c.equipage[nom])
        for _ in range(PS.ATROPHIE):
            PS.journee(c)
        self.assertAlmostEqual(AC.constitution(c, nom, c.equipage[nom]), avant - 1, delta=0.01)
        for _ in range(PS.ATROPHIE):
            PS.escale(c)
        self.assertAlmostEqual(AC.constitution(c, nom, c.equipage[nom]), avant)


class Montages(unittest.TestCase):
    def setUp(self):
        chantier_libre(self)

    def test_un_equipement_a_un_montage_et_une_paroi(self):
        c = Carriere()
        c.credits = 10**5
        libre = next(k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"])
        with self.assertRaisesRegex(Interdit, "Montages"):
            c.poser("dortoir", [libre], config="integrale")
        with self.assertRaisesRegex(Interdit, "Parois"):
            c.poser("dortoir", [libre], face="toit")
        c.poser("dortoir", [libre], face="nord")
        c.passer(c.estimer())
        self.assertEqual(c.vaisseau.dessus(libre)["face"], "nord")
        d = next(t for t in c.vaisseau.exporter()["tuiles"] if t.get("face"))
        self.assertEqual(d["face"], "nord")

    def test_un_montage_renforce_tient_plus(self):
        v = Vaisseau.depart()
        _, t = next((c, t) for c, t in v.tuiles() if C.TUILES[t["type"]]["couche"] == "equipement" and C.TUILES[t["type"]]["lieu"] == "interieur")
        self.assertGreater(AC.tenue(v, {**t, "config": "renforcee"}), AC.tenue(v, t))


class Bord(unittest.TestCase):
    def test_plusieurs_jours_et_des_impacts_dans_une_tour(self):
        c = a_bord("croiseur")
        Q.activer(c)
        Q.avancer(c, 1440 * 3, 30)
        avant = sum(t["etat"] for _, t in c.vaisseau.tuiles())
        _frapper(c, "essai", 4)
        self.assertLess(sum(t["etat"] for _, t in c.vaisseau.tuiles()), avant)

    def test_une_tour_vit_en_quarts(self):
        c = a_bord("aviso")
        Q.activer(c)
        plan = Q.Plan(c)
        haut = max(etage(k) for k in plan.sol)
        self.assertGreater(haut, 1)
        nom = c.capitaine["nom"]
        g = c.vie["quarts"]["gens"][nom]
        ici = tuple(g["case"])
        but = max((k for k in plan.libres if etage(k) != etage(ici)), key=lambda k: abs(etage(k) - etage(ici)))
        Q.ordonner(c, nom, {"quoi": "aller", "case": list(but)})
        for _ in range(60):
            Q.avancer(c, 1, 1)
            if tuple(c.vie["quarts"]["gens"][nom]["case"]) == but:
                break
        self.assertEqual(tuple(c.vie["quarts"]["gens"][nom]["case"]), but)

    def test_un_abordage_passe_d_un_etage_a_l_autre(self):
        d = a_bord("aviso").exporter()
        a = Abordage(d, "prendre", graine="1", force=4)
        self.assertTrue(any(etage(k) for k in a.portes))
        for x in a.noms:
            for y in a.noms:
                self.assertIsNotNone(a.chemin(x, y))
        self.assertGreater(a.carte().count("\n"), d["vaisseau"]["hauteur"])
        for _ in range(20):
            if a.fin:
                break
            a.jouer()


if __name__ == "__main__":
    unittest.main()
