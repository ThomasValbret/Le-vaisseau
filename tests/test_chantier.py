import itertools
import json
import tempfile
import unittest
from pathlib import Path

from technologies.catalogue import DOMAINES, TECHNOS
from technologies.partie import REVELATIONS

from chantier import histoire as H
from chantier import allegeance as A
from chantier import contenu as C
from chantier import effectifs as EF
from chantier import savoir as S
from chantier import quarts as Q
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.missions import MISSIONS
from chantier.vaisseau import Interdit, Vaisseau

from .aide import chantier_libre, module_ancien_vaisseau, officiers

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


class Contenu(unittest.TestCase):
    def test_references(self):
        self.assertEqual(len({t["symbole"] for t in C.TUILES.values()}), len(C.TUILES))
        for t in C.TUILES.values():
            self.assertLessEqual(set(t["materiaux"]), set(C.MATERIAUX))
            self.assertIn(t.get("techno"), {None, *TECHNOS})
        for m in C.MATERIAUX.values():
            self.assertIn(m["techno"], {None, *TECHNOS})
        for t in TECHNOS.values():
            self.assertLessEqual(set(S.CIBLES.get(t.cible, (t.cible,))), {None, *C.TUILES})
        for x in C.CONTRATS.values():
            self.assertLessEqual(set(x["domaines"]), set(DOMAINES))
        self.assertEqual(set(S.PORTS), set(C.LIEUX))
        for a, b in itertools.combinations(C.LIEUX, 2):
            self.assertTrue((a, b) in C.DISTANCES or (b, a) in C.DISTANCES)

    def test_missions(self):
        lieu, drapeaux = "Terre", set()
        for m in MISSIONS:
            self.assertEqual(m["de"], lieu)
            lieu = m["vers"]
            for e in m["etapes"]:
                self.assertIn(e.get("si"), {None, *drapeaux})
                self.assertTrue(any(not c.get("exige") and not c.get("si") for c in e["choix"]), "toujours une issue")
                for c in e["choix"]:
                    self.assertIn(c.get("exige"), {None, *C.TUILES})
                    self.assertLessEqual(set(c["effets"].get("rel", {})), set(C.FACTIONS))
                drapeaux |= {c["effets"]["drapeau"] for c in e["choix"] if "drapeau" in c["effets"]}


class Tuiles(unittest.TestCase):
    def setUp(self):
        self.v = Vaisseau.depart()

    def test_depart_pret(self):
        self.assertEqual(self.v.problemes(), [])
        self.assertEqual(len(self.v.compartiments()), 5)

    def test_breche_limitee_par_les_cloisons(self):
        self.v.cases[3, 4]["structure"]["etat"] = 0
        self.assertEqual([e for _, e in self.v.compartiments()].count(False), 1)
        self.assertIn("1 compartiment(s) ouvert(s) sur le vide.", self.v.problemes())

    def test_materiau_change_masse_trajet_et_resistance(self):
        t = Vaisseau.depart()
        for c, x in list(t.tuiles()):
            if x["type"] == "coque":
                t.placer(c, "coque", "titane")
        self.assertLess(t.masse(), self.v.masse())
        self.assertLess(t.duree_trajet("Terre", "Mars"), self.v.duree_trajet("Terre", "Mars"))
        self.assertGreater(t.frapper((3, 4), 800)["etat"], self.v.frapper((3, 4), 800)["etat"])

    def test_poses_refusees(self):
        for c, type_, mat in (((0, 0), "coque", "acier"), ((4, 4), "radiateur", "acier"), ((3, 3), "couchette", "acier"),
                              ((4, 3), "couchette", "acier"), ((3, 3), "reacteur", "aluminium"), ((99, 0), "pont", "acier")):
            with self.subTest(type_=type_, c=c), self.assertRaises(Interdit):
                self.v.verifier_pose(c, type_, mat)

    def test_sans_radiateur_surchauffe(self):
        self.v.retirer((11, 1))
        self.assertTrue(any("Surchauffe" in p for p in self.v.problemes()))

    def test_export(self):
        e = json.loads(json.dumps(self.v.exporter()))
        self.assertEqual(Vaisseau.importer(e).exporter(), e)
        par_type = {t["type"]: t for t in e["tuiles"]}
        self.assertFalse(par_type["coque"]["franchissable"])
        self.assertTrue(par_type["porte"]["franchissable"])
        self.assertIsNone(par_type["moteur"]["compartiment"])
        self.assertLessEqual({"passerelle", "com", "reacteur", "vie", "infirmerie", "quartiers"},
                             {m for k in e["compartiments"] for m in k["modules"]})


class Chantier(unittest.TestCase):
    def setUp(self):
        chantier_libre(self)
        self.c = Carriere()

    def finir(self):
        self.c.passer(self.c.estimer())
        self.assertEqual(self.c.travaux, [])

    def test_pose_payee_puis_batie_par_l_equipage(self):
        self.c.credits, avant = 500, self.c.equipage["Jun"]["technique"]
        r = self.c.poser("coque", [(3, y) for y in range(3, 8)], "aluminium")
        self.assertEqual(self.c.credits, 500 - r["cout"])
        self.assertEqual(self.c.vaisseau.cases[3, 4]["structure"]["materiau"], "acier")
        self.finir()
        self.assertEqual(self.c.vaisseau.cases[3, 4]["structure"]["materiau"], "aluminium")
        self.assertGreater(self.c.equipage["Jun"]["technique"], avant)
        self.assertGreater(self.c.stock["acier"], 20)

    def test_refus_ne_change_rien(self):
        avant = self.c.exporter()
        for args in (("coque", [(3, 3), (0, 0)], "acier"), ("coque", [(3, 3)], "titane"), ("bouclier", [(4, 4)]),
                     ("coque", [(x, 2) for x in range(3, 23)], "aluminium")):
            with self.subTest(args=args), self.assertRaises(Interdit):
                self.c.poser(*args)
            self.assertEqual(self.c.exporter(), avant)

    def test_niveau_du_chantier(self):
        self.c.lieu, self.c.credits = "Ceinture", 9999
        with self.assertRaisesRegex(Interdit, "niveau 3"):
            self.c.poser("moteur", [(23, 5)])

    def test_technologie_acquise_etudiee_maitrisee(self):
        with self.assertRaisesRegex(Interdit, "entendu parler"):
            self.c.acquerir("titane")
        self.c.bord.apercues.add("titane")
        self.c.bord.monde.connues["titane"] = (-600, "Terre")  # le lieu d'origine est tiré : ici c'est le port qui importe
        self.c.acquerir("titane")
        self.assertEqual(self.c.relations["ONU"], 5)
        self.c.credits = 99999
        lent = self.c.poser("coque", [(3, 3)], "titane")["heures"]
        self.finir()
        self.assertEqual(self.c.etudier("titane")[-1], "titane")
        while self.c.bord.file:
            self.c.passer(1)
        self.assertEqual(self.c.technos["titane"], C.COMPRIS)
        self.c.poser("coque", [(3, y) for y in range(4, 8)], "titane")
        self.finir()
        self.assertEqual(self.c.technos["titane"], C.MAITRISE)
        rapide = self.c.poser("coque", [(4, 2)], "titane")["heures"]
        self.assertEqual((lent, rapide), (20, 7.5))

    def test_agrandir_le_vaisseau(self):
        """Une salle de plus sous la soute, reliée par une porte, sans fuite."""
        c = self.c
        c.credits = 99999
        c.poser("coque", [(x, 9) for x in (4, 8)] + [(x, 10) for x in range(4, 9)])
        c.poser("pont", [(5, 9), (6, 9), (7, 9)])
        c.poser("porte", [(6, 8)])
        c.poser("couchette", [(5, 9)])
        self.finir()
        self.assertEqual(c.vaisseau.problemes(), [])
        self.assertEqual(len(c.vaisseau.compartiments()), 6)

    def test_annuler_rembourse(self):
        avant = self.c.stock["acier"]
        self.c.poser("cloison", [(5, 5)])
        self.assertEqual(self.c.annuler(), 1)
        self.assertEqual(self.c.stock["acier"], avant)


class Equipage(unittest.TestCase):
    def test_depart_dix_personnes_et_des_postes_vacants(self):
        c = Carriere()
        self.assertEqual(c.personnes(), 10)
        self.assertEqual(c.postes, {})
        self.assertEqual([n for n, p in c.equipage.items() if p["grade"] != C.MATELOT], ["Pavel"])  # le responsable du mess
        self.assertEqual(c.empechements(), [])

    def test_nominations(self):
        c = Carriere()
        with self.assertRaisesRegex(Interdit, "grade de lieutenant"):
            c.nommer("navigation", "Solène")
        c.echelon = 3
        c.nommer("transmissions", "tomas")
        with self.assertRaisesRegex(Interdit, "10 personnes à bord par officier"):
            c.nommer("machines", "Maud")
        c.recruter("machines", 20)
        c.nommer("machines", "Maud")
        self.assertEqual(c.equipage["Tomas"]["grade"], C.OFFICIER)
        for poste, nom, raison in (("intendance", "Pavel", "grade de colonel"), ("machines", "Awa", "spécialité"), ("second", "Jun", "brevet"),
                                   ("second", "Maud", "déjà un poste"), ("second", "Personne", "correspond"), ("cuistot", "Jun", "Postes")):
            with self.subTest(poste=poste), self.assertRaisesRegex(Interdit, raison):
                c.nommer(poste, nom)
        c.nommer("machines", "Idriss")
        self.assertEqual(c.equipage["Maud"]["grade"], C.SOUS_OFFICIER)

    def test_medecin_vacant_ferme_un_choix(self):
        c = Carriere()
        c.partir()
        c.choisir(1)
        c.partir()
        self.assertIn("vacant", c.choix()[0][1])
        officiers(c)
        self.assertIsNone(c.choix()[0][1])
        self.assertIsNone(c.choix()[-1][1])

    def test_recruter_exige_des_couchages(self):
        chantier_libre(self)
        c = Carriere()
        self.assertEqual(len(c.recruter("machines", 2)), 2)
        self.assertTrue(any("couchages" in p for p in c.empechements()))
        c.poser("dortoir", [(4, 5)])
        c.passer(c.estimer())
        self.assertFalse(any("couchages" in p for p in c.empechements()))

    def test_sans_sous_officiers_le_bord_travaille_moins(self):
        c = Carriere()
        c.credits, c.rang = 99999, 3  # le vivier suit le grade
        c.recruter("machines", 40)
        self.assertLess(c.encadrement()[2], 1)
        for nom in [n for n, p in c.equipage.items() if p["grade"] == C.MATELOT and p["competence"] >= 450][:5]:
            c.promouvoir(nom)
        self.assertEqual(c.encadrement()[2], 1)

    def test_grand_vaisseau_de_deux_cents_personnes(self):
        """Tout passe par les vraies commandes : aile, recrues, départ."""
        c = Carriere()
        c.rang, c.credits, c.lieu, c.relations["ONU"] = 3, 10**6, "Terre", 500
        c._agrandir_cale()
        x0, x1, y1 = 3, 54, 24
        c.poser("coque", [(x, y1) for x in range(x0, x1 + 1)] + [(x, y) for y in range(9, y1) for x in (x0, x1)] + [(x, 8) for x in range(23, x1 + 1)])
        interieur = [(x, y) for y in range(9, y1) for x in range(x0 + 1, x1)]
        c.poser("pont", interieur)
        c.poser("porte", [(6, 8)])
        c.poser("sas", [(40, 8)])
        libres = iter(interieur)
        for type_, n in (("dortoir", 34), ("recycleur", 17), ("soute", 66), ("reacteur", 4), ("reservoir", 1), ("cuisine", 3), ("medical", 4)):
            c.poser(type_, [next(libres) for _ in range(n)])
        c.poser("radiateur", [(x, y1 + 1) for x in range(x0, x0 + 20)])
        c.poser("moteur", [(x1 + 1, y) for y in range(9, 24)])
        self.assertIn(c.relations["ONU"], range(250, 420))  # un vaisseau entier se paie aussi en influence
        while c.travaux:
            c.passer(min(c.estimer(), 100))
        while c.personnes() < 200:
            c.recrues = 0
            c.recruter(C.SPECIALITES[c.personnes() % len(C.SPECIALITES)], 5)
        for poste, p in C.POSTES.items():
            if poste not in c.postes:
                c.nommer(poste, next(n for n, q in c.equipage.items() if q["competence"] >= 600 and n not in c.postes.values()
                                     and p["specialite"] in (None, q["specialite"])))
        for nom in [n for n, q in c.equipage.items() if q["grade"] == C.MATELOT and q["competence"] >= 450][:16]:
            c.promouvoir(nom)
        self.assertEqual(c.empechements(), [])
        self.assertEqual(len(c.postes), len(C.POSTES))
        self.assertEqual(c.encadrement()[2], 1)
        c.partir()
        self.assertIsNotNone(c.etape())
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())


class Histoire(unittest.TestCase):
    def test_l_incident_est_impose_mais_pas_son_auteur(self):
        auteurs = set()
        for graine in range(40):
            m = H.nouveau(graine)
            pallas = [n for n in m["faits"] if n.get("lieu") == "Pallas"]
            self.assertEqual([(n["morts"], n["g"], H.date(n["mois"])) for n in pallas], [(1312, "Ceinture", "janvier 2151")])
            self.assertIn("auteur inconnu", H.texte(m, pallas[0]))
            self.assertEqual(len(H.pourquoi(m, pallas[0]["id"])), 2)
            auteurs.add(pallas[0]["f"])
        self.assertGreaterEqual(len(auteurs), 3)

    def test_tout_fait_a_une_cause_anterieure(self):
        total = orphelins = 0
        for graine in range(25):
            m = H.nouveau(graine)
            for _ in range(120):
                H.avancer(m)
            for n in m["faits"]:
                self.assertTrue(all(c < n["id"] for c in n["causes"]))
                self.assertTrue(H.texte(m, n) and H.pourquoi(m, n["id"]))
                total += 1
                orphelins += not n["causes"] and n["type"] != "accident"
            self.assertTrue(all(0 <= v <= 100 for v in m["hostilite"].values()))
        self.assertLess(orphelins / total, 0.05)

    def test_le_monde_ne_s_effondre_pas(self):
        for graine in range(20):
            m = H.nouveau(graine)
            vides = 0
            for _ in range(240):
                H.avancer(m)
                vides += all(e["reserve"] < 10 for e in m["factions"].values())
            self.assertLess(vides, 12, graine)

    def test_missions_nees_du_monde(self):
        """Chaque mission possible est complète, et chaque choix s'applique."""
        types = set()
        for graine in range(25):
            for ici in C.LIEUX:
                m = H.nouveau(graine)
                H.ajouter(m, "decouvert", H.PAROLE, "Mars")
                while mission := H.mission(m, ici, m["mois"], C.EQUIPAGE):
                    n = H.fait(m, mission["fait"])
                    types.add(n["type"])
                    n["porte"] = True
                    self.assertNotEqual(mission["vers"], ici)
                    self.assertNotIn("{", json.dumps(mission["ordre"]))
                    for e in mission["etapes"]:
                        self.assertTrue(any(not {"exige", "poste", "si"} & set(o) for o in e["choix"]))
                        for o in e["choix"]:
                            self.assertIn(o.get("exige"), {None, *C.TUILES})
                            self.assertIn(o.get("poste"), {None, *C.POSTES})
                            H.appliquer(json.loads(json.dumps(m)), {**o["effets"]} if "echo_clos" not in o["effets"] else {}, n["id"])
        self.assertEqual(types, set(H.RECITS))

    def test_rencontres_en_route(self):
        """Abordages et intrusions : toujours une issue sans équipement, et une de plus avec."""
        vus = set()
        for i in range(40):
            for type_ in H.EPAVES:
                for e in H._rencontre({"graine": "x"}, {"id": i, "type": type_, "f": "Mars", "g": "Lune"}):
                    libres = [o for o in e["choix"] if not o.get("poste") and o.get("exige") in (None, "sas")]
                    self.assertTrue(libres and len(libres) < len(e["choix"]))
                    vus.add(e["texte"])
        self.assertEqual(len(vus), len(H.EPAVES) + 1)

    def test_un_mensonge_entre_dans_l_histoire(self):
        m = H.nouveau("parole")
        source = m["faits"][-1]["id"]
        H.appliquer(m, {"parole": {"type": "mensonge", "g": "Mars", "texte": "La Parole ment"}, "monde": {"Mars.reserve": -60}}, source)
        mensonge = m["faits"][-1]["id"]
        for _ in range(100):
            H.avancer(m)
        suites = [n for n in m["faits"] if mensonge in n["causes"]]
        self.assertIn("decouvert", {n["type"] for n in suites})
        self.assertGreater(len(suites), 1)

    def test_un_silence_revient(self):
        c = Carriere()
        H.appliquer(c.monde, {"echo": "Maud"}, 0)
        c.monde["mois"] += 1
        etape = H._bord(c.monde, c.monde["faits"][0], "Mars", c.equipage)[0]
        self.assertIn("Maud", etape["texte"])
        H.appliquer(c.monde, etape["choix"][0]["effets"], 0)
        self.assertEqual(c.monde["echos"], [])


class MisesAJour(unittest.TestCase):
    def prete(self, techno, lieu="Terre"):
        c = Carriere()
        c.credits, c.lieu = 50000, lieu
        c.bord._savoir(techno, C.COMPRIS, ["Maud"])
        return c

    def test_une_technologie_ne_sert_qu_une_fois_installee(self):
        for k, champ in (("membranes_air", "air"), ("fluide_caloporteur", "evacuation"), ("titane", None)):
            with self.subTest(techno=k):
                c = self.prete(k)
                avant, effets = c.vaisseau.bilan(), dict(c.vaisseau.effets)
                self.assertEqual(effets, {})
                c.installer(k)
                self.assertEqual(c.vaisseau.bilan(), avant)
                with self.assertRaisesRegex(Interdit, "déjà"):
                    c.installer(k)
                c.passer(c.estimer())
                self.assertTrue(c.vaisseau.effets)
                if champ:
                    self.assertGreater(c.vaisseau.bilan()[champ], avant[champ])
                self.assertEqual(Carriere.importer(c.exporter()).vaisseau.bilan(), c.vaisseau.bilan())
                with self.assertRaisesRegex(Interdit, "déjà"):
                    c.installer(k)

    def test_logiciel_en_route_mais_pas_la_carlingue(self):
        c = self.prete("ergols_optimises")
        c.installer("ergols_optimises")
        self.assertEqual(c.empechements(), [])
        c = self.prete("coque_alveolee")
        c.installer("coque_alveolee")
        self.assertTrue(any("travaux" in p for p in c.empechements()))
        c = self.prete("coque_alveolee", "Ceinture")
        with self.assertRaisesRegex(Interdit, "niveau 3"):
            c.installer("coque_alveolee")

    def test_coque_renforcee_encaisse_mieux(self):
        a, b = Vaisseau.depart(), Vaisseau.depart()
        b.effets = {"resistance": 20}
        self.assertLess(a.frapper((3, 2), 800)["etat"], b.frapper((3, 2), 800)["etat"])

    def test_rien_n_arrive_seul_a_bord(self):
        """Le monde découvre pendant vingt ans ; sans contrat ni achat, le bord ne gagne rien."""
        c = Carriere()
        c.contrats, etats = [], dict(c.bord.etats)
        c._actualiser()
        depart = dict(c.vaisseau.effets)
        self.assertLessEqual(set(depart), {"moteur.poussee"})   # deux pièces de fusion tiennent mieux leur plasma qu'une seule
        c.bord.monde.avancer(240)
        c._mises_a_jour()
        self.assertEqual(c.bord.etats, etats)
        self.assertEqual(c.vaisseau.effets, depart)

    def test_un_contrat_ne_livre_que_des_logiciels(self):
        c = Carriere()
        c.credits = 50000
        for k in C.CONTRATS:
            if k != "service_onu":
                c.contrat(k)
        etats = dict(c.bord.etats)
        c._mises_a_jour()
        nouvelles = set(c.bord.etats) - set(etats)
        self.assertGreaterEqual(len(nouvelles), 2)
        for k in nouvelles:
            self.assertEqual((TECHNOS[k].installation, c.bord.etats[k]), ("logiciel", C.UTILISE))
            self.assertIn(k, c.bord.installees)
        with self.assertRaisesRegex(Interdit, "contrat de travail"):
            c.contrat("service_onu")
        c.credits = 0
        c._primes()
        self.assertEqual(c.contrats, ["service_onu"])

    def test_l_offre_depend_du_port_et_grandit(self):
        c = Carriere()
        connues = [k for k in TECHNOS if c.bord.monde.connue(k) and TECHNOS[k].palier]
        offre = {l: {k for k in connues if S.en_vente(c.bord, k, l)} for l in C.LIEUX}
        self.assertGreater(len(offre["Terre"]), len(offre["Ceinture"]))
        self.assertTrue(offre["Ceinture"] - offre["Terre"])
        c.bord.monde.avancer(240)
        for l in C.LIEUX:
            self.assertGreater(len({k for k in connues if S.en_vente(c.bord, k, l)}), len(offre[l]))
        k = next(k for k in connues if k not in offre["Terre"])
        c.bord.monde.mois = 0
        c.bord.apercues.add(k)
        c.credits, c.rang = 99999, 3
        c.relations["ONU"] = 999
        with self.assertRaisesRegex(Interdit, "dispose pas"):
            c.acquerir(k)

    def test_un_logiciel_s_achete_en_credits(self):
        c = Carriere()
        k = next(k for k, t in TECHNOS.items() if t.installation == "logiciel" and t.palier == 1 and S.en_vente(c.bord, k, "Terre"))
        c.bord.apercues.add(k)
        c.acquerir(k)
        self.assertEqual((c.credits, c.relations["ONU"]), (1500 - S.prix_licence(k), 10))

    def test_les_champs_s_ouvrent_un_a_la_fois(self):
        c = Carriere()
        avant = len(c.bord.branches)
        c.decouvrir("sortie", "epidemie", "attaque")
        self.assertEqual(len(c.bord.branches), avant + 1)
        c.passer(C.DELAI_CHAMP + 31)
        self.assertGreater(len(c.bord.branches), avant + 1)

    def test_chaque_fait_de_decouverte_peut_arriver(self):
        import re
        code = "".join(Path(f).read_text(encoding="utf-8") for f in ("chantier/carriere.py", "chantier/histoire.py", "chantier/vie.py", "vaisseau/campagne.py"))
        for _, fait in REVELATIONS.values():
            self.assertRegex(code, re.escape(f'"{fait}"'))

    def test_le_savoir_part_avec_les_gens(self):
        c = self.prete("titane")
        c.bord.detenteurs["titane"] = {"Lin"}
        c._quitter("Lin")
        self.assertEqual(c.technos["titane"], C.UTILISE)

    def test_l_epoque_pese_sur_le_monde(self):
        m = H.nouveau("parole")
        H.entrer_dans_l_ere(m, {"prosperite": 200, "conflits": 60, "autonomie": 60, "couts": -60, "inegalites": 60})
        self.assertGreater(H.equilibre(m, "reserve"), 50)
        self.assertLess(H.equilibre(m, "soutien"), 50)
        self.assertGreater(H.equilibre(m, "Mars|ONU"), m["rancunes"]["Mars|ONU"])
        self.assertLess(H.cout_de_l_ere(m), 1)

    def test_zone_automatisee(self):
        chantier_libre(self)
        c = Carriere()
        c.credits = 50000
        c.poser("chassis", [(x, y) for x in range(4, 9) for y in (9, 10)])
        with self.assertRaisesRegex(Interdit, "besoin d'air"):
            c.poser("couchette", [(4, 9)])
        c.poser("soute", [(4, 9), (5, 9)])
        c.passer(c.estimer())
        self.assertTrue(any("automates" in p for p in c.empechements()))
        c.poser("automate", [(6, 9)])
        c.passer(c.estimer())
        self.assertEqual(c.empechements(), [])
        zone = [k for k in c.vaisseau.exporter()["compartiments"] if k["automatise"]]
        self.assertEqual([k["nom"] for k in zone], ["Zone automatisée"])
        self.assertFalse(any(t["franchissable"] for t in c.vaisseau.exporter()["tuiles"] if (t["x"], t["y"]) == (4, 9)))

    def test_un_pont_ouvert_sur_un_chassis_perd_son_air(self):
        v = Vaisseau.depart()
        v.placer((4, 8), "chassis", "acier")
        self.assertTrue(any("ouvert" in p for p in v.problemes()))

    def test_sorties_dans_l_espace(self):
        issues = set()
        for graine in range(60):
            c = Carriere(graine)
            with self.assertRaises(Interdit):
                c.sortir()
            c.partir()
            if any("Impact" in texte for _, texte in c.journal):
                continue  # rare : un débris a frappé dès l'aller, il y a déjà de quoi réparer
            with self.assertRaisesRegex(Interdit, "Rien"):
                c.sortir()
            c.vaisseau.frapper((3, 2), 1000)
            etat, acier, duree = c.vaisseau.cases[3, 2]["structure"]["etat"], c.stock["acier"], c.mission["duree"]
            c.sortir()
            self.assertGreaterEqual(c.mission["duree"], duree + 1)  # et parfois un imprévu
            self.assertIn("eva", c.bord.branches)
            if c.vaisseau.cases[3, 2]["structure"]["etat"] > etat:
                self.assertLess(c.stock["acier"], acier)
                issues.add("repare")
            else:
                self.assertTrue(any(p.get("repos") for p in c.equipage.values()))
                issues.add("blesse")
        self.assertEqual(issues, {"repare", "blesse"})


class VieABord(unittest.TestCase):
    def voyage(self, jours=120, **reglages):
        c = Carriere()
        c.vie.update(reglages)
        c.mission = {"contenu": {"etapes": []}, "etape": 0, "duree": jours, "jours": 0}
        c._route(jours)
        return c

    def test_chaque_tache_est_complete(self):
        self.assertGreaterEqual(len(V.TACHES), 30)
        for k, t in V.TACHES.items():
            with self.subTest(tache=k):
                self.assertIn(t["service"], (None, *C.SPECIALITES))
                self.assertLessEqual(set(t["quand"][0]), set(C.TUILES))
                self.assertTrue(t["geste"] and t["base"] + t["tuile"] + t["personne"] > 0)
                if t["suite"]:
                    c = self.voyage(1)
                    if t["suite"][0] == "use":
                        c.vaisseau.placer((4, 5) if C.TUILES[t["quand"][0][0]]["lieu"] == "interieur" else (0, 0), t["quand"][0][0], "acier")
                    c.vie["retards"][k] = 100
                    avant = c.exporter()
                    V._negligence(c, k)
                    apres = c.exporter()
                    self.assertEqual(c.vie["retards"][k], 75)
                    self.assertTrue(any(avant[x] != apres[x] for x in ("vaisseau", "equipage", "mission", "credits", "relations"))
                                    or avant["vie"]["fatigue"] != apres["vie"]["fatigue"])

    def test_un_rythme_normal_suffit_au_depart(self):
        c = self.voyage()
        self.assertTrue(all(r < V.ALERTE for r in c.vie["retards"].values()))
        self.assertTrue(any("30 jours sans faute" in t for _, t in c.journal))

    def test_negliger_abime_le_vaisseau(self):
        c = self.voyage(priorites={"reacteur": "arret"})
        etats = [t["etat"] for _, t in c.vaisseau.tuiles() if t["type"] == "reacteur"]
        self.assertLess(min(etats), 1000)
        self.assertEqual(c.vie["series"]["cuisine"], 120)

    def test_forcer_fatigue_et_fache(self):
        calme, force = self.voyage(200, rythme="normal"), self.voyage(300, rythme="force")
        self.assertGreater(force.vie["fatigue"], calme.vie["fatigue"])
        self.assertLess(sum(force.vie["liens"].values()), sum(calme.vie["liens"].values()))
        self.assertIn("dispute", {a["type"] for a in force.vie["affaires"]})

    def test_une_affaire_devient_un_choix(self):
        c = Carriere()
        c.vie["affaires"] = [{"type": "dispute", "noms": ["Awa", "Jun"], "tache": "cuisine"}]
        c.vie["liens"]["Awa|Jun"] = -30
        c.partir()
        while "ne se parlent plus" not in c.etape()["texte"]:
            c.choisir(1)
        c.choisir(1)
        self.assertGreater(c.vie["liens"]["Awa|Jun"], 0)
        self.assertEqual(c.vie["affaires"], [])

    def test_deux_cents_personnes_dirigees_par_service(self):
        c = Carriere()
        for i in range(190):
            c.equipage[f"P{i}"] = {"specialite": C.SPECIALITES[i % 9], "competence": 500, "technique": 300, "confiance": 500, "epargne": 0, "naissance": 2130,
                                   "grade": C.SOUS_OFFICIER if i % 10 == 0 else C.MATELOT}
        c.regler_priorite("machines", "haute")
        self.assertIn("ecole", V.besoins(c))
        c.mission = {"contenu": {"etapes": []}, "etape": 0, "duree": 60, "jours": 0}
        c._route(60)
        self.assertTrue(all(r < V.ALERTE for r in c.vie["retards"].values()))

    def test_decouverte_progressive(self):
        chantier_libre(self)
        c = Carriere()
        self.assertNotIn("hangar", executer(c, "catalogue")[1])
        self.assertNotIn("quipe rouge", executer(c, "postes")[1])
        self.assertNotIn("cultures", V.besoins(c))
        c.credits = 99999
        c.poser("chassis", [(4, 9)])
        with self.assertRaisesRegex(Interdit, "capitaine"):
            c.poser("hangar", [(4, 9)])
        c.rang = 1
        self.assertIn("hangar", executer(c, "catalogue")[1])
        c.poser("hangar", [(4, 9)])


class Argent(unittest.TestCase):
    def test_la_paie_va_aux_gens_et_non_au_vaisseau(self):
        c = Carriere()
        c.contrats, caisse, epargnes = ["service_onu"], c.credits, {n: p["epargne"] for n, p in c.equipage.items()}
        moi = c.capitaine["epargne"]
        c._mensuel()
        self.assertEqual(c.credits, caisse + c.budget())
        self.assertEqual(c.capitaine["epargne"], moi + c.grade["solde"])
        self.assertEqual({n: p["epargne"] - epargnes[n] for n, p in c.equipage.items()}, {n: C.SOLDES[p["grade"]] for n, p in c.equipage.items()})
        self.assertGreaterEqual(min(C.SOLDES.values()), 9)  # trois fois un salaire moyen sur Terre

    def test_au_dela_de_l_effectif_le_vaisseau_paie(self):
        c = Carriere()
        self.assertEqual(c.paie_du_vaisseau(), 0)
        c.recruter("machines", 2)
        self.assertEqual(c.paie_du_vaisseau(), 2 * C.SOLDES[C.MATELOT])

    def test_une_paie_en_retard_est_due_puis_reglee(self):
        c = Carriere()
        A.changer(c, "pirate", None)
        c.credits, du, moi = 0, sum(c.soldes().values()), c.capitaine["epargne"]
        c._mensuel()
        self.assertEqual((c.arrieres, c.capitaine["epargne"]), (du, moi))
        self.assertIn("paie", {g["sorte"] for g in c.griefs})
        c.credits = 10 * du
        c._mensuel()
        self.assertEqual((c.arrieres, c.dus, c.credits), (0, {}, 8 * du))
        self.assertEqual(c.capitaine["epargne"], moi + 2 * c.grade["solde"])

    def test_verser_de_sa_poche(self):
        c = Carriere()
        c.verser(100)
        self.assertEqual((c.credits, c.capitaine["epargne"]), (1600, 20))
        with self.assertRaises(Interdit):
            c.verser(21)

    def test_le_grade_et_le_savoir_agrandissent_le_vaisseau(self):
        c = Carriere()
        budget = c.budget()
        c.rang = 1
        c._promouvoir_vaisseau()
        c._promouvoir_vaisseau()  # une seule refonte par grade
        self.assertEqual((c.credits, c.vaisseau.largeur), (1500 + C.GRADES[1]["refonte"], C.GRADES[1]["cale"][0]))
        self.assertGreater(c.budget(), budget)
        budget = c.budget()
        for k in [k for k, t in TECHNOS.items() if t.palier][:100]:
            c.bord.etats[k] = C.COMPRIS
        self.assertGreater(c.budget(), budget)

    def test_un_butin_se_partage(self):
        c = Carriere()
        A.changer(c, "corsaire", "Mars")
        caisse, moi = c.credits, c.capitaine["epargne"]
        c._butin(1000)
        self.assertEqual((c.credits - caisse, c.capitaine["epargne"] - moi), (500, 30))


class Allegeance(unittest.TestCase):
    def voyage(self, c, cherche, choix):
        """Part, répond au hasard jusqu'à l'étape cherchée, puis choisit l'option dont le texte commence ainsi."""
        c.partir()
        while cherche not in c.etape()["texte"]:
            c.choisir(next(i for i, (_, r) in enumerate(c.choix(), 1) if not r))
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())
        i = next(i for i, (o, r) in enumerate(c.choix(), 1) if o["texte"].startswith(choix) and not r)
        return c.choisir(i)

    def finir(self, c):
        while c.mission:
            c.choisir(next(i for i, (_, r) in enumerate(c.choix(), 1) if not r))

    def test_pas_de_revolte_sans_raison(self):
        c = Carriere()
        self.assertIsNone(A.etape(c))
        for n in ("Lin", "Jun"):
            c.equipage[n]["confiance"] = 100
        self.assertIsNone(A.etape(c))

    def test_un_mecontent_entraine_ses_proches(self):
        c = Carriere()
        for f in c.equipage.values():
            f["traits"] = []
        c.equipage["Lin"]["confiance"] = 100
        for n in ("Jun", "Nour"):
            c.equipage[n]["confiance"] = 400
            c.vie["liens"][V._cle("Lin", n)] = 50
        self.assertEqual(A.mutins(c), ("Lin", ["Jun", "Lin", "Nour"]))
        A.grief(c, "choix", "« Refuser »", ["Lin"])
        self.assertIn("« Refuser »", A.etape(c)["texte"])
        self.assertIsNone(A.etape(c))  # un an de répit

    def fache(self, graine="parole", sorte=None):
        c = Carriere(graine)
        for n in ("Maud", "Jun", "Nour", "Lin"):
            c.equipage[n]["confiance"] = 50
        for _ in range(2 if sorte else 0):
            A.grief(c, sorte, "les paies n'arrivent plus")
        return c

    def lasse(self):
        """Un trajet commencé dans l'entente, où la confiance se perd en chemin."""
        c = Carriere("parole")
        c.postes["second"] = "Maud"
        Q.activer(c)
        c.partir()
        c.mission["contenu"] = {**c.mission["contenu"], "etapes": []}   # les missions écrites servent aux autres essais
        c.mission.update(etape=0, duree=120, jours=0)
        for n in ("Jun", "Nour", "Lin"):
            c.equipage[n]["confiance"] = 50
        return c

    def test_le_second_alerte_avant_la_revolte_en_route(self):
        c = self.lasse()
        vus = [A.en_route(c)]
        self.assertIn("Maud demande à vous parler", vus[0]["texte"])
        self.assertFalse(any(n in vus[0]["texte"] for n in ("Jun", "Nour", "Lin")))   # le second ne nomme personne
        while not vus[-1] or vus[-1].get("prive"):
            c.jour += 1
            vus.append(A.en_route(c))
        self.assertEqual(len(vus) - 1, A.SURSIS)
        self.assertEqual(sum(bool(e) for e in vus), 2)
        self.assertIn("fermée de l'intérieur", vus[-1]["texte"])
        self.assertIn("trop tard", c.allegeance["rappel"])
        c.jour += 1
        self.assertIsNone(A.en_route(c))

    def test_un_second_mutin_ne_previent_pas_mais_un_autre_le_fait(self):
        c = self.lasse()
        c.equipage["Maud"]["confiance"] = 50
        dit = A.en_route(c)["texte"]
        self.assertNotIn("Maud", dit)
        self.assertIn("demande à vous parler", dit)
        for f in c.equipage.values():
            f["confiance"] = 50
        c.allegeance.pop("alerte")
        self.assertIn("sans signature", A.en_route(c)["texte"])

    def test_soulager_le_bord_arrete_le_compte(self):
        c = self.lasse()
        c.vie["retards"] = {k: 90 for k in V.besoins(c)}
        self.assertIn("à l'abandon", A.en_route(c)["texte"])
        c.vie["retards"] = {k: 0 for k in c.vie["retards"]}
        for _ in range(2 * A.SURSIS):
            c.jour += 1
            self.assertIsNone(A.en_route(c))

    def test_la_route_reprend_apres_l_alerte_et_la_revolte(self):
        c = self.lasse()
        c.vie["quarts"]["voyage"] = {"jours": 80, "fini": True, "but": "arrivee"}
        c.mission["jours"] = 40
        self.assertTrue(c.gronder(80, "arrivee"))
        self.assertTrue(c.etape()["prive"])
        relu = Carriere.importer(c.exporter())
        self.assertEqual((relu.mission["reprise"], relu.etape(), relu.allegeance), (c.mission["reprise"], c.etape(), c.allegeance))
        c.choisir(1)
        self.assertEqual(c.vie["quarts"]["voyage"], {"jours": 80, "fini": True, "but": "arrivee"})
        self.assertEqual(c.allegeance["ecoutes"], 1)

    def test_un_trajet_interrompu_garde_ses_jours_avant_l_etape(self):
        c = self.lasse()
        c.mission["contenu"]["etapes"] = [{"moment": "route", "texte": "Un feu.", "choix": [{"texte": "Oui", "suite": "", "effets": {}}]}]
        c.vie["quarts"]["voyage"] = {"jours": 33, "fini": False, "but": "route"}
        c.mission["jours"] = 10
        c.gronder(33, "route")
        c.choisir(len(c.choix()))
        self.assertEqual(c.vie["quarts"]["voyage"], {"jours": 33, "fini": False, "but": "route"})

    def test_un_equipage_revolte_coute_une_part_de_l_indemnite(self):
        c = self.lasse()
        self.assertGreater(A.retenue(c), 0)
        self.assertLessEqual(A.retenue(c), A.RETENUE)
        for f in c.equipage.values():
            f["confiance"] = 700
        self.assertEqual(A.retenue(c), 0)

    def test_ceder_change_de_pavillon_et_garde_le_capitaine(self):
        c = self.fache(sorte="paie")
        moi = c.capitaine["nom"]
        self.voyage(c, "fermée de l'intérieur", "Céder")
        self.assertEqual((c.allegeance["statut"], c.capitaine["nom"]), ("pirate", moi))
        self.assertNotIn("service_onu", c.contrats)
        self.assertTrue(any("pavillon noir" in n.get("texte", "") for n in c.monde["faits"]))
        self.finir(c)
        self.assertEqual(c.empechements(), [])

    def test_rendre_le_commandement_fait_jouer_le_meneur(self):
        c = self.fache()
        self.voyage(c, "fermée de l'intérieur", "Rendre")
        self.assertEqual(c.capitaine["nom"], "Maud")
        self.assertNotIn("Maud", c.equipage)
        self.assertNotIn("machines", c.postes)
        self.assertFalse(c.onu)
        self.finir(c)

    def test_resister_peut_reussir_ou_echouer(self):
        issues = set()
        for graine in range(30):
            c = self.fache(graine)
            moi = c.capitaine["nom"]
            self.voyage(c, "fermée de l'intérieur", "Leur faire face")
            issues.add((c.capitaine["nom"] == moi, c.onu))
        self.assertEqual(issues, {(True, True), (False, False)})

    def test_le_renvoi(self):
        for choix, statut in (("Rendre", "onu"), ("Refuser, et naviguer", "libre"), ("Refuser, et hisser", "pirate"), ("Refuser, et vous mettre", "service"), ("Refuser, et prendre", "corsaire")):
            with self.subTest(choix=choix):
                c = Carriere()
                c.relations.update({"ONU": -40, "Mars": 12})
                moi = c.capitaine["nom"]
                self.voyage(c, "ordre de renvoi", choix)
                self.assertEqual(c.allegeance["statut"], statut)
                self.assertEqual(c.capitaine["nom"] == moi, statut != "onu")
                self.assertIsNone(c.mission)
                for _ in range(6):  # la carrière continue sous tous les pavillons
                    if c.reparer()["tuiles"]:
                        c.passer(c.estimer())
                    if c.mission_suivante().get("reportable"):
                        c.reporter()
                    for x in list(c.perso["a_pourvoir"]):
                        c.recruter(x["specialite"])
                    for _ in range(12):  # les planètes peuvent être trop loin pour les vivres du bord : on attend qu'elles se rapprochent
                        if c.empechements():
                            c.passer(10)
                    self.assertEqual(c.empechements(), [])
                    c.partir()
                    self.finir(c)

    def test_un_port_ferme_deroute_la_mission(self):
        c = self.fache(sorte="paie")
        c.lieu, c.acte, c.rang = "Ceinture", 3, 1
        self.voyage(c, "fermée de l'intérieur", "Céder")
        self.finir(c)
        self.assertNotEqual(c.lieu, "Terre")
        self.assertEqual(c.acte, 3)  # la mission de l'ONU n'est pas accomplie
        self.assertTrue(A.refuse(c, "Terre"))
        self.assertFalse(A.refuse(c, "Ceinture"))

    def test_rallier(self):
        c = Carriere()
        with self.assertRaisesRegex(Interdit, "renvoi ou une mutinerie"):
            c.rallier("pirate")
        A.changer(c, "pirate", None)
        c.lieu = "Mars"
        c.relations["Mars"] = 0
        with self.assertRaisesRegex(Interdit, "crédits relationnels"):
            c.rallier("service")
        c.rallier("corsaire")
        self.assertEqual((c.allegeance["statut"], c.allegeance["camp"]), ("corsaire", "Mars"))
        c.relations["ONU"] = 20
        c.rallier("onu")
        self.assertTrue(c.onu)
        self.assertIn("service_onu", c.contrats)

    def test_chaque_travail_sans_l_onu_est_complet(self):
        titres = set()
        for graine in range(25):
            for statut, camp in (("pirate", None), ("corsaire", "Mars"), ("service", "Ceinture")):
                c = Carriere(graine)
                A.changer(c, statut, camp)
                c.relations["Vénus"] = -40
                m = c.mission_suivante()
                self.assertEqual(m, c.mission_suivante())
                titres.add(m["titre"])
                self.assertNotIn("None", json.dumps(m["etapes"], ensure_ascii=False) + m["ordre"])
                for e in m["etapes"]:
                    self.assertTrue(any(not {"exige", "poste"} & set(o) and "credits" not in o["effets"] for o in e["choix"]))
        self.assertLessEqual({"La prise", "Sans questions", "Le convoi"}, titres)

    def test_les_siens_en_veulent_au_capitaine(self):
        c = Carriere()
        f = H.origine(c.monde, "Lin")
        c.relations[f] = -30
        A.ceux_du_pays(c)
        self.assertLess(c.equipage["Lin"]["confiance"], 500)


class Succession(unittest.TestCase):
    def test_la_partie_continue_apres_la_mort_du_capitaine(self):
        c = officiers(Carriere(), second="Idriss")
        c.vie["liens"][V._cle("Idriss", "Lin")] = 60
        c.vie["liens"][V._cle("Idriss", "Jun")] = -60
        epargne, ancien = c.equipage["Idriss"]["epargne"], c.capitaine["nom"]
        lignes = c.mourir(None, "tué par un éclat")
        self.assertIn("Vous êtes maintenant Idriss", lignes[1])
        self.assertEqual((c.capitaine["epargne"], c.anciens[0]["nom"]), (epargne, ancien))
        self.assertNotIn("second", c.postes)
        self.assertGreater(c.equipage["Lin"]["confiance"], c.equipage["Jun"]["confiance"])
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())
        c.partir()  # la mission écrite qui citait Idriss cite quelqu'un d'autre
        self.assertNotIn("Idriss", json.dumps(c.mission["contenu"], ensure_ascii=False))

    def test_dix_capitaines_de_suite(self):
        c = Carriere()
        for _ in range(12):
            c.mourir(None, "mort")
        self.assertEqual((c.equipage, len(c.anciens)), ({}, 12))
        self.assertTrue(any("trois personnes" in p for p in c.empechements()))
        c.credits = 0
        c.recruter("machines", 5)
        [seul] = c.empechements()                    # six à bord : l'ONU en impose sept
        self.assertIn("au moins 7", seul)
        EF.completer(c)
        self.assertEqual(c.empechements(), [])

    def test_en_vol_un_equipage_mort_n_invente_pas_de_capitaine(self):
        c = Carriere()
        c.choisie = c.mission_suivante()
        c.partir()
        self.assertTrue(c.mission)
        while c.equipage:
            c.mourir(next(iter(c.equipage)), "anoxie")
        ancien = c.capitaine["nom"]
        lignes = c.mourir(None, "anoxie cérébrale prolongée")
        self.assertEqual(c.capitaine["nom"], ancien)
        self.assertFalse(c.equipage)
        self.assertTrue(any("Plus personne ne peut prendre le commandement" in x for x in lignes))
        self.assertFalse(any("prend le commandement" in x for x in lignes))

    def test_la_mort_d_un_ami_se_reproche(self):
        c = Carriere()
        c.vie["liens"][V._cle("Lin", "Jun")] = 60
        c.mourir("Lin", "tué")
        self.assertNotIn("Lin", c.equipage)
        self.assertLess(c.equipage["Jun"]["confiance"], 500)
        self.assertEqual(c.griefs[-1]["sorte"], "deuil")

    def test_la_vieillesse_finit_par_venir(self):
        c = Carriere()
        c.capitaine["naissance"] = c.annee() - 70
        for _ in range(3000):
            c.jour += 30
            c._vieillir()
            if c.anciens:
                break
        self.assertIn("vieillesse", c.anciens[0]["cause"])

    def test_les_absents_des_missions_sont_remplaces(self):
        c = Carriere()
        c._quitter("Lin")
        m = c._distribuer(json.loads(json.dumps(MISSIONS[4])))
        self.assertNotIn("Lin ", json.dumps(m, ensure_ascii=False))
        self.assertIn(m["etapes"][1]["choix"][0]["effets"]["debarque"], c.equipage)


class CarriereComplete(unittest.TestCase):
    def jouer(self, preference, graine="parole", tours=9):
        c, vus = Carriere(graine), 0
        for _ in range(tours):
            if c.echelon and c.suivant() and c.relations["ONU"] >= c.suivant()["influence"]:
                c.promotion()
            if c.mission_suivante().get("reportable") and c.empechements():
                c.reporter()
            for x in list(c.perso["a_pourvoir"]):  # quelqu'un est parti étudier
                c.recruter(x["specialite"])
            self.assertEqual(c.empechements(), [])
            c.partir()
            while c.mission:
                copie = Carriere.importer(c.exporter())
                self.assertEqual(copie.exporter(), c.exporter())
                libres = [i for i, (_, r) in enumerate(c.choix(), 1) if not r]
                c.choisir(libres[preference % len(libres)])
                vus += 1
            if c.reparer()["tuiles"]:
                c.passer(c.estimer())
        return c, vus

    def sans_blocage(self, preference):
        for graine in range(8):
            with self.subTest(graine=graine):
                c, vus = self.jouer(preference, graine)
                self.assertGreaterEqual(c.acte, 2)
                self.assertGreaterEqual(c.credits, 0)

    def test_le_premier_choix_ne_bloque_pas_la_carriere(self):
        self.sans_blocage(0)

    def test_le_deuxieme_choix_ne_bloque_pas_la_carriere(self):
        self.sans_blocage(1)

    def test_le_troisieme_choix_ne_bloque_pas_la_carriere(self):
        self.sans_blocage(2)

    def test_acte_termine_et_promotion(self):
        # Le monde intercale ses propres missions : leur nombre dépend de la date, donc de la vitesse du vaisseau.
        c, _ = self.jouer(0, tours=12)
        self.assertEqual(c.acte, 4)  # l'escorte demande d'agrandir le vaisseau
        self.assertGreaterEqual(c.rang, 1)

    def test_escorte_de_l_aurore(self):
        chantier_libre(self)
        c = Carriere()
        c.acte, c.rang, c.credits = 4, 2, 30000
        self.assertNotEqual(c.mission_suivante()["id"], "escorte_aurore")  # l'ONU ne demande que le faisable
        self.assertEqual(c.en_attente()[0]["id"], "escorte_aurore")
        self.assertEqual(c.empechements(), [])
        c._agrandir_cale()  # une aile sous la passerelle, bâtie comme le ferait un joueur
        c.poser("coque", [(x, 11) for x in range(3, 15)] + [(x, y) for y in (9, 10) for x in (3, 14)])
        cale = [(x, y) for y in (9, 10) for x in range(4, 14)]
        c.poser("pont", cale)
        c.poser("porte", [(6, 8)])
        c.poser("reservoir", cale[:3])
        c.poser("soute", cale[3:])
        c.passer(c.estimer())
        self.assertEqual(c.empechements(), [])
        c.partir()
        self.assertEqual(c.mission["jours"], 0)
        c.choisir(1)
        self.assertAlmostEqual(c.mission["jours"], c.mission["duree"] // 2, delta=2)  # un imprévu décale le milieu
        c.choisir(1)
        self.assertNotIn("Lin", c.equipage)
        depart = S.nef(c.bord)["depart"]
        while c.mission:
            c = Carriere.importer(c.exporter())
            c.choisir(2 if len(c.choix()) == 3 else 1)
        self.assertEqual((c.lieu, c.acte), ("Terre", len(MISSIONS)))
        self.assertGreaterEqual(S.nef(c.bord)["depart"], depart)
        self.assertTrue("interstellaire" in c.bord.branches or "escorte_nef" in c.vecus)

    def test_un_local_porte_le_nom_de_ce_qu_il_contient(self):
        v = Vaisseau.depart()
        for coord, t in list(v.tuiles()):
            if C.TUILES[t["type"]]["couche"] == "equipement":
                v.retirer(coord)
        for (x, y), type_ in zip([(4, 3), (8, 3), (16, 3)], ("archive", "dortoir", "atelier")):
            v.placer((x, y), type_, "acier")
        noms = {k["nom"] for k in v.exporter()["compartiments"]}
        self.assertLessEqual({"Archive", "Quartiers", "Atelier"}, noms)

    def test_reproductible(self):
        self.assertEqual(self.jouer(1)[0].exporter(), self.jouer(1)[0].exporter())

    def test_vivres_et_ergols(self):
        c = Carriere()
        c.lieu, c.acte, c.rang = "Mars", 2, 1
        self.assertEqual(c.empechements(), [])
        for coord, t in list(c.vaisseau.tuiles()):
            if t["type"] in ("soute", "reservoir"):
                c.vaisseau.retirer(coord)
        self.assertTrue(any("vivres" in p for p in c.empechements()))
        self.assertTrue(any("ergols" in p for p in c.empechements()))


class Interface(unittest.TestCase):
    def test_seul_quitter_ferme_la_partie(self):
        from chantier.interface import AIDE
        mots = {m for ligne in AIDE.splitlines() for bout in ligne.split("  ") for part in bout.split(" | ") for m in part.split()[:1] if m.isascii() and m.isalpha() and m.islower()}
        self.assertLessEqual({"sillages", "procedes", "versions", "carte", "quitter"}, mots)
        c = Carriere("aide")
        self.assertEqual({m for m in sorted(mots) if not executer(c, m)[2]}, {"quitter"})

    def test_commandes(self):
        c = Carriere()
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "partie.json")
            for ligne in ("aide", "plan", "etat", "catalogue", "materiaux", "technos", "mission", "journal", "monde", "pourquoi 0", "vie", "liens", "rythme calme", "priorite cuisine haute", "priorite machines basse", "quart cuisine", "fiche 3,3",
                          "poser coque 3,3 3,5 aluminium", "plan", "finir", "acquerir titane", "etudier titane", "installer ergols_optimises", "technos chaleur", "contrats", "contrat suivi_medical", "port", "capitaine", "camp", "verser 10", "sortie", "retirer 4,3", "annuler",
                          "equipage", "postes", "grades", "domaines", "vivier", "engager 0", "renvoyer Jun", "convoquer Maud", "ecouter Maud", "entrainements", "entrainer vol Maud", "manquements", "masque", "partir", "1", "etat", f"sauver {f}", f"charger {f}", "dotation 1", "reparer", "jours 2"):
                c, texte, suite = executer(c, ligne)
                self.assertTrue(suite and texte, ligne)
                self.assertNotIn("inconnue. Tapez", texte)
                self.assertNotIn("illisible", texte)
        self.assertEqual(c.lieu, "Lune")

    def test_erreurs_sans_plantage(self):
        c = Carriere()
        for ligne in ("", "poser", "poser coque", "poser coque a,b", "poser zzz 3,3", "poser coque 3,3 zzz", "jours", "jours x", "jours 0",
                      "9", "fiche", "charger /nexiste/pas", "zzz", "poser coque 0,0 9999,9999", "acquerir zzz", "etudier zzz", "dotation 999", "verser", "verser 9999", "rallier", "rallier pirate", "agrandir", "pourquoi", "pourquoi x", "technos zzz", "techno zzz", "contrat zzz", "techno", "rythme", "rythme zzz", "priorite", "priorite cuisine", "priorite zzz haute", "quart zzz", "installer", "installer zzz", "installer titane", "pourquoi 99999", "recruter", "recruter zzz", "recruter machines 99", "recruter a b c",
                      "nommer", "nommer second", "promouvoir", "promouvoir Pavel", "debarquer", "debarquer Personne", "renvoyer", "engager", "engager 999", "punir", "punir Jun", "punir Jun zzz", "entrainer", "entrainer vol", "entrainer zzz Jun", "convoquer", "ecouter", "pretexte avarie", "rallier corsaire"):
            avant = c.exporter()
            c, _, suite = executer(c, ligne)
            self.assertTrue(suite)
            self.assertEqual(c.exporter(), avant, ligne)


if __name__ == "__main__":
    unittest.main()
