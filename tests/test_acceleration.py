import json
import unittest
from unittest.mock import patch

from chantier import acceleration as A
from chantier import contenu as C
from chantier import propulsions as PR
from chantier.carriere import Carriere
from chantier.interface import executer

from tests.aide import officiers

SOLIDE = {"nom": "Essai", "base": 5.0, "aide": 1.0, "souffle": 1.0, "vaisseaux": 1.0, "mobilite": 1.0}


class Marche(unittest.TestCase):
    def test_on_ralentit_au_dessus_d_un_g_et_l_on_s_arrete_entre_deux_et_trois(self):
        for base, arret in ((4.0, 2.0), (6.0, 3.0)):
            self.assertEqual(A.marche(1.0, base), 1)
            self.assertTrue(0 < A.marche((1 + arret) / 2, base) < 1)
            self.assertEqual(A.marche(arret, base), 0)
        self.assertEqual(A.travail(1.9, "pilotage"), 1)          # assis à son poste
        self.assertLess(A.travail(1.9, "menage"), 0.5)
        self.assertEqual(A.travail(3.1, "pilotage"), 0)          # couché
        self.assertEqual([A.palier(g) for g in (0.5, 1.5, 2.5, 3.5)], [0, 1, 2, 3])

    def test_une_forte_poussee_cloue_l_equipage(self):
        from chantier import quarts as Q
        faits = {}
        for g in (0.5, 1.5, 3.1):
            c = officiers(Carriere("a"))
            Q.activer(c)
            Q.affecter(c, next(n for n in c.equipage), ["menage"])
            c.partir()
            with patch.object(Q, "pesee", lambda _c, g=g: g):
                dits = [e["texte"] for e in Q.avancer(c, 90)]
            faits[g] = c.vie["quarts"]["faits"].get("menage", 0)
            self.assertEqual(any(" g : " in t for t in dits), g > 1, dits)
        self.assertGreater(faits[0.5], faits[1.5])
        self.assertEqual(faits[3.1], 0)


class Corps(unittest.TestCase):
    def test_chacun_tient_de_quatre_a_six_g(self):
        bases = [p["base"] for g in range(8) for p in A.profils(Carriere(g))]
        self.assertGreaterEqual(min(bases), 4)
        self.assertLessEqual(max(bases), 6)
        self.assertGreater(max(bases) - min(bases), 0.8)

    def test_les_effets_montent_dans_l_ordre(self):
        rangs = [A.subir(SOLIDE, None, 7, s)["pire"] for s in range(1, 90)]
        self.assertEqual(rangs, sorted(rangs))
        self.assertLessEqual({3, 4, 5, 6, 7}, set(rangs))
        self.assertEqual([A.stade(SOLIDE, None, g)["rang"] for g in (1, 1.5, 3, 4.5)], [0, 1, 2, 3])

    def test_douze_secondes_au_dela_du_seuil(self):
        self.assertLess(A.subir(SOLIDE, None, 5.8, 11)["pire"], 4)
        self.assertEqual(A.subir(SOLIDE, None, 5.8, 13)["pire"], 4)

    def test_petits_et_grands_pas_donnent_le_meme_etat(self):
        for g, puis in ((1.4, 1), (3, 2), (6, 1), (5.8, 2.5)):
            un = A.subir(SOLIDE, A.subir(SOLIDE, None, g, 20), puis, 40)
            cent = None
            for i in range(600):
                cent = A.subir(SOLIDE, cent, g if i < 200 else puis, 0.1)
            self.assertAlmostEqual(un["u"], cent["u"], places=6)
            self.assertEqual(un["pire"], cent["pire"])

    def test_on_se_reveille_mais_on_ne_ressuscite_pas(self):
        evanoui = A.subir(SOLIDE, None, 6, 15)
        self.assertGreaterEqual(evanoui["u"], 1)
        self.assertEqual(A.stade(SOLIDE, A.subir(SOLIDE, evanoui, 0, 40), 0)["rang"], 3)
        self.assertEqual(A.stade(SOLIDE, A.subir(SOLIDE, evanoui, 0, 3000), 0)["rang"], 0)
        mort = A.subir(SOLIDE, None, 12, 60)
        self.assertEqual(A.stade(SOLIDE, A.subir(SOLIDE, mort, 0, 1e6), 0)["capacite"], 0)

    def test_chaque_protection_repousse_son_stade(self):
        for cle, g, s in (("souffle", 3, 5), ("mobilite", 4.2, 5), ("vaisseaux", 6, 26)):
            avec = {**SOLIDE, cle: 1.6}
            self.assertLess(A.stade(avec, A.subir(avec, None, g, s), g)["rang"], A.stade(SOLIDE, A.subir(SOLIDE, None, g, s), g)["rang"], cle)

    def test_l_entrainement_se_perd(self):
        c = Carriere(3)
        f = c.equipage[min(c.equipage)]
        f["entraine_g"] = (1.0, c.jour)
        self.assertEqual(A.entrainement(c, f), 1)
        c.jour += 14
        self.assertAlmostEqual(A.entrainement(c, f), 0.5)
        c.jour += 30
        self.assertEqual(A.entrainement(c, f), 0)


class Limite(unittest.TestCase):
    def test_huit_dixiemes_de_la_moyenne_sauf_ordre_du_capitaine(self):
        c = Carriere(3)
        for h in (0.01, 1, 240):
            moyenne = sum(A.seuil(p, h) for p in A.profils(c)) / len(A.profils(c))
            self.assertAlmostEqual(A.limite_ia(c, h), 0.8 * moyenne)
        avant = PR.limite(c)(1)
        executer(c, "depasser 2")
        self.assertAlmostEqual(PR.limite(c)(1) - avant, 2 * PR.G)
        self.assertAlmostEqual(A.limite_ia(c, 1) * PR.G, avant)
        executer(c, "depasser 0")
        self.assertAlmostEqual(PR.limite(c)(1), avant)

    def test_un_passager_abaisse_la_moyenne(self):
        c = Carriere(3)
        self.assertLess(A.limite_ia(c, 1, {"passagers": 4}), A.limite_ia(c, 1))

    def test_on_nomme_les_personnes_en_danger(self):
        c = Carriere(3)
        self.assertEqual(A.en_danger(c, 1, 1), [])
        noms = [n for n, _ in A.en_danger(c, 3.5, 1)]
        self.assertEqual(noms[0], PR.fragile(c)[0])
        self.assertLess(len(noms), len(A.profils(c)))


class Structure(unittest.TestCase):
    def test_du_moins_fixe_au_plus_fixe(self):
        c = Carriere(3)
        couches = []
        for g in (5, 12, 22, 45):
            r = A.contraindre(c, g, 15, essai=True)
            couches.append(len(r["arrachees"]) + len(r["abimees"]))
            tenues = [A.tenue(c.vaisseau, c.vaisseau.cases[p][C.TUILES[k]["couche"]]) for p, k in r["arrachees"]]
            self.assertEqual(tenues, sorted(tenues))
            self.assertEqual(r["rupture"], g == 45)
        self.assertEqual(couches[0], 0)
        self.assertEqual(couches, sorted(couches))

    def test_l_essai_ne_change_rien_et_les_pas_se_valent(self):
        a, b = Carriere(3), Carriere(3)
        avant = json.dumps(a.vaisseau.exporter(), sort_keys=True)
        A.contraindre(a, 25, 8, essai=True)
        self.assertEqual(json.dumps(a.vaisseau.exporter(), sort_keys=True), avant)
        A.contraindre(a, 25, 8)
        for _ in range(40):
            A.contraindre(b, 25, 0.2)
        etats = lambda c: {(p, t["type"]): t["etat"] for p, t in c.vaisseau.tuiles()}
        self.assertEqual(set(etats(a)), set(etats(b)))
        self.assertTrue(all(abs(n - etats(b)[k]) <= 1 for k, n in etats(a).items()))
        self.assertLess(len(etats(a)), len(etats(Carriere(3))))


class Voyage(unittest.TestCase):
    def test_un_ordre_imprudent_se_paie(self):
        c = Carriere(3)
        n = len(c.equipage)
        A.valider(c, 5)
        A.traverser(c, [(5, 1500)])
        self.assertTrue(any(f.get("repos", 0) > c.jour for f in c.equipage.values()))
        A.traverser(c, [(9, 600)])
        self.assertLess(len(c.equipage), n)

    def test_sous_la_limite_personne_n_est_blesse(self):
        for graine in range(4):
            c = Carriere(graine)
            for heures in (0.1, 1, 24, 240):
                A.traverser(c, [(A.permise(c, heures), heures * 3600)])
                self.assertTrue(all(f.get("repos", 0) <= c.jour for f in c.equipage.values()), (graine, heures))
                c.vie.pop("corps_g", None)

    def test_les_efforts_couvrent_le_voyage(self):
        c = Carriere(3)
        p = c.plan(c.mission_suivante())
        morceaux = [e for j in range(p["jours"] + 1) for e in PR.efforts(p, j, j + 1)]
        self.assertAlmostEqual(sum(s for _, s in morceaux), sum(x["jours"] for x in PR.phases(p)) * PR.JOUR, delta=1)


if __name__ == "__main__":
    unittest.main()
