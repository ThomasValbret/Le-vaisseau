import unittest
from random import Random
from unittest.mock import patch

from chantier import histoire as H
from societe import communautes as C
from societe import ecrans as E
from societe import evenements as V
from societe import habitats as B
from societe import politiques as P
from societe import populations as G
from societe import querelles as Q
from societe import reseau as R
from societe.catalogue import FACTION, LIEUX, org
from societe.plans import PACIFIQUES, natures_possibles
from societe.systeme import generer, lieu
from technologies.monde import Monde
from technologies.partie import Arbre
from technologies.principes import accepte


def partie(graine, mois=0):
    m, monde = H.nouveau(graine), Monde(Arbre(graine))
    s = R.nouveau(m, monde)
    for _ in range(mois):
        monde.avancer()
        H.entrer_dans_l_ere(m, monde.effets())
        H.avancer(m)
        R.avancer(s, m, monde, "Terre")
    return s, m, monde


class Politiques(unittest.TestCase):
    def setUp(self):
        self.s, self.m, _ = partie("lois")

    def test_les_arbres_tiennent(self):
        for siennes in ([p for p in P.POLITIQUES.values() if p.privee], [p for p in P.POLITIQUES.values() if not p.privee]):
            self.assertGreater(len(siennes), 15)
            self.assertGreater(max(P.palier(p.id) for p in siennes), 1)

    def test_rien_d_incompatible_au_depart(self):
        for e in self.s["orgs"].values():
            for p in e["politiques"]:
                self.assertFalse(set(P.POLITIQUES[p].exclut) & set(e["politiques"]))
                self.assertIn(P.POLITIQUES[p].requis, ("", *e["politiques"]))

    def test_on_ne_saute_pas_de_marche(self):
        o = self.s["pouvoir"]["Mars"]
        self.s["orgs"][o]["politiques"] = []
        self.assertTrue(P.peut(self.s, o, "fichage"))
        self.assertFalse(P.peut(self.s, o, "etat_urgence"))
        self.assertFalse(P.peut(self.s, o, "journees"))  # une mesure d'entreprise
        self.s["orgs"][o]["politiques"] = ["presse"]
        self.assertFalse(P.peut(self.s, o, "censure"))

    def test_un_peuple_malade_reclame_des_soins(self):
        o = self.s["pouvoir"]["Mars"]
        self.s["orgs"][o]["culture"] |= {"vie": 40, "partage": 40}
        bien = dict.fromkeys(G.CLES, 50.0) | {"colere": 40}
        self.assertGreater(P.note(self.s, o, "soins", bien | {"sante": 10.0}), P.note(self.s, o, "soins", bien))

    def test_un_gouvernement_peut_conserver_dix_politiques_compatibles(self):
        o = self.s["pouvoir"]["Mars"]
        lois = self.s["orgs"][o]["politiques"] = []
        programme = ("soins", "prevention", "quarantaine", "assemblees", "amnistie",
                     "autonomie", "fichage", "prediction", "presse", "registres")
        for loi in programme[:-1]:
            self.assertTrue(P.peut(self.s, o, loi), loi)
            lois.append(loi)
        self.assertTrue(P.peut(self.s, o, "registres"))

        def soutien(s, org, loi, peuple=None):
            return 30 if org == o and loi in programme else 0

        r = Random(42)
        with patch.object(P, "note", soutien), patch.object(r, "random", return_value=0), patch.object(r, "gauss", return_value=0):
            P.decider(self.s, self.m, r)
        self.assertEqual(lois, list(programme))

    def test_une_abrogation_preserve_le_prerequis_d_une_loi_en_vigueur(self):
        o = self.s["pouvoir"]["Mars"]
        lois = self.s["orgs"][o]["politiques"] = ["fichage", "prediction"]

        def soutien(s, org, loi, peuple=None):
            return {"fichage": -50, "prediction": -30}.get(loi, 0) if org == o else 0

        r = Random(42)
        with patch.object(P, "note", soutien), patch.object(r, "random", return_value=0), patch.object(r, "gauss", return_value=0):
            P.decider(self.s, self.m, r)
            self.assertEqual(lois, ["fichage"])
            P.decider(self.s, self.m, r)
            self.assertEqual(lois, [])


class Populations(unittest.TestCase):
    def setUp(self):
        self.s, self.m, _ = partie("gens")

    def _apres(self, politiques):
        o = self.s["pouvoir"]["Mars"]
        self.s["orgs"][o]["politiques"] = politiques
        self.s["peuples"]["Mars"] = G._neuf()
        bilans = {x: P.bilan(self.s, x) for x in self.s["orgs"]}
        for _ in range(200):
            G._mettre_a_jour(self.s, self.m, bilans, "Mars")
        return self.s["peuples"]["Mars"]

    def test_les_lois_changent_la_vie(self):
        dur, doux = self._apres(["fichage", "prediction", "etat_urgence", "censure"]), self._apres(["assemblees", "amnistie", "presse", "soins"])
        self.assertGreater(dur["repression"], doux["repression"] + 20)
        self.assertGreater(dur["colere"], doux["colere"] + 10)
        self.assertGreater(doux["information"], dur["information"])

    def test_la_colere_finit_par_eclater(self):
        p = self.s["peuples"]["Mars"]
        n = len(self.m["faits"])
        for k in range(400):
            p |= {"colere": 95.0, "repression": 90.0}
            G._arriver(self.s, self.m, Random(k), "Mars")
        types = {f["type"] for f in self.m["faits"][n:]}
        self.assertTrue(types & {"soulevement", "emeute"})
        self.assertLess(len(self.m["faits"]) - n, 6)  # puis on se tait quelque temps

    def test_des_gens_heureux_ne_font_pas_d_emeute(self):
        self.s["peuples"]["Mars"] = dict.fromkeys(G.CLES, 60.0) | {"repression": 20.0, "inegalites": 30.0, "colere": 10.0, "dits": {}}
        n = len(self.m["faits"])
        for k in range(400):
            G._arriver(self.s, self.m, Random(k), "Mars")
        self.assertEqual(n, len(self.m["faits"]))

    def test_la_colere_se_voit_avant(self):
        self.s["peuples"]["Mars"]["colere"] = 90.0
        e = next(e for e in V.en_cours(self.s, self.m, "Mars") if e["type"] == "colere" and not e["habitat"])
        avant = self.s["peuples"]["Mars"]["espoir"]
        self.assertTrue(V.resoudre(self.s, self.m, e["id"], "negocier", True))
        self.assertGreater(self.s["peuples"]["Mars"]["espoir"], avant)


class Querelles(unittest.TestCase):
    def test_une_technique_de_conflit_divise_presque_toujours(self):
        s, m, _ = partie("querelles")
        n = 0
        for k in range(40):
            s["querelles"] = {}
            n += Q.ouvrir(s, m, Random(k), "lignees_amendees") is not None
        self.assertGreaterEqual(n, 38)

    def test_une_technique_sans_ennemi_ne_divise_personne(self):
        s, m, _ = partie("querelles")
        s["querelles"] = {}
        self.assertIsNone(Q.ouvrir(s, m, Random(1), "dessalement" if "dessalement" in Q.TECHNOS else next(t for t in Q.TECHNOS if not Q.heurts(t))))

    def test_une_interdiction_ferme_un_port(self):
        s, m, monde = partie("querelles")
        t = next(iter(monde.connues))
        s["interdits"]["Mars"] = {t: {"par": s["pouvoir"]["Mars"], "mois": 0}}
        self.assertFalse(R.acces(s, t, "Mars", -5000))
        self.assertTrue(R.acces(s, "x", "Mars", -5000))


class Communautes(unittest.TestCase):
    def test_chacune_peut_naitre_et_reste_fidele(self):
        for i, (id_, c) in enumerate(C.COMMUNAUTES.items()):
            if i % 7 == 0:
                s, m, _ = partie(f"foi{i}")
            h = C.fonder(s, m, Random(i), id_)
            y = s["habitats"][h]
            self.assertEqual(y["communaute"], id_)
            self.assertIn(y["nature"], natures_possibles(generer(s["graine"])[y["corps"]]))
            if "non_violence" in c.principes:
                self.assertEqual(c.armes, "aucune")
                self.assertLessEqual(set(y["defenses"]), set(PACIFIQUES))
                self.assertEqual((y["drones"], y["automates"], y["garnison"]), (0, 0, 0))
            self.assertTrue(all(not accepte(c.principes, t) for t in C.refus(id_)))
            self.assertIn("ommunauté", E.habitat(s, m, y["nom"]))

    def test_les_pacifistes_ne_s_arment_pas_avec_le_temps(self):
        s, m, _ = partie("paix")
        y = s["habitats"][C.fonder(s, m, Random(3), "bouddhistes")]
        s["orgs"][y["proprio"]]["caisse"] = 100
        for k in range(300):
            s["orgs"][y["proprio"]]["caisse"], y["attaque"] = 100, m["mois"]
            B.veiller(s, m, Random(k))
        self.assertLessEqual(set(y["defenses"]), set(PACIFIQUES))

    def test_quelques_unes_par_monde(self):
        n = [sum("communaute" in h for h in partie(f"univers{g}")[0]["habitats"].values()) for g in range(4)]
        self.assertTrue(all(x <= 12 for x in n) and sum(n) >= 4 and len(set(n)) > 1, n)


class Lointain(unittest.TestCase):
    def test_le_systeme_est_complet(self):
        corps = generer("loin")
        for id_ in ("jupiter", "saturne", "uranus", "neptune", "charon", "eris", "sedna", "miranda", "halley"):
            self.assertIn(id_, corps)
        self.assertEqual(lieu(corps["uranus"]), "autour d'Uranus")
        self.assertEqual(natures_possibles(corps["jupiter"]), ["anneau", "orbitale"])

    def test_la_distance_decourage_sauf_les_solitaires(self):
        self.assertGreater(B.portee(1, 0), 100 * B.portee(30, 0))
        self.assertGreater(B.portee(30, 100) / B.portee(1, 100), 50 * B.portee(30, 10) / B.portee(1, 10))


class Secrets(unittest.TestCase):
    def test_pas_d_entreprise_uniquement_secrete(self):
        s, m, _ = partie("secrets")
        o = next(o for o in s["orgs"] if org(s, o).genre == "corporation" and B.a_decouvert(s, o))
        self.assertTrue(B.peut_cacher(s, o))
        h = B.fonder(s, m, Random(1), "ce3", "roche_creuse", o, 0.5, objectif="cacher")
        y = s["habitats"][h]
        self.assertIn(y["branche"]["but"], B.BRANCHES)
        y["branche"]["contrat"] = None
        for x in [*s["infras"].values(), *s["habitats"].values()]:
            if x is not y and B.maison(s, x["proprio"]) == o:
                x["proprio"] = s["pouvoir"]["ONU"]
        for k in s["ententes"]:
            if o in k.split("|"):
                s["ententes"][k] = -50
        self.assertFalse(B.peut_cacher(s, o))
        B.veiller(s, m, Random(1))
        self.assertNotIn("secret", y)
        self.assertEqual("scandale", next(f for f in reversed(m["faits"]) if f.get("habitat") == h)["type"])

    def test_un_contrat_d_etat_suffit(self):
        s, m, _ = partie("secrets")
        o = next(o for o in s["orgs"] if org(s, o).genre == "corporation")
        etat = s["pouvoir"]["ONU"]
        s["infras"] = {}
        s["habitats"] = {}
        s["ententes"][B.A.cle(o, etat)] = 90
        self.assertIsNotNone(B.mandant(s, o))
        self.assertTrue(B.peut_cacher(s, o))

    def test_jamais_en_quinze_ans(self):
        m, monde = H.nouveau("ombre"), Monde(Arbre("ombre"))
        s = R.nouveau(m, monde)
        for _ in range(180):
            monde.avancer()
            H.entrer_dans_l_ere(m, monde.effets())
            H.avancer(m)
            R.avancer(s, m, monde, "Terre")
            for h in s["habitats"].values():
                o = B.maison(s, h["proprio"])
                if h.get("secret") and org(s, o).genre in B.ENTREPRISES:
                    self.assertTrue(B.a_decouvert(s, o) or h["branche"]["contrat"] in s["orgs"])
            for cles in (*s["peuples"].values(), *(h["peuple"] for h in s["habitats"].values() if "peuple" in h)):
                self.assertTrue(all(0 <= cles[k] <= 100 for k in G.CLES))
        for x in ("populations", "politiques", "querelles", "communautes"):
            for l in ("", *LIEUX):
                self.assertNotIn("None", E.ecran(s, m, x, l))
        self.assertIn("Suppose", E.ecran(s, m, "politique", "police prédictive"))
        self.assertIn("POLITIQUES D'ENTREPRISE", E.ecran(s, m, "politique", ""))
        types = {f["type"] for f in m["faits"]}
        self.assertTrue({"loi", "querelle"} <= types)
        self.assertTrue(all(f in FACTION.values() for f in s["pouvoir"]))


if __name__ == "__main__":
    unittest.main()
