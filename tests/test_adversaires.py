"""Plusieurs adversaires dans une bataille, et le convoi : vaisseau/adversaires.py."""
import json
import unittest

from chantier import bord3d as B3
from chantier import quarts as Q
from chantier.carriere import Carriere
from tests.aide import officiers
from tests.test_espace import BORD
from vaisseau import campagne as K
from vaisseau import espace as E
from vaisseau.adversaires import SOURD
from vaisseau.moteur import OrdreInvalide, Partie
from vaisseau.objectifs import _percer


def bataille(*autres, graine="t", adversaire="chasseur", bord=None, **o):
    return E.Bataille(Partie(graine), "fusion", "militaire", adversaire, bord={**BORD, **(bord or {})}, autres=autres, **o)


def passif(b):
    b.modes = dict.fromkeys(b.modes, "capitaine")
    return b


class Presences(unittest.TestCase):
    def test_chacun_a_sa_place_ses_armes_et_ses_yeux(self):
        b = bataille("suiveur", "corsaire")
        e, f, h = b.adversaires
        self.assertEqual([a.id for a in b.adversaires], ["E", "F", "G"])
        self.assertLess(e.eux.distance(f.eux), 3300)           # le suiveur vole avec son meneur
        self.assertGreater(e.eux.distance(h.eux), 8000)        # l'autre arrive de son côté
        self.assertEqual(len({id(a.f) for a in b.adversaires}), 3)
        self.assertEqual((len(f.tubes_lui), f.suit), (1, e))
        f.ennemi, f.piste_lui = 400, object()
        self.assertEqual((b.ennemi, b.piste_lui), (1000, None))

    def test_un_duel_ne_change_pas_parce_que_d_autres_pourraient_venir(self):
        """Les hasards du premier ne dépendent pas des autres."""
        a, b = bataille(), bataille("suiveur")
        self.assertEqual((a.eux.x, a.eux.y, a.tubes_lui), (b.eux.x, b.eux.y, b.tubes_lui))

    def test_meme_graine_meme_bataille(self):
        t = [E.derouler(bataille("suiveur", "chasseur", cargos=3)) for _ in range(2)]
        self.assertEqual(t[0].journal, t[1].journal)
        self.assertTrue(json.dumps(t[0].tableau()))

    def test_au_plus_huit_et_des_types_connus(self):
        for autres in (["suiveur"] * 8, ["dragon"]):
            with self.assertRaises(OrdreInvalide):
                bataille(*autres)

    def test_leurs_salves_portent_leur_lettre(self):
        b = passif(bataille("suiveur"))
        while b.t < 1500 and not {s.id[0] for s in b.salves} >= {"E", "F"}:
            b._seconde()
        self.assertEqual({s.id[0]: s.adv.id for s in b.salves}, {"E": "E", "F": "F"})


class Viser(unittest.TestCase):
    def setUp(self):
        self.b = passif(bataille("suiveur", "chasseur"))
        self.e, self.f, self.g = self.b.adversaires

    def test_la_cible_du_bord(self):
        self.b.forcer("tir", {"viser": "G"})
        self.assertIs(self.b.eux, self.g.eux)
        self.assertEqual([a["vise"] for a in self.b.tableau()["adverses"]], [False, False, True])
        with self.assertRaises(OrdreInvalide):
            self.b.forcer("tir", {"viser": "Z"})

    def test_une_salve_vers_un_autre_puis_reorientee(self):
        self.b.forcer("tir", {"charge": {"penetrant": 2}, "contre": "F"})
        s = self.b.salves[0]
        self.assertIs(s.adv, self.f)
        self.b.forcer("tir", {"salve": s.id, "contre": "G"})
        self.assertIs(s.adv, self.g)
        self.assertIs(self.b.vise, self.e)

    def test_une_salve_touche_celui_qu_elle_vise(self):
        self.b.forcer("tir", {"viser": "F"})
        self.b.forcer("tir", {"charge": {"penetrant": 5}, "contre": "F"})
        self.f.f["contre"] = 0
        while not self.f.fin and self.b.t < 4000 and not self.b.fin:
            self.b._seconde()
        self.assertEqual(self.f.fin, "detruit")
        self.assertEqual(self.e.ennemi, 1000)
        self.assertFalse(self.b.fin)

    def test_chaque_tourelle_peut_avoir_la_sienne(self):
        b = self.b
        b.forcer("tir", {"monture": 0, "emploi": "attaque", "contre": "F"})
        self.f.eux.x, self.f.eux.y, self.f.eux.vx, self.f.eux.vy = b.nous.x + 900, b.nous.y, b.nous.vx, b.nous.vy
        b.forcer("tir", {"monture": 0, "emploi": "attaque"})     # l'emploi seul ne change pas la cible
        for _ in range(60):
            b._tirer_montures()
            b.t += 1
        self.assertLess(self.f.ennemi, 1000)
        self.assertEqual(self.e.ennemi, 1000)
        x = b.tableau()["montures"][0]
        self.assertEqual((x["contre"], x["distance"]), ("F", 900))

    def test_un_groupe_de_drones_va_vers_le_sien(self):
        b = passif(bataille("chasseur", drones=4))
        b.forcer("drones", {"repartir": {"B": 2}})
        b.forcer("drones", {"drones": "attaque", "viser": {"B": "F"}})
        for _ in range(900):
            b._voler_drones()
        a, g = b.groupes
        e, f = (x.eux for x in b.adversaires)
        self.assertLess(g.distance(f), g.distance(e))
        self.assertLess(a.distance(e), a.distance(f))
        self.assertEqual([x["contre"] for x in b.vue_groupes()], [None, "F"])

    def test_manoeuvrer_par_rapport_a_un_autre(self):
        b = self.b
        b.forcer("manoeuvre", {"mode": "fuite", "poussee": 100, "de": "G"})
        self.assertIs(b._repere(), self.g)
        b.forcer("manoeuvre", {"poussee": 50})
        self.assertIs(b._repere(), self.g)
        b.forcer("manoeuvre", {"mode": "fuite"})
        self.assertIs(b._repere(), self.e)


class Sorties(unittest.TestCase):
    def setUp(self):
        self.b = passif(bataille("suiveur", "corsaire", adversaire="corsaire"))
        self.e, self.f, self.g = self.b.adversaires

    def test_le_combat_dure_jusqu_au_dernier(self):
        b = self.b
        self.f.ennemi = 0
        b._juger()
        self.assertEqual((self.f.fin, b.fin), ("detruit", None))
        self.g.ennemi = 0
        b._juger()
        self.e.ennemi = 0
        b._juger()
        self.assertEqual((b.fin, b.restant()), ("detruit", 0))

    def test_le_meneur_cede_et_les_siens_avec_lui(self):
        self.e.ennemi = 100
        self.b._juger()
        self.assertEqual((self.e.fin, self.f.fin, self.g.fin, self.b.fin), ("rupture", "rupture", None, None))
        self.assertIs(self.b.vise, self.g)

    def test_le_meneur_detruit_ils_se_battent_encore(self):
        self.e.ennemi = 0
        self.b._juger()
        self.assertEqual((self.e.fin, self.f.fin), ("detruit", None))

    def test_nos_salves_changent_de_but_si_on_les_guide_encore(self):
        b = self.b
        b.forcer("tir", {"charge": {"penetrant": 2}})
        s = b.salves[0]
        self.e.ennemi = 0
        b._juger()
        self.assertIs(s.adv, b.vise)
        self.assertFalse(b.vise.fin)
        b.p.modules["com"] = 0
        b.vise.ennemi = 0
        b._juger()
        self.assertEqual(b.salves, [])

    def test_treve_avec_celui_que_l_on_vise(self):
        self.e.ennemi = 600
        self.b.appeler()
        self.assertEqual((self.e.fin, self.b.fin), ("treve", None))
        self.assertIs(self.b.vise, self.g)

    def test_ouvrir_la_ligne_se_compte_sur_tous(self):
        b = passif(bataille("suiveur", adversaire="barrage"))
        b.adversaires[0].ennemi = 300
        b.fin = "croisement"
        self.assertLess(b.restant(), 500)
        self.assertEqual(_percer(b)[0], 0)


class SeParler(unittest.TestCase):
    def test_ce_que_l_un_voit_les_autres_l_apprennent(self):
        b = passif(bataille("chasseur"))
        e, f = b.adversaires
        for a in (e, f):
            a.piste_nous = E.Mobile(0, 0, 0, 0)
        b.t = 30
        e.piste_nous, e.vu_nous = None, 30
        f.sourd = SOURD
        b._se_prevenir()
        self.assertIsNotNone(f.piste_nous)       # son électronique est morte : il n'entend rien
        f.sourd = 0
        b._se_prevenir()
        self.assertIsNone(f.piste_nous)

    def test_deux_paires_d_yeux_ecartees_visent_mieux(self):
        seul, deux = passif(bataille()), passif(bataille("chasseur"))
        for b in (seul, deux):
            for _ in range(900):
                b._seconde()
        self.assertGreater(deux.adversaires[0].solution_lui, seul.solution_lui)

    def test_un_tir_se_voit_de_tous(self):
        b = passif(bataille("chasseur"))
        for a in b.adversaires:
            a.piste_nous = E.Mobile(0, 0, 0, 0)
        b.forcer("tir", {"charge": {"penetrant": 1}})
        self.assertEqual([a.piste_nous for a in b.adversaires], [None, None])

    def test_leur_defense_couvre_un_voisin(self):
        b = passif(bataille("suiveur"))
        e, f = b.adversaires
        f.f["contre"] = 0
        b.forcer("tir", {"charge": {"penetrant": 2}, "contre": "F"})
        s = b.salves[0]
        s.x, s.y = e.eux.x - 3000, e.eux.y
        b._defendre()
        self.assertTrue(b.contres)


class Officiers(unittest.TestCase):
    def test_l_officier_change_de_cible_mais_pas_contre_le_capitaine(self):
        b = bataille("chasseur")
        e, f = b.adversaires
        f.eux.x, f.eux.y = 8000, 0
        self.assertEqual(b._conseiller("tir")[0], {"viser": "F"})
        b.forcer("tir", {"viser": "E"})
        self.assertNotIn("viser", b._conseiller("tir")[0])

    def test_il_s_ecarte_du_plus_dangereux(self):
        b = bataille("chasseur")
        e, f = b.adversaires
        e.eux.y, e.eux.vy = 40_000, 0
        f.eux.y, f.eux.vy, f.eux.vx = 0, 0, -12
        self.assertEqual(b._conseiller("manoeuvre")[0]["de"], "F")

    def test_un_petit_engin_ne_vide_pas_les_tubes(self):
        b = bataille("suiveur")
        f = b.adversaires[1]
        f.eux.x, f.eux.y = 9000, 0
        b.forcer("tir", {"viser": "F"})
        for x in b.montures:
            x["etat"] = 0
        o = b._conseiller("tir")[0]
        self.assertLessEqual(sum(o["charge"].values()), 3)
        b._appliquer("tir", o)
        self.assertIsNone(b._conseiller("tir"))

    def test_ils_menent_seuls_une_bataille_a_quatre(self):
        combats = [E.derouler(bataille("suiveur", "suiveur", graine=f"g{g}")) for g in range(3)]
        self.assertTrue(all(b.fin for b in combats))
        self.assertGreaterEqual(sum(bool(a.fin) for b in combats for a in b.adversaires), 3)


class NotreVaisseau(unittest.TestCase):
    """Notre bord est un vaisseau comme les autres : seul le détail de sa simulation change."""

    def test_il_est_du_meme_objet_que_les_autres(self):
        b = bataille(cargos=1)
        self.assertIsInstance(b.bord, type(b.vise))
        self.assertIs(b.bord.eux, b.nous)
        self.assertEqual((b.bord.camp, b.bord.avis, b.bord.signature(b)), ("nous", "ami", b.signature()))
        avant, b.p.modules["com"] = b.bord.ennemi, 0
        self.assertLess(b.bord.ennemi, avant)
        self.assertNotIn(b.bord, b.batiments)        # la Bataille le simule elle-même, pièce par pièce

    def test_un_adversaire_nous_suit_et_nous_vise_comme_n_importe_qui(self):
        b = passif(bataille(cargos=1))
        self.assertIs(b.vise.proie, b.bord)
        self.assertIs(type(b.vise.pistes[b.bord]), type(b.vise.pistes[b.convoi[0]]))
        while b.t < 1500 and not b.salves:
            b._seconde()
        self.assertIn(b.salves[0].but, (b.bord, b.convoi[0]))

    def test_un_coup_reste_a_celui_qu_il_touche(self):
        """Un coup peut nous faire changer de cible pendant que la salve arrive : la suite de la salve ne saute pas sur l'autre."""
        b = passif(bataille("suiveur"))
        e, f = b.adversaires
        b._designer(e)
        b._notre_coup = lambda: b._designer(f)
        b._reussit = lambda *a: True
        b._eclater = lambda m, elan, *a: (1, elan, 0)
        s = E.Salve("V1", "nous", b.eux, {"penetrant": 4}, "croisiere", 900, 4)
        b._impact(s)
        self.assertIs(b.vise, f)
        self.assertLess(e.ennemi, 1000)
        self.assertEqual(f.ennemi, 1000)


class Convoi(unittest.TestCase):
    def test_ils_suivent_a_la_mesure_de_leurs_moteurs(self):
        b = passif(bataille(cargos=4))
        b.forcer("manoeuvre", {"mode": "cap", "angle": 90, "poussee": 100})
        for _ in range(300):
            b._seconde()
        c = b.convoi[0]
        self.assertGreater(b.nous.distance(c), 5)
        self.assertLessEqual(c.vy, .0005 * 301)

    def test_plus_on_les_couvre_plus_ils_sont_serres(self):
        loin, pres = (bataille(cargos=4, couverture=k) for k in (500, 200))
        self.assertGreater(loin.nous.distance(loin.convoi[3]), pres.nous.distance(pres.convoi[3]))

    def test_une_salve_sur_un_cargo_ne_nous_touche_pas(self):
        b = passif(bataille(adversaire="drones", cargos=4, couverture=1000))
        b.stocks["antimissiles"] = b.rapprochee = 0
        b.canaux = 1
        while not b.fin and b.cargos == 4 and b.t < 5000:
            b._seconde()
        self.assertEqual((b.cargos, b.impacts), (3, 0))
        self.assertEqual(sum(c["perdu"] for c in b.tableau()["convoi"]), 1)

    def test_un_cargo_est_un_vaisseau_comme_un_autre(self):
        """Même objet, mêmes dégâts, mêmes yeux ; et l'on peut en amener un que l'on a décrit soi-même."""
        b = bataille(cargos=["cargo", {"nom": "minéralier", "fiche": {"masse": 20_000, "acc": .2}, "coque": 7}])
        self.assertTrue(all(isinstance(c, type(b.vise)) and c in b.batiments and c.camp == "nous" for c in b.convoi))
        self.assertEqual((b.cargos, b.convoi[1].gabarit["coque"], b._nommer(b.convoi[1])), (2, 7, "minéralier C2"))
        c = b.convoi[0]
        with b._sur(c):
            b._blesser_lui(50)
        self.assertLess(c.ennemi, 1000)
        self.assertFalse(c.fin)                      # entamé, il suit encore
        with b._sur(c):
            b.ennemi = 0
        b._juger()
        self.assertEqual((c.fin, b.cargos, b.fin), ("detruit", 1, None))

    def test_on_ne_vise_pas_les_siens(self):
        b = bataille(cargos=2)
        self.assertNotIn("C1", [x["id"] for x in b.tableau()["adverses"]])
        with self.assertRaisesRegex(OrdreInvalide, "des nôtres"):
            b.forcer("tir", {"viser": "C1"})

    def test_s_ils_nous_perdent_ils_se_rabattent_sur_les_cargos(self):
        b = bataille(cargos=2)
        a = b.vise
        self.assertIs(b._choisir_proie(a), b.bord)
        a.piste_nous = a._trace_nous
        self.assertIn(b._choisir_proie(a), b.convoi)

    def test_le_convoi_garde_ses_noms_au_milieu_des_inconnus(self):
        b = bataille(cargos=2, allies=("escorteur",), neutres=("marchand",))
        self.assertEqual([(c.id, c.avis) for c in b.convoi], [("C1", "ami"), ("C2", "ami")])
        self.assertEqual({a.avis for a in b.batiments if a not in b.convoi}, {"inconnu"})
        E.derouler(b)
        self.assertTrue(b.fin)


class EnCarriere(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("a")
        officiers(self.c)
        self.c.partir()

    def test_un_renfort_est_un_engin_de_plus(self):
        class Ecran:
            bataille = None
        b = K.engager(self.c, "chasseur", Ecran(), renfort=2)
        self.assertEqual(([a.adversaire for a in b.adversaires], b.renfort), (["chasseur", "suiveur", "suiveur"], 0))
        t = K.engager(self.c, "chasseur", None, renfort=2)        # par tableaux, il grossit les salves
        self.assertEqual(t.renfort, 2)

    def test_un_combat_des_l_appareillage_se_joue_a_sa_distance(self):
        """La coque prend sa place dans le système avant le branle-bas, sinon l'ennemi se retrouvait à une unité astronomique."""
        c = Carriere("a")
        officiers(c)
        Q.activer(c)
        B3.ouvrir(c)
        c.partir()

        class Ecran:
            bataille = None
        b = K.engager(c, "chasseur", Ecran(), cargos=2)
        self.assertTrue(hasattr(b, "carriere"))
        passif(b)._seconde()
        self.assertLess(b.distance(), 70_000)
        self.assertLess(b.nous.distance(b.convoi[0]), 500)

    def test_plus_le_monde_est_tendu_moins_on_vient_seul(self):
        def escortes(hostilite):
            self.c.monde["hostilite"] = dict.fromkeys(self.c.monde["hostilite"], hostilite)
            n = 0
            for j in range(200):
                self.c.jour = j
                n += bool(K.accompagnes(self.c, "chasseur"))
            return n
        self.assertEqual(escortes(30), 0)
        self.assertGreater(escortes(90), escortes(50))


if __name__ == "__main__":
    unittest.main()
