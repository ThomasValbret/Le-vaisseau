"""Capteurs, suivi des armes, contre-mesures, élan des armes et yeux des drones."""
import json
import unittest

from chantier import bord3d as B3
from chantier import quarts as Q
from chantier.carriere import Carriere
from objets import atelier
from objets.catalogue import OBJETS
from .test_espace import BORD, bataille, calme
from vaisseau import espace as E
from vaisseau import veille as V
from vaisseau.arsenal import MISSILES, CHOC, SEC, arme, elan_missile, elan_obus
from vaisseau.combat3d import Combat3D
from vaisseau.moteur import OrdreInvalide
from vaisseau.partie_hybride import PartieHybride
from vaisseau.regards import SOSIE, equipement

from .aide import officiers

DEPART = {"thermographie", "telescopes", "radar"}
AVANCE = {"peinture_absorbante", "infrarouge_froid", "radar_balayage", "leurres_calibres", "leurres_actifs", "brouillage_cible", "contre_autodirecteur"}


def avec(sues=DEPART, capteurs=2, graine="g", **k):
    bord = {**BORD, "vision": equipement(sues, capteurs), "sues": sorted(sues), "capteurs": capteurs, "charges": [*BORD["charges"], "sosie"], **k.pop("bord", {})}
    return bataille(graine, bord=bord, **k)


def radar(b):
    return next(x for x in b.appareils if b._est_actif(x))


class Appareils(unittest.TestCase):
    def test_le_bord_de_depart_a_des_yeux(self):
        b = avec()
        self.assertEqual({OBJETS[x["objet"]].details["canal"] for x in b.appareils}, {"thermique", "optique", "radar"})
        self.assertEqual(b.vision["etape"], 0)                  # sans contact perdu : cette règle s'apprend plus tard
        self.assertFalse(b.actif)
        self.assertTrue(all(x["marche"] for x in b.appareils if x is not radar(b)))

    def test_on_allume_un_appareil_et_il_nous_trahit(self):
        b = avec()
        self.assertEqual(b.signature()["emissions"], 0)
        b.forcer("electronique", {"capteur": radar(b)["id"], "marche": True})
        self.assertTrue(b.actif)
        self.assertGreater(b.signature()["emissions"], 0)
        b.forcer("machines", {"silence": True})
        self.assertEqual(b.signature()["emissions"], 0)

    def test_le_radar_donne_la_distance_donc_le_tir(self):
        def vise(allume):
            b = calme(avec())
            b.eux.x, b.eux.y = b.nous.x + 4000, b.nous.y
            b.eux.vx, b.eux.vy = b.nous.vx, b.nous.vy
            b.actif = allume
            for _ in range(240):
                b._seconde()
            return b.solution, b.tableau()["montures"][0]["chance"]
        (flou, peu), (net, mieux) = vise(False), vise(True)
        self.assertGreater(net, flou + 100)
        self.assertGreater(mieux, peu)

    def test_deux_yeux_eloignes_mesurent_sans_emettre(self):
        vues = [(.9, 300, False), (.9, 350, False)]
        self.assertGreater(V.solution(vues, 1), V.solution(vues, 0))
        self.assertGreater(V.solution(vues + [(.9, 450, True)]), V.solution(vues, 1))
        self.assertEqual(V.solution([]), 0)

    def test_quelqu_un_lit_et_cela_compte(self):
        b = avec()
        x = b.appareils[0]
        b.forcer("electronique", {"capteur": 0, "servant": None})
        seul = b._attention(x)
        uid = max(b.p.vivants(), key=lambda u: b.p.efficacite(u, "signal"))
        b.forcer("electronique", {"capteur": 0, "servant": uid})
        self.assertGreater(b._attention(x), seul)
        b.p.equipage[uid]["sante"] = 0
        self.assertEqual(b._attention(x), seul)
        b._placer_veilleurs()                                 # la relève
        self.assertNotEqual(x["qui"], uid)

    def test_l_ia_lit_tout_tant_qu_elle_repond(self):
        b = avec(ia="militaire")
        b.forcer("electronique", {"capteur": 0, "servant": "ia"})
        self.assertGreater(b._attention(b.appareils[0]), 1)
        b.ia_muette = True
        self.assertEqual(b._attention(b.appareils[0]), V.SEUL / 1000)
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"capteur": 0, "servant": "ia"})

    def test_les_ordres_impossibles_ne_changent_rien(self):
        b = avec()
        avant = json.dumps(b.appareils)
        for o in ({"capteur": 99, "marche": True}, {"capteur": True}, {"capteur": 0, "servant": 999}, {"marche": True}, {"brouiller": True, "brouillage": "tetes"}):
            with self.assertRaises(OrdreInvalide):
                b.forcer("electronique", o)
        self.assertEqual(json.dumps(b.appareils), avant)
        self.assertFalse(b.brouiller)

    def test_sans_reacteur_la_batterie_se_vide(self):
        b = calme(avec())
        b.p.modules["reacteur"] = 0
        b.batterie = .05
        b.actif = True
        for _ in range(60):
            b._alimenter_capteurs()
        self.assertTrue(b.a_plat)
        self.assertFalse(b.actif)
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"actif": True})
        b.p.modules["reacteur"] = 900
        b._alimenter_capteurs()
        self.assertTrue(b.actif)

    def test_un_passif_dure_plus_longtemps_qu_un_radar(self):
        b = avec()
        muet = b.kw_capteurs()
        b.actif = True
        self.assertGreater(b.kw_capteurs(), 5 * muet)
        self.assertGreater(b.chaleur_capteurs(), 0)

    def test_un_coup_peut_l_emporter(self):
        b = avec()
        b._reussit = lambda *a: True
        for i in range(8):
            b._toucher_capteur("essai", i)
        self.assertTrue(all(x["etat"] < V.MARCHE for x in b.appareils))
        self.assertTrue(b._nos_vues(b.signature_lui())[0])     # il reste les hublots
        with self.assertRaises(OrdreInvalide):
            b.forcer("electronique", {"capteur": 0, "marche": True})

    def test_le_jet_vient_des_moteurs(self):
        def vus(mw):
            b = avec(bord={"jet": mw})
            b.cap["poussee"] = 100
            return b.distance_vus()
        self.assertLess(vus(19), vus(4_000))
        self.assertLess(vus(4_000), vus(100_000))
        self.assertEqual(vus(None), vus(V.JET_REPERE))


class Suivi(unittest.TestCase):
    def test_les_canaux_se_partagent(self):
        b = avec()
        guides, arrets = b._guides(), b._arrets()
        b.forcer("tir", {"suivi": "attaque"})
        self.assertGreater(b._guides(), guides)
        self.assertLess(b._arrets(), arrets)
        b.forcer("tir", {"suivi": "defense"})
        self.assertLess(b._guides(), guides)
        self.assertGreater(b._arrets(), arrets)
        with self.assertRaises(OrdreInvalide):
            b.forcer("tir", {"suivi": "tout"})


class ContreMesures(unittest.TestCase):
    def test_un_feu_ne_trompe_pas_un_radar(self):
        b = avec(AVANCE)
        reste = b.stocks["leurres"]
        b.forcer("defense", {"leurres": "feux"})
        self.assertEqual(b.stocks["leurres"], reste - 1)
        self.assertGreater(b.leurre("missile_chaleur"), b.leurre("missile_multimode"))
        self.assertGreater(b.leurre("missile_multimode"), 0)
        self.assertEqual(b.leurre("missile_radar"), 0)
        self.assertEqual(b.leurre("missile_silence"), 0)
        b.forcer("defense", {"leurres": "paillettes"})
        self.assertGreater(b.leurre("missile_radar"), 0)
        b.t += 41
        self.assertEqual(b.leurre("missile_radar"), 0)

    def test_le_bruit_se_perce_de_pres(self):
        self.assertLess(V.percer(500, 1000), 100)
        self.assertGreater(V.percer(500, 30_000), 450)

    def test_chaque_brouillage_a_son_emploi(self):
        b = avec(AVANCE)
        self.assertEqual(set(b.brouillages_connus()), set(V.BROUILLAGES))
        self.assertEqual(set(avec().brouillages_connus()), {"bruit"})
        b.forcer("electronique", {"brouiller": True, "brouillage": "tetes"})
        self.assertEqual(b._bruit(), 0)
        emet = b.signature()["emissions"]
        b.forcer("electronique", {"brouillage": "bruit"})
        self.assertGreater(b.signature()["emissions"], emet)

    def test_le_sosie_attire_les_missiles(self):
        b = calme(avec(AVANCE, bord={"soute": {"sosie": 1}}, missiles=1))
        b.forcer("tir", {"charge": {"sosie": 1}})
        self.assertEqual((len(b.sosies), len(b.salves), b.soute["sosie"]), (1, 0, 0))
        s = b.sosies[0]
        for _ in range(SOSIE["pousse"] + 400):
            b.t += 1
            b._voler_sosies()
        self.assertGreater(s.distance(E.Mobile(s.x - s.vx * 580 + b.nous.vx * 580, s.y - s.vy * 580 + b.nous.vy * 580, 0, 0)), 500)
        b.dupe = s
        salve = E.Salve("E1", "ennemi", b.eux, {"penetrant": 2}, "croisiere", 0, 9)
        salve.but = b.bord
        self.assertIs(b._pour(salve), s)
        b.nous.x, b.nous.y = s.x + 20_000, s.y                 # nous sommes loin : les têtes ne trouvent que lui
        salve.x, salve.y = s.x, s.y
        b._impact(salve)
        self.assertEqual(b.sosies, [])
        self.assertIsNone(b.dupe)
        self.assertEqual(b.impacts, 0)

    def test_un_sosie_ne_vaut_que_par_notre_silence(self):
        b = avec(AVANCE, bord={"soute": {"sosie": 1, "penetrant": 3}}, missiles=4)
        b.chaleur = 200
        b.forcer("tir", {"charge": {"sosie": 1}})
        s = b.sosies[0]
        discret = b.credit_sosie(s)
        self.assertGreater(discret, 300)
        b.cap["poussee"] = 100
        self.assertLess(b.credit_sosie(s), discret)
        b.cap["poussee"] = 0
        b.actif = True
        self.assertEqual(b.credit_sosie(s), 0)
        b.dupe = s
        b.forcer("tir", {"charge": {"penetrant": 1}})           # un sosie ne tire pas : il sait lequel est le vrai
        self.assertIsNone(b.dupe)

    def test_un_sosie_part_seul(self):
        b = avec(AVANCE, bord={"soute": {"sosie": 2, "penetrant": 2}}, missiles=4)
        for charge in ({"sosie": 2}, {"sosie": 1, "penetrant": 1}):
            with self.assertRaises(OrdreInvalide):
                b.forcer("tir", {"charge": charge})
        self.assertEqual(b.soute["sosie"], 2)


class Elan(unittest.TestCase):
    def test_la_vitesse_fait_les_degats(self):
        m = {"famille": "missile", "sec": SEC}
        self.assertAlmostEqual(elan_missile(m, CHOC), 1)
        self.assertLess(elan_missile(m, 12), .7)
        self.assertEqual(elan_missile(m, 500), 2)
        self.assertGreater(elan_missile({**m, "sec": 2 * SEC}, CHOC), 1)
        self.assertEqual(elan_missile({"famille": "souffle"}, 5), 1)      # une charge nucléaire n'a pas besoin d'élan
        self.assertTrue(all("sec" in x for k, x in MISSILES.items() if k not in E.SERIE))

    def test_un_obus_gagne_la_vitesse_de_la_cible(self):
        rail, laser = arme("canon_rail"), arme("laser_lourd")
        self.assertGreater(elan_obus(rail, 25), 1.4)
        self.assertLess(elan_obus(rail, -25), .6)
        self.assertEqual(elan_obus(laser, 25), 1)


class YeuxDesDrones(unittest.TestCase):
    def test_ils_voient_avec_ce_qu_ils_portent(self):
        flotte = {"flotte": [atelier.modele("eclaireur").exporter()]}
        b = avec(bord=flotte, drones=1)
        b.ordres["drones"] = "eclairage"
        self.assertEqual(b.yeux_drones(), ["yeux_optiques"])
        for p in b.flotte[0].pieces:
            if p["id"] == "yeux_optiques":
                p["etat"] = 0
        self.assertEqual(b.yeux_drones(), [])

    def test_vus_d_ailleurs_la_distance_vient_sans_radar(self):
        b = calme(avec(drones=2))
        b.ordres["drones"] = "eclairage"
        b.eux.x, b.eux.y = b.nous.x + 12_000, b.nous.y
        b.escadrille.x, b.escadrille.y = b.nous.x + 8_000, b.nous.y + 3_000
        _, parallaxe = b._nos_vues(b.signature_lui())
        self.assertGreater(parallaxe, .5)
        b.p.modules["com"] = 0                                 # plus de liaison : ce qu'ils voient ne nous arrive pas
        self.assertEqual(b._nos_vues(b.signature_lui())[1], 0)

    def test_un_drone_prend_le_missile_a_notre_place(self):
        b = calme(avec(drones=3))
        b._reussit = lambda *a: True
        self.assertFalse(b._drone_leurre("x"))
        b.forcer("drones", {"drones": "leurre"})
        self.assertTrue(b._drone_leurre("x"))
        self.assertEqual(b.drones, 2)


class Fin(unittest.TestCase):
    def test_tout_se_rejoue_et_se_montre(self):
        for adversaire in E.FICHES:
            t = [E.derouler(avec(AVANCE | DEPART, graine=adversaire, adversaire=adversaire, renfort=2)).tableau() for _ in range(2)]
            self.assertEqual(json.dumps(t[0]), json.dumps(t[1]))


class ABord(unittest.TestCase):
    def test_dans_la_coque_l_appareil_tient_a_sa_machine(self):
        c = officiers(Carriere("a"))
        Q.activer(c)
        c.partir()
        while c.etape():
            c.choisir(0)
        B3.ouvrir(c)
        b = Combat3D(PartieHybride(c), "chasseur")
        self.assertEqual({OBJETS[x["objet"]].details["canal"] for x in b.appareils}, {"thermique", "optique", "radar"})
        self.assertGreater(b.jet_montre(), 0)
        x, uid = b.appareils[0], b.ids_capteurs[0]
        machine = b.sim.machines[uid]
        machine.objet.etat = 0
        b._relire()
        self.assertEqual(x["etat"], 0)                         # la machine détruite emporte son appareil
        json.dumps(b.tableau())
        b.actif = True
        b.avancer(20)
        self.assertGreater(b.chaleur_capteurs(), 0)


if __name__ == "__main__":
    unittest.main()
