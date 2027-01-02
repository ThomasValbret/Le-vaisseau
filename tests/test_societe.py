"""Les organisations et les flux : python3 -m unittest tests.test_societe"""
import json
import unittest
from random import Random
from collections import Counter
from copy import deepcopy

from chantier import histoire as H
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import ecrans as E
from societe import reseau as R
from societe.catalogue import AU, BESOINS, FACTION, GENRES, LIEUX, ORGS, VENDEURS, a, au, de, distance, jours, minutes, org, pretendants
from technologies.catalogue import CAMPS, DOMAINES, TECHNOS
from technologies.monde import Monde
from technologies.partie import Arbre


def monde(graine):
    m, t = H.nouveau(graine), Monde(Arbre(graine))
    return m, t, R.nouveau(m, t)


def mois(m, t, s, n=1, lieu="Terre"):
    entendu = []
    for _ in range(n):
        t.avancer()
        H.entrer_dans_l_ere(m, t.effets())
        H.avancer(m)
        entendu += R.avancer(s, m, t, lieu)
    return entendu


class Catalogue(unittest.TestCase):
    def test_coherence(self):
        for o in ORGS.values():
            self.assertIn(o.genre, GENRES)
            self.assertIn(o.camp, CAMPS)
            self.assertIn(o.lieu, LIEUX)
            self.assertLessEqual(set(o.domaines), set(DOMAINES), o.id)
            self.assertLessEqual(set(o.vend), set(BESOINS), o.id)
        self.assertEqual({o.genre for o in ORGS.values()} | {"cite"}, set(GENRES))  # une cité naît pendant la partie
        self.assertEqual({o.camp for o in ORGS.values()}, set(CAMPS))

    def test_la_terre_domine_sans_etre_seule(self):
        self.assertGreater(len(AU["Terre"]), len(ORGS) / 2)
        self.assertTrue(all(len(x) >= 3 for x in AU.values()))
        for graine in "abcde":
            _, _, s = monde(graine)
            self.assertGreater(len(au(s, "Terre")), 0.4 * len(s["orgs"]))
            self.assertTrue(all(len(au(s, l)) >= 3 for l in LIEUX))
            self.assertTrue(all(len(pretendants(s, f)) >= 2 for f in H.LIEU))

    def test_chaque_besoin_a_un_vendeur_ailleurs(self):
        for r, besoins in BESOINS.items():
            for lieu in besoins:
                self.assertTrue(any(ORGS[v].lieu != lieu for v in VENDEURS[r]), (r, lieu))
        for f, (r, vendeur, _) in H.BESOINS.items():  # les besoins de histoire.py existent ici, chez le même vendeur
            self.assertIn(H.LIEU[f], BESOINS[r])
            self.assertTrue(any(ORGS[v].lieu == H.LIEU[vendeur] for v in VENDEURS[r]), f)

    def test_distances(self):
        d = [distance("Terre", "Mars", k) for k in range(60)]
        self.assertTrue(0.37 < min(d) < 0.7 and 2.3 < max(d) < 2.69)   # les vraies orbites, selon l'opposition
        self.assertAlmostEqual(minutes(distance("Terre", "Lune", 3)) * 60, 1.3, places=1)
        self.assertTrue(1 < jours(distance("Terre", "Lune", 3)) < 2)

    def test_articles(self):
        self.assertEqual((de("fil"), a("fil"), de("premiers"), de("asclepe"), a("indus")), ("du Fil", "au Fil", "des Premiers-Nés", "d'Asclépios", "à la Confédération de l'Indus au Gange"))


class Fiabilite(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("fiable")

    def test_elle_monte_avec_la_relation(self):
        avant = R.fiabilite(self.s, self.m, "garantie", "tessel")
        R.ajuster(self.s, "garantie", "tessel", 40)
        self.assertGreater(R.fiabilite(self.s, self.m, "garantie", "tessel"), avant)

    def test_elle_baisse_avec_la_distance(self):
        R.ajuster(self.s, "garantie", "derive", 200)
        R.ajuster(self.s, "garantie", "regolithe", 200)
        self.assertLess(R.fiabilite(self.s, self.m, "garantie", "derive"), R.fiabilite(self.s, self.m, "garantie", "regolithe"))

    def test_elle_monte_avec_les_temoins_et_la_franchise(self):
        f = R.fiabilite(self.s, self.m, "ishtar", "tessel")
        self.s["gens"][H.paire(ORGS["ishtar"].lieu, ORGS["tessel"].lieu)] = 500
        g = R.fiabilite(self.s, self.m, "ishtar", "tessel")
        self.s["orgs"]["ishtar"]["franchise"] = 5
        self.assertTrue(f < g > R.fiabilite(self.s, self.m, "ishtar", "tessel"))

    def test_la_tension_verite_l_abaisse(self):
        f = R.fiabilite(self.s, self.m, "garantie", "tessel")
        self.m["ere"] = {"verite": 100}
        self.assertLess(R.fiabilite(self.s, self.m, "garantie", "tessel"), f)

    def test_deux_sources_concordantes_se_renforcent(self):
        n = R._publier(self.s, self.m, "Essai.", ["fil"])
        R._recevoir(self.s, self.m, n, "tessel", 40, R.EXACTE, "garantie")
        R._recevoir(self.s, self.m, n, "tessel", 40, R.EXACTE, "regolithe")
        self.assertGreater(n["recues"]["tessel"][1], 40)
        R._recevoir(self.s, self.m, n, "tessel", 20, R.NIEE, "ishtar")
        self.assertEqual(n["recues"]["tessel"][2], R.EXACTE)


class Flux(unittest.TestCase):
    def test_une_nouvelle_arrive_tard_deformee_ou_jamais(self):
        versions, retards, absents = Counter(), Counter(), 0
        for graine in "abc":
            m, t, s = monde(graine)
            for _ in range(60):
                mois(m, t, s)
                for n in s["nouvelles"]:
                    if m["mois"] - n["mois"] == 10:
                        versions.update(v[2] for v in n["recues"].values())
                        retards.update(min(6, v[0] - n["mois"]) for v in n["recues"].values())
                        absents += max(0, len(s["orgs"]) - len(n["recues"]))
        self.assertGreater(versions[R.EXACTE], versions[R.GROSSIE] + versions[R.NIEE])
        self.assertTrue(versions[R.GROSSIE] and versions[R.NIEE] and absents and retards[6])

    def test_des_secours_ne_partent_que_si_l_on_y_croit(self):
        m, t, s = monde("secours")
        n = R._publier(s, m, "Mars manque d'azote.", ["sol"], H.ajouter(m, "penurie", "Mars")["id"], "penurie", lieu="Mars")
        s["orgs"]["mains"]["caisse"] = 60
        avant = len(m["faits"])
        R._recevoir(s, m, n, "mains", 20, R.EXACTE, "sol")
        self.assertEqual(len(m["faits"]), avant)
        R._recevoir(s, m, n, "mains", 60, R.EXACTE, "sol")
        self.assertEqual((m["faits"][-1]["type"], m["faits"][-1]["causes"]), ("aide", [n["fait"]]))

    def test_l_embargo_ne_laisse_que_la_contrebande(self):
        m, t, s = monde("embargo")
        m["embargos"]["ONU"] = 0
        mois_ = [R._commercer(s, m, R.Random(k)) or [c for c in s["cargaisons"] if c["quoi"] == "métaux" and c["vers"] == "Terre"] for k in range(5)]
        self.assertTrue(any(mois_))
        self.assertTrue(all(c["de"] == "derive" and c["clandestin"] for x in mois_ for c in x))
        self.assertLess(s["stocks"]["Terre"]["métaux"], 45)

    def test_la_population_ne_change_que_de_quelques_naissances(self):
        m, t, s = monde("gens")
        total = sum(s["population"].values())
        mois(m, t, s, 60)
        self.assertLess(abs(sum(s["population"].values()) - total), 2)
        self.assertTrue(all(v > 0 for v in s["population"].values()))

    def test_une_technique_voyage_plus_vite_entre_allies(self):
        def ports(delta):
            m, t, s = monde("technique")
            for cle in s["ententes"]:
                s["ententes"][cle] = delta
            ids = [k for k, x in TECHNOS.items() if x.palier == 3][:60]
            s["savoirs"] = {k: {"garantie": 100} for k in ids}
            for k in range(18):
                R._enseigner(s, m, R.Random(k))
            return sum(len({org(s, o).lieu for o in R.maitres(s, k)}) if k in s["savoirs"] else 5 for k in ids)
        self.assertGreater(ports(60), 1.3 * ports(-40))

    def test_l_offre_des_ports_suit_les_organisations(self):
        m, t, s = monde("offre")
        id_ = next(k for k in t._eligibles if k not in t.arbre.impasses and TECHNOS[k].palier == 3)
        t.decouvrir(id_, "Mars")
        self.assertEqual([l for l in ("Terre", "Lune", "Mars") if t.disponible(id_, l)], ["Mars"])
        R._decouvertes(s, m, Random(1), t)
        self.assertFalse(t.disponible(id_, "Lune"))
        s["savoirs"][id_]["regolithe"] = R.seuil(id_)
        self.assertTrue(t.disponible(id_, "Lune"))
        self.assertFalse(t.disponible(id_, "Terre"))

    def test_vingt_ans_sans_blocage(self):
        for graine in ("x", "y"):
            m, t, s = monde(graine)
            departs = len(m["faits"])
            reserves = []
            for _ in range(240):
                mois(m, t, s)
                reserves += [f["reserve"] for f in m["factions"].values()]
            types = Counter(n["type"] for n in m["faits"][departs:])
            self.assertLessEqual({"aide", "rumeur", "majorite"}, set(types))
            self.assertTrue(30 < sum(reserves) / len(reserves) < 75)
            self.assertTrue(all(c < n["id"] for n in m["faits"] for c in n["causes"]))
            m2, s2 = json.loads(json.dumps([m, s]))
            self.assertEqual((m, s), (m2, s2), graine)
            t2 = deepcopy(t)
            R.brancher(s2, t2)
            mois(m, t, s)
            mois(m2, t2, s2)
            self.assertEqual((m, s), (m2, s2), graine)

    def test_deterministe_et_sauvegardable(self):
        m, t, s = monde("meme")
        mois(m, t, s, 12)
        m2, s2 = json.loads(json.dumps([m, s]))
        t2 = deepcopy(t)
        R.brancher(s2, t2)
        mois(m, t, s, 12)
        mois(m2, t2, s2, 12)
        self.assertEqual((m, s), (m2, s2))


class Partie(unittest.TestCase):
    def test_la_parole_est_crue_meme_quand_elle_ment(self):
        for vrai, attendu in ((True, R.EXACTE), (False, R.NIEE)):
            m, t, s = monde("parole")
            fait = m["faits"][-1]["id"]
            R.temoigner(s, m, fait, "Mars", vrai)
            n = next(n for n in s["nouvelles"] if n["fait"] == fait)
            self.assertTrue(all(n["recues"][o][1:3] == [95, attendu] for o in au(s, "Mars")))
            mois(m, t, s, 4)
            self.assertGreater(len(n["recues"]), len(au(s, "Mars")) + 5)
            self.assertEqual(n["recues"][R.BORD][2], R.EXACTE)

    def test_seule_une_nouvelle_livree_vaut_temoignage(self):
        # Une institution peut déjà avoir diffusé le fait avant le départ.
        # Mesurer ce que le choix ajoute, y compris si la nouvelle existe.
        for diffuse in (False, True):
            for mission in ("histoire", "libre"):
                with self.subTest(diffuse=diffuse, mission=mission):
                    c = Carriere("acte")
                    nouvelles = c.societe["nouvelles"]
                    if diffuse:
                        fait = next(f["id"] for f in reversed(c.monde["faits"])
                                    if f["type"] == "apprentissage")
                    else:
                        fait = H.ajouter(c.monde, "secours", "ONU", "Lune")["id"]
                    avant = deepcopy([n for n in nouvelles if n["fait"] == fait])
                    self.assertEqual(len(avant), int(diffuse))
                    if diffuse:
                        self.assertNotIn(R.BORD, avant[0]["recues"])
                    effets = {"parole": {"type": "parole", "g": "Mars", "texte": "Essai"}}
                    choix = {"texte": "Oui", "effets": effets, "suite": ""}
                    etape = {"moment": "arrivee", "texte": "", "choix": [choix]}
                    contenu = {"id": mission, "fait": fait, "titre": "Essai", "de": "Terre",
                               "vers": "Mars", "indemnite": 0, "etapes": [etape]}
                    c.mission = {"contenu": contenu, "etape": 0, "duree": 0, "jours": 0}
                    c.choisir(1)
                    apres = [n for n in c.societe["nouvelles"] if n["fait"] == fait]
                    if mission == "libre":
                        self.assertEqual(apres, avant)
                    else:
                        self.assertEqual(len(apres), 1)
                        if diffuse:
                            self.assertEqual(apres[0]["id"], avant[0]["id"])
                        port = list(au(c.societe, "Mars"))
                        self.assertTrue(port)
                        for organe in [R.BORD, *port]:
                            self.assertEqual(apres[0]["recues"].get(organe),
                                             [c.monde["mois"], 95, R.EXACTE, R.BORD])
                    reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
                    self.assertEqual([n for n in reprise.societe["nouvelles"] if n["fait"] == fait],
                                     apres)

    def test_le_bord_ne_sait_pas_tout(self):
        c = Carriere("sourd")
        c.credits = 10 ** 6
        c.passer(400)
        nouveaux = c.monde["faits"][c.societe["depart"]:]
        vus = [n for n in nouveaux if R.vu_du_bord(c.societe, c.monde, n)]
        self.assertTrue(0 < len(vus) < len(nouveaux))
        inconnu = next(n for n in nouveaux if n not in vus)
        self.assertIn("rien entendu", executer(c, f"pourquoi {inconnu['id']}")[1])
        with self.assertRaises(Interdit):
            c.acquerir("inexistante")

    def test_sauvegarde_de_la_partie(self):
        c = Carriere("garde")
        c.passer(65)
        d = c.exporter()
        e = Carriere.importer(d)
        self.assertEqual(e.exporter(), d)
        c.passer(65)
        e.passer(65)
        self.assertEqual(e.exporter(), c.exporter())
        self.assertIs(e.bord.monde.acces.args[0], e.societe)

    def test_ecrans(self):
        c = Carriere("ecrans")
        c.passer(120)
        for commande, attendu in (("organisations", "TERRE"), ("organisations mars", "Premiers-Nés"), ("organisation miroir", "corporation"), ("organisation zzz", "Aucune"),
                                  ("organisations nulle", "Lieux"), ("flux", "RESSOURCES"), ("nouvelles", "fiabilité"), ("monde", "connus du bord")):
            self.assertIn(attendu, executer(c, commande)[1], commande)
        for o in c.societe["orgs"]:
            self.assertIn(org(c.societe, o).nom[1:], E.organisation(c.societe, c.monde, o))


if __name__ == "__main__":
    unittest.main()
