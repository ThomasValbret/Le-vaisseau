"""Les durées de trajet viennent de la physique : l'élan se garde, les ports tournent, le moteur ne donne que sa poussée."""
import unittest
from math import dist
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import carte as CA
from chantier import contenu as C
from chantier import detours as DT
from chantier import flotte as F
from chantier import machines as M
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.spatial3d import norme, sub

from tests.aide import moteur_vif, officiers, quitter_la_planete

JOUR = 86400.0


def partir(modele="cargo", de="Terre", vers="Lune", etapes=()):
    c = officiers(Carriere("a"))
    if modele:
        c.vaisseau, c.modele = F.composer(modele), modele
    Q.activer(c)
    m = {**c.mission_suivante(), "de": de, "vers": vers, "etapes": list(etapes)}
    with patch.object(type(c), "mission_suivante", lambda _: m):
        c.partir()
    B3.ouvrir(c)
    return c


def voler(c, jours):
    fin = c.vie["solaire"]["secondes"] + jours * JOUR
    while c.mission and not c.etape() and c.vie["solaire"]["secondes"] < fin:
        Q.avancer(c, 60, Q.PAS_MAX)


class Plans(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("a")
        self.c.vaisseau, self.c.modele = F.composer("aviso"), "aviso"

    def test_la_duree_suit_la_place_des_planetes(self):
        durees = set()
        for jour in (1, 180, 420):
            self.c.jour = jour
            p = self.c.plan({"de": "Terre", "vers": "Mars", "etapes": []})
            durees.add((p["jours"], p["tonnes"]["fusion"]))
        self.assertEqual(len(durees), 3)

    def test_on_ne_depasse_pas_la_poussee_du_moteur(self):
        plein = PR.caracteristiques(self.c, "fusion")["poussee"] / PR.masse(self.c)
        for p in PR.plans(self.c, {"de": "Terre", "vers": "Mars", "etapes": []}):
            self.assertLessEqual(p["acceleration"], plein * p["debit"] * 1.001)
            self.assertLess(p["vitesse"], 0.01)   # part de la lumière

    def test_le_plein_debit_echange_du_carburant_contre_du_temps(self):
        """À puissance égale, pousser k fois plus fort jette k² fois plus d'ergols par seconde."""
        plans = {p["allure"]: p for p in PR.plans(self.c, {"de": "Terre", "vers": "Lune", "etapes": []}) if p["moteur"] == "fusion"}
        vite, lent = plans["rapide"], plans["continue"]
        self.assertLess(vite["jours"], 0.75 * lent["jours"])
        self.assertGreater(vite["tonnes"]["fusion"], 3 * lent["tonnes"]["fusion"])
        self.assertLessEqual(vite["tonnes"]["fusion"], PR.caracteristiques(self.c, "fusion")["tonnes"])
        self.assertTrue(1 < vite["debit"] <= PR.debit_max(self.c, "fusion") + 0.001)
        self.assertEqual(lent["debit"], 1)

    def test_les_moteurs_connus_ont_leurs_chiffres_reels(self):
        """Éjection en km/s : Raptor à vide, NERVA, propulseur à effet Hall AEPS. L'ionique prolonge un peu le NEXT-C, à 41."""
        for tuile, ejection in (("moteur_chimique", 3.7), ("moteur_nucleaire", 8.5), ("moteur_hall", 28)):
            self.assertAlmostEqual(C.TUILES[tuile]["ejection"], ejection, delta=0.05 * ejection)
        self.assertTrue(41 <= C.TUILES["moteur_ionique"]["ejection"] <= 60)

    def test_la_puissance_par_kilo_est_celle_des_etudes_publiees(self):
        """Fusion : étude de la NASA pour Jupiter, 8,62 kW par kilo. Fission électrique : 20 kg par kilowatt visés, réacteur compris."""
        def jet(t):
            return C.TUILES[t].get("poussee", C.TUILES[t].get("jet")) * C.TUILES[t]["ejection"] / 2 * 1000   # kW
        def masse(t):
            return self.c.vaisseau.masse_tuile({"type": t, "materiau": "acier"}) * 1000   # kg
        self.assertAlmostEqual(jet("moteur") / masse("moteur"), 8.62, delta=1.5)
        une = C.TUILES["reacteur_fission"]["energie"] / -C.TUILES["moteur_ionique"]["energie"]   # moteurs nourris par un réacteur
        kilos = masse("reacteur_fission") + une * masse("moteur_ionique")
        self.assertLess(une * jet("moteur_ionique") / kilos, 0.1)

    def test_des_moteurs_decentres_se_brident(self):
        self.assertEqual(M.part_centree(((-2, 0, 1), (2, 0, 1))), 1.0)
        self.assertAlmostEqual(M.part_centree(((-2, 0, 1), (4, 0, 1))), 0.75, places=2)          # celui de droite tombe à la moitié
        self.assertAlmostEqual(M.part_centree(((-2, 0, 1), (2, 0, 1), (4, 0, 1))), 2 / 3, places=2)   # le plus lointain ne sert à rien
        self.assertLess(M.part_centree(((1, 0, 1),)), 0.01)

    def test_un_trajet_rapide_vaut_presque_la_ligne_droite(self):
        """Un moteur très fort finit par ne plus sentir le Soleil : accélérer la moitié du chemin, freiner l'autre."""
        p, v = (tuple(x) for x in B3._port(self.c, "Terre", 1))
        a = 2.0
        for quart in range(4, 200):
            q, w = (tuple(x) for x in B3._port(self.c, "Mars", 1 + quart / 4))
            un, deux, _ = TF.deux_poussees(p, v, q, w, quart / 4 * JOUR, a)
            if un + deux <= quart / 4 * JOUR:
                break
        droit = 2 * (dist(p, q) / a) ** 0.5 / JOUR
        self.assertAlmostEqual(quart / 4, droit, delta=0.25 * droit)

    def test_le_freinage_rend_l_elan_pris(self):
        """Hors du puits du Soleil, on pousse autant pour s'arrêter que pour partir."""
        loin = 1e14
        un, deux, _ = TF.deux_poussees((loin, 0.0, 0.0), (0.0, 1.0, 0.0), (loin, 1e10, 0.0), (0.0, 1.0, 0.0), 20 * JOUR, 0.1)
        self.assertAlmostEqual(un, deux, delta=0.01 * un)


class Calcul(unittest.TestCase):
    def test_une_orbite_se_remonte_a_l_identique(self):
        """Même très longue, même trop rapide pour rester autour du Soleil."""
        for part in (0.3, 1.0, 1.4, 2.4):        # fraction de la vitesse d'une orbite ronde
            for jours in (0.1, 30, 4000):
                for sens in (1, -1):
                    r = 0.4 * TF.UA
                    v = part * (TF.MU / r) ** 0.5
                    p, u = TF.propager((r, 0, 0), (0.3 * v, 0.95 * v, 0.05 * v), sens * jours * JOUR)
                    energie = norme(u) ** 2 / 2 - TF.MU / norme(p)
                    attendue = (v * norme((0.3, 0.95, 0.05))) ** 2 / 2 - TF.MU / r
                    self.assertAlmostEqual(energie / (TF.MU / r), attendue / (TF.MU / r), places=5, msg=(part, jours, sens))
                    retour, _ = TF.propager(p, u, -sens * jours * JOUR)
                    if jours < 100:
                        self.assertLess(dist(retour, (r, 0, 0)) / r, 1e-4, (part, jours, sens))


class Vol(unittest.TestCase):
    def setUp(self):
        moteur_vif(self)   # un trajet de quelques jours : c'est la conduite du vol que l'on regarde

    def test_un_moteur_fort_arrive_vraiment(self):
        c = partir()
        prevu, plein = c.mission["plan"]["jours"], sum(c.bord3d.vol.ergols.values())
        self.assertIsNotNone(c.bord3d.vol.champ)
        voler(c, 1)
        s = c.vie["solaire"]
        self.assertTrue(s.get("file"))   # sur l'erre, rien ne ralentit
        self.assertEqual(B3.consigne_poussee(c), 0.0)
        elan = norme(sub(tuple(s["vitesse"]), tuple(B3._port(c, "Terre", s["jour0"] + s["secondes"] / JOUR)[1])))
        self.assertGreater(elan, 500)
        brule = plein - sum(c.bord3d.vol.ergols.values())
        voler(c, prevu + 3)
        self.assertEqual((c.mission, c.lieu), (None, "Lune"))
        self.assertGreater(plein - sum(c.bord3d.vol.ergols.values()), 1.6 * brule)   # il a fallu freiner

    def test_un_vaisseau_sans_tuyeres_tourne_sur_ses_gyroscopes(self):
        c = partir()
        self.assertTrue(all(p.angle == 0 for p in c.bord3d.vol.propulseurs))
        Q.avancer(c, 60, Q.PAS_MAX)
        self.assertLess(B3._cap_a_prendre(c), 0.02)

    def test_couper_ne_coute_rien_sur_l_erre(self):
        c = partir()
        self.assertGreater(DT.couper(c, 1)["jours"], 0.4)   # on perd de la poussée
        voler(c, 1)
        avant = c.vie["solaire"]["arrivee"]
        devis = DT.couper(c, 1)
        self.assertEqual((devis["jours"], devis["tonnes"]), (0, {}))
        self.assertIn("sans retard", DT.retarder(c, 1))
        self.assertEqual(c.vie["solaire"]["arrivee"], avant)
        self.assertIsNone(B3._guidage(c))
        self.assertEqual(DT.position(c)["phase"], "moteurs coupés")

    def test_trop_pres_le_travail_attend_le_quai(self):
        c = partir()
        voler(c, 2.5)
        devis = DT.couper(c, 4)
        self.assertEqual((devis["quai"], devis["tonnes"]), (4, {}))
        duree = c.mission["duree"]
        self.assertIn("4 jours à quai", DT.retarder(c, 4))
        self.assertGreaterEqual(c.mission["duree"], duree + 3)
        voler(c, 1.5)
        self.assertTrue(DT.amarre(c))
        place, _ = B3._port(c, "Lune", c.vie["solaire"]["jour0"] + c.vie["solaire"]["secondes"] / JOUR)
        self.assertLess(dist(place, c.vie["solaire"]["position"]), 1000)
        voler(c, 5)
        self.assertIsNone(c.mission)

    def test_un_choix_en_route_montre_son_vrai_prix(self):
        etape = {"moment": "route", "texte": "?", "choix": [{"texte": "Couper", "suite": "", "effets": {"jours": 1}}, {"texte": "Continuer", "suite": "", "effets": {}}]}
        c = partir(etapes=[etape])
        voler(c, 2)
        self.assertTrue(c.etape())
        choix = c.etape()["choix"]
        self.assertIsNone(c.devis(choix[1]))
        self.assertIn("moteurs coupés 1 jour", DT.dire(c.devis(choix[0])))
        self.assertTrue(any("oteurs coupés" in x for x in c.choisir(1)))
        self.assertGreater(c.vie["solaire"]["coupe"], c.vie["solaire"]["secondes"])

    def test_sans_pilote_on_compte_les_jours(self):
        c = Carriere("a")
        c.partir()
        duree = c.mission["duree"]
        self.assertIsNone(DT.retarder(c, 2))
        self.assertEqual(c.mission["duree"], duree + 2)

    def test_changer_de_vol_repart_de_la_vraie_place(self):
        c = partir("aviso", "Terre", "Mars")
        voler(c, 1)
        suites = {p["allure"]: p for p in PR.suites(c) if not p["refus"]}
        self.assertLess(suites["continue"]["jours"], suites["longue_derive"]["jours"])
        self.assertGreater(suites["continue"]["tonnes"]["fusion"], suites["longue_derive"]["tonnes"]["fusion"])
        PR.virer(c, "fusion", "longue_derive")
        voler(c, 0.1)
        s = c.vie["solaire"]
        self.assertAlmostEqual(s["arrivee"] / JOUR, suites["longue_derive"]["jours"], delta=2)


class Carte(unittest.TestCase):
    def setUp(self):
        moteur_vif(self)

    def test_la_carte_montre_le_vol_reel(self):
        c = partir()
        voler(c, 1)
        s = c.vie["solaire"]
        avant = {k: v for k, v in s.items()}
        dans = c.vie["quarts"]["minute"] / 1440
        b = CA.carte(c, dans)["bord"]
        self.assertEqual(s, avant)   # regarder ne change rien
        self.assertLess(dist((b["x"], b["y"], b["z"]), [x / TF.UA for x in s["position"]]), 1e-6)
        self.assertEqual(b["vol"]["phase"], "sur l'erre")
        self.assertLess(dist(b["trace"][-1], CA.carte(c, b["arrivee"] - c.jour)["ports"] and [x / TF.UA for x in B3._port(c, "Lune", b["arrivee"])[0]]), 1e-5)
        self.assertIn("du port (Lune)", DT.dire_vol(c))

    def test_la_route_prevue_est_celle_que_l_on_suit(self):
        c = partir()
        voler(c, 1)
        jour, place = next(x for x in DT.position(c)["route"] if x[0] > c.jour + 0.5 + c.vie["quarts"]["minute"] / 1440)
        s = c.vie["solaire"]
        voler(c, jour - s["jour0"] - s["secondes"] / JOUR)
        ici = TF.propager(tuple(s["position"]), tuple(s["vitesse"]), (jour - s["jour0"]) * JOUR - s["secondes"])[0]   # à la même seconde
        self.assertLess(dist(place, ici), 2e7)   # vingt mille km, sur un million parcourus


class Choix(unittest.TestCase):
    """Ce que le plan promet, le vol le tient."""

    def _partir(self, modele, vers, *vol):
        c = officiers(Carriere("a"))
        if modele:
            c.vaisseau, c.modele = F.composer(modele), modele
        Q.activer(c)
        m = {**c.mission_suivante(), "de": "Terre", "vers": vers, "etapes": []}
        with patch.object(type(c), "mission_suivante", lambda _: m):
            c.voler(*vol)
            c.partir()
        B3.ouvrir(c)
        return c

    def test_a_plein_debit_on_arrive_au_jour_dit(self):
        c = self._partir("cargo", "Lune", "fusion", "rapide")   # trois moteurs mal centrés, en plus
        p, plein = c.mission["plan"], c.bord3d.vol.ergols["fusion"]
        for _ in range((p["jours"] + 3) * 24):
            Q.avancer(c, 60, Q.PAS_MAX)
            if not c.mission:
                break
        self.assertEqual(c.lieu, "Lune")
        self.assertLessEqual(c.jour, 1 + p["jours"] + 1)
        self.assertAlmostEqual((plein - c.bord3d.vol.ergols["fusion"]) / 1000, p["tonnes"]["fusion"], delta=0.15 * p["tonnes"]["fusion"])

    def test_a_court_d_ergols_on_arrive_plus_tard(self):
        c = partir("aviso", "Terre", "Mars")
        quitter_la_planete(c)
        voler(c, 0.5)
        avant, vol = c.vie["solaire"]["arrivee"], c.bord3d.vol
        vol.ergols = {k: v * 0.45 for k, v in vol.ergols.items()}
        c.vie["solaire"].pop("compte", None)
        B3._guidage(c)
        s = c.vie["solaire"]
        self.assertGreater(s["arrivee"], avant)
        port, vport = B3._port(c, "Mars", s["jour0"] + s["arrivee"] / JOUR)
        a = B3.acceleration_disponible(c) * B3.PLEIN
        un, deux, _ = TF.deux_poussees(tuple(s["position"]), tuple(s["vitesse"]), tuple(port), tuple(vport), s["arrivee"] - s["secondes"], a)
        self.assertLessEqual((un + deux) * a, B3.elan_restant(c))

    def test_l_appoint_donne_l_elan_du_depart_puis_se_tait(self):
        c = self._partir(None, "Lune", "magnetoplasma", "longue_derive", "chimique")
        lance, liquide = c.mission["plan"]["lance"], c.bord3d.vol.ergols["liquide"]
        self.assertGreater(lance["elan"], 100)
        voler(c, 0.5)
        brule = (liquide - c.bord3d.vol.ergols["liquide"]) / 1000
        self.assertAlmostEqual(brule, lance["tonnes"], delta=0.02 * lance["tonnes"])
        self.assertLessEqual(c.vie["solaire"]["arrivee"] / JOUR, c.mission["plan"]["jours"] + 0.5)
        self.assertGreater(norme(B3._guidage(c)[1]), 0)
        gaz = c.bord3d.vol.ergols["gaz"]
        voler(c, 0.5)
        self.assertLess(c.bord3d.vol.ergols["gaz"], gaz - 100)   # si faible soit-il, le moteur de route prend la suite
        self.assertAlmostEqual((liquide - c.bord3d.vol.ergols["liquide"]) / 1000, brule, delta=0.1)


if __name__ == "__main__":
    unittest.main()
