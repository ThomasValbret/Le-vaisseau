"""Missiles et drones livrés aux lois du vol, et à leur conduite quand plus personne ne les commande."""

import unittest
from math import hypot

from chantier import liaisons as CO
from chantier.carriere import Carriere
from chantier.interface import executer
from objets.atelier import modele as plan
from vaisseau import espace as E
from vaisseau.moteur import OrdreInvalide

from .test_espace import BORD, bataille, calme


def salve(b, regime="croisiere", nez=None, charge=None):
    s = E.Salve("V1", "nous", b.nous, charge or {"penetrant": 2}, regime, 900, 9, nez)
    b.salves.append(s)
    return s


class Vol(unittest.TestCase):
    def test_un_missile_s_allege_en_brulant(self):
        b = calme(bataille())
        s = salve(b, "sprint")
        debut = s.acc
        for _ in range(60):
            s.voler(b.eux)
        self.assertGreater(s.acc, debut * 1.2)

    def test_un_etage_vide_se_decroche(self):
        b = calme(bataille())
        s = salve(b, "sprint")
        (premier, depart, jet), (_, ensuite, _) = s.etages
        s.reserve = s.dv - premier + .01
        self.assertAlmostEqual(s.acc, depart * E.exp((premier - .01) / jet), 3)       # presque vide, il n'a jamais été aussi vif
        s.reserve = s.dv - premier
        self.assertAlmostEqual(s.acc, ensuite)
        self.assertGreater(s.dv, 5.5)                                                  # un SM-3 de 2026 atteint 4,5 km/s ; celui-ci fait mieux

    def test_largue_de_dos_il_se_tourne_avant_de_pousser(self):
        b = calme(bataille())
        dos, face = salve(b, nez=180.0), salve(b, "direct", nez=0.0)
        for _ in range(E.LARGAGE + E.TOURNER // 2 - 2):
            dos.voler(b.eux)
            face.voler(b.eux)
        self.assertEqual(dos.reserve, dos.dv)                   # il a tourné sans rien brûler
        self.assertEqual((dos.vx, dos.vy), (b.nous.vx, b.nous.vy))
        self.assertLess(face.reserve, face.dv)

    def test_eteint_il_garde_l_elan_du_vaisseau(self):
        b = calme(bataille())
        s = salve(b, "froid")
        for _ in range(300):
            s.voler(b.eux)
        self.assertAlmostEqual(s.x, b.nous.vx * 300)
        self.assertEqual(s.reserve, s.dv)

    def test_le_tir_direct_demande_la_proue(self):
        b = calme(bataille(missiles=20))
        b.nez = 90.0
        with self.assertRaises(OrdreInvalide):
            b.forcer("tir", {"charge": {"penetrant": 1}, "regime": "direct"})
        self.assertFalse(b.salves)
        b.nez = 0.0
        b.forcer("tir", {"charge": {"penetrant": 1}, "regime": "direct"})
        self.assertEqual(b.salves[0].attend, 0)

    def test_un_lanceur_orientable_tire_droit_sans_tourner_le_vaisseau(self):
        b = calme(bataille(bord={**BORD, "tubes": 5, "orientables": 2}, missiles=20))
        b.nez = 90.0
        with self.assertRaisesRegex(OrdreInvalide, "2 tubes orientables"):
            b.forcer("tir", {"charge": {"penetrant": 3}, "regime": "direct"})
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "direct"})
        self.assertEqual([bool(x) for x in b.tubes], [False] * 3 + [True] * 2)
        b.salves[0].voler(b.eux)
        self.assertLess(b.salves[0].reserve, b.salves[0].dv)    # il pousse tout de suite, déjà pointé
        with self.assertRaises(OrdreInvalide):
            b.forcer("tir", {"charge": {"penetrant": 1}, "regime": "direct"})
        b.forcer("tir", {"charge": {"penetrant": 1}, "regime": "croisiere"})     # les tubes fixes larguent toujours

    def test_le_lanceur_orientable_du_chantier_arme_la_bataille(self):
        c = Carriere(graine="affut")
        d = c.exporter()
        avant = E.armes_du_bord(d)
        t = next(t for t in d["vaisseau"]["tuiles"] if t["type"] == "lance_missiles")
        t["type"] = "affut_missiles"
        apres = E.armes_du_bord(d)
        self.assertEqual((avant["orientables"], apres["orientables"]), (0, 2))
        self.assertEqual(apres["tubes"], avant["tubes"] - 1)

    def test_passe_au_large_il_revient_s_il_en_a_de_quoi(self):
        b = calme(bataille())
        s = salve(b)
        s.x, s.y, s.vx, s.vy = b.eux.x + 50, b.eux.y, b.eux.vx + 3, b.eux.vy    # il s'éloigne doucement
        self.assertTrue(s.peut_revenir(b.eux))
        s.retour, loin = True, 0
        for _ in range(400):
            s.voler(b.eux)
            b.eux.avancer()
            loin = max(loin, s.distance(b.eux))
            if s.distance(b.eux) < 5:
                break
        self.assertGreater(loin, 50)
        self.assertLess(s.distance(b.eux), 40)
        s.vx = b.eux.vx + 200
        s.retour = False
        self.assertFalse(s.peut_revenir(b.eux))


class Froid(unittest.TestCase):
    def poste(self):
        b = calme(bataille(missiles=20))
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "froid"})
        return b, b.salves[0]

    def test_il_derive_sur_un_souffle_puis_s_allume_ou_il_est(self):
        b, s = self.poste()
        b.forcer("tir", {"salve": s.id, "ecarter": "gauche"})
        with self.assertRaises(OrdreInvalide):
            b.forcer("tir", {"salve": s.id, "ecarter": "droite"})
        for _ in range(600):
            b._seconde()
        self.assertAlmostEqual(s.distance(b.nous), 600, delta=60)
        self.assertFalse(s.allumee())
        b.forcer("tir", {"salve": s.id})
        self.assertTrue(s.allumee())

    def test_une_salve_postee_ailleurs_ne_rejoint_pas_les_autres(self):
        b, s = self.poste()
        s.y += 2000
        for _ in range(b.recharge + 1):
            b._seconde()
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "croisiere"})
        self.assertEqual([len(x.vivants) for x in b.salves], [2, 2])
        self.assertTrue(all(x.regime == "croisiere" for x in b.salves))

    def test_une_salve_ecartee_attend_son_propre_ordre(self):
        b, s = self.poste()
        b.forcer("tir", {"salve": s.id, "ecarter": "droite"})
        for _ in range(b.recharge + 1):
            b._seconde()
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "direct"})
        self.assertEqual([x.regime for x in b.salves], ["froid", "direct"])
        b.forcer("tir", {"allumer": True})
        self.assertEqual([x.regime for x in b.salves], ["croisiere", "direct"])

    def test_venir_d_ailleurs_prend_sa_defense_a_revers(self):
        b, s = self.poste()
        self.assertEqual(b._de_face(s), 1)
        s.x = b.eux.x + 3000
        s.y = b.eux.y
        self.assertAlmostEqual(b._de_face(s), .5)


class Minuterie(unittest.TestCase):
    def test_perdu_il_se_detruit_apres_l_impact_prevu(self):
        for delai in (60, 300):
            b = calme(bataille())
            b.forcer("tir", {"delai": delai})
            s = salve(b)
            b._minuterie(s)
            prevu = s.arrivee(b.eux)
            self.assertAlmostEqual(s.limite, prevu + delai, delta=1)
            b.p.modules["com"] = 0                             # plus de liaison : la minuterie ne bouge plus
            limite, b.t = s.limite, round(prevu)
            self.assertFalse(b._minuterie(s))
            self.assertEqual(s.limite, limite)
            b.t = limite + 1
            self.assertTrue(b._minuterie(s))

    def test_guide_il_attend_ses_ordres_aussi_longtemps_qu_il_faut(self):
        b = calme(bataille())
        s = salve(b, "froid")
        for b.t in range(0, 4000, 500):
            self.assertFalse(b._minuterie(s))


class Conduite(unittest.TestCase):
    def dehors(self, mode, epargner=True, mission="attaque"):
        b = calme(bataille(drones=2, bord={**BORD, "flotte": [plan("chasseur").exporter()] * 2, "conduite": {"mode": mode, "epargner": epargner}}))
        b.forcer("drones", {"drones": mission})
        b._suivre_liaison()
        self.assertFalse(b.coupee)
        b.p.modules["com"] = 0
        b._suivre_liaison()
        return b

    def test_sans_liaison_chaque_conduite_donne_sa_mission(self):
        for mode, attendu in (("proteger", "interception"), ("rentrer", "bord"), ("poursuivre", "eclairage"), ("achever", "attaque")):
            b = self.dehors(mode, mission="eclairage")
            self.assertEqual(b.ordres["drones"], attendu, mode)
            with self.assertRaises(OrdreInvalide):
                b._appliquer("drones", {"drones": "brouillage"})

    def test_plus_personne_a_proteger(self):
        b = self.dehors("proteger")
        for q in b.p.equipage.values():
            q["sante"] = 0
        b._suivre_liaison()
        self.assertEqual(b.ordres["drones"], "attaque")

    def test_le_controle_direct_revient_avec_la_liaison(self):
        b = self.dehors("proteger")
        b.p.modules["com"] = 1000
        b._suivre_liaison()
        self.assertFalse(b.coupee)
        b.forcer("drones", {"drones": "attaque"})
        self.assertEqual(b.ordres["drones"], "attaque")

    def test_la_retenue_desarme_sans_tuer(self):
        b = self.dehors("achever", True)
        avant = b.ennemi
        b._coup_porte({"coque": 40, "modules": 0, "electronique": 0, "equipage": 0})
        self.assertEqual((b.ennemi, b.sourd), (avant, 40))
        b = self.dehors("achever", False)
        b._coup_porte({"coque": 400, "modules": 0, "electronique": 0, "equipage": 0})
        self.assertLess(b.ennemi, avant)

    def test_sans_noyau_un_drone_seul_ne_tire_plus(self):
        for tete in (True, False):
            b = self.dehors("achever")
            if not tete:
                for p in b.flotte:
                    for x in p.pieces:
                        if x["id"] == "cerveau_simple":
                            x["etat"] = 0
            b.escadrille.x, b.escadrille.y = b.eux.x - 500, b.eux.y
            b._drones_combattent()
            self.assertEqual(bool(b._coups), tete)


class Camp(unittest.TestCase):
    def test_l_onu_protege_et_retient_ses_coups(self):
        c = Carriere()
        r = CO.reglee(c)
        self.assertEqual((r["mode"], r["epargner"], r["delai"]), ("proteger", True, 60))

    def test_les_autres_suivent_leur_doctrine(self):
        s = Carriere().societe
        for camp in s["pouvoir"]:
            r = CO.du_camp(s, camp)
            self.assertIn(r["mode"], CO.CONDUITES)
            if camp != "ONU" and s["pouvoir"][camp] and (n := CO.DO.niveau(s, s["pouvoir"][camp], "autonomes")) is not None:
                self.assertEqual(r["mode"], CO.SELON[n])

    def test_le_capitaine_decide_puis_rend_la_main(self):
        c = Carriere()
        for ligne in ("liaison achever", "liaison epargner non", "liaison delai 120"):
            c = executer(c, ligne)[0]
        self.assertEqual(CO.reglee(c), {"mode": "achever", "epargner": False, "delai": 120})
        for faux in ("liaison tuer", "liaison delai 5"):
            self.assertNotIn("ont pour conduite", executer(c, faux)[1])
        self.assertEqual(CO.reglee(Carriere.importer(c.exporter()))["delai"], 120)
        c = executer(c, "liaison camp")[0]
        self.assertEqual(CO.reglee(c)["mode"], "proteger")


if __name__ == "__main__":
    unittest.main()
