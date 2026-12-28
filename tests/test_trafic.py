"""Le trafic entre les lieux : python3 -m unittest tests.test_trafic"""
import json
import unittest
from copy import deepcopy
from random import Random

from chantier import carte as CA
from chantier import chantier_naval as CN
from chantier import histoire as H
from chantier import tirs as TI
from chantier.carriere import Carriere
from societe import coques as Q
from societe import factions as F
from societe import navires as N
from societe import orbites as R
from societe import trafic as T
from societe.catalogue import LIEUX
from vaisseau import rencontres as RE

from .test_societe import mois, monde

M, TE, S = monde("trafic")
mois(M, TE, S, 48)


def copie():
    return deepcopy(M), deepcopy(S)


class Longues(unittest.TestCase):
    def test_les_livraisons_suivent_les_approvisionnements(self):
        livraisons = [n for n in S["navires"] if n.get("livre")]
        self.assertGreater(len(livraisons), 8)
        for n in livraisons:
            self.assertEqual(n["quais"][1], n["livre"][0])
            self.assertEqual((n["genre"], n["vers"]), ("cargo", S["habitats"][n["livre"][0]]["region"]))
        for h in {n["livre"][0] for n in livraisons if S["habitats"][n["livre"][0]].get("secret")}:
            self.assertTrue(all(n["clandestin"] for n in livraisons if n["livre"][0] == h))      # on ne déclare pas une cache

    def test_il_va_de_quai_en_quai(self):
        n = N.tracer(S, next(n for n in S["navires"] if n.get("livre")))
        for bout, x, quand in ((0, n["quais"][0], n["depart"]), (1, n["quais"][1], n["arrivee"])):
            for p, q in zip(N.situer(n, quand), R.position(S, x, quand)):
                self.assertAlmostEqual(p, q, 4)

    def test_une_cargaison_perdue_manque_vraiment(self):
        m, s = copie()
        n = next(n for n in s["navires"] if n.get("livre"))
        h, quoi = n["livre"]
        F.etat(s)["lieux"][h]["stock"] = [100.0] * len(F.RESSOURCES)
        Q._priver(s, Q.coque(s, n), .5)
        Q.finir(s, Q.coque(s, n), "perdu")
        stock = F.etat(s)["lieux"][h]["stock"]
        for i in range(len(F.RESSOURCES)):
            self.assertEqual(stock[i], 100 - 1.5 * T.PERTE if i in quoi else 100)
        self.assertNotIn(n["id"], [x["id"] for x in s["navires"]])

    def test_la_sauvegarde_ne_garde_pas_ce_qui_se_deduit(self):
        self.assertFalse(any("trace" in n or "elans" in n for n in S["navires"]))
        self.assertTrue(all("trace" in n for n in N.en_route(S, M["mois"] + 0.5)))


class Ensemble(unittest.TestCase):
    def test_la_peur_fait_les_escortes_et_la_guerre_les_escadres(self):
        def combien(haine):
            m, s = copie()
            m["hostilite"] = dict.fromkeys(m["hostilite"], haine)
            s["coques"] = {}
            liste, r = [], Random("x")
            lancer = lambda genre, proprio, de, vers, **plus: N._lancer(s, r, genre, proprio, de, vers, m["mois"], **plus)
            for f, camp in H.LIEU.items():
                for g in H.LIEU.values():
                    if g != camp:
                        liste += [lancer(k, s["pouvoir"][f], camp, g) for k in ("cargo", "cargo", "patrouille")]
            plus = T.grouper(s, m, r, liste, lancer)
            chefs = {n["id"]: n for n in liste}
            for x in plus:
                self.assertEqual([x[k] for k in ("de", "vers", "depart", "arrivee")], [chefs[x["avec"]][k] for k in ("de", "vers", "depart", "arrivee")])
            escortes = sum(chefs[x["avec"]]["genre"] == "cargo" for x in plus)
            return escortes, len(plus) - escortes, sum("avec" in n for n in liste)
        calme, guerre = combien(10), combien(95)
        self.assertEqual(calme, (0, 0, 0))
        self.assertTrue(all(n > 3 for n in guerre), guerre)

    def test_l_escorte_s_interpose(self):
        def pilles(avec):
            total = 0
            for i in range(60):
                s, r = deepcopy(S), Random(i)
                s["navires"], s["coques"] = [], {}
                proprio = next(iter(s["orgs"]))
                def un(nom, metier, armement, **plus):
                    c = Q.nouvelle(s, M, nom, proprio, metier, "Terre", M["mois"], True)
                    c.update(axes=[50, armement, 0, 50, 50, 50, 50, 50], taille=1, lieu=None, vecu=[])
                    s["navires"].append({"id": nom, "genre": metier, "proprio": proprio, "coque": c["id"], **plus})
                    return c
                proie, raider = un("a", "cargo", 5), un("b", "rodeur", 55)
                if avec:
                    un("c", "patrouille", 85, avec="a")
                Q._attaquer(s, M["mois"], r, raider, proie, [])
                total += any(k in ("pille", "capture") for _, k, _ in proie["vecu"]) or bool(proie.get("fin"))
            return total
        self.assertLess(pilles(True) * 2, pilles(False))


class Courtes(unittest.TestCase):
    def test_denses_et_habitees(self):
        c = T.courts(S, M, M["mois"] + 0.4)
        self.assertGreater(len(c), 15)
        self.assertLessEqual({"navette", "taxi"}, {n["genre"] for n in c})
        for n in c:
            a, b = n["quais"]
            self.assertLess(R.distance(S, a, b, int(n["depart"])), F.COURT * 1.5)
            self.assertLess(n["arrivee"] - n["depart"], 7 / H.MOIS)
            if n["genre"] in T.REGULIERS:
                self.assertLess(Q.axe(T.coque(S, M, n), "automatisation"), Q.SEUL)
        def vides(cargos):
            return sum(Q.axe(q, "automatisation") >= Q.SEUL for q in cargos) / len(cargos)
        org = [o for o in S["orgs"]][:30]
        court, long = ([Q.faconner(S, M, f"e{i}{o}", "E", o, "cargo", "Terre", M["mois"], True, jours) for i, o in enumerate(org)] for jours in (1.5, 60))
        self.assertLess(vides(court), 0.2)
        self.assertGreater(vides(long), 0.4)

    def test_toujours_les_memes_et_jamais_enregistres(self):
        avant, quand = json.dumps(S), M["mois"] + 0.3
        self.assertEqual(T.courts(S, M, quand), T.courts(S, M, quand))
        self.assertEqual(json.dumps(S), avant)
        plus_tard = {n["id"]: n for n in T.courts(S, M, quand + 0.01)}
        suivis = [n for n in T.courts(S, M, quand) if n["id"] in plus_tard]
        self.assertGreater(len(suivis), 5)
        for n in suivis:
            self.assertAlmostEqual(n["depart"], plus_tard[n["id"]]["depart"], 6)

    def test_une_guerre_ferme_les_lignes(self):
        m, s = copie()
        m["hostilite"] = dict.fromkeys(m["hostilite"], 95)
        for l in T.lignes(s, m):
            if T._region(s, l["a"]) != T._region(s, l["b"]):
                self.assertIn(l["genre"], ("cargo", "patrouille"))

    def test_une_cache_n_a_pas_de_ligne(self):
        m, s = copie()
        h = next(l["b"] for l in T.lignes(s, m) if l["b"] in s["habitats"])
        s["habitats"][h]["secret"] = True
        self.assertFalse(any(h in (l["a"], l["b"]) for l in T.lignes(s, m)))
        self.assertEqual(T.nom_quai(s, h), "un point sans nom")

    def test_ce_qui_lui_arrive_l_inscrit_et_la_ligne_continue(self):
        m, s = copie()
        quand = m["mois"] + 0.3
        n = T.courts(s, m, quand)[0]
        q = T.coque(s, m, n)
        T.inscrire(s, m, n)
        T.inscrire(s, m, n)
        self.assertEqual([x["id"] for x in s["navires"]].count(n["id"]), 1)
        self.assertEqual(s["coques"][n["coque"]]["axes"], q["axes"])           # celui que l'on avait vu
        self.assertEqual([x["id"] for x in T.en_route(s, m, quand)].count(n["id"]), 1)
        Q.finir(s, s["coques"][n["coque"]], "detruit")
        autres = T.courts(s, m, quand)
        self.assertNotIn(n["coque"], [x["coque"] for x in autres])
        self.assertIn("c1" + n["coque"][2:], [T._coque_id(s, l, k) for l in T.lignes(s, m) for k in range(l["nombre"])])

    def test_chaque_metier_se_dessine_et_se_rencontre(self):
        c = Carriere("trafic")
        for metier in ("navette", "taxi", "yacht"):
            q = Q.faconner(c.societe, c.monde, f"e-{metier}", "Essai", next(iter(c.societe["orgs"])), metier, "Terre", c.monde["mois"])
            self.assertGreater(CN.dessiner(c.societe, c.bord.monde, q).bilan()["masse"], 0)
            self.assertIn(metier, RE.dictionnaire(c.societe, c.bord.monde, q, 1)["nom"])
            self.assertIn(metier, TI.ARRET.keys() & TI.TIENT.keys() & TI.GRAVITE.keys())


class Commande(unittest.TestCase):
    def test_un_vaisseau_vide_obeit_a_quelqu_un(self):
        vides = [c for c in S["coques"].values() if Q.axe(c, "automatisation") >= Q.SEUL]
        sources = set()
        for c in vides:
            x = T.controle(S, c, Q.voyage(S, c["id"]))
            self.assertEqual(x, T.controle(S, c, Q.voyage(S, c["id"])))
            self.assertTrue(T.dire_controle(x))
            sources.add(x[0])
        self.assertLessEqual({"ia", "base"}, sources)
        self.assertTrue(all(T.controle(S, c) is None for c in S["coques"].values() if c not in vides))

    def test_il_faut_ecouter_pour_le_savoir(self):
        c = next(c for c in S["coques"].values() if Q.axe(c, "automatisation") >= Q.SEUL)
        sur, doute, rien = (T.ecoute(S, c, None, Q.axe(c, "discretion") + n) for n in (20, -10, -60))
        self.assertIn(T.dire_controle(T.controle(S, c)), sur)
        self.assertIn(" ou ", doute)
        self.assertIn("rien ne dit", rien)

    def test_les_pirates_ont_le_plus_souvent_un_equipage(self):
        proprio = next(o for o in S["orgs"] if Q.org(S, o).genre == "reseau")
        vides = sum(Q.axe(Q.faconner(S, M, f"p{i}", "P", proprio, "rodeur", "Ceinture", M["mois"], True), "automatisation") >= Q.SEUL for i in range(200))
        self.assertTrue(15 < vides < 90, vides)


class Ecrans(unittest.TestCase):
    def test_le_trafic_se_lit(self):
        for l in (None, *LIEUX):
            texte = T.ecran(S, l, M)
            self.assertIn("LIGNES COURTES", texte)
            for h, y in S["habitats"].items():
                if y.get("secret") and sum(y["nom"] in z["nom"] for z in S["habitats"].values()) == 1:
                    self.assertNotIn(f" {y['nom']},", texte)

    def test_une_navette_de_la_carte_a_un_dossier(self):
        c = Carriere("trafic")
        n = next(n for n in CA.carte(c)["navires"] if n["genre"] == "navette")
        self.assertIn(n["nom"], CA.dossier(c, n["id"]))
        self.assertIn("Sur les lignes courtes", CA.ecran(c))


if __name__ == "__main__":
    unittest.main()
