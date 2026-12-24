import json
import unittest

from vaisseau import espace as E
from vaisseau.moteur import OrdreInvalide, Partie

BORD = {"tubes": 5, "montures": ["laser_lourd", "canon_rail"], "canaux": 4, "rapprochee": 1, "charges": list(E.MISSILES), "acc": .1}


def bataille(graine="g", adversaire="chasseur", ia="aucune", techno="fusion", bord=None, **options):
    return E.Bataille(Partie(graine), techno, ia, adversaire, bord=bord or BORD, **options)


def calme(b):
    """Plus personne ne décide ni ne tire : il ne reste que la physique."""
    b.modes = dict.fromkeys(b.modes, "capitaine")
    b.f = {**b.f, "missiles": 0, "acc": 0, "contre": 0, "rapprochee": 0}
    b.montures_lui = []
    return b


class Elan(unittest.TestCase):
    def test_sans_poussee_on_file_droit(self):
        b = calme(bataille())
        t, passe = E.croisement(b.nous, b.eux)
        for _ in range(600):
            b._seconde()
        t2, passe2 = E.croisement(b.nous, b.eux)
        self.assertAlmostEqual(t - 600, t2, places=3)
        self.assertAlmostEqual(passe, passe2, places=3)

    def test_pousser_deplace_le_croisement_sans_l_empecher(self):
        ecarts = {}
        for mode in ("approche", "balistique", "ecart"):
            b = calme(bataille())
            b.forcer("manoeuvre", {"mode": mode, "poussee": 100})
            for _ in range(1200):
                b._seconde()
            t, ecarts[mode] = E.croisement(b.nous, b.eux)
            self.assertGreater(t, 0)
        self.assertLess(ecarts["approche"], ecarts["balistique"])
        self.assertLess(ecarts["balistique"], ecarts["ecart"])

    def test_couper_les_moteurs_ne_freine_pas(self):
        b = calme(bataille())
        b.forcer("manoeuvre", {"mode": "cap", "angle": 90, "poussee": 100})
        for _ in range(100):
            b._seconde()
        b.forcer("manoeuvre", {"mode": "balistique"})
        vitesse = b.nous.vx, b.nous.vy
        self.assertGreater(b.nous.vy, 0)
        for _ in range(100):
            b._seconde()
        self.assertEqual((b.nous.vx, b.nous.vy), vitesse)


class Missiles(unittest.TestCase):
    def arrivee(self, regime, esquive):
        """(durée du vol, écart au passage) d'un tir de loin contre une cible qui pousse en travers."""
        b = calme(bataille())
        cible = b.eux
        s = E.Salve("V1", "nous", b.nous, {"penetrant": 1}, regime, 900, 9)
        for t in range(1, 5000):
            cible.avancer(0, esquive)
            avant = s.distance(cible)
            s.voler(cible)
            if b._arrive(s, cible, avant):
                return t, s.zem
        self.fail("jamais arrivé")

    def test_le_sprint_va_plus_vite_mais_se_laisse_eviter(self):
        rapide, loin = self.arrivee("sprint", .005)
        lent, pres = self.arrivee("croisiere", .005)
        self.assertLess(rapide, lent)
        self.assertGreater(loin, 100)
        self.assertLess(pres, 5)

    def test_la_reserve_ne_depasse_jamais_le_plein(self):
        b = calme(bataille())
        s = E.Salve("V1", "nous", b.nous, {"fusion": 1}, "croisiere", 900, 9)
        v = s.vx
        for _ in range(400):
            s.voler(b.eux)
        self.assertGreaterEqual(s.reserve, 0)
        self.assertLessEqual(E.hypot(s.vx - v, s.vy), s.dv + .01)

    def test_les_salves_froides_partent_ensemble(self):
        b = calme(bataille(missiles=20))
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "froid"})
        self.assertEqual(b.salves[0].regime, "froid")
        for _ in range(b.recharge + 1):
            b._seconde()
        b.forcer("tir", {"charge": {"penetrant": 2}, "regime": "croisiere"})
        self.assertEqual([len(s.vivants) for s in b.salves], [4])

    def test_un_tir_refuse_ne_change_rien(self):
        b = calme(bataille())
        avant = dict(b.soute), list(b.tubes)
        for o in ({"charge": {}}, {"charge": {"penetrant": 99}}, {"charge": {"penetrant": -1}}, {"charge": {"penetrant": True}}, {"charge": {"bombe": 1}}, {"charge": {"penetrant": 1}, "regime": "vite"}, {"charge": "x"}):
            with self.assertRaises(OrdreInvalide):
                b.forcer("tir", o)
        self.assertEqual((b.soute, b.tubes), avant)

    def test_la_soute_compte_juste(self):
        for n in range(0, 60, 7):
            self.assertEqual(sum(E.soute(n, list(E.MISSILES)).values()), n)


class Armes(unittest.TestCase):
    def test_l_obus_manque_ce_qui_manoeuvre_la_lumiere_non(self):
        b = bataille()
        loin = 2400
        self.assertLess(b._toucher("canon_rail", loin, .005, 800, 0)[0], b._toucher("canon_rail", loin, 0, 800, 0)[0] / 5)
        self.assertGreater(b._toucher("laser_lourd", loin, .005, 800, .5)[0], 400)

    def test_un_faisceau_s_etale(self):
        b = bataille()
        self.assertLess(b._toucher("laser_lourd", 8900, 0, 800, 0)[1], b._toucher("laser_lourd", 2000, 0, 800, 0)[1])

    def test_les_tourelles_du_bord_ne_sont_pas_toutes_pareilles(self):
        d = {"vaisseau": {"tuiles": [{"type": "arme", "etat": 1000}] * 2 + [{"type": "moteur", "etat": 1000}]}, "savoir": {"etats": {"laser_combat": 1, "aimants_haute_temperature": 2, "essaims": 0}}}
        bord = E.armes_du_bord(d)
        self.assertEqual(len(set(bord["montures"])), 2)
        self.assertNotIn("essaim", bord["charges"])


class Pupitres(unittest.TestCase):
    def test_un_officier_nomme_prend_son_poste(self):
        p = Partie("g")
        nom = p.equipage[2]["nom"]
        b = E.Bataille(p, "fusion", "aucune", "chasseur", bord=BORD, noms={"armement": nom})
        self.assertEqual(p.nom(b.postes["tir"]), nom)

    def test_l_officier_propose_et_rien_ne_part_sans_accord(self):
        b = bataille()
        while not any(p["pupitre"] == "tir" and "charge" in p["ordre"] for p in b.propositions):
            b._seconde()
            self.assertFalse(b.fin)
        self.assertEqual(b.tirs, 0)
        p = next(p for p in b.propositions if p["pupitre"] == "tir")
        b.valider(p["id"])
        self.assertEqual(b.tirs, 1)
        with self.assertRaises(OrdreInvalide):
            b.valider(p["id"])

    def test_un_refus_est_retenu(self):
        b = bataille()
        while not b.propositions:
            b._seconde()
        p = b.propositions[0]
        b.refuser(p["id"])
        for _ in range(60):
            b._seconde()
        self.assertFalse(any(q["ordre"] == p["ordre"] for q in b.propositions))

    def test_l_ordre_force_prime_sur_le_pupitre(self):
        b = bataille()
        b.confier("manoeuvre", "officier")
        b.forcer("manoeuvre", {"mode": "fuite", "poussee": 40})
        for _ in range(E.GARDE - 1):
            b._seconde()
        self.assertEqual(b.cap["mode"], "fuite")
        for _ in range(60):
            b._seconde()
        self.assertNotEqual(b.cap["mode"], "fuite")

    def test_l_ia_ne_tient_que_ce_qu_elle_sait(self):
        b = bataille(ia="fret")
        b.confier("defense", "ia")
        with self.assertRaises(OrdreInvalide):
            b.confier("manoeuvre", "ia")
        with self.assertRaises(OrdreInvalide):
            bataille().confier("defense", "ia")

    def test_une_ia_isolee_rend_la_main(self):
        b = bataille(ia="militaire")
        b.confier("defense", "ia")
        b.ia_muette = True
        b._seconde()
        self.assertEqual(b.modes["defense"], "officier")

    def test_un_pupitre_ne_commande_que_ses_affaires(self):
        with self.assertRaises(OrdreInvalide):
            bataille().forcer("drones", {"bouclier": False})


class Derouler(unittest.TestCase):
    def test_toutes_les_batailles_finissent_et_se_rejouent(self):
        for adversaire in E.FICHES:
            for armes in ("missiles", "essaim", "faisceaux", "brouilleurs"):
                b = E.derouler(bataille(adversaire, adversaire, armes=armes, renfort=1))
                self.assertIsNotNone(b.fin)
                self.assertTrue(all(0 <= v <= 1000 for v in b.p.modules.values()))
                self.assertGreaterEqual(min(b.stocks.values()), 0)
        a, b = (E.derouler(bataille("meme")) for _ in range(2))
        self.assertEqual(a.journal, b.journal)

    def test_le_tableau_ne_dit_que_ce_que_l_on_sait(self):
        b = bataille(techno="optique")
        while not any(s.camp == "ennemi" for s in b.salves):
            b._seconde()
        t = b.tableau()
        json.dumps(t)
        self.assertIsNone(next(s for s in t["salves"] if s["camp"] == "ennemi")["vrais"])
        self.assertIsNone(t["lui"]["portee"])
        self.assertEqual(t["lui"]["etat"], "état inconnu")

    def test_se_rendre(self):
        b = bataille()
        b.rendre()
        self.assertEqual(b.fin, "reddition")
        with self.assertRaises(OrdreInvalide):
            b.avancer(1)


if __name__ == "__main__":
    unittest.main()
