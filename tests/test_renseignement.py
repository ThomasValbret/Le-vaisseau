import json
import unittest
from random import Random
from unittest.mock import patch

from chantier import interface as I
from chantier import renseignement as RE
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from societe import arsenal as SA
from societe import catalogue as O
from societe import habitats as B
from societe import renseignements as W
from vaisseau import campagne
from vaisseau.jeu import Jeu

BASE = json.dumps(Carriere("7").exporter())


def carriere():
    c = Carriere.importer(json.loads(BASE))
    c.courriers = 1
    c.credits, c.relations["ONU"] = 10**5, 500
    return c


def un_habitat(c, region="Lune"):
    return next(h["id"] for h in B.escales(c.societe) if h["region"] == region)


def note(c, sujet="defense", cle=None, valeur=2, source=None, age=0, precision=2, **plus):
    cle = cle or [un_habitat(c)]
    source = source or RE.bureau(c)
    return RE._verser(c, {"sujet": sujet, "cle": list(cle), "valeur": valeur, "source": source, "mois": c.monde["mois"] - age, "precision": precision}, **plus)


def deux_sources(c):
    return [o for o in sorted(c.societe["orgs"]) if O.org(c.societe, o).genre == "laboratoire"][:2]


def faire(c, genre, choix):
    """Mène cette mission à son terme sans voyager : (phrases des choix, phrases de l'arrivée)."""
    m = RE._mission(c, genre, RE.bureau(c), un_habitat(c) if genre != "porter" else None, "Lune", "essai", **choix.pop("plus", {}))
    c.mission = {"contenu": m, "etape": 0, "duree": 1, "jours": 0, **RE.au_depart(c, m)}
    dits = RE.appliquer(c, {"rens": choix})
    return dits, RE.terminer(c, m)


class Sources(unittest.TestCase):
    def test_chaque_sujet_se_lit_et_s_ecrit(self):
        c = carriere()
        s, m = c.societe, c.monde
        for sujet, x in W.SUJETS.items():
            self.assertIn(x["domaine"], W.DOMAINES)
            cles = [k for l in (*O.OU, ) for k in x["candidats"](s, m, l)]
            self.assertTrue(cles, sujet)
            for cle in cles[:5]:
                v = W.verite(s, m, sujet, cle)
                self.assertTrue(W.existe(s, sujet, cle))
                self.assertTrue(W.dire(s, sujet, cle, v))
                self.assertTrue(RE.annonce(c, {"sujet": sujet, "cle": list(cle)}))
        self.assertEqual({x["domaine"] for x in W.SUJETS.values()}, set(W.DOMAINES))

    def test_une_bonne_source_se_trompe_moins(self):
        c, r = carriere(), Random(1)
        cle = (un_habitat(c),)
        vrai = W.verite(c.societe, c.monde, "defense", cle)
        faux = [sum(W.observer(c.societe, c.monde, r, "bord", "defense", cle, qualite=q, age=0)["valeur"] != vrai for _ in range(300)) for q in (95, 40)]
        self.assertLess(faux[0], 30)
        self.assertGreater(faux[1], 60)

    def test_un_menteur_cache_ce_qui_est_a_lui_et_noircit_l_ennemi(self):
        self.assertEqual(W._tromper("defense", 3, True), 1)
        self.assertEqual(W._tromper("defense", 1, False), 3)
        self.assertFalse(W._tromper("arme", True, True))
        self.assertTrue(W._tromper("arme", False, False))
        c, r = carriere(), Random(2)
        o = RE.bureau(c)
        c.societe["orgs"][o]["franchise"] = 100
        self.assertFalse(any(W.ment(c.societe, r, o, [o]) for _ in range(200)))
        c.societe["orgs"][o]["franchise"] = 5
        self.assertTrue(any(W.ment(c.societe, r, o, [o]) for _ in range(50)))

    def test_une_nouvelle_famille_d_armes_devient_un_sujet(self):
        c = carriere()
        famille = {"essai": ("gaz d'essai", *next(iter(SA.REGIMES.values()))[1:])}
        with patch.dict(SA.REGIMES, famille):
            o = W._des_maitres(c.societe, "Lune")[0]
            self.assertIn((o, "essai"), W.SUJETS["arme"]["candidats"](c.societe, c.monde, "Lune"))
            note(c, "arme", (o, "essai"), True)
            self.assertIn("gaz d'essai", RE.croit(c, "arme", o, "essai")["texte"])


class Croire(unittest.TestCase):
    def test_ignorer_n_ecrit_rien(self):
        c = carriere()
        self.assertIsNone(RE.croit(c, "defense", un_habitat(c)))
        RE.vue(c)
        RE.ecran(c)
        self.assertNotIn("renseignement", c.vie)

    def test_deux_sources_se_renforcent_ou_s_annulent(self):
        c, h = carriere(), None
        h = un_habitat(c)
        a, b = deux_sources(c)
        note(c, valeur=2, source=a)
        seul = RE.croit(c, "defense", h)["surete"]
        note(c, valeur=2, source=a)
        self.assertEqual(RE.croit(c, "defense", h)["surete"], seul, "la même source ne compte qu'une fois")
        note(c, valeur=2, source=b)
        self.assertGreater(RE.croit(c, "defense", h)["surete"], seul)
        d = carriere()
        note(d, valeur=2, source=a)
        note(d, valeur=0, source=b)
        self.assertLess(RE.croit(d, "defense", h)["surete"], seul)

    def test_une_note_vieillit(self):
        c = carriere()
        a, b = deux_sources(c)
        self.assertGreater(RE.poids(c, note(c, source=a)), RE.poids(c, note(c, source=b, age=20)))

    def test_une_source_prise_en_faute_perd_sa_lettre(self):
        c = carriere()
        o = RE.bureau(c)
        avant = RE.valeur_source(c, o)
        h = un_habitat(c)
        vrai = W.verite(c.societe, c.monde, "defense", (h,))
        n = note(c, valeur=vrai)
        self.assertIn("disait vrai", RE.constater(c, h)[0])
        self.assertTrue(n["juge"])
        mieux = RE.valeur_source(c, o)
        note(c, valeur=(vrai + 2) % 5)
        self.assertIn("C'était faux", RE.constater(c, h)[0])
        self.assertGreater(mieux, avant)
        self.assertLess(RE.valeur_source(c, o), avant)

    def test_la_verite_ne_passe_pas_dans_ce_que_l_on_montre(self):
        c = carriere()
        h = un_habitat(c)
        vrai = W.verite(c.societe, c.monde, "defense", (h,))
        note(c, valeur=(vrai + 2) % 5)
        n = RE.vue(c)["notes"][0]
        self.assertIsNone(n["juge"])
        self.assertNotIn(W.dire(c.societe, "defense", (h,), vrai), json.dumps(RE.vue(c), ensure_ascii=False))
        for x in RE.marche(c):   # avant de payer, on ne lit pas la réponse
            self.assertNotIn(W.dire(c.societe, x["note"]["sujet"], x["note"]["cle"], x["note"]["valeur"]), [y["texte"] for y in RE.vue(c)["marche"]])

    def test_l_officier_repere_une_partie_des_divergences_documentees(self):
        c = carriere()
        ns = [note(c, valeur=1) for _ in range(30)]
        c.postes["renseignement"] = next(iter(c.equipage))
        # Des affirmations identiques, même fausses, ne se contredisent pas.
        # L'ancienne recette fournissait la vérité au relecteur ; elle est
        # remplacée par un contre-document effectivement reçu.
        with patch.object(Carriere, "talent", lambda *_: 1.0), \
                patch.object(W, "verite", side_effect=AssertionError("oracle interdit")):
            self.assertEqual(RE._relire(c), [])
            self.assertFalse(any(n["doute"] for n in ns))
            note(c, valeur=2, source=deux_sources(c)[0], age=1)
            self.assertEqual(RE._relire(c), [])
            contre = note(c, valeur=2, source=deux_sources(c)[0])
            for _ in range(11):
                RE._relire(c)
            self.assertTrue(10 < sum(n["doute"] for n in ns) < 30)
            self.assertTrue(all(contre["id"] in n["relecture_refs"] for n in ns))
            self.assertTrue(all(n["juge"] is None for n in [*ns, contre]))
            self.assertEqual(RE._relire(c), [])
            nouveau = note(c, valeur=3, source=deux_sources(c)[1])
            for _ in range(11):
                RE._relire(c)
            self.assertTrue(all(nouveau["id"] in n["relecture_refs"] for n in ns))


class Commerce(unittest.TestCase):
    def test_le_marche_reste_le_meme_dans_le_mois(self):
        c = carriere()
        a = RE.marche(c)
        c._marche = (None,)
        self.assertEqual(a, RE.marche(c))
        self.assertTrue(0 < len(a) <= RE.AU_MARCHE)

    def test_acheter_coute_de_l_influence_et_retire_du_marche(self):
        c = carriere()
        liste = RE.marche(c)
        i = next(i for i, x in enumerate(liste) if x["monnaie"] == "influence")
        avant = c.relations[liste[i]["faction"]]
        I.executer(c, f"renseignement acheter {i + 1}")
        self.assertEqual(c.relations[liste[i]["faction"]], avant - liste[i]["prix"])
        self.assertEqual(len(RE.marche(c)), len(liste) - 1)
        self.assertEqual(len(RE.notes(c)), 1)
        c.relations = {k: 0 for k in c.relations}
        c.credits = 0
        with self.assertRaises(Interdit):
            RE.acheter(c, 1)
        self.assertEqual(len(RE.notes(c)), 1)

    def test_on_ne_gagne_rien_a_revendre_sur_place(self):
        c = carriere()
        for _ in range(12):
            c.monde["mois"] += 1
            for x in RE._composer_marche(c):
                if x["monnaie"] == "credits":
                    a = RE.acheteurs(c, RE._verser(c, x["note"], achetee=c.lieu))
                    self.assertLess(sum(y["credits"] * RE.DOUBLE ** i for i, y in enumerate(a)), x["prix"] * 1.1)

    def vendable(self, c, **plus):
        """Une note dont quelqu'un veut ici, et qui ne vient pas d'ici."""
        for h in B.escales(c.societe):
            n = note(c, cle=[h["id"]], source=deux_sources(c)[0], **plus)
            if RE.acheteurs(c, n):
                return n
        self.fail("personne n'achète rien")

    def test_vendre_paie_et_fait_baisser_le_prix(self):
        c = carriere()
        n = self.vendable(c)
        a, credits_ = RE.acheteurs(c, n), c.credits
        RE.vendre(c, n["id"], 1)
        self.assertEqual(c.credits, credits_ + a[0]["credits"])
        self.assertNotIn(a[0]["qui"], [x["qui"] for x in RE.acheteurs(c, n)])
        reste = {x["qui"]: x["credits"] for x in RE.acheteurs(c, n)}
        self.assertTrue(all(reste.get(x["qui"], 0) < x["credits"] for x in a[1:]))

    def test_vendre_ce_que_l_on_vous_a_confie_est_une_fuite(self):
        c = carriere()
        n = self.vendable(c, secrete=True)
        k = next(i for i, x in enumerate(RE.acheteurs(c, n), 1) if x["fuite"])
        with patch.object(RE.F, "commettre") as f:
            RE.vendre(c, n["id"], k)
        self.assertEqual(f.call_args.args[1], "fuite")

    def test_un_acheteur_trompe_s_en_souvient(self):
        c = carriere()
        n = self.vendable(c)
        n["valeur"] = (W.verite(c.societe, c.monde, "defense", n["cle"]) + 2) % 5
        qui = RE.acheteurs(c, n)[0]["qui"]
        RE.vendre(c, n["id"], 1)
        avant = T.contact(c, qui)
        c.monde["mois"] += RE.RETOUR
        self.assertTrue(any("était faux" in x for x in RE.mois(c)))
        self.assertLess(T.contact(c, qui), avant)

    def test_un_secret_vendu_eclate_au_grand_jour(self):
        c = carriere()
        s = c.societe
        h = next(k for k, y in s["habitats"].items() if y.get("secret"))
        media = next(o for o in s["orgs"] if O.org(s, o).genre == "media")
        n = note(c, "cache", [h], True)
        self.assertTrue(W.reveler(s, c.monde, n, media))
        self.assertFalse(s["habitats"][h].get("secret"))


class Dossier(unittest.TestCase):
    def mission(self, c, client, danger=2, titre="Essai"):
        h = un_habitat(c)
        choix = [{"texte": "Entrer", "effets": {}, "suite": "", "combat": "abordage"}, {"texte": "Partir", "effets": {}, "suite": ""}]
        return {"id": "contrat", "type": "otages", "client": client, "titre": titre, "niveau": 1, "de": c.lieu, "vers": "Lune", "etape": {"id": h, "nom": c.societe["habitats"][h]["nom"]},
                "etapes": [{"moment": "arrivee", "texte": "x", "choix": choix, "force": danger - 1}]}

    def test_l_onu_n_envoie_pas_dans_l_inconnu(self):
        c = carriere()
        o = RE.bureau(c)
        liste = [self.mission(c, o, titre=f"Essai {i}") for i in range(80)]
        for rang in (0, 3):
            c.rang = rang
            with patch.object(RE, "_avis_du_client", lambda *_: None), patch.object(T, "obstacles", lambda *_: []):
                r = RE.regle_onu(c, liste)
            self.assertTrue(r)
            exceptions = [m for m in r if m.get("exception")]
            self.assertTrue(2 <= len(exceptions) <= 20, "rares")
            for m in r:
                if m.get("genre") == "reconnaitre" or m.get("exception"):
                    continue
                self.assertGreaterEqual(rang, RE.RANG_LOURD)
                self.assertTrue(m["escorte"] and set(RE.LOURD) <= set(m["requis"]))
            if rang == 0:
                self.assertEqual(sum(m.get("genre") == "reconnaitre" for m in r), 1, "on n'envoie voir qu'une fois")

    def test_une_mission_connue_ou_privee_reste_telle_quelle(self):
        c = carriere()
        prive = next(o for o in c.societe["orgs"] if O.org(c.societe, o).genre == "corporation")
        with patch.object(RE, "_avis_du_client", lambda *_: None):
            r = RE.regle_onu(c, [self.mission(c, prive)])
            self.assertEqual(r[0]["titre"], "Essai")
            self.assertIn("Personne ne sait", RE.dossier(c, r[0])["texte"])
        with patch.object(RE, "_avis_du_client", lambda *_: {"source": RE.bureau(c), "valeur": 2, "precision": 2}):
            r = RE.regle_onu(c, [self.mission(c, RE.bureau(c))])
            self.assertNotIn("escorte", r[0])
            self.assertNotIn("exception", r[0])

    def test_un_second_avis_se_paie_une_fois(self):
        c = carriere()
        avant = c.relations["ONU"]
        n = len(RE.dossier(c, c.offres()[0])["avis"])
        RE.verifier(c, 1)
        self.assertEqual(c.relations["ONU"], avant - RE.VERIFIER["influence"])
        self.assertEqual(len(RE.dossier(c, c.offres()[0])["avis"]), n + 1)
        with self.assertRaises(Interdit):
            RE.verifier(c, 1)
        self.assertEqual(c.relations["ONU"], avant - RE.VERIFIER["influence"])

    def test_celui_qui_vous_a_menti_est_juge_a_l_arrivee(self):
        c = carriere()
        o = next(o for o in c.societe["orgs"] if O.org(c.societe, o).genre == "corporation")
        m = self.mission(c, o, danger=4)
        avant = RE.valeur_source(c, o)
        c.mission = {"contenu": m, "danger": 4, "avis": [{"source": o, "valeur": 1, "precision": 2}]}
        self.assertTrue(any("On s'en souviendra" in x for x in RE.terminer(c, m)))
        self.assertLess(RE.valeur_source(c, o), avant)

    def test_la_page_numerote_comme_accepter(self):
        j = Jeu(graine="7")
        j.c.courriers = 1
        p = j.agir({"type": "temps", "n": 1})["port"]
        self.assertEqual([m["titre"] for m in p["missions"]], [m["titre"] for m in j.c.offres()])
        x = next(m for m in p["missions"] if not m["manque"])
        r = j.agir({"type": "ligne", "ligne": f"accepter {x['n']}"})
        self.assertEqual(r["port"]["attend"]["titre"], x["titre"])
        self.assertTrue(x["savoir"])
        self.assertIn("marche", r["renseignement"])

    def test_l_escorte_allege_le_combat(self):
        for escorte, attendu in ((0, 2), (1, 1), (3, 0)):
            c = carriere()
            c.mission = {"contenu": {"niveau": 1, "type": "otages", "escorte": escorte}, "duree": 60, "jours": 0}
            vus, engager = [], campagne.engager

            class Fin(Exception):
                pass

            def espion(*a, **o):
                vus.append(engager(*a, **o).renfort)
                raise Fin
            with patch.object(campagne, "objectif", lambda *_: {"combat": "percer", "texte": "x"}), patch.object(campagne, "engager", espion), patch.object(Carriere, "etape", lambda _: {"force": 2}):
                self.assertRaises(Fin, campagne.tour, c, "1", None, lambda _: None)
            self.assertEqual(vus, [attendu])


class Agents(unittest.TestCase):
    def test_deposer_puis_recevoir_puis_ramener(self):
        c = carriere()
        _, r = faire(c, "deposer", {"agent": "depose"})
        self.assertIn("vit désormais", " ".join(r))
        a = c.vie["renseignement"]["agents"][0]
        c.mission = None
        ecrits = 0
        for _ in range(12):
            c.monde["mois"] += 1
            if a["etat"] == "place":
                ecrits += any("Un message de" in x for x in RE.mois(c))
        self.assertTrue(ecrits and any(n["source"] == RE.AGENT for n in RE.notes(c)))
        a["etat"], a["depuis"] = "brule", c.monde["mois"]
        o = RE.vue(c)["agents"]
        self.assertTrue(o[0]["danger"])
        c.mission = None
        _, r = faire(c, "recuperer", {"agent": "repris", "plus": {"agent": a["nom"]}})
        self.assertIn("a parlé", " ".join(r))
        self.assertFalse(c.vie["renseignement"]["agents"])

    def test_un_agent_laisse_en_danger_est_pris(self):
        c = carriere()
        faire(c, "deposer", {"agent": "depose"})
        c.mission = None
        a = c.vie["renseignement"]["agents"][0]
        a["etat"], a["depuis"] = "brule", c.monde["mois"]
        c.monde["mois"] += 9
        self.assertTrue(any("a été pris" in x for x in RE.mois(c)))
        self.assertFalse(c.vie["renseignement"]["agents"])

    def test_aller_voir_donne_des_notes_sures(self):
        c = carriere()
        dits, _ = faire(c, "reconnaitre", {"vu": 4})
        self.assertGreaterEqual(len(dits), 2)
        self.assertTrue(all(n["source"] == RE.BORD for n in RE.notes(c)))
        self.assertGreaterEqual(RE.croit(c, "defense", un_habitat(c))["surete"], 65)

    def test_inventer_un_rapport_est_un_mensonge(self):
        c = carriere()
        with patch.object(RE.F, "commettre") as f:
            faire(c, "reconnaitre", {"invente": True})
        self.assertEqual(f.call_args.args[1], "mensonge")

    def test_les_missions_passent_sous_un_autre_pavillon_et_se_jouent(self):
        c, vus = carriere(), {}
        for i in range(12):
            c.jour += 1
            for m in RE.offres(c):
                vus.setdefault(m["genre"], m)
        self.assertGreaterEqual(len(vus), 3)
        for genre, m in vus.items():
            if genre != "porter":
                y = c.societe["habitats"][m["etape"]["id"]]
                self.assertNotEqual(B.maison(c.societe, y["proprio"]), m["client"])
            for e in m["etapes"]:
                self.assertTrue(any("exige" not in x and "poste" not in x and "combat" not in x for x in e["choix"]), "on peut toujours éviter le combat")

    def test_un_voyage_entier_et_une_sauvegarde(self):
        c = carriere()
        m = next(m for i in range(20) for m in [*(c.__setattr__("jour", c.jour + 1) or RE.offres(c))] if m["genre"] in ("deposer", "reconnaitre"))
        c.choisie = json.loads(json.dumps(m))
        c.empechements = lambda: []
        with patch("chantier.vie.etape", lambda c: None), patch("chantier.allegeance.etape", lambda c: None):
            c, _ = campagne.tour(c, "partir", None, lambda _: None)
        for _ in range(12):
            if not c.mission:
                break
            libres = [i for i, (o, x) in enumerate(c.choix(), 1) if not x and "combat" not in o]
            c, _ = campagne.tour(c, str(libres[0]), None, lambda _: None)
        self.assertIsNone(c.mission)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(RE.vue(d), RE.vue(c))


if __name__ == "__main__":
    unittest.main()
