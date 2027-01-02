"""Personnes, volontés, système solaire, habitats et machines : python3 -m unittest tests.test_volontes"""
import json
import os
import subprocess
import sys
import unittest
from collections import Counter
from copy import deepcopy
from random import Random

from chantier.carriere import Carriere
from chantier.interface import executer
from societe import ames as A
from societe import ecrans as E
from societe import habitats as B
from societe import pieces as P
from societe import volontes as V
from societe.catalogue import COINS, LIEUX, MOTS, RACINES, org
from societe.systeme import generer
from tests.test_societe import mois, monde

VIDE = dict.fromkeys(A.VALEURS, 0)


class Systeme(unittest.TestCase):
    def test_les_grands_astres_sont_vrais_et_les_petits_changent(self):
        a, b = generer("a"), generer("b")
        self.assertEqual((a["mars"].rayon, a["titan"].pression), (b["mars"].rayon, b["titan"].pression))
        self.assertNotEqual(a, b)
        self.assertEqual({c.region for c in a.values()}, set(LIEUX))

    def test_la_nature_de_l_astre_decide_de_la_facon_d_y_vivre(self):
        corps = generer("a")
        self.assertEqual(B.natures_possibles(corps["io"]), [])
        self.assertEqual(B.natures_possibles(corps["europe"]), [])
        self.assertIn("nuages", B.natures_possibles(corps["venus"]))
        self.assertNotIn("domes", B.natures_possibles(corps["venus"]))
        self.assertIn("brume", B.natures_possibles(corps["titan"]))
        self.assertIn("domes", B.natures_possibles(corps["mars"]))

    def test_la_plupart_des_astres_restent_deserts(self):
        for graine in "abc":
            s = monde(graine)[2]
            habites = {h["corps"] for h in s["habitats"].values()}
            self.assertTrue(8 <= len(habites) < len(generer(graine)) / 4)
            for h in s["habitats"].values():
                self.assertIn(h["nature"], B.natures_possibles(generer(graine)[h["corps"]]))


class Depart(unittest.TestCase):
    def test_chaque_partie_est_differente(self):
        a, b = monde("un")[2], monde("deux")[2]
        noms = lambda s: ({org(s, o).nom for o in s["orgs"]}, {p["nom"] for p in s["ames"].values()}, {(h["nom"], h["corps"]) for h in s["habitats"].values()})
        for x, y in zip(noms(a), noms(b)):
            self.assertLess(len(x & y), 0.75 * len(x))

    def test_la_meme_graine_donne_le_meme_monde_a_chaque_lancement(self):
        code = "import json,hashlib;from tests.test_societe import monde,mois;m,t,s=monde('g');mois(m,t,s,30);print(hashlib.md5(json.dumps([m,s]).encode()).hexdigest())"
        lances = [subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "PYTHONHASHSEED": k}, stdout=subprocess.PIPE) for k in "12"]
        self.assertEqual(*(p.communicate()[0] for p in lances))


class Personnes(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("gens")

    def personne(self, **plus):
        o = next(o for o in self.s["orgs"] if org(self.s, o).genre == "corporation")
        p = self.s["ames"][A.naitre(self.s, 0, o, Random(1), "industriel")]
        p |= {"valeurs": dict(VIDE), "traits": dict.fromkeys(A.TRAITS, 50), "besoins": dict.fromkeys(A.BESOINS, 50), "directions": []} | plus
        A.orienter(p)
        return p

    def test_les_valeurs_et_les_manques_donnent_la_direction(self):
        self.assertIn("préserver les mondes", self.personne(valeurs=VIDE | {"ecologie": 90})["directions"])
        self.assertIn("transformer l'humain", self.personne(valeurs=VIDE | {"corps": 90})["directions"])
        self.assertIn("s'enrichir", self.personne(besoins=dict.fromkeys(A.BESOINS, 90) | {"securite": 0}, valeurs=VIDE | {"partage": -40})["directions"])

    def test_ce_que_l_on_vit_change_ce_que_l_on_croit(self):
        p = self.personne()
        A.vivre(p, 5, "a compté les morts", vie=20)
        self.assertGreater(p["valeurs"]["vie"], 10)
        self.assertEqual(p["vecu"][-1], [5, "a compté les morts"])

    def test_la_mort_laisse_un_successeur_et_des_heritiers(self):
        o, e = next((o, e) for o, e in self.s["orgs"].items() if e["dirigeant"])
        ancien = e["dirigeant"]
        i = B.poser(self.s, "usine", "mars", ancien, 0, "pièces")
        V.mourir(self.s, self.m, Random(1), ancien, "à 80 ans")
        self.assertIn(e["dirigeant"], self.s["ames"])
        self.assertNotEqual(self.s["infras"][i]["proprio"], ancien)


class Organismes(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("org")

    def test_un_laboratoire_peut_naitre_quand_tous_les_noms_locaux_sont_pris(self):
        possibles = {patron.format(x=coin, r=racine)
                     for patron in MOTS["laboratoire"] for coin in COINS["Mars"] for racine in RACINES}
        r = Random(53)
        for nom in sorted(possibles - {org(self.s, o).nom for o in self.s["orgs"]}):
            V.naissance(self.s, self.m, r, "laboratoire", "Mars", None, None, nom=nom)
        noms = {o: org(self.s, o).nom for o in self.s["orgs"]}
        self.assertLessEqual(possibles, set(noms.values()))
        compteur = self.s["naissances"]
        copie_s, copie_m = deepcopy(self.s), deepcopy(self.m)

        nouveau = V.naissance(self.s, self.m, Random(91), "laboratoire", "Mars", None, None)
        self.assertEqual(nouveau, f"o{compteur}")
        dirigeant = self.s["orgs"][nouveau]["dirigeant"]
        self.assertEqual(dirigeant, f"p{compteur + 1}")
        self.assertEqual(self.s["naissances"], compteur + 2)
        self.assertEqual(nouveau, V.naissance(copie_s, copie_m, Random(91), "laboratoire", "Mars", None, None))
        self.assertEqual(self.s, copie_s)
        self.assertEqual(self.m, copie_m)
        self.assertNotIn(org(self.s, nouveau).nom, noms.values())
        self.assertEqual({o: org(self.s, o).nom for o in noms}, noms)
        self.assertEqual(self.s["ames"][dirigeant]["org"], nouveau)

    def test_sans_argent_on_se_conduit_moins_bien(self):
        o = next(iter(self.s["orgs"]))
        e = self.s["orgs"][o]
        e["opinion"], e["caisse"] = 60, 60
        avant = A.conduite(self.s, self.m, o)
        e["caisse"] = 0
        apres = A.conduite(self.s, self.m, o)
        self.assertTrue(all(apres[v] < avant[v] or avant[v] == -100 for v in A.SOUS_PRESSION))
        self.assertEqual(apres["liberte"], avant["liberte"])

    def test_le_dirigeant_deplace_la_culture(self):
        o = next(iter(self.s["orgs"]))
        e = self.s["orgs"][o]
        def apres(vie):
            e["culture"] = {v: 0.0 for v in A.VALEURS}
            self.s["ames"][e["dirigeant"]] |= {"valeurs": VIDE | {"vie": vie}, "renom": 90}
            for k in range(12):
                A.evoluer(self.s, self.m, Random(k))
            return e["culture"]["vie"]
        self.assertGreater(apres(90), apres(-90) + 10)


class Habitats(unittest.TestCase):
    def test_les_pieces_repondent_a_l_astre(self):
        c = generer("a")
        self.assertIn("flotteur", P.programme(c["venus"], "nuages", VIDE, 10))
        self.assertNotIn("manteau", P.programme(c["venus"], "nuages", VIDE, 10))
        self.assertIn("pilotis", P.programme(c["titan"], "brume", VIDE, 10))
        self.assertIn("verriere", P.programme(c["mars"], "domes", VIDE, 10))
        self.assertIn("clinique", P.programme(c["mars"], "domes", VIDE | {"corps": 60}, 10))

    def test_equipements_de_travail_et_de_long_sejour(self):
        lune = generer("a")["lune"]
        pieces = P.programme(lune, "tunnel", VIDE, 10, ("métaux",))
        voulus = P.equipements_voulus(lune, "tunnel", pieces, ("métaux",))
        self.assertLessEqual({"haveuse", "scaphandres", "bras", "ciel", "maternite", "suivi"}, set(voulus))
        self.assertNotIn("fondeuse", voulus)
        rien, plein = P.sejour({}, voulus, lune, "tunnel")[0], P.sejour(dict.fromkeys(voulus, 100), voulus, lune, "tunnel")[0]
        self.assertTrue(rien < 45 < 80 < plein)

    def test_negliger_le_sejour_abime_les_gens(self):
        def sante(vie):
            m, t, s = monde("sejour")
            h = next(h for h in s["habitats"].values() if h["corps"] == "lune")
            s["orgs"][h["proprio"]]["culture"] |= {"vie": vie, "temps": vie}
            corps = generer(s["graine"])["lune"]
            for k in range(240):
                s["orgs"][h["proprio"]]["caisse"] = 60
                m["mois"] += 1
                B._equiper(s, m, Random(k), h, corps, B.activites(s, "lune"), True)
            return h["sante"]
        self.assertGreater(sante(90), sante(-90) + 15)


class Machines(unittest.TestCase):
    def setUp(self):
        self.m, self.t, self.s = monde("machines")

    def trouver(self, refuse):
        return next(o for o in self.s["orgs"] if A.refuse_les_machines(self.s, o) == refuse and org(self.s, o).genre not in ("media", "banque"))

    def test_presque_tous_automatisent_sauf_ceux_qui_refusent(self):
        refus = [o for o in self.s["orgs"] if A.refuse_les_machines(self.s, o)]
        self.assertTrue(0 < len(refus) < 0.35 * len(self.s["orgs"]))
        for o in self.s["orgs"]:
            seul, habite = A.part_des_machines(self.s, self.m, o, True), A.part_des_machines(self.s, self.m, o)
            self.assertTrue((seul, habite) == (20, 5) if o in refus else seul == 100 and 15 <= habite <= 88)

    def test_un_lieu_automatique_a_des_pieces_ou_l_on_n_entre_pas(self):
        auto = {P.acces(p) for p in P.pieces_d_installation("mine", 100)}
        self.assertTrue("machines" in auto and "libre" not in auto)
        self.assertNotIn("machines", {P.acces(p) for p in P.pieces_d_installation("mine", 5)})
        self.assertIn("nid", P.programme(generer("a")["mars"], "domes", VIDE, 10, (), 80))

    def test_le_germe_batit_avant_les_humains(self):
        for refuse in (False, True):
            o, r = self.trouver(refuse), Random(3)
            g = B.poser_un_germe(self.s, self.m, r, generer(self.s["graine"])["mars"], "domes", o)
            site, avant = self.s["sites"][g], set(self.s["habitats"])
            self.assertEqual(site["doctrine"] == "mains", refuse)
            while g in self.s["sites"]:
                self.assertEqual(set(self.s["habitats"]), avant)
                self.m["mois"] += 1
                B.germer(self.s, self.m, r)
            nouveau = [h for k, h in self.s["habitats"].items() if k not in avant]
            self.assertEqual(len(nouveau), 1)
            self.assertIn("livraison", nouveau[0])
            self.assertGreater(site["fin"], site["ne"])

    def test_personne_ne_meurt_la_ou_il_n_y_a_personne(self):
        o = self.trouver(False)
        i = self.s["infras"][B.poser(self.s, "mine", "psyche", o, 0, "métaux")]
        i["auto"], avant = 100, len(self.m["faits"])
        for k in range(300):
            i["etat"] = 80
            B._accident(self.s, self.m, Random(k), "x", i, generer(self.s["graine"])["psyche"])
        self.assertLess(len(self.m["faits"]) - avant, 5)


class Monde(unittest.TestCase):
    def test_quarante_ans(self):
        m, t, s = monde("long")
        mois(m, t, s, 480)
        types = Counter(n["type"] for n in m["faits"])
        self.assertLessEqual({"germe", "fondation", "catastrophe", "independance", "deuil"}, set(types))
        # La quantité change avec l'histoire. Vérifier l'inscription de chaque
        # maison vivante et ses relations, même après scission ou disparition.
        presentes = [o for lieu in LIEUX for o in s["presentes"][lieu]]
        self.assertCountEqual(presentes, list(s["orgs"]))
        self.assertEqual(set(s["ententes"]), {A.cle(a, b) for a in presentes for b in presentes if a < b})
        for o in presentes:
            self.assertIn(o, s["presentes"][org(s, o).lieu])
            self.assertEqual(s["ames"][s["orgs"][o]["dirigeant"]]["org"], o)
        for x in B.possessions(s):
            self.assertTrue(x["proprio"] in s["orgs"] or x["proprio"] in s["ames"])
        for e in s["orgs"].values():
            self.assertTrue(e["dirigeant"] in s["ames"] and all(-100 <= v <= 100 for v in e["culture"].values()))
        self.assertTrue(all(0 <= h["etat"] <= 100 and 0 <= h["sante"] <= 100 and h["population"] >= 0 for h in s["habitats"].values()))
        json.dumps(s)
        for liste in E.LISTES:
            self.assertTrue(E.ecran(s, m, liste, "") and E.ecran(s, m, liste, "ceinture"))
        for fiche, ids in (("organisation", s["orgs"]), ("personnalite", s["ames"]), ("habitat", [h for h, y in s["habitats"].items() if not y.get("secret")]), ("astre", generer(s["graine"]))):
            for i in ids:
                self.assertGreater(len(E.ecran(s, m, fiche, i).splitlines()), 2, (fiche, i))

    def test_commandes_de_la_partie(self):
        c = Carriere("commandes")
        for commande, attendu in (("astres", "Ganymède"), ("astre ceres", "Gisements"), ("habitats mars", "MARS"), ("personnalites", "TERRE")):
            self.assertIn(attendu, executer(c, commande)[1])
        h = next(iter(c.societe["habitats"].values()))
        self.assertIn("Pièces", executer(c, "habitat " + h["nom"])[1])
        self.assertIn("Lieux", executer(c, "habitats nulle")[1])


if __name__ == "__main__":
    unittest.main()
