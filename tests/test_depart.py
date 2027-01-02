"""Le vaisseau de départ à cinq niveaux : ce qu'il contient, son eau, son oxygène, et ses vols autour du Soleil."""
import json
import random
import unittest
from unittest.mock import patch
from math import sqrt

from chantier import bord3d as B3
from chantier import conduites as CD
from chantier import contenu as C
from chantier import detours as DT
from chantier import eau as EAU
from chantier import gravite as G
from chantier import machines as M
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier import sante as SA
from chantier import transferts as TF
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.spatial3d import cross, mul, norme, sub
from chantier.vaisseau import Interdit, Vaisseau
from vaisseau.abordage import Abordage
from vaisseau.combat3d import Combat3D
from vaisseau.partie_hybride import PartieHybride

from .aide import ancien_vaisseau, officiers, quitter_la_planete


def en_route(jours=1, graine=3):
    c = Carriere(graine)
    c.vie["solaire"]["vol_solaire"] = True
    c.mission = {"contenu": {"etapes": []}, "etape": -1, "duree": 400, "jours": 0, "plan": None}
    c._route(jours)
    return c


def cases(v, type_):
    return [p for p, t in v.tuiles() if t["type"] == type_]


class Plan(unittest.TestCase):
    def setUp(self):
        self.v = Vaisseau.depart()

    def test_tout_ce_qu_il_faut_a_bord(self):
        for type_ in ("reacteur", "moteur_magnetoplasma", "cuisine", "carre", "salle_repos", "couchette", "chambre_commandant", "sanitaires", "medical", "pilotage",
                      "commandement", "recycleur", "sas", "vestiaire", "armurerie", "reserve_oxygene", "reserve_eau", "recycleur_eau", "radiateur", "lance_missiles", "poste_tir", "soute"):
            self.assertTrue(cases(self.v, type_), type_)
        ancien_vaisseau(self)
        self.assertGreater(len(cases(self.v, "soute")), 2 * len(cases(Vaisseau.depart(), "soute")))

    def test_il_part_et_tout_se_rejoint(self):
        self.assertEqual((self.v.problemes(9), self.v.inaccessibles(), self.v.axe), ([], set(), [0, 0, 1]))
        self.assertEqual(len({p[2] if len(p) > 2 else 0 for p, _ in self.v.tuiles()}), 5)
        a = Abordage(Carriere("t").exporter(), "voler")
        self.assertEqual([a.nom(i) for i in a.noms if a.chemin(min(a.noms), i) is None], [])

    def test_les_reacteurs_nourrissent_le_bord_puis_les_moteurs(self):
        b = self.v.bilan(20)
        bord = b["energie_utilisee"] - b["energie_reglable"]
        self.assertLess(bord, 0.25 * b["energie_produite"])
        self.assertGreater(b["energie_utilisee"], 0.9 * b["energie_produite"])    # les moteurs prennent presque tout le reste
        self.assertGreater(M.alimentation(self.v, ("moteur_magnetoplasma",)), 0.9)
        self.assertGreater(b["evacuation"], b["chaleur"])
        for p in cases(self.v, "reacteur")[:3]:
            self.v.cases[p]["equipement"]["etat"] = 0
        self.assertLess(M.alimentation(self.v, ("moteur_magnetoplasma",)), 0.6)

    def test_en_route_on_flotte_encore(self):
        c = Carriere(3)
        self.assertLess(PR.caracteristiques(c, "magnetoplasma")["poussee"] / PR.masse(c) / G.G, 0.002)

    def test_la_masse_ne_change_pas_quand_on_ouvre_le_volume(self):
        c = Carriere(3)
        avant = PR.masse(c)
        B3.ouvrir(c)
        self.assertAlmostEqual(PR.masse(c), avant, places=2)


class Eau(unittest.TestCase):
    def test_deux_recycleurs_suffisent_un_seul_non(self):
        c = en_route()
        v = EAU.vue(c)
        self.assertLess(v["debit"] / 2, v["demande"])
        self.assertGreater(v["debit"], v["demande"])
        self.assertLess(v["propre"], v["capacite"])
        self.assertGreater(v["jours"], 200)

    def test_une_panne_se_paie_et_la_consigne_aide(self):
        c = en_route()
        normal = EAU.autonomie(c)
        for p in cases(c.vaisseau, "recycleur_eau"):
            c.vaisseau.cases[p]["equipement"]["etat"] = 0
        panne = EAU.autonomie(c)
        self.assertLess(panne, normal / 2)
        self.assertIn("restreinte", executer(c, "eau restreinte")[1].lower())
        self.assertGreater(EAU.autonomie(c), 2 * panne)
        with self.assertRaises(Interdit):
            EAU.ordonner(c, "gazeuse")

    def test_sans_eau_on_a_soif_puis_on_meurt(self):
        c = en_route()
        Q.activer(c)
        c.vie["eau"].update(propre=0.0, usee=0.0)
        for p in cases(c.vaisseau, "recycleur_eau"):
            c.vaisseau.cases[p]["equipement"]["etat"] = 0
        EAU.journee(c)
        self.assertEqual(c.vie["eau"]["bu"], 0)
        gens = c.vie["sante"]["gens"]
        self.assertTrue(gens and all(g.get("soif") for g in gens.values()))
        for _ in range(int(SA.SOIF)):
            EAU.journee(c)
        self.assertTrue(all(g["decede"] for g in gens.values()))

    def test_lire_l_eau_ne_change_pas_la_partie(self):
        c = Carriere(3)
        avant = json.dumps(c.exporter(), sort_keys=True)
        EAU.vue(c)
        executer(c, "eau")
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)

    def test_le_port_remplit_et_la_partie_se_garde(self):
        c = en_route(5)
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        avant = EAU.vue(c)["propre"]
        self.assertLess(avant, 18000)
        self.assertFalse(EAU.a_quai(c))
        self.assertEqual(EAU.vue(c)["propre"], avant)

        # Le scénario abstrait rejoint son port de départ, contrat toujours en cours.
        c.vie["solaire"]["vol_solaire"] = False
        self.assertEqual(DT.port_amarrage(c), c.lieu)
        self.assertTrue(EAU.a_quai(c))
        self.assertEqual(EAU.vue(c)["propre"], 18000)


class Conduites(unittest.TestCase):
    def test_une_paroi_rompue_fuit(self):
        c = en_route()
        perte = EAU.perte(c)
        mur = next(p for p, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "cloison")
        c.vaisseau.cases[mur]["structure"]["etat"] = 0
        self.assertEqual(EAU.perte(c), perte + CD.FUITE_EAU)
        B3.ouvrir(c)
        reste = c.bord3d.stocks["oxygene"]
        B3.fuites_oxygene(c)
        self.assertEqual(c.bord3d.stocks["oxygene"], reste - CD.FUITE_OXYGENE)

    def test_les_murs_coupes_isolent_une_piece(self):
        v = Vaisseau.depart()
        self.assertEqual((CD.coupes(v), CD.coupes(v, "oxygene")), ([], []))
        douche = cases(v, "sanitaires")[0]
        for p, d in v.cases.items():
            if len(p) > 2 and p[2] == douche[2] and d["structure"] and d["structure"]["type"] != "pont":
                d["structure"]["etat"] = 0
        self.assertIn((douche, "sanitaires"), CD.coupes(v))

    def test_un_ancien_vaisseau_ne_compte_ni_eau_ni_conduites(self):
        ancien_vaisseau(self)
        c = en_route(3)
        self.assertIsNone(EAU.vue(c))
        self.assertNotIn("eau", c.vie)
        self.assertEqual(CD.coupes(c.vaisseau), [])


MARS = {"de": "Lune", "vers": "Mars", "etapes": []}


class Transferts(unittest.TestCase):
    def test_joindre_retrouve_l_orbite(self):
        d = random.Random(1)
        for _ in range(60):
            p = (TF.UA * d.uniform(0.8, 3), 0.0, 0.0)
            rond = sqrt(TF.MU / norme(p))
            v = (d.uniform(-0.2, 0.2) * rond, d.uniform(0.8, 1.2) * rond, d.uniform(-0.05, 0.05) * rond)
            t = 10 ** d.uniform(4, 7.2)
            q, _ = TF.propager(p, v, t)
            self.assertLess(norme(sub(TF.joindre(p, q, t, cross(p, v))[0], v)), 0.01)

    def test_un_an_ramene_la_terre(self):
        p, v = (TF.UA, 0.0, 0.0), (0.0, sqrt(TF.MU / TF.UA), 0.0)
        self.assertLess(norme(sub(TF.propager(p, v, 365.2569 * 86400)[0], p)), 1e-4 * TF.UA)

    def test_deux_poussees_retrouvent_un_freinage(self):
        a, duree = 0.0095, 0.8 * 86400
        port, vport = (TF.UA, 0.0, 0.0), (0.0, sqrt(TF.MU / TF.UA), 0.0)
        p, v = TF.propager(port, vport, -duree / 2)
        p, v = TF.propager(p, sub(v, mul((0.6, 0.8, 0.0), a * duree)), -duree)
        un, deux, _ = TF.deux_poussees(p, v, port, vport, 1.5 * duree, a)
        self.assertLess(un, 0.02 * duree)
        self.assertAlmostEqual(deux / duree, 1, places=2)

    def _vers_mars(self, jour):
        c = Carriere("a")
        c.lieu, c.jour = "Lune", jour
        return c, PR.plan(c, MARS)

    def test_mars_s_atteint_si_l_on_part_a_temps(self):
        for jour in (12, 45, 89, 130):   # la première mission finit vers le jour 12, et la route de Mars vient de s'ouvrir
            c, p = self._vers_mars(jour)
            self.assertIsNone(p["refus"], jour)
            self.assertLess(p["jours"], c.autonomie({}) - 60)
            self.assertLess(p["tonnes"]["gaz"], PR.MARGE * c.vaisseau.carburants()["gaz"])
        c, p = self._vers_mars(300)   # Mars s'est éloigné : il faut attendre son retour, 780 jours plus tard
        self.assertIn("vivres", p["refus"])
        self.assertTrue(150 < PR.prochain_depart(c, MARS, 800, 10) < 260)   # une route longue ouvre plus tôt
        self.assertEqual(c.jour, 300)
        self.assertAlmostEqual(300 + PR.meilleur_depart(c, MARS), 930, delta=80)

    def test_le_cap_vise_la_place_de_mars_sans_sortir_du_plan(self):
        """À presque un demi-tour, la route exacte passerait par-dessus le Soleil. L'inclinaison se corrige en chemin."""
        port, vport = (TF.UA, 0.0, 0.0), (0.0, sqrt(TF.MU / TF.UA), 0.0)
        r = 1.52 * TF.UA
        but, vbut = (-0.999 * r, 0.04 * r, 0.02 * r), (-0.04 * sqrt(TF.MU / r), -sqrt(TF.MU / r), 0.0)
        _un, _deux, dv = TF.deux_poussees(port, vport, but, vbut, 259 * 86400.0, 1000.0)
        self.assertLess(norme(dv), 4000)
        self.assertLess(abs(dv[2]), 500)


class Vol(unittest.TestCase):
    def test_le_premier_voyage_atteint_la_lune(self):
        c = officiers(Carriere("a"))
        Q.activer(c)
        c.partir()
        prevu, prevus = c.mission["duree"], c.mission["plan"]["tonnes"]["gaz"]
        B3.ouvrir(c)
        gaz = c.bord3d.vol.ergols["gaz"]
        for _ in range((prevu + 3) * 24):
            B3.avancer(c, 60)
            if B3.au_port(c):
                break
        self.assertTrue(B3.au_port(c))
        self.assertLess(c.vie["solaire"]["secondes"] / 86400, prevu + 1.5)
        self.assertAlmostEqual((gaz - c.bord3d.vol.ergols["gaz"]) / 1000, prevus, delta=0.12 * prevus)
        self.assertEqual(c.bord3d.vol.ergols["liquide"], 60000)                  # l'appoint reste pour le combat

    def test_un_detour_se_chiffre_puis_se_vole(self):
        c = officiers(Carriere("a"))
        c.jour = 65
        Q.activer(c)
        self.assertIsNotNone(DT.chiffrer(c, jours=2)["refus"])                  # à quai
        c.voler("magnetoplasma", "longue_derive")
        m = {**c.mission_suivante(), "de": "Terre", "vers": "Mars", "etapes": []}
        with patch.object(type(c), "mission_suivante", lambda _: m):
            c.partir()
        B3.ouvrir(c)
        quitter_la_planete(c)
        for _ in range(12):
            B3.avancer(c, 60)
        avant = json.dumps(c.exporter(), sort_keys=True, default=str)
        devis = DT.chiffrer(c, jours=6)
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True, default=str), avant)   # demander ne change rien
        self.assertIsNone(devis["refus"])
        self.assertTrue(0 <= devis["jours"] < 30)                               # le moteur peut rattraper le retard, en brûlant plus
        self.assertLess(devis["tonnes"]["gaz"], 30)
        self.assertIsNotNone(DT.chiffrer(c, jours=400)["refus"])                 # plus long que le voyage
        plein, c.bord3d.vol.ergols["gaz"] = c.bord3d.vol.ergols["gaz"], 20000.0
        self.assertIn("il en reste 20", DT.chiffrer(c, jours=1)["refus"])
        c.bord3d.vol.ergols["gaz"] = plein
        DT.inscrire(c, devis, "l'épave")
        for _ in range(8 * 24):
            B3.avancer(c, 60)
            if "passe" in c.vie["solaire"]:
                break
        self.assertLess(c.vie["solaire"]["passe"]["km"], 2000)   # assez près pour envoyer du monde : voir detours.proche
        self.assertGreater(c.vie["solaire"]["arrivee"], c.vie["solaire"]["secondes"] + 86400)

    def test_en_montant_vers_la_lune_un_detour_se_paie_d_avance(self):
        c = officiers(Carriere("a"))
        c.partir()
        B3.ouvrir(c)
        B3.avancer(c, 1440)
        gaz, arrivee = c.bord3d.vol.ergols["gaz"], c.vie["solaire"]["arrivee"]
        self.assertIsNotNone(DT.chiffrer(c, jours=100)["refus"])                 # plus long que le voyage
        devis = DT.chiffrer(c, jours=3)
        self.assertIsNone(devis["refus"])
        DT.inscrire(c, devis)
        self.assertAlmostEqual(c.bord3d.vol.ergols["gaz"], gaz - 1000 * devis["tonnes"]["gaz"], delta=1)
        self.assertAlmostEqual(c.vie["solaire"]["arrivee"], arrivee + 3 * 86400, delta=1)

    def test_un_detour_sans_volume_ou_a_moteur_fort_brule_d_avance(self):
        ancien_vaisseau(self)
        c = officiers(Carriere("a"))
        c.partir()
        devis, avant, duree = DT.chiffrer(c, jours=2), PR.reste(c)["fusion"], c.mission["duree"]
        self.assertIsNone(devis["refus"])
        self.assertIsNone(devis["passage"])
        DT.inscrire(c, devis)
        self.assertEqual(c.mission["duree"], duree + 2)
        self.assertAlmostEqual(PR.reste(c)["fusion"], avant - devis["tonnes"]["fusion"], delta=c.mission["plan"]["tonnes"]["fusion"])   # ce qui reste du plan s'étale autrement

    def test_au_combat_il_tourne_puis_le_chimique_pousse(self):
        c = officiers(Carriere("a"))
        Q.activer(c)
        c.partir()
        while c.etape():
            c.choisir(0)
        B3.ouvrir(c)
        b = Combat3D(PartieHybride(c), "chasseur")
        b.cap = {"mode": "cap", "poussee": 100, "angle": 90}
        plein = c.bord3d.vol.ergols["liquide"]
        for _ in range(20):   # les tuyères ioniques poussent peu : il lui faut près de cinq minutes
            if b.fin or abs(b.nez - 90) < 5 and c.bord3d.vol.ergols["liquide"] < plein - 2000:
                break
            b.avancer(20)
        self.assertLess(abs(b.nez - 90), 15)
        self.assertLess(c.bord3d.vol.ergols["liquide"], plein - 2000)


if __name__ == "__main__":
    unittest.main()
