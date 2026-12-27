"""Les missiles dessinés à bord : la table, la soute, le prix, et ce qu'il en reste après un combat."""

import unittest

from chantier.vaisseau import Interdit
from objets.drones import Refus
from objets.catalogue import TECHNOS
from objets.munitions import JET, MODELES, TOURNER, Munition
from vaisseau import arsenal, espace, missiles
from vaisseau.jeu import Jeu

TOUT = frozenset(TECHNOS)
AIGUILLE = list(MODELES["aiguille"][1])


def jeu(sues=TOUT):
    j = Jeu(graine="missiles")
    c = j.c
    for t in sues:
        c.bord.etats[t] = 2
    c.credits = 50_000
    return j


def agir(j, faire, **kw):
    r = j.agir({"type": "missile", "faire": faire, **kw})
    return r["port"]["armement"]["table"], r["refus"]


class Table(unittest.TestCase):
    def test_sans_la_technologie_rien_a_dessiner(self):
        t, _ = agir(jeu(()), "nouveau")
        self.assertEqual(t["rayons"], {})
        with self.assertRaises(Interdit):
            missiles.dessiner({"nom": "M", "pieces": []}, "poser", {"id": "corps_court"}, ())

    def test_piece_par_piece_et_la_table_dit_ce_qui_manque(self):
        j = jeu()
        agir(j, "nouveau")
        for x in AIGUILLE[:-1]:
            t, _ = agir(j, "poser", id=x)
        self.assertIn("nez", t["plan"]["probleme"])
        self.assertIn("nez", agir(j, "garder")[1])
        t, _ = agir(j, "poser", id="nez_thermique")
        self.assertIsNone(t["plan"]["probleme"])
        self.assertEqual(t["plan"]["bilan"]["cherche"], ["thermique"])

    def test_un_autre_corps_remplace_le_premier(self):
        p = missiles.dessiner({"nom": "M", "pieces": AIGUILLE}, "poser", {"id": "corps_long"}, TOUT)
        self.assertEqual([x for x in p["pieces"] if x.startswith("corps")], ["corps_long"])

    def test_un_etage_s_ajoute_sans_remplacer_le_moteur(self):
        p = missiles.dessiner({"nom": "M", "pieces": AIGUILLE}, "poser", {"id": "etage_poudre"}, TOUT)
        self.assertEqual(sorted(p["pieces"]), sorted([*AIGUILLE, "etage_poudre"]))
        nu, deux = Munition(AIGUILLE, ()), Munition(p["pieces"], ())
        self.assertGreater(deux.reserve, 1.7 * nu.reserve)
        self.assertEqual((deux.seche, len(deux.vol)), (nu.seche, 2))
        with self.assertRaises(Refus):                       # un corps court n'en pousse qu'un
            Munition([*p["pieces"], "etage_poudre"], ())

    def test_les_technologies_ameliorent_la_poudre(self):
        jet = lambda sues: Munition(AIGUILLE, sues).vol[0][2]
        self.assertTrue(2.7 < jet(()) < jet(TOUT) < 3.5)     # l'énergie d'une poudre a une limite

    def test_chaque_piece_pese(self):
        nu, charge = Munition(AIGUILLE, ()), Munition([*AIGUILLE, "peau_munition"], ())
        self.assertLess(charge.acceleration, nu.acceleration)
        self.assertLess(charge.reserve, nu.reserve)

    def test_la_peinture_cache_moins_que_la_peau(self):
        def furtif(*plus):
            return Munition(["corps_long", *AIGUILLE[1:], *plus], ()).objet.valeurs.get("furtif", 0)
        self.assertTrue(0 == furtif() < furtif("peinture_munition") < furtif("peau_munition") < furtif("peinture_munition", "peau_munition") < 1000)
        self.assertLess(furtif(*["peinture_munition"] * 4), 1000)

    def test_les_jets_froids_le_tournent_et_le_postent_mieux(self):
        m = Munition([*AIGUILLE, "jets_froids"], ())
        self.assertGreater(m.gaz, JET)
        self.assertLess(m.tourner, TOURNER)
        arsenal.inscrire("bord:essai", m)
        self.addCleanup(arsenal.MISSILES.pop, "bord:essai")
        s = espace.Salve("V", "nous", espace.Mobile(0, 0, 0, 0), {"bord:essai": 1}, "froid", 900, 9, 0.0)
        s.ecarter(espace.Mobile(1000, 0, 0, 0), 1)
        self.assertAlmostEqual(s.vy, m.gaz)


class Soute(unittest.TestCase):
    def setUp(self):
        self.j = jeu()
        self.j._ligne({"ligne": "munitions plein"})
        self.j.fil and self.j._attendre()
        agir(self.j, "modele", id="aiguille")
        self.assertIsNone(agir(self.j, "garder")[1])
        self.cle = next(m["cle"] for m in self.j.etat()["port"]["armement"]["missiles"] if m["nom"] == "Aiguille")

    def charger(self, n):
        return self.j.agir({"type": "armement", "soute": {self.cle: n}})

    def test_il_se_paie_et_se_reprend_a_moitie(self):
        c, moitie = self.j.c, self.j.c.statut()["ravitaille"]
        prix = next(m["supplement"] for m in self.j.etat()["port"]["armement"]["missiles"] if m["cle"] == self.cle)
        self.assertEqual(prix, missiles.supplement(Munition(AIGUILLE, espace.connues(c.exporter())), moitie))
        avant = c.credits
        self.assertIsNone(self.charger(3)["refus"])
        self.assertEqual(c.credits, avant - 3 * prix)
        self.charger(3)
        self.assertEqual(c.credits, avant - 3 * prix)           # les mêmes ne se paient pas deux fois
        self.charger(1)
        self.assertEqual(c.credits, avant - 3 * prix + 2 * prix // 2)
        c.credits = 0
        self.assertIn("crédits", self.charger(5)["refus"])

    def test_un_dessin_en_soute_ne_s_efface_pas(self):
        self.charger(2)
        self.assertIn("débarquez", agir(self.j, "effacer", nom="Aiguille")[1])
        self.charger(0)
        self.assertEqual(agir(self.j, "effacer", nom="Aiguille")[0]["dessins"], [])

    def test_il_part_au_combat_meme_dans_une_partie_rechargee(self):
        self.charger(2)
        d = self.j.c.exporter()
        arsenal.MISSILES.pop(self.cle)                          # un autre programme, qui n'a jamais vu ce dessin
        bord = espace.armes_du_bord(d)
        self.assertEqual(bord["soute"][self.cle], 2)
        self.assertIn(self.cle, bord["charges"])
        self.assertEqual(arsenal.MISSILES[self.cle]["nom"], "Aiguille")

    def test_les_armuriers_n_en_chargent_jamais_d_eux_memes(self):
        self.assertNotIn(self.cle, arsenal.charger(40, ["penetrant", "leurre", self.cle]))

    def test_les_tires_ne_reviennent_pas(self):
        a = {"soute": {self.cle: 4, "leurre": 2}}
        missiles.apres_combat(a, {self.cle: 1, "penetrant": 5})
        self.assertEqual(a["soute"], {self.cle: 1, "leurre": 2})

    def test_un_drone_peut_le_porter(self):
        d = self.j.c.exporter()
        self.assertIn(self.cle, missiles.propres(d, TOUT))
        t = self.j.agir({"type": "atelier", "faire": "montrer"})["atelier"]
        self.assertIn(self.cle, [m["id"] for m in t["munitions"]])


if __name__ == "__main__":
    unittest.main()
