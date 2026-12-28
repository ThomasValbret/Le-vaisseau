"""Les factions des lieux habités : python3 -m unittest tests.test_factions"""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import communications as CO
from chantier import histoire as H
from chantier.carriere import Carriere
from societe import ecrans as E
from societe import evenements as V
from societe import factions as F
from societe.catalogue import LIEUX

from .test_societe import mois, monde

M, T, S = monde("factions")
mois(M, T, S, 96)


def copie():
    return deepcopy(M), deepcopy(S)


def libre(s, h):
    s["habitats"][h]["autonomie"] = 80
    F.etat(s)["lieux"][h]["libre"] = True
    return h


def ouverts(s):
    return [h for h, y in s["habitats"].items() if not y.get("secret")]


class Qui(unittest.TestCase):
    def test_chaque_lieu_a_une_faction(self):
        for h in S["habitats"]:
            f = F.faction(S, h)
            self.assertTrue(F.existe(S, f))
            self.assertIn(h, F.lieux(S, f))
            self.assertIn(F.inconnu(S, M, f), F.INCONNU)
            self.assertTrue(F.nom(S, f))

    def test_une_faction_peut_avoir_plusieurs_lieux(self):
        self.assertTrue(any(len(F.lieux(S, f)) > 1 for f in F.toutes(S)))

    def test_un_lieu_qui_s_emancipe_parle_en_son_nom_puis_rentre(self):
        m, s = copie()
        h = next(h for h in ouverts(s) if F.org(s, F.tutelle(s, h)).genre != "cite")
        patron = F.tutelle(s, h)
        s["habitats"][h]["autonomie"] = F.LIBRE
        F._parler(s, h)
        self.assertEqual(F.faction(s, h), h)
        self.assertNotIn(h, F.lieux(s, patron))
        s["habitats"][h]["autonomie"] = F.LIBRE - 5                    # il ne change pas d'avis tous les mois
        F._parler(s, h)
        self.assertEqual(F.faction(s, h), h)
        s["habitats"][h]["autonomie"] = F.SOUMIS - 1
        F._parler(s, h)
        self.assertEqual(F.faction(s, h), patron)

    def test_attitude_envers_toutes_celles_que_l_on_connait(self):
        for f in F.toutes(S):
            for n, x in F.relations(S, M, f):
                self.assertTrue(-100 <= n <= 100)
                self.assertNotEqual(x, f)

    def test_ce_que_l_on_fait_se_retient(self):
        m, s = copie()
        a, b = [libre(s, h) for h in ouverts(s)[:2]]
        avant, retour = F.attitude(s, m, a, b), F.attitude(s, m, b, a)
        F.marquer(s, a, b, -30)
        self.assertEqual(F.attitude(s, m, a, b), max(-100, avant - 30))
        self.assertEqual(F.attitude(s, m, b, a), retour)               # l'autre n'en pense pas moins

    def test_devant_un_vaisseau(self):
        m, s = copie()
        h = libre(s, ouverts(s)[0])
        self.assertEqual(F.devant(s, m, h), (0, F.inconnu(s, m, h)))
        self.assertEqual(F.devant(s, m, h, F.tutelle(s, h)), (F.attitude(s, m, h, F.tutelle(s, h)), None))
        F.marquer(s, h, H.PAROLE, 40)
        self.assertEqual(F.devant(s, m, h, navire=H.PAROLE), (40, None))

    def test_la_politique_suit_la_peur_et_les_valeurs(self):
        m, s = copie()
        h = libre(s, ouverts(s)[0])
        s["habitats"][h].update(objectif="accueillir", valeurs=dict.fromkeys(s["habitats"][h]["valeurs"], 0) | {"partage": 90, "vie": 90})
        self.assertEqual(F.inconnu(s, m, h), "ouvrir")
        s["habitats"][h].update(objectif="garder", garnison=3, attaque=m["mois"], valeurs=dict.fromkeys(s["habitats"][h]["valeurs"], 0) | {"partage": -60, "vie": -90})
        m["hostilite"] = dict.fromkeys(m["hostilite"], 95)
        self.assertIn(F.inconnu(s, m, h), ("tirer", "ranconner", "ecarter", "identifier"))
        self.assertNotEqual(F.inconnu(s, m, h), "ouvrir")


class Vivre(unittest.TestCase):
    def test_chacun_a_des_reserves_et_de_quoi_les_refaire(self):
        for h, x in F.etat(S)["lieux"].items():
            self.assertEqual(len(x["stock"]), len(F.RESSOURCES))
            part = F.production(S, h)
            self.assertTrue(part["vivres"] > 0)
            self.assertTrue(x["lignes"] or min(part.values()) >= 1)
            for i, forme, source in x["lignes"]:
                self.assertIn(i, range(len(F.RESSOURCES)))
                self.assertTrue(F._tient(S, source))
                self.assertEqual(source is None, tuple(F.FORMES)[forme] == "rapine")

    def test_plusieurs_formes_coexistent(self):
        formes = {l[1] for x in F.etat(S)["lieux"].values() for l in x["lignes"]}
        self.assertGreaterEqual(len(formes), 3)

    def test_sans_approvisionnement_on_finit_par_manquer(self):
        m, s = copie()
        h = min(ouverts(s), key=lambda h: F.production(s, h)["vivres"])
        s["habitats"][h]["population"] = max(2, s["habitats"][h]["population"])
        x, produits = F.etat(s)["lieux"][h], {h: F.production(s, h)}
        x.pop("faim", None)
        x["lignes"], sante, faits = [], s["habitats"][h]["sante"], len(m["faits"])
        for _ in range(60):
            m["mois"] += 1
            F._vivre(s, m, h, produits)
        self.assertEqual(F.survie(s, h)[0], 0)
        self.assertLess(s["habitats"][h]["sante"], sante)
        self.assertEqual([n["type"] for n in m["faits"][faits:]].count("disette"), 1)   # dite une fois, pas chaque mois

    def test_un_raid_vide_une_livraison_remplit(self):
        m, s = copie()
        h = ouverts(s)[0]
        F.etat(s)["lieux"][h]["stock"] = [50.0] * len(F.RESSOURCES)
        self.assertEqual(F.piller(s, h), 50)
        self.assertEqual(F.reserves(s, h)["vivres"], 0)
        self.assertEqual(F.ravitailler(s, h, "vivres", 9999), F.capacite(s, h))

    def test_la_faim_devient_une_situation(self):
        m, s = copie()
        h = next(h for h in ouverts(s) if s["habitats"][h]["population"] >= 2)
        for x in F.etat(s)["lieux"].values():
            x["stock"] = [100.0] * len(F.RESSOURCES)
        F.etat(s)["lieux"][h]["stock"][F.RESSOURCES.index("vivres")] = 4.0
        e = [e for e in V._des_lieux(s, m, s["habitats"][h]["region"]) if e["type"] == "faim"]
        self.assertEqual([x["habitat"] for x in e], [h])

    def test_la_survie_vient_en_premier(self):
        for f in F.toutes(S):
            buts = F.objectifs(S, M, f)
            self.assertTrue(buts[0][1].startswith("survivre"))
            self.assertGreaterEqual(len(buts), 2)


class Ecrans(unittest.TestCase):
    def test_fiches(self):
        for f in F.toutes(S):
            self.assertIn("CE QU'ELLE VEUT", F.fiche(S, M, f))
        for l in (None, *LIEUX):
            self.assertIn("factions y tiennent", F.ecran(S, l, M))

    def test_une_cache_ne_se_trahit_pas(self):
        m, s = copie()
        cachees = [h for h, y in s["habitats"].items() if y.get("secret")]
        for h in ouverts(s)[:3]:
            s["habitats"][h]["secret"] = True
            cachees.append(h)
        textes = [F.ecran(s, None, m)] + [F.ecran(s, l, m) for l in LIEUX] + [F.fiche(s, m, f) for f in F.toutes(s) if not F.cachee(s, f)]
        noms = [s["habitats"][h]["nom"] for h in cachees if sum(s["habitats"][h]["nom"] in y["nom"] for y in s["habitats"].values()) == 1]
        noms = [n for n in noms if not any(n in F.nom(s, o) for o in s["orgs"])]
        for n in noms:
            for t in textes:
                self.assertNotRegex(t, rf"\b{n}\b(?!-)")

    def test_la_fiche_d_un_lieu_dit_sa_faction(self):
        h = ouverts(S)[0]
        self.assertIn("Faction : ", "\n".join(F.lignes_du_lieu(S, M, h)))


class Partie(unittest.TestCase):
    def test_meme_graine_meme_monde(self):
        def un():
            m, t, s = monde("pareil")
            mois(m, t, s, 14)
            return json.dumps(s["factions"])
        self.assertEqual(un(), un())

    def test_une_ancienne_partie_recoit_ses_factions(self):
        m, t, s = deepcopy((M, T, S))
        del s["factions"]
        mois(m, t, s)
        self.assertEqual(set(F.etat(s)["lieux"]), set(s["habitats"]))
        self.assertTrue(json.dumps(s))

    def test_l_accueil_pese_sur_la_demande_de_quai(self):
        c = Carriere("quai")
        s = c.societe
        h = libre(s, ouverts(s)[0])
        x, liens = {"genre": "habitat", "id": f"habitat:{h}", "org": F.tutelle(s, h)}, F.etat(s)["liens"]
        liens[f"{h}|{H.PAROLE}"] = 40
        self.assertEqual(CO._accueil(c, x)[0], 20)
        del liens[f"{h}|{H.PAROLE}"]
        with patch.object(CO.T, "contact", lambda *_: 0):
            self.assertEqual(CO._accueil(c, x)[0], F.INCONNU[F.accueil(s, c.monde, h)][1])
        with patch.object(CO.T, "contact", lambda *_: 50):             # on nous connaît : plus de politique type
            self.assertEqual(CO._accueil(c, x), (0, ""))


if __name__ == "__main__":
    unittest.main()
