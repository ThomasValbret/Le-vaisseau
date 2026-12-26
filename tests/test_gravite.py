"""La Parole en vol libre, en manœuvre et sous faible poussée."""
import unittest
from math import exp, inf

from chantier import gravite as G
from chantier import pesanteur as PS
from chantier import vie
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit, Vaisseau

from .aide import module_ancien_vaisseau, officiers

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


class Physique(unittest.TestCase):
    def setUp(self):
        self.v = Vaisseau.depart()
        self.a = self.v.bilan(20)["acceleration"]

    def test_acceleration_et_freinage_ont_le_meme_bas(self):
        self.assertGreater(self.a, 0)
        self.assertLess(self.a / G.G, 0.02)
        for minute, nom in ((360, "accélération"), (1080, "freinage")):
            self.assertEqual(G.phase({}, 1, minute, self.a), (nom, self.a, False))
        self.assertTrue(G.phase({}, 1, 0, self.a)[2])
        self.assertEqual(G.phase({}, 1, 720, self.a), ("retournement", 0, True))
        self.assertEqual(G.phase({}, 1, 1440, self.a), ("à quai", 0, False))
        self.assertEqual(G.phase({}, 1, 300, 0)[1], 0)

    def test_retournement_par_troncon(self):
        self.assertEqual(list(G.troncons({"troncons": [1, 4]}, 3)), [(0, 1440), (1440, 4320)])
        for minute in [720, 2160]:
            self.assertEqual(G.phase({"ua": 30}, 2, minute, self.a)[0], "retournement")

    def test_hydrostatique_et_air_isotherme(self):
        self.assertEqual(G.delta_p(1000, 0, 2), 0)
        self.assertAlmostEqual(G.delta_p(1000, self.a, 2), 1000 * self.a * 2, places=1)
        self.assertAlmostEqual(G.delta_p(1000, self.a, -2), -1000 * self.a * 2, places=1)
        self.assertEqual(set(G.pressions(self.v, 0).values()), {G.PRESSION})
        air = G.pressions(self.v, self.a)
        self.assertAlmostEqual(air[6, 3] / air[4, 3], exp(4 * self.a / G.RT_AIR), places=11)
        self.assertEqual(air[4, 3], air[4, 7])
        for zone, _ in self.v.compartiments():
            self.assertAlmostEqual(sum(air[p] for p in zone) / len(zone), G.PRESSION)
        self.assertNotIn((6, 1), air)

    def test_breche_localisee_porte_verrouillee_puis_reparation(self):
        self.v.frapper((3, 6), 1800)
        air = G.pressions(self.v, 0)
        self.assertEqual(air[4, 3], 0)
        self.assertEqual(air[8, 4], G.PRESSION)
        self.assertEqual(G.ecart_porte(air, (7, 4)), G.PRESSION)
        for p in [(7, 4), (4, 3)]:
            with self.assertRaises(Interdit):
                G.chemin(self.v, (8, 4), p)
        self.v.placer((3, 6), "coque", "acier")
        self.assertGreater(G.chemin(self.v, (8, 4), (4, 3))[0], 0)

    def test_cloison_change_la_zone_de_pression(self):
        self.v.placer((4, 5), "porte", "acier")
        for x in (5, 6):
            self.v.placer((x, 5), "cloison", "acier")
        self.v.frapper((3, 6), 1800)
        air = G.pressions(self.v, 0)
        self.assertEqual(air[4, 3], G.PRESSION)
        self.assertEqual(air[4, 6], 0)
        self.assertEqual(G.ecart_porte(air, (4, 5)), G.PRESSION)

    def test_appui_sur_le_pont_meme_sous_un_equipement(self):
        self.assertEqual(G.cout_pas(self.v, (4, 3)), 1)
        self.assertEqual(G.cout_pas(self.v, (4, 3), False), 2)
        for mat in ("aluminium", "titane", "composite", "regolithe"):
            self.v.placer((4, 3), "pont", mat)
            self.assertFalse(G.magnetique(self.v, (4, 3)))
            self.assertEqual(G.cout_pas(self.v, (4, 3)), 2)
        for p in [(3, 3), (0, 0), (6, 1)]:
            self.assertEqual(G.cout_pas(self.v, p), inf)

    def test_chemin_choisit_les_appuis_et_evite_les_ruptures(self):
        for x in range(9, 12):
            self.v.placer((x, 4), "pont", "aluminium")
        t, trajet = G.chemin(self.v, (8, 4), (12, 4))
        self.assertEqual(t, 6)
        self.assertIn((10, 3), trajet)
        self.assertEqual(G.chemin(self.v, (8, 4), (12, 4), bottes=False)[0], 8)
        self.v.cases[10, 3]["structure"]["etat"] = 299
        self.assertEqual(G.chemin(self.v, (8, 4), (12, 4))[0], 7)


class VieEnVol(unittest.TestCase):
    def setUp(self):
        self.c = Carriere()

    def lire(self, ligne):
        return executer(self.c, "gravite " + ligne)[1]

    def test_previsions_en_lecture_seule(self):
        avant = self.c.exporter()
        self.assertIn("À quai", self.lire(""))
        g = f"{self.c.vaisseau.bilan(self.c.charge(), self.c.personnes(self.c.mission_suivante()))['acceleration'] / G.G:.5f} g"
        self.assertIn(g, self.lire("vol 25"))
        self.assertIn("Tout le monde attaché", self.lire("vol 50"))
        self.assertIn("Freinage", self.lire("vol 75 4,3"))
        self.assertRegex(self.lire("vol 25 6,4"), r"0\.\d+ Pa")
        self.assertIn("0.00 Pa", self.lire("vol 50 6,4"))
        self.assertIn("18 s", self.lire("chemin 4,3 8,7"))  # sans bottes, tant que la technique n'est pas sue
        self.assertEqual(avant, self.c.exporter())

    def test_sieges_controles_au_depart(self):
        self.assertEqual(sum(G.sieges(self.c.vaisseau).values()), 13)
        self.assertIn("4,3", self.lire("sieges"))
        for p in [(8, 3), (8, 4)]:
            self.c.vaisseau.cases[p]["structure"]["etat"] = 0
        with self.assertRaisesRegex(Interdit, "Sièges à sangles"):
            self.c.partir()
        self.assertIsNone(self.c.mission)

    def test_bottes_et_taches(self):
        self.assertFalse(G.bottes(self.c))
        self.c.bord.etats["bottes_magnetiques"] = 2
        PS.equiper(self.c)
        self.c.vie.setdefault("gravite", {})["bottes"] = True
        self.assertFalse(G.bottes(self.c))  # le drapeau seul n'autorise rien
        sans = vie.besoins(self.c)
        PS.fabriquer_bottes(self.c, 1)
        self.lire("bottes oui")
        normal = vie.besoins(self.c)
        self.assertLess(normal["pieces"], sans["pieces"])
        self.lire("bottes non")
        self.assertGreater(vie.besoins(self.c)["pieces"], normal["pieces"])
        self.assertEqual(vie.besoins(self.c)["radio"], normal["radio"])
        self.assertFalse(G.bottes(Carriere.importer(self.c.exporter())))
        self.lire("bottes oui")
        self.c.vaisseau.placer((20, 6), "pont", "aluminium")
        self.assertGreater(vie.besoins(self.c)["pieces"], normal["pieces"])
        self.assertEqual(vie.besoins(self.c)["cuisine"], normal["cuisine"])

    def test_infirmerie_depressurisee_ferme_les_soins_et_la_cuisine(self):
        c = officiers(self.c)
        c.partir()
        c.choisir(1)
        c.partir()
        self.assertIsNone(c.choix()[0][1])
        c.vaisseau.frapper((10, 8), 1800)
        self.assertIn("dépressurisé", c.choix()[0][1])
        self.assertIn("verrouillée", self.lire("8,5"))
        fait = vie.travail_effectif(c)
        self.assertEqual(fait["cuisine"][1], 0)
        self.assertEqual(fait["pharmacie"][1], 0)
        self.assertGreater(fait["pieces"][1], 0)
        c.vaisseau.placer((10, 8), "coque", "acier")
        self.assertIsNone(c.choix()[0][1])

    def test_sieges_indisponibles_en_route(self):
        c = self.c
        c.mission = {"contenu": {}, "jours": 0, "duree": 2}
        G.depart(c)
        c.vaisseau.frapper((10, 2), 1800)
        c._route(1)
        self.assertIn("Longes de secours", self.lire(""))
        self.assertIn("longes de secours", str(c.journal))

    def test_commandes_invalides_sans_effet(self):
        avant = self.c.exporter()
        for ligne in ("vol -1", "vol 101", "vol ²", "vol", "chemin 7,9 xx", "bottes non oui"):
            self.assertTrue(self.lire(ligne))
        self.assertEqual(avant, self.c.exporter())

    def test_passagere_et_retournement_sauvegarde(self):
        c = self.c
        c.partir()
        c.choisir(1)
        c.partir()
        self.assertIn("11 personnes sanglées", str(c.journal))
        self.assertEqual(G.situation(c), G.situation(Carriere.importer(c.exporter())))
        self.assertGreater(c.vie["gravite"]["adaptation"], 0)
        self.assertIn("Retournement", str(c.journal))

    def test_retard_ne_rejoue_pas_la_manoeuvre(self):
        c = self.c
        c.mission = {"contenu": {}, "jours": 0, "duree": 4}
        G.depart(c)
        c._route(2)
        c.mission["duree"] += 1
        c._route(2)
        self.assertEqual(G.situation(c)[0], "freinage")
        self.assertEqual(sum("Retournement" in s for _, s in c.journal), 1)
        for p, t in c.vaisseau.tuiles():
            if t["type"] == "moteur":
                t["etat"] = 0
        self.assertEqual(G.situation(c)[1], 0)

    def test_exercice_adaptation_et_recuperation(self):
        c = self.c
        c.regler_priorite("exercice", "arret")
        c.mission = {"contenu": {}, "jours": 0, "duree": 40}
        G.depart(c)
        c._route(1)
        g = c.vie["gravite"]
        self.assertGreater(g["stress"], 0)
        c._route(21)
        self.assertEqual(g["adaptation"], 100)
        self.assertEqual(g["stress"], 0)
        self.assertEqual(g["deconditionnement"], 22)
        self.assertGreater(G.surcroit_fatigue(c), 0)
        c.regler_priorite("exercice", "haute")
        c._route(5)
        self.assertLess(g["deconditionnement"], 22)
        vie.a_quai(c)
        self.assertLess(g["deconditionnement"], 20)

    def test_autre_modele_inchange(self):
        self.c.modele = "prospecteur"
        self.assertIn("pas encore", self.lire("bottes non"))
        self.c.partir()
        self.assertNotIn("gravite", self.c.vie)
        self.assertNotIn("vol", self.c.mission)
