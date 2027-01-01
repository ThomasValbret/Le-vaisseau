"""Les vaisseaux du monde : l'abrégé qui vit sans être vu, et le vaisseau entier dessiné quand il le faut."""
import json
import unittest
from random import Random
from types import SimpleNamespace
from unittest.mock import patch

from chantier import carte as CA
from chantier import chantier_naval as CN
from chantier import contenu as C
from chantier import flotte as F
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from objets import detection as D
from societe import coques as Q
from societe.catalogue import FACTION, org
from technologies.catalogue import TECHNOS
from vaisseau import campagne as K
from vaisseau import objectifs as OB
from vaisseau import rencontres as X


def coque(c, metier="patrouille", **axes):
    """Une coque aux critères choisis, neuve, à quai."""
    s = c.societe
    q = Q.nouvelle(s, c.monde, "Essai", sorted(s["orgs"])[0], metier, "Terre", c.monde["mois"], neuve=True)
    q["axes"], q["taille"], q["chantier"] = [axes.get(k, 40) for k in Q.AXES], 1.0, "Terre"
    return q


def n(v, *types):
    return sum(v.nombre(t) for t in types)


class Abrege(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Carriere("coques")
        cls.depart = json.loads(json.dumps(cls.c.societe["coques"]))
        cls.c.passer(720)

    def test_chaque_voyage_a_sa_coque(self):
        s = self.c.societe
        for x in s["navires"]:
            q = Q.coque(s, x)
            self.assertEqual((q["nom"], q["proprio"], q["lieu"]), (x["nom"], x["proprio"], None))
        en_route = [x["coque"] for x in s["navires"]]
        self.assertEqual(len(en_route), len(set(en_route)))

    def test_le_monde_en_garde_peu_et_tout_se_transmet(self):
        s = self.c.societe
        self.assertLess(len(s["coques"]), 900)
        self.assertLess(len(json.dumps(s["coques"])), 450_000)
        self.assertEqual(json.loads(json.dumps(s["coques"])), s["coques"])
        self.assertTrue(all(len(q["vecu"]) <= Q.MEMOIRE and not any(isinstance(x, list) and x and isinstance(x[0], dict) for x in q.values()) for q in s["coques"].values()))   # ni tuiles ni équipage

    def test_il_leur_arrive_des_choses(self):
        avant = {k: len(q["vecu"]) for k, q in self.depart.items()}
        vecu = {quoi for k, q in self.c.societe["coques"].items() for mois, quoi, _ in q["vecu"] if mois > self.c.societe["debut"]}
        self.assertTrue(avant)
        self.assertGreater(len(vecu), 3)
        for q in self.c.societe["coques"].values():
            self.assertTrue(all(mois <= self.c.monde["mois"] and quoi in Q.FAITS for mois, quoi, _ in q["vecu"]))

    def test_la_meme_graine_donne_le_meme_monde(self):
        self.assertEqual(json.loads(json.dumps(Carriere("coques").societe["coques"])), self.depart)

    def test_une_vieille_sauvegarde_se_repeuple(self):
        c = Carriere("ancienne")
        del c.societe["coques"]
        for x in c.societe["navires"]:
            del x["coque"]
        CA.ecran(c)
        self.assertIn("rien de plus", CA.dossier(c, CA.carte(c)["navires"][0]["nom"]))
        c.passer(60)
        self.assertTrue(c.societe["coques"])


class Lecons(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("lecons")
        self.s, self.m = self.c.societe, self.c.monde

    def test_la_refonte_tire_les_lecons(self):
        q = coque(self.c, "cargo")
        neuf = n(CN.dessiner(self.s, self.c.bord.monde, q), "arme", "antimissile", "lance_leurres")
        for k in (1, 2):
            Q.noter(q, self.m["mois"] + k, "pille", "vaisseau de course X")
        Q._refondre(q, self.m["mois"] + 3)
        self.assertEqual(Q.axe(q, "militarisation"), 70)
        self.assertGreater(n(CN.dessiner(self.s, self.c.bord.monde, q), "arme", "antimissile", "lance_leurres"), neuf)

    def test_le_plus_fort_l_emporte_quel_que_soit_son_camp(self):
        def repousses(proie, raider):
            k = 0
            for i in range(60):
                a, b = coque(self.c, "rodeur", militarisation=raider), coque(self.c, "cargo", militarisation=proie)
                Q._attaquer(self.s, self.m["mois"], Random(i), a, b, [])
                k += any(quoi == "repousse" for _, quoi, _ in b["vecu"])
            return k
        self.assertGreater(repousses(80, 20), 50)
        self.assertLess(repousses(5, 90), 5)

    def test_un_proprietaire_peu_franc_se_tait(self):
        q = coque(self.c)
        Q.noter(q, 1, "mutinerie")
        self.s["orgs"][q["proprio"]]["franchise"] = 10
        self.assertEqual((Q.raconter(self.s, q), len(Q.raconter(self.s, q, True))), ([], 1))
        self.s["orgs"][q["proprio"]]["franchise"] = 90
        self.assertEqual(len(Q.raconter(self.s, q)), 1)


class Entier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Carriere("entier")
        cls.s, cls.monde = cls.c.societe, cls.c.bord.monde

    def dessin(self, metier="patrouille", **axes):
        return CN.dessiner(self.s, self.monde, coque(self.c, metier, **axes))

    def test_tous_les_vaisseaux_du_monde_tiennent_debout(self):
        for metier in Q.METIERS:
            for q in [q for q in self.s["coques"].values() if q["metier"] == metier][:5]:
                with self.subTest(q["id"], metier=metier):
                    savoirs = CN.sues(self.s, self.monde, q)
                    f = CN.cahier(q, savoirs)
                    v, bord = F.batir(f, q["nom"]), f["equipage"] + f["plus"].get("cabine", 0)
                    self.assertEqual(v.problemes(personnes=bord, equipage=f["equipage"]), [] if bord else ["Il manque : cuisine."])
                    for _, t in v.tuiles():   # rien que l'époque ne sache faire
                        self.assertIn(C.TUILES[t["type"]].get("techno"), {None, *savoirs}, t["type"])
                        self.assertIn(C.MATERIAUX[t["materiau"]]["techno"], {None, *savoirs})

    def test_meme_histoire_meme_vaisseau(self):
        q = next(iter(self.s["coques"].values()))
        a = CN.dessiner(self.s, self.monde, q).exporter()
        CN._faits.clear()
        self.assertEqual(a, CN.dessiner(self.s, self.monde, json.loads(json.dumps(q))).exporter())

    def test_chaque_critere_se_voit(self):
        for axe, tuiles in (("militarisation", ("arme", "lance_missiles", "antimissile")), ("medicalisation", ("medical",)), ("automatisation", ("automate",)), ("confort", ("salle_repos", "alcove")), ("endurance", ("soute",)), ("interdits", ("baie_intrusion",))):
            with self.subTest(axe):
                self.assertGreater(n(self.dessin(**{axe: 80}), *tuiles), n(self.dessin(**{axe: 10}), *tuiles))
        self.assertGreater(self.dessin(automatisation=10).somme("couchages"), self.dessin(automatisation=80).somme("couchages"))

    def test_sans_personne_a_bord_rien_ne_fait_vivre(self):
        v = self.dessin("cargo", automatisation=95)
        self.assertEqual(n(v, "dortoir", "cuisine", "medical", "recycleur", "sanitaires", "salle_repos"), 0)
        self.assertGreater(n(v, "automate", "moteur"), 1)

    def test_une_invention_attend_la_refonte(self):
        q, debut = coque(self.c, technique=80), self.s["debut"]
        jeune = next(k for k, (mois, _) in self.monde.connues.items() if TECHNOS[k].palier == 2 and mois > -20)
        mois, _ = self.monde.connues[jeune]
        q["refonte"] = debut + mois - 1
        self.assertNotIn(jeune, CN.sues(self.s, self.monde, q))
        q["refonte"] = debut + mois + 60
        self.assertIn(jeune, CN.sues(self.s, self.monde, q))
        Q.renforcer(q, "technique", -75)
        self.assertNotIn(jeune, CN.sues(self.s, self.monde, q))

    def test_ce_qu_on_lui_fait_reste(self):
        q = coque(self.c)
        v = CN.dessiner(self.s, self.monde, q)
        c, t = next((c, t) for c, t in v.tuiles() if t["type"] == "arme")
        t["etat"] = 0
        CN.rendre(self.s, self.monde, q, self.c.monde["mois"] + 1, "une tourelle arrachée", apres=v)
        self.assertEqual(len(q["traces"]), 1)
        q = json.loads(json.dumps(q))
        revu = CN.dessiner(self.s, self.monde, q)
        self.assertEqual(next(t["etat"] for k, t in revu.tuiles() if k == c and t["type"] == "arme"), 0)
        self.assertEqual(revu.nombre("arme"), CN.F.batir(CN.cahier(q, CN.sues(self.s, self.monde, q)), "x").nombre("arme") - 1)
        self.assertIn("une tourelle arrachée", Q.raconter(self.s, q)[0][1])
        self.assertTrue(q["connue"])

    def test_detruit_il_quitte_la_route_et_reste_connu(self):
        c = Carriere("fin")
        s, x = c.societe, c.societe["navires"][0]
        q = Q.coque(s, x)
        CN.rendre(s, c.bord.monde, q, c.monde["mois"], "détruit", etat=0, fin="detruit")
        self.assertIsNone(Q.voyage(s, q["id"]))
        c.passer(90)
        self.assertEqual(s["coques"][q["id"]]["fin"], "detruit")


class Bataille(unittest.TestCase):
    def test_deux_camps_un_seul_calcul(self):
        c = Carriere("bataille")
        a, b = coque(c, militarisation=80), coque(c, militarisation=80)
        b["id"], b["proprio"] = a["id"], sorted(c.societe["orgs"])[-1]
        self.assertEqual(*(X.dictionnaire(c.societe, c.bord.monde, q, 1) for q in (a, b)))

    def test_ce_qu_il_porte_vient_de_ses_tuiles(self):
        c = Carriere("bataille")
        q = coque(c, militarisation=80)
        d, v = X.dictionnaire(c.societe, c.bord.monde, q, 1), CN.dessiner(c.societe, c.bord.monde, q)
        self.assertEqual((len(d["fiche"]["montures"]), d["fiche"]["contre"], d["fiche"]["missiles"]), (v.nombre("arme"), v.somme("antimissiles"), v.somme("missiles")))
        self.assertEqual(json.loads(json.dumps(d["table"])), d["table"])
        nu = X.dictionnaire(c.societe, c.bord.monde, coque(c, "cargo", militarisation=0), 1)["fiche"]
        self.assertEqual((nu["missiles"], nu["tubes"], nu["contre"], nu["montures"]), (0, 0, 0, ()))

    def test_ses_yeux_ne_devancent_le_bord_que_d_une_etape(self):
        c = Carriere("bataille")
        q = coque(c, technique=100)
        c.bord.monde.connues.update({t: (-600, "Terre") for e in D.ETAPES for t in e["technos"]})
        self.assertEqual([D.etape(X.dictionnaire(c.societe, c.bord.monde, q, k)["sues"]) for k in (0, 1, 2, 4)], [1, 2, 3, 4])


class Rencontres(unittest.TestCase):
    """Celui qui coupe notre route est un vaisseau du monde, et il se souvient de nous."""

    def setUp(self):
        self.c = Carriere("rencontre")
        self.s = self.c.societe

    def combattre(self, fin, ennemi, genre="chasseur"):
        """Un combat par tableaux dont on écrit l'issue."""
        vus = []
        def livrer(c, combat, lire, ecrire, suite=None):
            # Même contrat que _livrer : True signifie terminé, False suspendu.
            self.assertEqual(suite["type"], "rencontre")
            self.assertEqual(suite["adversaire"], genre)
            vus.append(combat)
            combat.fin, combat.ennemi = fin, ennemi
            K.appliquer(c, combat)
            return True
        with patch.object(K, "_livrer", livrer), patch.object(K, "_livrer_abordage", lambda *a: vus.append("abordage")):
            K.rencontrer(self.c, genre, None, lambda t: None)
        return vus

    def test_il_sort_du_registre_et_toujours_le_meme(self):
        a, b = X.face_a(self.c, "corsaire"), X.face_a(self.c, "corsaire")
        self.assertEqual(a["cle"], b["cle"])
        self.assertIn(a["coque"], self.s["coques"])
        self.assertNotEqual(X.choisir(self.c, X.METIERS["corsaire"], (a["cle"],)), self.s["coques"][a["cle"]])

    def test_sans_personne_sur_la_route_un_inconnu_surgit(self):
        for q in self.s["coques"].values():
            q["etat"] = 0
        d = X.face_a(self.c, "chasseur")
        self.assertEqual(self.s["coques"][d["coque"]]["metier"], "rodeur")

    def test_une_patrouille_ne_barre_la_route_qu_a_ceux_que_son_camp_n_aime_pas(self):
        q = next(q for q in self.s["coques"].values() if q["metier"] == "patrouille" and org(self.s, q["proprio"]).genre != "onu")
        camp = FACTION[org(self.s, q["proprio"]).lieu]
        self.c.relations[camp] = 5
        self.assertFalse(X._hostile(self.c, q))
        self.c.relations[camp] = -20
        self.assertTrue(X._hostile(self.c, q))

    def test_ce_qui_lui_arrive_reste(self):
        lui = X.face_a(self.c, "chasseur")
        q = self.s["coques"][lui["coque"]]
        avant = q["etat"]
        self.combattre("rupture", 500)
        self.assertEqual(q["etat"], avant // 2)
        self.assertIn("il a renoncé", Q.raconter(self.s, q, True)[0][1])
        self.combattre("detruit", 0)
        self.assertTrue(any(x.get("fin") == "detruit" for x in self.s["coques"].values()))

    def test_la_defaite_sans_acces_ne_declenche_pas_d_abordage(self):
        coque = self.s["coques"][X.face_a(self.c, "corsaire")["coque"]]
        for automatisation, pilleur in ((20, True), (95, False)):
            with self.subTest(automatisation=automatisation):
                Q.renforcer(coque, "automatisation", automatisation - Q.axe(coque, "automatisation"))
                lui = X.montrer(self.c, coque["id"])
                self.assertEqual(X.pilleur(self.c, lui), pilleur)
                # La coque choisie pour ce témoin n'a ni approche ni accès établis.
                with patch.object(K, "face_a", return_value=lui):
                    vus = self.combattre("perdu", 1000, "corsaire")
                self.assertNotIn("abordage", vus)

    def test_un_passant_que_l_on_epargne_n_a_rien_a_raconter(self):
        q = Q.nouvelle(self.s, self.c.monde, "Passante 1", sorted(self.s["orgs"])[0], "cargo", "Terre", 0)
        d = X.montrer(self.c, q["id"])
        a = SimpleNamespace(gabarit=d, camp="neutre", ennemi=1000, fin=None)
        X.solder(self.c, SimpleNamespace(batiments=[a], fin="croisement"))
        self.assertNotIn("connue", q)
        a.ennemi, a.fin = 0, "detruit"
        X.solder(self.c, SimpleNamespace(batiments=[a], fin="croisement"))
        self.assertEqual(q["fin"], "detruit")


class Missions(unittest.TestCase):
    """L'histoire de la mission dit le métier et l'équipage de celui d'en face ; le monde dit qui il est."""

    def setUp(self):
        self.c = Carriere("missions")
        self.s = self.c.societe
        self.client = next(o for o in sorted(self.s["orgs"]) if org(self.s, o).genre == "etat")
        self.c.mission = {"contenu": {"client": self.client, "vers": "Mars"}, "etape": 0, "jours": 30}

    def face(self, combat, force=0, **effets):
        d = X.vis_a_vis(self.c, {"combat": combat, "effets": effets}, {**OB.OBJECTIFS, "interception": {"adversaire": OB.INTERCEPTEUR}}[combat]["adversaire"], force)
        return d, self.s["coques"][d["coque"]]

    def test_au_service_d_un_camp_l_adversaire_n_en_est_pas(self):
        self.c.allegeance = {**self.c.allegeance, "statut": "service", "camp": "Mars"}
        for combat in OB.OBJECTIFS:
            _, q = self.face(combat)
            self.assertNotEqual(FACTION.get(org(self.s, q["proprio"]).lieu), "Mars")

    def test_chaque_histoire_garde_ses_contraintes(self):
        for combat, o in OB.OBJECTIFS.items():
            with self.subTest(combat):
                d, q = self.face(combat)
                self.assertEqual((q["metier"], Q.axe(q, "automatisation") >= Q.SEUL), (o["adversaire"]["metier"], o["adversaire"]["seul"]))
                self.assertNotEqual(q["proprio"], self.client)
                self.assertNotEqual(org(self.s, q["proprio"]).genre, "onu")
                self.assertEqual(self.face(combat)[0]["coque"], d["coque"], "le demander deux fois ne change pas de vaisseau")
        d, _ = self.face("arraisonner")
        self.assertGreater(d["table"]["rupture"], 0)
        self.assertIn("se rend", d["table"]["cede"])

    def test_la_mission_dit_parfois_a_qui_il_est(self):
        reseau, autre, parti = [o for o in sorted(self.s["orgs"]) if o != self.client and org(self.s, o).genre != "onu"][:3]
        self.assertEqual(self.face("interception", hostile=reseau)[1]["proprio"], reseau)
        self.c.mission["contenu"]["attaquant"] = autre
        self.assertEqual(self.face("soute")[1]["proprio"], autre)
        self.c.mission["contenu"].update(attaquant=None, adverse=parti)
        self.assertEqual(self.face("arraisonner")[1]["proprio"], parti)
        h, y = next((h, y) for h, y in self.s["habitats"].items() if y["proprio"] in self.s["orgs"] and y["proprio"] != self.client)
        self.c.mission["contenu"].update(adverse=None, etape={"id": h})
        self.assertEqual(self.face("franchir")[1]["proprio"], y["proprio"])

    def test_une_offre_plus_rude_met_en_face_une_coque_plus_forte(self):
        for q in self.s["coques"].values():
            if q["metier"] == "rodeur":
                q["fin"] = "perdu"
        reseau = next(o for o in sorted(self.s["orgs"]) if org(self.s, o).genre == "reseau")
        for i in range(4):
            q = Q.nouvelle(self.s, self.c.monde, f"Essai {i}", reseau, "rodeur", "Mars", self.c.monde["mois"], True)
            q["axes"] = [50, 20 + 20 * i, 50, 40, 20, 20, 50, 50]
            q["taille"] = 1
        self.assertEqual([self.face("soute", f)[1]["nom"] for f in range(4)], [f"Essai {i}" for i in range(4)])

    def test_un_blocus_perce_laisse_sa_trace(self):
        d, q = self.face("percer")
        X.solder(self.c, SimpleNamespace(batiments=[SimpleNamespace(gabarit=d, camp="eux", ennemi=400, fin=None)], fin="croisement"))
        self.assertTrue(q["connue"])
        self.assertLess(q["etat"], 500)


class Dossier(unittest.TestCase):
    def test_de_loin_on_ne_sait_que_ce_que_l_on_raconte(self):
        c = Carriere("dossier")
        vus = {x["vu"]: x["nom"] for x in CA.carte(c)["navires"]}
        avant = json.dumps(c.exporter())
        loin = executer(c, f"navire {vus['transpondeur']}")[1]
        self.assertIn("Trop loin", loin)
        self.assertNotIn("CE QUE L'ON VOIT", loin)
        if "capteurs" in vus:
            self.assertIn("CE QUE L'ON VOIT", CA.dossier(c, vus["capteurs"]))
        self.assertEqual(avant, json.dumps(c.exporter()))
        with self.assertRaises(Interdit):
            CA.dossier(c, "Personne 0")


if __name__ == "__main__":
    unittest.main()
