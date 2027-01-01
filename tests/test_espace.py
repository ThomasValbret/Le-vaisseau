import json
import unittest
from unittest.mock import patch

from objets import atelier
from objets.catalogue import OBJETS
from vaisseau import arsenal
from vaisseau import espace as E
from vaisseau.escadrille import etat
from vaisseau.moteur import OrdreInvalide, Partie
from vaisseau.regards import equipement

BORD = {"tubes": 5, "montures": ["laser_lourd", "canon_rail"], "canaux": 4, "rapprochee": 1, "charges": ["penetrant", "leurre", "brouilleur", "missile_grappe", "missile_lourd"], "acc": .1}


def bataille(graine="g", adversaire="chasseur", ia="aucune", techno="fusion", bord=None, **options):
    return E.Bataille(Partie(graine), techno, ia, adversaire, bord=bord or BORD, **options)


def calme(b):
    """Plus personne ne décide ni ne tire : il ne reste que la physique."""
    b.modes = dict.fromkeys(b.modes, "capitaine")
    b.f = {**b.f, "missiles": 0, "acc": 0, "contre": 0, "rapprochee": 0}
    b.montures_lui = []
    return b


class Elan(unittest.TestCase):
    def test_le_banc_peut_terminer_un_croisement_hors_portee(self):
        b = calme(bataille())
        b.eux.x, b.eux.y = b.nous.x + E.ECART + 1, b.nous.y
        b.eux.vx, b.eux.vy = b.nous.vx + .4, b.nous.vy
        b.avancer(1)
        self.assertEqual(b.fin, 'croisement')

    def test_sans_poussee_on_file_droit(self):
        b = calme(bataille())
        t, passe = E.croisement(b.nous, b.eux)
        for _ in range(600):
            b._seconde()
        t2, passe2 = E.croisement(b.nous, b.eux)
        self.assertAlmostEqual(t - 600, t2, places=3)
        self.assertAlmostEqual(passe, passe2, places=3)

    def test_il_faut_se_retourner_pour_freiner(self):
        def vitesse(**plus):
            b = calme(bataille(bord={**BORD, **plus}))
            b.forcer("manoeuvre", {"mode": "cap", "angle": 180, "poussee": 100})
            avant = b.nous.vx
            for _ in range(60):
                b._seconde()
            return avant - b.nous.vx, b
        perdu, b = vitesse(demi_tour=100)
        self.assertEqual(perdu, 0)                                      # la coque tourne encore
        self.assertGreater(b.tourne, 0)
        for _ in range(60):
            b._seconde()
        self.assertEqual(b.tourne, 0)
        self.assertGreater(vitesse(demi_tour=100, proue=.8)[0], 0)      # des moteurs de proue freinent tout de suite
        self.assertGreater(vitesse()[0], vitesse(demi_tour=100, proue=.8)[0])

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

    def test_poussee_nulle_ou_faible_suit_la_capacite_reelle(self):
        fiche = {"vaisseau": {"tuiles": [{"type": "moteur", "etat": 1000},
                                       {"type": "pilotage", "etat": 1000}]}}
        self.assertGreater(E.armes_du_bord(fiche)["acc"], 0)
        for disponible in (0., .005):
            with self.subTest(disponible=disponible):
                bord = E.armes_du_bord({**fiche, "acceleration": disponible})
                self.assertEqual(bord["acc"], disponible)
                b = calme(bataille(bord=bord))
                b.forcer("manoeuvre", {"mode": "cap", "angle": 90, "poussee": 100})
                vx, vy = b.nous.vx, b.nous.vy
                elan = b.moteur / 1000 * (b.p.modules["reacteur"] / E.ECHELLE)
                b._seconde()
                self.assertAlmostEqual(b.nous.vx, vx)
                self.assertAlmostEqual(b.nous.vy - vy, elan)


    def test_les_corps_bornent_la_manoeuvre(self):
        fort = {**BORD, "acc": 5}
        self.assertAlmostEqual(bataille(bord={**fort, "tolere": 20}).acc, .02)
        self.assertGreater(bataille(bord={**fort, "tolere": 300}).acc, .05)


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
        rapide, loin = self.arrivee("sprint", .0005)
        lent, pres = self.arrivee("croisiere", .0005)
        self.assertLess(rapide, lent)
        self.assertGreater(loin, 100)
        self.assertLess(pres, 5)

    def test_on_attend_que_le_missile_puisse_suivre(self):
        nous, vif, lourd = E.Mobile(0, 0, 0, 0), .003, .0002
        loin, pres = E.Mobile(45_000, 3000, -25, 0), E.Mobile(12_000, 3000, -25, 0)
        dv = E.MISSILES["penetrant"]["dv"]
        self.assertFalse(E.bon_moment(nous, loin, vif, dv, 100))             # il aurait une demi-heure pour s'écarter
        self.assertTrue(E.bon_moment(nous, pres, vif, dv, 100))
        self.assertTrue(E.bon_moment(nous, loin, lourd, dv, 100))            # un gros vaisseau se tire de bien plus loin
        self.assertFalse(E.trop_pres(nous, pres, vif, dv))
        self.assertTrue(E.trop_pres(nous, E.Mobile(1000, 0, -25, 0), vif, dv))

    def test_il_garde_de_quoi_suivre_la_cible(self):
        tir = lambda acc: (s := E.Salve("V", "nous", E.Mobile(0, 0, 0, 0), {"penetrant": 1}, "croisiere", 900, 9), s.doser(E.Mobile(20_000, 0, -25, 0), acc))[0].bruler
        self.assertLess(tir(.004), tir(.0001))

    def test_la_reserve_ne_depasse_jamais_le_plein(self):
        b = calme(bataille())
        s = E.Salve("V1", "nous", b.nous, {"missile_lourd": 1}, "croisiere", 900, 9)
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
            self.assertEqual(sum(E.charger(n, list(E.MISSILES)).values()), n)


class Armes(unittest.TestCase):
    def tir(self, arme, d, acc):
        b = bataille()
        b.nous.x = b.nous.y = b.eux.y = 0
        b.eux.x, b.eux.vy = d, b.nous.vy
        return b._toucher(arsenal.arme(arme), d, acc, 800)

    def test_l_obus_manque_ce_qui_manoeuvre_la_lumiere_non(self):
        self.assertLess(self.tir("canon_rail", 5500, .02), self.tir("canon_rail", 5500, 0) / 5)
        self.assertEqual(self.tir("laser_lourd", 5500, .02), self.tir("laser_lourd", 5500, 0))

    def test_un_laser_s_etale_un_faisceau_de_particules_non(self):
        coup = lambda f, part: sum(E._effets(f, 200, part, 0, 0, 1).values())  # noqa: E731
        self.assertLess(coup("laser", 1), coup("laser", .1) / 2)
        self.assertEqual(coup("particules", 1), coup("particules", .1))

    def test_les_particules_rendent_sourd_avant_de_tuer(self):
        b = bataille()
        b._blesser_lui(E._effets("particules", 400, .5, 0, 200, 1))
        self.assertGreater(b.sourd, 1000 - b.ennemi)

    def test_les_statistiques_viennent_du_catalogue(self):
        for k in arsenal.CANONS:
            self.assertEqual(arsenal.arme(k)["portee"], OBJETS[k].valeurs["portee"])
        self.assertGreater(len(arsenal.CANONS), 12)

    def test_une_arme_lourde_prend_plusieurs_tourelles(self):
        sues = {x for k in ("laser_x", "canon_rail") for g in OBJETS[k].requis for x in g}
        self.assertNotIn("laser_x", arsenal.choisir_tourelles(2, sues))
        self.assertIn("laser_x", arsenal.choisir_tourelles(3, sues))
        self.assertEqual(arsenal.choisir_tourelles(2, sues, voulu=["canon_rail", "canon_rail"]), ["canon_rail"] * 2)

    def test_une_arme_politique_demande_un_titre_et_un_ordre(self):
        sues = {x for g in OBJETS["torpille_fission"].requis for x in g}
        d = {"vaisseau": {"tuiles": []}, "savoir": {"etats": dict.fromkeys(sues, 2)}, "vie": {"quarts": {"armement": {"soute": {"torpille_fission": 2}}}}}
        self.assertNotIn("torpille_fission", E.armes_du_bord(d)["charges"])
        bord = E.armes_du_bord(d, ["nucleaire"])
        self.assertEqual(arsenal.charger(12, bord["charges"], bord["soute"])["torpille_fission"], 2)
        self.assertNotIn("torpille_fission", arsenal.charger(12, bord["charges"]))

    def test_la_tete_qui_ecoute_ne_voit_pas_qui_se_tait(self):
        b = bataille()
        self.assertEqual(b._nez("missile_silence", b.signature()), 0)
        b.actif = True
        self.assertGreater(b._nez("missile_silence", b.signature()), 500)

    def test_les_tourelles_du_bord_ne_sont_pas_toutes_pareilles(self):
        d = {"vaisseau": {"tuiles": [{"type": "arme", "etat": 1000}] * 2 + [{"type": "moteur", "etat": 1000}, {"type": "pilotage", "etat": 1000}]}, "savoir": {"etats": {"laser_combat": 1, "aimants_haute_temperature": 2, "essaims": 0}}}
        bord = E.armes_du_bord(d)
        self.assertEqual(len(set(bord["montures"])), 2)
        self.assertNotIn("missile_lourd", bord["charges"])


class Pupitres(unittest.TestCase):
    def test_sans_officier_nomme_un_pupitre_propose(self):
        p = Partie("officiers")
        nom = p.nom(p.vivants()[0])
        b = E.Bataille(p, "fusion", "aucune", "chasseur", bord=BORD, noms={"securite": nom})
        self.assertEqual(b.modes["defense"], "officier")
        self.assertEqual(b.modes["machines"], "valider")
        with self.assertRaises(OrdreInvalide):
            b.confier("machines", "officier")
        b.affecter("machines", b.postes["defense"])
        self.assertEqual(b.modes["defense"], "valider")
        b.confier("machines", "officier")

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


class Regarder(unittest.TestCase):
    SUES = ({"peinture_absorbante", "radiateurs_deployables"}, {"infrarouge_froid", "radar_balayage"}, {"leurres_calibres", "radiateurs_orientables"}, {"discrimination_ia"})

    def avec(self, etape, graine="g", **k):
        return bataille(graine, bord={**BORD, "vision": equipement(set().union(*self.SUES[:etape]), 1)}, **k)

    def test_les_regles_arrivent_une_a_une(self):
        for n in range(5):
            self.assertEqual(self.avec(n).vision["etape"], n)
        self.assertEqual(self.avec(1).vision_lui["leurres"], None)
        b = E.derouler(self.avec(0))
        self.assertIsNone(b.piste_nous)

    def test_le_silence_raccourcit_la_distance_et_chauffe(self):
        b = self.avec(1)
        b.forcer("manoeuvre", {"mode": "ecart", "poussee": 100})
        avant, chaleur = b.distance_vus(), b.chaleur
        b.forcer("machines", {"silence": True})
        self.assertLess(b.distance_vus(), avant / 2)
        for _ in range(500):
            b._seconde()
        self.assertGreater(b.chaleur, chaleur)

    def test_on_ne_tire_pas_sur_ce_que_l_on_a_perdu(self):
        b = self.avec(1)
        b.piste_lui = b._trace_lui
        with self.assertRaises(OrdreInvalide):
            b.forcer("tir", {"charge": {"penetrant": 1}})
        self.assertEqual(b.tableau()["lui"]["etat"], "perdu de vue")

    def test_tirer_nous_trahit(self):
        b = self.avec(1)
        b.piste_nous = b._trace_nous
        b.forcer("tir", {"charge": {"penetrant": 1}, "regime": "froid"})
        self.assertIsNotNone(b.piste_nous)
        b._seconde()
        b.forcer("tir", {"charge": {"penetrant": 1}})
        self.assertIsNone(b.piste_nous)

    def test_une_salve_cherche_la_ou_l_on_n_est_plus(self):
        b = self.avec(1)
        b.piste_nous = b._trace_nous
        self.assertGreater(b._tete(b.nous, b.piste_nous, b.signature()), 300)
        b.nous.y += 5000
        self.assertLess(b._tete(b.nous, b.piste_nous, b.signature()), 5)

    def test_un_point_n_est_pas_une_piste(self):
        b = self.avec(1)
        b.piste_nous = b._trace_nous
        b._reussit = lambda chance, *a: a[0] == "vus"
        b.t = 30
        b._regarder()
        self.assertIsNotNone(b.piste_nous)
        b.t = 60
        b._regarder()
        self.assertIsNone(b.piste_nous)

    def test_l_ia_apprend_a_trier_les_leurres(self):
        for etape, use in ((3, False), (4, True)):
            b = self.avec(etape)
            b.forcer("defense", {"leurres": True})
            debut = b.leurre()
            b.t += 240
            self.assertEqual(b.leurre() < debut, use)
            b.t += 120
            self.assertEqual(b.leurre(), 0)

    def test_orienter_ses_radiateurs_s_apprend(self):
        with self.assertRaises(OrdreInvalide):
            self.avec(1).forcer("machines", {"radiateurs": "orientes"})
        b = self.avec(3)
        b.forcer("machines", {"radiateurs": "orientes"})
        self.assertEqual(b.ordres["radiateurs"], "orientes")

    def test_toutes_les_etapes_finissent(self):
        for n in range(1, 5):
            for adversaire in E.FICHES:
                b = E.derouler(self.avec(n, adversaire, adversaire=adversaire, renfort=2))
                self.assertIsNotNone(b.fin)
                json.dumps(b.tableau())


class Drones(unittest.TestCase):
    def avec(self, *modeles, graine="g", adversaire="chasseur"):
        return bataille(graine, adversaire, bord={**BORD, "flotte": [atelier.modele(k).exporter() for k in modeles]}, drones=len(modeles))

    def test_ils_tirent_avec_leurs_propres_armes(self):
        b = calme(self.avec("brute"))
        b.ordres["drones"] = "attaque"
        b.escadrille.x, b.escadrille.y = b.eux.x - 400, b.eux.y
        b.escadrille.vx, b.escadrille.vy = b.eux.vx, b.eux.vy
        avant = b.ennemi
        for _ in range(200):
            b._drones_combattent()
            b.t += 1
        self.assertLess(b.ennemi, avant)

    def test_un_missile_de_drone_part_du_drone(self):
        b = calme(self.avec("chasseur"))
        b.ordres["drones"] = "attaque"
        b.escadrille.x, b.escadrille.y = b.eux.x - 5000, b.eux.y
        for _ in range(1000):
            b._drones_combattent()
            b.t += 1
        self.assertEqual(len([s for s in b.salves if s.id.startswith("D")]), 8)      # deux lanceurs de quatre
        self.assertGreater(b.salves[0].x, b.nous.x + 1000)

    def test_on_les_touche_piece_par_piece(self):
        b = self.avec("brute", "garde")
        for i in range(60):
            if not b.flotte:
                break
            b._frapper_drone(b.flotte[0], 700, i)
        self.assertEqual((b.drones, b.ordres["drones"]), (0, "bord"))
        self.assertTrue(any("hors service" in x for _, x in b.journal))

    def test_un_drone_qui_pense_seul_ne_change_pas_de_camp(self):
        b = self.avec("garde", "chasseur")
        for _ in range(3):
            b.ordres["drones"], b.intrusion = "eclairage", 990
            b._jouer_piratage(0, 100)
        self.assertEqual([p.nom for p in b.flotte], ["Garde rapproché"])

    def pousse(self, b, g):
        """Donne à tous ses drones un moteur de g."""
        patch.object(type(b.flotte[0].drone()), "acceleration", g).start()
        self.addCleanup(patch.stopall)
        b._recompter()                      # un drone n'est relu que lorsqu'il change
        b.ordres["drones"] = "eclairage"

    def test_leur_ia_s_arrete_avant_la_casse(self):
        b = self.avec("eclaireur")
        self.pousse(b, 30)
        limite = b.vue_drones()[0]["limite"]
        self.assertAlmostEqual(b.poussee_drones() * 1000 / 9.81, limite, delta=.06)
        for _ in range(60):
            b._voler_drones()
        self.assertEqual(etat(b.flotte[0]), 1000)
        self.assertEqual(b.vue_drones()[0]["effort"], 0)

    def test_force_il_tient_un_moment_puis_casse(self):
        b = self.avec("eclaireur")
        self.pousse(b, 20)
        b.lancer_drone(0, True)
        self.assertAlmostEqual(b.poussee_drones() * 1000 / 9.81, 20)
        b._voler_drones()
        self.assertEqual(etat(b.flotte[0]), 1000)                  # la force est déjà trop grande, le dommage vient après
        self.assertGreater(b.vue_drones()[0]["effort"], 0)
        for _ in range(60):
            if b.flotte:
                b._voler_drones()
        self.assertTrue(not b.flotte or etat(b.flotte[0]) < 1000)
        self.assertTrue(any("secoué" in x or "perdu" in x for _, x in b.journal))

    def test_un_drone_abime_s_arrete_plus_tot(self):
        b = self.avec("eclaireur")
        avant = b.vue_drones()[0]["limite"]
        for p in b.flotte[0].pieces:
            p["etat"] = 500
        b._recompter()
        self.assertLess(b.vue_drones()[0]["limite"], avant)

    def test_celui_qui_pense_seul_recoit_l_ordre_avant_de_partir(self):
        b = self.avec("garde")
        b.lancer_drone(0, True)
        b.ordres["drones"] = "eclairage"
        for n, oui in ((0, False), (7, True), (None, True)):
            with self.assertRaises(OrdreInvalide):
                b.lancer_drone(n, oui)

    def test_ils_finissent_leurs_batailles(self):
        for k in ("eclaireur", "tireur", "porteur", "ligne", "foudre"):
            b = E.derouler(self.avec(k, k, graine=k))
            self.assertIsNotNone(b.fin)
            json.dumps(b.tableau())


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
        self.assertIsNone(next(s for s in t["salves"] if s["camp"] == "hostile")["vrais"])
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
