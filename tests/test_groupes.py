"""Plusieurs groupes de drones : chacun sa mission, sa place, son élan ; on les sépare et on les réunit."""
import unittest
from unittest.mock import patch

from objets import atelier
from tests.test_espace import BORD
from vaisseau import espace as E
from vaisseau.moteur import OrdreInvalide, Partie


def bataille(flotte=(), drones=6, graine="g"):
    bord = {**BORD, "flotte": [atelier.modele(k).exporter() for k in flotte]}
    b = E.Bataille(Partie(graine), "fusion", "militaire", "chasseur", bord=bord, drones=len(flotte) or drones)
    b.modes = dict.fromkeys(b.modes, "capitaine")
    return b


def etat(b):
    return [(g.nom, g.nombre, b.mission(g)) for g in b.groupes]


class DeSerie(unittest.TestCase):
    def test_deux_groupes_volent_chacun_de_son_cote(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2}, "drones": {"A": "interception", "B": "eclairage"}})
        self.assertEqual(etat(b), [("A", 4, "interception"), ("B", 2, "eclairage")])
        for _ in range(200):
            b._voler_drones()
        a, c = b.groupes
        self.assertGreater(a.distance(c), 500)
        self.assertGreater(c.distance(b.nous), a.distance(b.nous))
        self.assertEqual((b.drones, b._en_mission("interception"), b._en_mission("eclairage")), (6, 4, 2))

    def test_chaque_regle_ne_compte_que_les_drones_de_sa_mission(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2, "C": 1}, "drones": {"A": "attaque", "B": "brouillage", "C": "leurre"}})
        self.assertEqual(b._poids("attaque"), 3 * b.profil["attaque"])
        self.assertEqual(b.brouillage(), min(400, 2 * b.profil["brouillage"] * b.guidage // 1000 // 10))
        self.assertEqual(b._en_mission("leurre"), 1)
        self.assertTrue(b._dehors())

    def test_une_mission_sans_groupe_vaut_pour_tous(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 3}})
        b.forcer("drones", {"drones": "attaque"})
        self.assertEqual({b.mission(g) for g in b.groupes}, {"attaque"})
        b.forcer("drones", {"drones": "bord"})
        self.assertFalse(b._dehors())

    def test_on_les_reunit_au_hangar(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2, "C": 2}})
        b.forcer("drones", {"repartir": {"A": 6, "B": 0, "C": 0}})
        self.assertEqual(etat(b), [("A", 6, "bord")])
        b.forcer("drones", {"repartir": {"B": 6}})                 # tous dans B : A disparaît, B prend sa place
        self.assertEqual((etat(b), b.escadrille.nom), ([("B", 6, "bord")], "B"))
        b.forcer("drones", {"drones": {"B": "attaque"}})
        self.assertEqual(b.ordres["drones"], "attaque")

    def test_dehors_il_faut_se_rejoindre(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2}, "drones": {"B": "attaque"}})
        for _ in range(300):
            b._voler_drones()
        avant = etat(b)
        with self.assertRaisesRegex(OrdreInvalide, "trop loin"):
            b.forcer("drones", {"repartir": {"A": 5}})
        self.assertEqual(etat(b), avant)
        b.forcer("drones", {"repartir": {"C": 1, "B": 1}})         # se séparer en vol est toujours possible : même place, même élan
        x, y = b.groupes[1], b.groupes[2]
        self.assertEqual((x.x, x.vx, b.mission(x)), (y.x, y.vx, b.mission(y)))
        b.forcer("drones", {"repartir": {"C": 0, "B": 2}})
        self.assertEqual(etat(b), avant)

    def test_un_mauvais_ordre_ne_change_rien(self):
        b = bataille()
        avant = etat(b)
        for o in ({"repartir": {"Z": 1}}, {"repartir": {"B": 7}}, {"repartir": {"B": True}}, {"repartir": {"B": [0]}}, {"repartir": {}}, {"repartir": {"B": 2}, "drones": {"C": "attaque"}},
                  {"repartir": {"B": 2}, "drones": {"B": "danser"}}, {"drones": {"B": "attaque"}}, {"drones": ["attaque"]}, {"drones": {"A": ["attaque"]}}):
            with self.assertRaises(OrdreInvalide, msg=o):
                b.forcer("drones", o)
            self.assertEqual(etat(b), avant, o)

    def test_l_intrus_ne_prend_qu_un_groupe(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2}, "drones": {"A": "interception", "B": "attaque"}})
        for _ in range(100):
            b._voler_drones()
        b.intrusion = 990
        b._jouer_piratage(0, 100)
        self.assertEqual(etat(b), [("A", 4, "interception")])       # B était le plus près de lui

    def test_liaison_coupee_tous_suivent_leur_conduite(self):
        b = bataille()
        b.forcer("drones", {"repartir": {"B": 2, "C": 1}, "drones": {"A": "attaque", "B": "eclairage"}})
        b.p.modules["com"] = 0
        b._suivre_liaison()
        self.assertEqual(etat(b), [("A", 3, "interception"), ("B", 2, "interception"), ("C", 1, "bord")])
        with self.assertRaisesRegex(OrdreInvalide, "liaison"):
            b.forcer("drones", {"drones": {"A": "bord"}})


class Construits(unittest.TestCase):
    FLOTTE = ["eclaireur", "brute", "brute", "chasseur"]

    def test_chacun_vole_au_rythme_de_son_plus_lent(self):
        b = bataille(self.FLOTTE)
        b.forcer("drones", {"repartir": {"B": [0]}})
        a, c = b.groupes
        self.assertGreater(b.poussee_drones(c), b.poussee_drones(a))      # l'éclaireur n'attend plus la brute
        self.assertEqual([x["groupe"] for x in b.vue_drones()], ["B", "A", "A", "A"])
        self.assertEqual([x["n"] for x in b.vue_drones()], [0, 1, 2, 3])

    def test_un_groupe_vide_disparait_et_le_suivant_garde_sa_mission(self):
        b = bataille(["eclaireur", "brute"])
        b.forcer("drones", {"repartir": {"B": [1]}, "drones": {"A": "eclairage", "B": "interception"}})
        b._oublier(b.flotte[0])
        b._recompter()
        self.assertEqual((etat(b), b.ordres["drones"], b.drones), ([("B", 1, "interception")], "interception", 1))
        b._oublier(b.flotte[0])
        b._recompter()
        self.assertEqual((b.drones, b.ordres["drones"], b.vue_groupes()), (0, "bord", []))

    def test_seul_le_groupe_en_attaque_tire(self):
        b = bataille(["brute", "brute"])
        b.forcer("drones", {"repartir": {"B": [1]}, "drones": {"A": "interception", "B": "attaque"}})
        g = b.groupes[1]
        g.x, g.y, g.vx, g.vy = b.eux.x - 300, b.eux.y, b.eux.vx, b.eux.vy
        b.piste_lui = None
        with patch.object(b, "_reussit", return_value=False):
            for b.t in range(1, 60):
                b._drones_combattent()
        self.assertEqual({b.numero(p) for p in b.flotte if any(k[0] == id(p) for k in b._coups)}, {1})

    def test_numeros_faux(self):
        b = bataille(self.FLOTTE)
        for v in ({"B": 2}, {"B": [9]}, {"B": [0, 0]}, {"B": [0], "C": [0]}, {"B": [True]}):
            with self.assertRaises(OrdreInvalide, msg=v):
                b.forcer("drones", {"repartir": v})
        self.assertEqual(etat(b), [("A", 4, "bord")])

    def test_les_eclaireurs_mesurent_mieux_de_cote(self):
        b = bataille(["eclaireur", "brute"])
        b.forcer("drones", {"repartir": {"B": [0]}, "drones": {"B": "eclairage"}})
        g = b.groupes[1]
        k = .6                                                     # sur l'axe, puis à côté : la même distance parcourue, un autre angle
        g.x, g.y = b.nous.x + (b.eux.x - b.nous.x) * k, b.nous.y + (b.eux.y - b.nous.y) * k
        droit = b._nos_vues(b.signature_lui())[1]
        ex, ey = b._ecart(g, "eclairage", b.eux)
        g.x, g.y = g.x + ex, g.y + ey
        self.assertAlmostEqual(droit, 0)
        self.assertGreater(b._nos_vues(b.signature_lui())[1], .01)


class Officier(unittest.TestCase):
    def ia(self, *a, **k):
        b = bataille(*a, **k)
        b.modes["drones"] = "ia"
        return b

    def test_il_separe_escorte_et_frappe(self):
        b = self.ia(drones=6)
        for _ in range(30):
            b._reflechir()
            b.t += 1
        self.assertEqual([g.nombre for g in b.groupes], [3, 3])
        self.assertEqual(len({b.mission(g) for g in b.groupes}), 2)

    def test_il_met_les_yeux_sans_arme_a_part(self):
        b = self.ia(["eclaireur", "brute", "brute"])
        ordre = b._conseiller_drones(1e9, 60_000)[0]
        self.assertEqual(ordre, {"repartir": {"B": [0]}})
        b._appliquer("drones", ordre)
        self.assertEqual([b._role(g) for g in b.groupes], ["frappe", "eclaireurs"])
        self.assertEqual(b._conseiller_drones(1e9, 20_000)[0], {"drones": {"B": "eclairage"}})

    def test_il_ne_defait_pas_les_groupes_du_capitaine(self):
        b = self.ia(drones=6)
        b.forcer("drones", {"repartir": {"A": 6}})
        self.assertIsNone(b._groupes_utiles())

    def test_peu_de_drones_restent_ensemble(self):
        self.assertIsNone(self.ia(drones=3)._groupes_utiles())
        self.assertIsNone(self.ia(["brute", "brute"])._groupes_utiles())

    def test_meme_graine_meme_bataille(self):
        def jouer():
            b = self.ia(drones=8, graine="deux")
            b.modes = dict.fromkeys(b.modes, "ia")
            while not b.fin:
                b._seconde()
            return b.fin, b.t, b.drones, b.journal
        self.assertEqual(jouer(), jouer())


class ABord(unittest.TestCase):
    """Le combat de la carrière : chaque groupe a sa réserve, sort et rentre pour son compte."""

    def combat(self):
        from chantier import bord3d as B3
        from chantier import quarts as Q
        from chantier.carriere import Carriere
        from vaisseau.combat3d import Combat3D
        from vaisseau.partie_hybride import PartieHybride
        c = Carriere("groupes")
        Q.activer(c)
        B3.ouvrir(c)
        c.vie["quarts"].setdefault("atelier", {"plans": {}, "drones": []})["drones"] = [atelier.modele(k).exporter() for k in ("eclaireur", "chasseur")]
        from .aide import tenir_pupitre
        tenir_pupitre(c, "drones")
        b = Combat3D(PartieHybride(c), "chasseur")
        b.modes = dict.fromkeys(b.modes, "capitaine")
        self.assertEqual(len(b.flotte), 2)
        return b

    def test_un_groupe_sort_l_autre_reste(self):
        b = self.combat()
        plein = [b._reserve(p) for p in b.flotte]
        b.forcer("drones", {"repartir": {"B": [0]}, "drones": {"B": "interception"}})
        for _ in range(30):
            b._seconde()
        self.assertEqual([x["amarre"] for x in b.vue_drones()], [False, True])
        self.assertLess(b._reserve(b.flotte[0]), plein[0])
        self.assertEqual(b._reserve(b.flotte[1]), plein[1])
        self.assertFalse(b._drones_amarres)
        with self.assertRaisesRegex(OrdreInvalide, "trop loin"):       # l'un au hangar, l'autre dehors
            b.forcer("drones", {"repartir": {"A": [0]}})
        b.forcer("drones", {"drones": {"B": "bord"}})
        for _ in range(900):
            b._mouvement_bord((0., 0.))
            b._voler_drones()
        self.assertTrue(b._drones_amarres)
        b.forcer("drones", {"repartir": {"A": [0]}})
        self.assertEqual(etat(b), [("A", 2, "bord")])

    def test_il_part_d_ou_est_le_vaisseau(self):
        b = self.combat()
        for m in (b.nous, b.eux):                                   # en route, la coque compte ses kilomètres depuis le Soleil
            m.x += 1.5e8
        b.forcer("drones", {"drones": "interception"})
        b._voler_drones()
        self.assertLess(b.escadrille.distance(b.nous), 50)          # une seconde d'élan au plus, pas une unité astronomique

    def test_la_reserve_d_un_groupe_ne_rappelle_que_lui(self):
        b = self.combat()
        b.forcer("drones", {"repartir": {"B": [0]}, "drones": {"A": "interception", "B": "interception"}})
        b._voler_drones()
        b.carriere.drones_3d[b._ids_drones[id(b.flotte[0])]]["reserve"] = .1
        b._voler_drones()
        self.assertEqual(etat(b), [("A", 1, "interception"), ("B", 1, "bord")])

    def test_ils_gardent_de_quoi_rentrer(self):
        for mission in ("eclairage", "attaque", "interception"):
            b = self.combat()
            b.forcer("drones", {"drones": mission})
            loin = rentres = 0
            for t in range(3000):
                b._mouvement_bord((0., 0.))
                b.eux.avancer()
                b._voler_drones()
                loin = max(loin, b.escadrille.distance(b.nous))
                if mission == "interception" and t == 600:
                    self.assertEqual(b.mission(b.escadrille), mission)      # à son poste, l'escorte ne brûle rien
                    b.forcer("drones", {"drones": "bord"})
                rentres = t > 60 and b._drones_amarres
                if rentres:
                    break
            self.assertTrue(rentres, mission)
            self.assertGreater(loin, 40, mission)
            self.assertGreater(min(map(b._reserve, b.flotte)), 0, mission)


if __name__ == "__main__":
    unittest.main()
