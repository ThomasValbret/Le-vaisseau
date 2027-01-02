import copy
import json
import unittest
from unittest.mock import patch

from chantier import bord3d as B3
from chantier import detours as DT
from chantier import equite as EQ
from chantier import passes as PAS
from chantier import psyche as PSY
from chantier import quarts as Q
from chantier import vivres as VI
from chantier.carriere import Carriere
from chantier.missions import MISSIONS
from chantier.vaisseau import Interdit
from tests.aide import officiers, quitter_la_planete
from vaisseau import passerelle
from vaisseau.jeu import Jeu


def devant(c, situation, gens):
    """Le bord est arrêté devant cette situation, et chacun porte l'histoire donnée ; les autres n'en ont pas."""
    for f in c.equipage.values():
        f.update(traits=[], confiance=600)
    with patch.object(PAS, "SOUVENT", 100), patch.object(PAS, "SITUATIONS", {situation: PAS.SITUATIONS[situation]}):
        etape = PAS.etape(c, 10)
    c.partir()
    c.vie["quarts"]["voyage"] = None
    c.mission["contenu"] = {**c.mission["contenu"], "etapes": [etape, *c.mission["contenu"]["etapes"]]}
    c.mission["etape"] = 0
    c.mission.pop("audiences", None)
    p = patch.object(PAS, "histoires", lambda _, nom: gens.get(nom, []))
    p.start()
    return c, p


class Bord(unittest.TestCase):
    def bord(self, situation="detresse", gens=None, graine="passe"):
        c = Carriere(graine)
        Q.activer(c)
        c, p = devant(c, situation, gens or {"Maud": ["mere_perdue"], "Tomas": ["mariage"]})
        self.addCleanup(p.stop)
        return c


class Plaider(Bord):
    def test_l_exemple_du_mariage_et_de_la_mere(self):
        gens = PAS.plaideurs(self.bord())
        self.assertEqual({x["nom"]: x["choix"] for x in gens}["Maud"], 0)
        self.assertNotEqual({x["nom"]: x["choix"] for x in gens}["Tomas"], 0)
        self.assertIn("six mois trop tard", next(x["dit"] for x in gens if x["nom"] == "Maud"))

    def test_chaque_situation_divise_et_a_une_voix_pour_chaque_avis(self):
        for k, (_, choix) in PAS.SITUATIONS.items():
            with self.subTest(situation=k):
                vus = set()
                for h, x in PAS.HISTOIRES.items():
                    notes = [sum(x["tient"].get(a, 0) * b for a, b in y["pour"].items()) for y in choix]
                    if max(notes) - sum(notes) / len(notes) >= PAS.TOUCHE:
                        vus.add(notes.index(max(notes)))
                self.assertGreaterEqual(len(vus), 2)
                for y in choix:
                    self.assertEqual(y["suites"][-1][0], 100)
                    self.assertLessEqual(set(y["pour"]), set(PAS.CAUSES))

    def test_porte_fermee_personne_ne_vient_et_le_refus_coute_plus(self):
        pertes = {}
        for porte in ("ouverte", "fermee"):
            c = self.bord()
            PAS.regler_porte(c, porte)
            self.assertEqual(bool(PAS.plaideurs(c)), porte == "ouverte")
            PAS.juger(c, 2)
            pertes[porte] = 600 - c.equipage["Maud"]["confiance"]
        self.assertGreater(pertes["fermee"], 1.5 * pertes["ouverte"] > 0)

    def test_sans_confiance_on_ne_dit_rien(self):
        c = self.bord()
        c.equipage["Maud"]["confiance"] = 200
        self.assertNotIn("Maud", {x["nom"] for x in PAS.plaideurs(c)})

    def test_le_second_filtre(self):
        c = self.bord()
        with self.assertRaises(Interdit):
            PAS.regler_porte(c, "second")
        c.postes["second"] = "Idriss"
        PAS.regler_porte(c, "second")
        self.assertEqual(len(PAS.plaideurs(c)), 1)

    def test_ceux_qui_s_opposent_s_eloignent(self):
        c = self.bord()
        cle = "|".join(sorted(("Maud", "Tomas")))
        avant = c.vie["liens"].get(cle, 0)
        c.choisir(1)
        self.assertLess(c.vie["liens"].get(cle, 0), avant)

    def test_une_mission_ordinaire_s_y_prete_aussi(self):
        c = self.bord(gens={"Maud": ["dette"], "Tomas": ["radie"]})
        c.mission["contenu"]["etapes"][0]["choix"] = [{"texte": "Prendre la soute", "suite": "", "effets": {"butin": 500}}, {"texte": "Passer", "suite": "", "effets": {}}]
        self.assertEqual({x["nom"]: x["choix"] for x in PAS.plaideurs(c)}, {"Maud": 0})

    def test_personne_ne_connait_la_suite_d_un_choix(self):
        self.assertEqual(PAS.causes({"texte": "Tenir le cap", "effets": {"choc": 900, "jours": 5, "service": 8}}), {})

    def test_les_missions_ecrites_ont_leurs_voix(self):
        textes = {x["texte"] for m in MISSIONS for e in m["etapes"] for x in e["choix"]}
        self.assertEqual(set(PAS.VOIX) - textes, set())
        for texte, (pour, _) in PAS.VOIX.items():
            self.assertLessEqual(set(pour), set(PAS.CAUSES), texte)

    def test_personne_ne_plaide_pour_laisser_mourir(self):
        c = self.bord()
        choix = next(e["choix"] for e in MISSIONS[1]["etapes"] if "poison" in e["texte"])
        for h in PAS.HISTOIRES:
            with patch.object(PAS, "histoires", lambda _, n, h=h: [h]):
                i, _, k = PAS.avis(c, "Maud", choix)
                self.assertFalse(k and i == 2, h)

    def test_une_histoire_ne_se_dit_qu_une_fois(self):
        c = self.bord(gens={n: ["mere_perdue"] for n in ("Maud", "Tomas", "Lin")})
        self.assertEqual(len(PAS.plaideurs(c)), 1)

    def test_on_apprend_l_histoire_de_qui_a_parle(self):
        c = self.bord()
        self.assertEqual(PAS.connues(c, "Maud"), [])
        PAS.plaideurs(c)
        self.assertEqual(PAS.connues(c, "Maud"), [PAS.HISTOIRES["mere_perdue"]["resume"]])


class Situations(Bord):
    def test_les_bouches_en_plus_mangent(self):
        c = self.bord("clandestin")
        avant = VI.reel(c)
        PAS.appliquer(c, {"bouches": 2})
        self.assertEqual(VI.reel(c), avant - 2 * max(1, c.mission["duree"] - c.mission["jours"]))

    def test_le_detour_prend_des_jours(self):
        c = self.bord()
        avant, devis = c.mission["duree"], c.devis(c.etape()["choix"][0])
        c.choisir(1)
        self.assertGreaterEqual(devis["jours"], 1)
        self.assertEqual(c.mission["duree"], avant + devis["jours"])

    def test_le_sort_varie(self):
        suites = set()
        for g in range(40):
            c = Carriere(str(g))
            with patch.object(PAS, "SOUVENT", 100), patch.object(PAS, "SITUATIONS", {"detresse": PAS.SITUATIONS["detresse"]}):
                suites.add(PAS.etape(c, 10)["choix"][0]["sur_place"]["texte"])
        self.assertEqual(len(suites), 2)

    def test_un_trajet_court_reste_calme(self):
        with patch.object(PAS, "SOUVENT", 100):
            self.assertIsNone(PAS.etape(Carriere("court"), PAS.COURT - 1))

    def test_la_page_montre_les_voix_sans_le_sort(self):
        jeu = Jeu(None, "parole")
        jeu.c, p = devant(jeu.c, "detresse", {"Maud": ["mere_perdue"]})
        self.addCleanup(p.stop)
        PAS.plaideurs(jeu.c)
        d = jeu.etat()["decision"]
        self.assertEqual([x["nom"] for x in d["audiences"]], ["Maud"])
        self.assertNotIn(jeu.c.etape()["choix"][0]["sur_place"]["texte"], json.dumps(d, ensure_ascii=False))
        self.assertIn("de plus", d["choix"][0]["prix"])
        self.assertFalse(d["choix"][1].get("prix"))


class Detours(Bord):
    """Un détour se paie d'avance en jours et en ergols, d'après le vol, et l'on n'apprend la suite que sur place."""

    def test_le_prix_ne_change_rien_et_c_est_celui_que_l_on_paie(self):
        c = self.bord()
        choix, avant = c.etape()["choix"][0], json.dumps(c.exporter(), sort_keys=True, default=str)
        devis = c.devis(choix)
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True, default=str), avant)
        self.assertGreater(sum(devis["tonnes"].values()), 0)
        c.choisir(1)
        for k, n in devis["tonnes"].items():
            self.assertAlmostEqual(c.mission["brule"][k], n, places=2)

    def test_sans_assez_d_ergols_on_ne_part_pas(self):
        c = self.bord()
        with patch.object(DT.PR, "reste", lambda c: {}), patch.object(type(c.vaisseau), "carburants", lambda v: {}):
            if getattr(c, "bord3d", None) is not None:
                c.bord3d.vol.ergols = dict.fromkeys(c.bord3d.vol.ergols, 0.0)
            obstacles = [o for _, o in c.choix()]
            self.assertTrue(obstacles[0])
            self.assertFalse(any(obstacles[1:]))
            with self.assertRaises(Interdit):
                c.choisir(1)

    def test_la_suite_attend_sur_place(self):
        c = self.bord()
        texte, etape = c.etape()["choix"][0]["sur_place"]["texte"], c.mission["etape"]
        dit = c.choisir(1)
        self.assertNotIn(texte, " ".join(dit))
        self.assertIsNone(c.etape())
        self.assertEqual(c.vie["quarts"]["voyage"]["but"], "passage")
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))   # une sauvegarde faite en chemin garde le rendez-vous
        for _ in range(5):
            if c.etape():
                break
            Q._jour(c)
        self.assertEqual(c.etape()["texte"], texte)
        self.assertEqual(c.mission["etape"], etape + 1)
        c.choisir(1)
        self.assertNotEqual((c.etape() or {}).get("texte"), texte)

    def test_un_moteur_faible_y_va_vraiment(self):
        c = officiers(Carriere("a"))
        c.jour = 65   # vers Mars : autour de la Terre, un moteur faible paie son détour sans quitter sa spirale
        Q.activer(c)
        B3.ouvrir(c)
        for f in c.equipage.values():
            f.update(traits=[], confiance=600)
        with patch.object(PAS, "SOUVENT", 100), patch.object(PAS, "SITUATIONS", {"obseques": PAS.SITUATIONS["obseques"]}):
            etape = PAS.etape(c, 20)
        mars = {**c.mission_suivante(), "de": "Terre", "vers": "Mars"}
        with patch.object(type(c), "mission_suivante", lambda _: mars):
            c.partir()
        while c.etape():
            c.choisir(next(i for i, (_, o) in enumerate(c.choix(), 1) if not o))
        quitter_la_planete(c)
        Q.avancer(c, 60, Q.PAS_MAX)
        c.vie["quarts"]["voyage"] = None
        c.mission["contenu"] = {**c.mission["contenu"], "etapes": [etape, *[x for x in c.mission["contenu"]["etapes"] if x["moment"] == "arrivee"]]}
        c.mission["etape"] = 0
        devis = c.devis(etape["choix"][0])
        self.assertIsNone(devis["refus"])
        self.assertIsNotNone(devis["passage"])
        avant = c.bord3d.vol.ergols["gaz"]
        repris = Carriere.importer(json.loads(json.dumps(c.exporter())))   # le même prix après une reprise
        self.assertEqual(repris.devis(etape["choix"][0])["tonnes"], devis["tonnes"])
        c.choisir(1)
        self.assertEqual(c.bord3d.vol.ergols["gaz"], avant)   # rien n'est prélevé d'avance : le moteur le brûlera
        for _ in range(40):
            if c.etape():
                break
            Q.avancer(c, 60, Q.PAS_MAX)
        self.assertEqual(c.etape()["texte"], etape["choix"][0]["sur_place"]["texte"])
        self.assertNotIn("passage", c.vie["solaire"])   # rejoint : la route reprend
        self.assertLess(c.bord3d.vol.ergols["gaz"], avant)


class Vies(unittest.TestCase):
    def test_deux_histoires_ne_se_contredisent_pas(self):
        for g in range(40):
            c = Carriere(str(g))
            for n in c.equipage:
                h = PAS.histoires(c, n)
                self.assertTrue(1 <= len(h) <= 2)
                self.assertFalse(any(set(p) <= set(h) for p in PAS.ENSEMBLE))
                self.assertEqual(h, PAS.histoires(c, n))

    def _attente(self, cle, promis, mission, *, vol=False):
        c = Carriere("date")
        with patch.object(PAS, "histoires", lambda c, n: [cle] if n == "Maud" and cle not in c.vie.get("passes", {}).get("gens", {}).get(n, {}).get("finies", ()) else []):
            PAS.journee(c)
            e = PAS._etat(c)
            jour = e["gens"]["Maud"]["dates"][cle]
            if promis:
                e["demandes"] = [{"nom": "Maud", "cle": cle, "jour": c.jour, "date": jour}]
                PAS.repondre(c, "Maud", cle, True)
            avant, c.jour = c.equipage["Maud"]["confiance"], jour
            c.mission = {"contenu": {}, "jours": 1, "duree": 5} if mission else None
            if vol:
                c.vie["solaire"].update(integre=True, vol_solaire=True)
            PAS.journee(c)
            return c.equipage["Maud"]["confiance"] - avant

    def test_une_promesse_tenue_ou_trahie(self):
        self.assertGreater(self._attente("mariage", True, False), self._attente("mariage", False, False))
        # Une mission acceptée pendant l'amarrage ne fait pas quitter le quai.
        self.assertEqual(self._attente("mariage", True, False), self._attente("mariage", True, True))
        self.assertLess(self._attente("mariage", True, True, vol=True),
                        self._attente("mariage", False, True, vol=True))

    def test_demander_et_repondre(self):
        c = Carriere("demande")
        with patch.object(PAS, "histoires", lambda c, n: ["dette"] if n == "Maud" else []):
            PAS.journee(c)
            self.assertEqual([d["nom"] for d in PAS.demandes(c)], ["Maud"])
            avant = c.credits
            passerelle.agir(c, {"faire": "repondre", "nom": "Maud", "cle": "dette", "oui": True})
        self.assertEqual(c.credits, avant - PAS.AVANCE)
        self.assertEqual(PAS.demandes(c), [])
        with self.assertRaises(Interdit):
            PAS.repondre(c, "Maud", "dette", True)

    def test_le_passe_marque(self):
        c = Carriere("marque")
        avec = lambda k: patch.object(PAS, "histoires", lambda _, n: [k])
        with avec("guerre"):
            self.assertGreater(PAS.marque(c, "Maud", "choc"), 1)
        with avec("station"):
            self.assertLess(PAS.marque(c, "Maud", "usure"), 1)
        with avec("dette"):
            sans = EQ.motifs(c, "Maud")["faim"]
        with avec("faim"):
            self.assertGreater(EQ.motifs(c, "Maud")["faim"], sans)

    def test_regarder_ne_change_rien(self):
        c = Carriere("regard")
        avant = copy.deepcopy((c.vie, c.equipage))
        PAS.vue(c), [PAS.connues(c, n) for n in c.equipage]
        self.assertEqual(avant, (c.vie, c.equipage))


if __name__ == "__main__":
    unittest.main()
