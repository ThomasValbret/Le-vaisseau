"""Quarts, repos, loisirs, promiscuité, et ce que le capitaine peut y faire."""
import json
import unittest
from copy import deepcopy

from chantier import besoins as B
from chantier import commandement as COM
from chantier import personnes as PE
from chantier import presence as PC
from chantier import quarts as Q
from chantier import service as SE
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit


def en_route(graine=3, continu=False):
    c = Carriere(graine)
    if continu:
        Q.activer(c)
    c.mission = {"contenu": {"etapes": []}, "etape": -1, "duree": 4000, "jours": 0, "plan": None}
    for n in c.equipage:
        PE.de(c, n).update(traits=[], sante=[], idee="indifferent")
    return c


def chef(c, s, traits=(), confiance=600):
    """Un officier pour ce service, avec le caractère voulu."""
    n = next(n for n, f in c.equipage.items() if f["specialite"] == s)
    c.postes[V.CHEFS[s]] = n
    c.equipage[n].update(competence=800, traits=list(traits), confiance=confiance)
    return n


def service(c, s):
    return next(x for x in SE.vue(c)["services"] if x["service"] == s)


class Quarts(unittest.TestCase):
    def test_l_effectif_donne_le_quart(self):
        self.assertEqual([SE.quart(n, h) for n, h in ((1, 12), (2, 12), (2, 8), (3, 8), (4, 6), (9, 8))], ["1x12", "2x12", "2x8", "3x8", "4x8", "4x8"])

    def test_un_officier_fait_tenir_le_poste_sans_qu_on_le_demande(self):
        c = en_route()
        self.assertEqual(service(c, "navigation")["heures"], 8)
        chef(c, "navigation")
        SE.repartir(c)
        seul = service(c, "navigation")
        self.assertEqual((seul["quart"], seul["heures"]), ("1x12", 12))
        self.assertLess(seul["loisirs"], 3)
        self.assertLess(seul["sommeil"], 8)
        SE.preter(c, "Jun", "navigation")
        self.assertEqual((service(c, "navigation")["quart"], SE.vides(c, "navigation")), ("2x12", 0))
        SE.preter(c, "Lin", "navigation")
        self.assertEqual((service(c, "navigation")["quart"], service(c, "navigation")["heures"]), ("3x8", 8))

    def test_les_heures_sont_reparties_des_le_depart(self):
        c = Carriere(3)
        c.mission_suivante()
        n = chef(c, "navigation")
        vus = []
        c._avancer = lambda: vus.append(SE.heures(c, n))
        c.partir()
        self.assertEqual(vus, [12])

    def test_le_caractere_ou_la_mesentente_laisse_le_poste_vide(self):
        for traits, confiance, attendu in (((), 600, 12), (("paresseux",), 600, 8), ((), 200, 8), (("felon",), 450, 8), (("protecteur",), 600, 10)):
            c = en_route()
            chef(c, "navigation", traits, confiance)
            SE.repartir(c)
            self.assertEqual(service(c, "navigation")["heures"], attendu, (traits, confiance))
        self.assertIsNotNone(service(c, "navigation")["vide"])

    def test_le_manque_de_bras_rogne_les_loisirs_puis_le_repos(self):
        plein, court = en_route(), en_route()
        for c in (plein, court):
            for s in ("machines", "navigation"):
                chef(c, s)
        for n in ("Idriss", "Jun", "Lin"):
            court.equipage.pop(n, None)
        for c in (plein, court):
            c._route(60)
        self.assertGreater(court.vie["fatigue"], plein.vie["fatigue"])
        a, b = (B.manques(c)["machines"] for c in (plein, court))
        self.assertGreater(b["loisirs"], a["loisirs"] + 10)
        self.assertGreater(b["repos"], a["repos"])

    def test_assez_de_monde_permet_quatre_equipes(self):
        c = en_route()
        chef(c, "machines")
        f = c.equipage["Jun"]
        for i in range(24):
            c.equipage[f"Renfort {i}"] = {**deepcopy(f), "specialite": ("machines", "medecine", "intendance", "intendance")[i % 4], "grade": "sous-officier"}
        SE.repartir(c)
        self.assertEqual((service(c, "machines")["quart"], service(c, "machines")["heures"]), ("4x8", 6))

    def test_minute_par_minute_les_levers_se_decalent(self):
        c = en_route(continu=True)
        chef(c, "machines")
        SE.repartir(c)
        gens = c.vie["quarts"]["gens"]
        self.assertGreater(len({gens[n]["quart"] for n in SE.presents(c, "machines")}), 1)
        self.assertLess(SE.vides(c, "machines"), 3)
        Q.horaire(c, "Jun", "nuit")
        SE.repartir(c)
        self.assertEqual(gens["Jun"]["quart"], "nuit")
        for nom in gens:    # chacun mange, travaille et dort, quelles que soient ses heures
            vus = {Q.moment(c, nom) for c.vie["quarts"]["minute"] in range(0, 1440, 10)}
            self.assertEqual(vus, {"manger", "travailler", "libre", "dormir"})

    def test_un_poste_vide_finit_par_se_payer(self):
        c = en_route()
        SE.consigner(c, "machines", "menager")
        for n in ("Maud", "Idriss", "Jun"):
            c.equipage.pop(n)
        duree = c.mission["duree"]
        for _ in range(900):
            c.jour += 1
            SE.jour(c)
        self.assertGreater(c.mission["duree"], duree)
        self.assertTrue(any("Il n'y avait personne devant le réacteur" in t for _, t in c.journal))


class Leviers(unittest.TestCase):
    def test_menager_ou_pousser(self):
        c = en_route()
        chef(c, "navigation")
        SE.repartir(c)
        SE.consigner(c, "navigation", "menager")
        self.assertEqual(service(c, "navigation")["heures"], 8)
        self.assertGreater(SE.vides(c, "navigation"), 12)
        avant = c.equipage["Jun"]["confiance"]
        SE.consigner(c, "machines", "pousser")
        self.assertGreaterEqual(service(c, "machines")["heures"], 10)
        self.assertLess(c.equipage["Jun"]["confiance"], avant)
        with self.assertRaises(Interdit):
            SE.consigner(c, "machines", "fouetter")

    def test_un_officier_fache_pousse_a_peine(self):
        c = en_route()
        chef(c, "machines", confiance=100)
        SE.consigner(c, "machines", "pousser")
        self.assertEqual(service(c, "machines")["heures"], 9)

    def test_preter_quelqu_un(self):
        c = en_route()
        heures = V._heures(c)
        SE.preter(c, "Jun", "navigation")
        apres = V._heures(c)
        self.assertLess(apres["machines"], heures["machines"])
        gagne = apres["navigation"] - heures["navigation"]
        self.assertTrue(0 < gagne < heures["machines"] - apres["machines"])   # hors de son métier, on aide moins bien
        SE.preter(c, "Jun", None)
        self.assertAlmostEqual(V._heures(c)["navigation"], heures["navigation"])
        with self.assertRaises(Interdit):
            SE.preter(c, "Jun", None)
        n = chef(c, "navigation")
        with self.assertRaises(Interdit):
            SE.preter(c, n, "machines")

    def test_la_relache(self):
        c = en_route()
        c._route(60)
        avant = B.manques(c)["machines"]["loisirs"]
        SE.relacher(c)
        self.assertLess(B.manques(c)["machines"]["loisirs"], avant)
        c.jour += 1
        self.assertEqual(SE.heures(c, "Jun"), SE.RELACHE)
        c.jour += 1
        self.assertEqual(SE.heures(c, "Jun"), 8)
        with self.assertRaises(Interdit):
            SE.relacher(c)


class Presence(unittest.TestCase):
    def test_le_meme_geste_se_juge_sur_ce_qui_est_vrai(self):
        gains = {}
        for court in (True, False):
            c = en_route()
            c.equipage["Jun"]["traits"] = ["indiscipline"]
            c.equipage["Lin"]["traits"] = ["travailleur"]
            if court:
                c.vie["retards"]["reacteur"] = 60
            self.assertEqual(SE.manque(c, "machines"), court)
            avant = {n: f["confiance"] for n, f in c.equipage.items()}
            executer(c, "rejoindre machines")
            c.jour += 1
            PC.jour(c)
            gains[court] = {n: f["confiance"] - avant[n] for n, f in c.equipage.items()}
        self.assertTrue(all(x > 0 for x in gains[True].values()))
        self.assertLess(gains[False]["Jun"], 0)
        self.assertGreater(gains[False]["Lin"], 0)
        self.assertGreater(sum(gains[True].values()), sum(gains[False].values()) + 50)

    def test_la_passerelle_attend_un_peu_et_l_effet_s_use(self):
        c = en_route()
        c.vie["retards"]["reacteur"] = 60
        chef(c, "navigation")
        nav, mac = COM.efficacite(c, "navigation"), COM.efficacite(c, "machines")
        gains = []
        PC.rejoindre(c, "machines")
        for _ in range(4):
            c.jour += 1
            avant = c.equipage["Jun"]["confiance"]
            PC.jour(c)
            gains.append(c.equipage["Jun"]["confiance"] - avant)
        self.assertEqual(sorted(gains, reverse=True), gains)
        self.assertGreater(gains[0], gains[-1])
        self.assertLess(COM.efficacite(c, "navigation"), nav)
        self.assertEqual(COM.efficacite(c, "machines"), mac)
        PC.revenir(c)
        c.jour += 2
        self.assertEqual(COM.efficacite(c, "navigation"), nav)

    def test_minute_par_minute_il_faut_vraiment_y_travailler(self):
        c = en_route(continu=True)
        PC.rejoindre(c, "machines")
        PC.jour(c)
        self.assertNotIn("machines", (c.vie.get("presence") or {}).get("vu", {}))
        PC.noter(c, "reacteur", 5)
        PC.jour(c)
        self.assertEqual(c.vie["presence"]["vu"]["machines"], [c.jour])


class Place(unittest.TestCase):
    def test_la_promiscuite_vient_de_la_place(self):
        c = en_route()
        avant = SE.promiscuite(c)
        for i in range(8):
            c.equipage[f"De trop {i}"] = deepcopy(c.equipage["Jun"])
        self.assertGreater(SE.promiscuite(c), avant + 20)
        self.assertGreater(SE.ajouts(c, "machines")["intimite"], 5)
        self.assertGreater(SE.tension(c), 5)

    def test_le_sexisme_ne_dit_rien_des_capacites(self):
        c = en_route()
        avant = V._heures(c)
        for f in c.equipage.values():
            f["genre"] = "homme" if f["genre"] == "femme" else "femme"
        self.assertEqual(V._heures(c), avant)

    def plainte(self, confiance):
        """Un bord où Jun s'en prend à quelqu'un, et le premier mois où cela arrive."""
        c = en_route()
        vrai, SE.sexiste = SE.sexiste, lambda _, n: n == "Jun"
        self.addCleanup(setattr, SE, "sexiste", vrai)
        for f in c.equipage.values():
            f["confiance"] = confiance
        for _ in range(60):
            c.jour += 30
            SE._incidents(c)
            if c.vie["service"]["tus"] or c.vie["service"]["plaintes"]:
                return c
        self.fail("rien en cinq ans")

    def test_se_plaindre_punir_ou_laisser_passer(self):
        for punir in (True, False):
            c = self.plainte(600)
            faute = next(m for m in PE.manquements(c) if m["sorte"] == "sexisme")
            avant = c.equipage[faute["victime"]]["confiance"]
            if punir:
                COM.punir(c, "Jun", "blame")
                self.assertGreater(c.equipage[faute["victime"]]["confiance"], avant)
                self.assertEqual(c.vie["service"]["plaintes"], [])
            else:
                c.jour += PE.OUBLI + 1
                SE.mois(c)
                self.assertLess(c.equipage[faute["victime"]]["confiance"], avant)

    def test_sans_confiance_on_se_tait_jusqu_a_ce_qu_on_ecoute(self):
        c = self.plainte(300)
        self.assertFalse(any(m["sorte"] == "sexisme" for m in PE.manquements(c)))
        victime = c.vie["service"]["tus"][0]["victime"]
        self.assertIn("raconte", PE.convoquer(c, victime))
        self.assertTrue(any(m.get("victime") == victime for m in PE.manquements(c)))

    def test_regarder_ne_change_rien_et_tout_se_sauve(self):
        c = en_route()
        for n in c.equipage:
            PE.de(c, n)
        avant = deepcopy(c.vie)
        executer(c, "service")
        SE.vue(c)
        self.assertEqual(c.vie, avant)
        for ligne in ("consigne machines pousser", "preter Jun navigation", "dortoirs separes", "rejoindre machines", "relache"):
            executer(c, ligne)
        c._route(5)
        self.assertEqual(json.loads(json.dumps(c.vie["service"])), c.vie["service"])
        executer(c, "rappeler Jun")
        executer(c, "passerelle")
        self.assertIsNone(PC.ou(c))


if __name__ == "__main__":
    unittest.main()
