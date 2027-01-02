"""Le transport d'armes : l'équipage qu'il exige, ceux qu'il tente, et ce qu'il en reste à l'arrivée."""
import json
import unittest
from unittest.mock import patch

from chantier import armurerie as AM
from chantier import convoitises as CV
from chantier import fautes as F
from chantier import occasions as OC
from chantier import personnes as PE
from chantier import renseignement as RE
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import executer
from societe import arsenal as W

G = "nucleaire"


def partie(graine="a"):
    c = Carriere(graine)
    c.rang, c.acte = 1, 9
    return c


def proprio(c):
    return next(o for o, x in c.societe["armes"]["detenteurs"][G].items() if not x["secret"])


def mission(c, attaque=False, secret=False, demonter=False):
    o = proprio(c)
    c.societe["armes"]["detenteurs"][G][o]["secret"] = secret
    m = CV._mission(c, o, G, "Lune")
    m["etapes"] = [e for e in m["etapes"] if e.get("texte") != CV.DEHORS[0]]
    m.pop("attaquant", None)
    m.update(caisses=4, demonter=demonter)
    if attaque:
        m["attaquant"] = next(x for x in sorted(c.societe["orgs"]) if x != o and not W.titre(c.societe, x, G))
        m["etapes"].insert(1, CV._scene(c, "dehors", m["niveau"], 1))
    return m


def partir(c, m):
    c.choisie = json.loads(json.dumps(m))
    c.vie.pop("quarts", None)     # par sauts, sans jouer les minutes
    with patch.object(Carriere, "empechements", return_value=[]):
        c.partir()


def choisir(c, **voulu):
    """Prend le choix qui porte cette suite."""
    i = next(i for i, (x, _) in enumerate(c.choix(), 1) if voulu.items() <= x["effets"].get("convoi", {}).items())
    return c.choisir(i)


def calme():
    return patch.multiple(CV, cede=lambda *_: False, ose=lambda *_: None)


class Offre(unittest.TestCase):
    def test_il_faut_des_gens_a_bord(self):
        c = partie()
        m = mission(c)
        self.assertFalse(any("personnes" in x for x in T.obstacles(c, m)))
        for n in list(c.equipage)[3:]:
            del c.equipage[n]
        self.assertIn(f"il faut {CV.PERSONNES} personnes à bord", T.obstacles(c, m))

    def test_le_port_la_propose_a_qui_a_fait_ses_preuves(self):
        c = partie()
        vues = []
        with patch.object(T, "_a_portee", return_value=["Lune"]), patch.object(T, "obstacles", return_value=[]):   # longs à calculer, et essayés ailleurs
            for c.jour in range(1, 40):
                vues += CV.offres(c)
        self.assertTrue(vues)
        self.assertLess(len(vues), 30)
        for m in vues[:3]:
            self.assertTrue(W.titre(c.societe, m["proprio"], m["regime"]))
            self.assertEqual(json.loads(json.dumps(m)), m)
            self.assertTrue(RE.dire_dossier(c, m))
        c.rang = 0
        self.assertFalse(any(CV.offres(c) for c.jour in range(1, 40)))

    def test_seuls_ceux_qui_osent_attaquent(self):
        c = partie()
        o = proprio(c)
        gens = CV.convoiteux(c, o, G)
        self.assertNotIn(o, gens)
        self.assertNotIn(c.societe["pouvoir"]["ONU"], gens)
        with calme():
            self.assertNotIn("attaquant", CV._mission(c, o, G, "Lune"))
        with patch.object(CV, "ose", return_value="tete"):
            self.assertIn(CV._mission(c, o, G, "Lune")["attaquant"], gens)


class Voyage(unittest.TestCase):
    def test_tout_arrive_et_l_on_demonte(self):
        c = partie()
        o = proprio(c)
        with calme():
            partir(c, mission(c, demonter=True))
            choisir(c, cle="fidele")
            self.assertIn(CV.cargaison(c)["cle"], c.equipage)
            choisir(c, remise="compter")
        self.assertIsNone(c.mission)
        self.assertIsNone(CV.cargaison(c))
        self.assertIsNone(W.titre(c.societe, o, G))

    def test_accepter_a_distance_ne_cede_pas_les_caisses(self):
        c = partie()
        with calme():
            m = mission(c, attaque=True)
            partir(c, m)
            choisir(c, cle="seul")
            textes = choisir(c, prendre=True)
        self.assertNotIn("rendent les sangles", str(textes))
        self.assertEqual(CV.reste(c), 4)
        self.assertFalse(W.titre(c.societe, m["attaquant"], G))
        choisir(c, remise="compter")
        self.assertIsNone(c.mission)
        self.assertIsNone(CV.cargaison(c))

    def test_un_combat_perdu_ne_livre_pas_la_soute(self):
        c = partie()
        with calme():
            m = mission(c, attaque=True)
            partir(c, m)
            choisir(c, cle="seul")
            for perte in (0, 0.8, 1):
                CV.appliquer(c, {"convoi": {"defendre": True}, "manque": perte})
                c = Carriere.importer(json.loads(json.dumps(c.exporter())))
                self.assertEqual(CV.reste(c), 4)
                self.assertFalse(W.titre(c.societe, m["attaquant"], G))
                self.assertNotIn("remise_proposee", CV.cargaison(c))

    def test_notre_camp_en_demande_une(self):
        c = partie()
        with patch.object(CV, "cede", return_value=False), patch.object(CV, "ose", return_value="tete"):
            partir(c, mission(c))
            choisir(c, cle="seul")
            o = c.mission["contenu"]["patron"]
            choisir(c, camp="ceder")
            choisir(c, remise="signer")
        self.assertEqual({f["sorte"] for f in F.secretes(c)}, {"trahison", "mensonge"})
        self.assertTrue(W.titre(c.societe, o, G))

    def test_le_commandant_peut_en_garder_une(self):
        c = partie()
        with calme():
            partir(c, mission(c))
            choisir(c, cle="fidele")
            porte = CV.cargaison(c)["cle"]
            choisir(c, remise="garder")
        self.assertTrue(W.titre(c.societe, W.BORD, G)["secret"])
        self.assertEqual(sum(AM.soute(c).values()), 1)
        f, = F.secretes(c)
        self.assertEqual((f["sorte"], f["temoins"]), ("vol", [porte]))

    def test_ou_en_vendre_une(self):
        c = partie()
        with calme():
            partir(c, mission(c))
            choisir(c, cle="seul")
            o = next((x for i in range(30) if (x := OC.proposer(c, "arme_confiee", i))), None)
            self.assertIsNotNone(o)
            OC.saisir(c, o["id"], 1)
            self.assertEqual(CV.registre(c), 3)
        self.assertTrue(W.titre(c.societe, o["roles"]["acheteur"], G))
        self.assertIn("trahison", {f["sorte"] for f in F.secretes(c)})

    def test_ou_partir_avec_tout(self):
        c = partie()
        with calme():
            partir(c, mission(c))
            choisir(c, cle="seul")
            c.mission["contenu"] = {**c.mission["contenu"], "type": "libre"}
            c.vie["cap"] = {"ordre": {"type": "armes", "client": c.mission["contenu"]["client"]}}
            CV.jour(c)
            self.assertIsNotNone(CV.cargaison(c), "tant que l'ordre tient, on peut encore les rendre")
            c.vie.pop("cap")
            CV.jour(c)
        self.assertIsNone(CV.cargaison(c))
        self.assertTrue(W.titre(c.societe, W.BORD, G))
        self.assertEqual(sum(AM.soute(c).values()), AM.places(c))


class Equipage(unittest.TestCase):
    def en_route(self, mobile="cupidite", vu=(None, 0), cle="fidele", qui=None):
        c = partie()
        with calme():
            partir(c, mission(c))
            choisir(c, cle=cle)
        x = CV.cargaison(c)
        qui = qui or x["cle"] or min(c.equipage)
        with patch.object(CV, "tentation", lambda c, n, _: (100 if n == qui else 0, mobile)), patch.object(CV, "cede", return_value=True), patch.object(CV, "_surpris", return_value=vu):
            CV._tenter(c, x)
        return c, x, qui

    def test_un_vol_sans_temoin_ne_s_affiche_pas(self):
        c, x, qui = self.en_route()
        self.assertEqual((CV.reste(c), CV.registre(c)), (3, 4))
        self.assertIn("4 caisses sur 4", CV.ecran(c))
        self.assertFalse(PE.manquements(c))
        self.assertNotIn("caisse", " ".join(t for _, t in c.journal[-1:]))
        _, texte, _ = executer(c, "cargaison compter")
        self.assertIn("Il manque 1 caisse", texte)
        self.assertEqual(CV.registre(c), 3)
        self.assertEqual([(m["nom"], m["preuve"]) for m in PE.manquements(c)], [(qui, 30)])

    def test_un_vol_vu_ne_reussit_pas(self):
        c, x, qui = self.en_route(vu=("Quelqu'un", 85))
        self.assertEqual(CV.reste(c), 4)
        self.assertIsNone(x["cle"])
        self.assertEqual(PE.manquements(c)[0]["nom"], qui)

    def test_un_pacifiste_ne_vend_pas(self):
        c, x, _ = self.en_route(mobile="conscience")
        self.assertEqual((x["pertes"][0]["comment"], x["pertes"][0]["a"]), ("jetee", None))

    def test_sans_cle_on_vend_la_route(self):
        c, x, _ = self.en_route(cle="seul")
        self.assertEqual(CV.reste(c), 4)
        self.assertIn("attaquant", c.mission["contenu"])
        reste = c.mission["contenu"]["etapes"][c.mission["etape"]:]
        self.assertTrue(any(e and e.get("texte") == CV.DEHORS[0] for e in reste))

    def test_ce_qui_tente_et_ce_qui_retient(self):
        c = partie()
        with calme():
            partir(c, mission(c))
        n = min(c.equipage)
        f = c.equipage[n]
        f.update(traits=["loyal", "discipline"], idee="indifferent", confiance=900)
        self.assertEqual(CV.tentation(c, n, True)[0], 0)
        f.update(traits=["avare", "felon"], idee="pacifiste", confiance=100)
        tente = CV.tentation(c, n, True)[0]
        self.assertGreater(tente, 60)
        self.assertTrue(CV.tentation(c, n, False)[0], "sans clé aussi, on peut vendre quelque chose")
        f.update(traits=["avare"], idee="indifferent", confiance=600)
        self.assertGreater(CV.tentation(c, n, True)[0], CV.tentation(c, n, False)[0])

    def test_la_meme_regle_que_les_autres_interdits(self):
        """La loyauté retient, et la conscience pousse celui qui veut jeter les caisses."""
        c = partie()
        with calme():
            partir(c, mission(c))
        n = min(c.equipage)

        def chances(mobile=None, **change):
            c.equipage[n].update(change)
            fois = 0
            for c.jour in range(1, 400):
                fois += CV.cede(c, n, 90, 30, mobile)
            return fois
        self.assertGreater(chances(traits=["felon"], idee="militariste", confiance=100), chances(traits=["loyal"], confiance=900))
        self.assertGreater(chances("conscience", traits=[], idee="pacifiste", confiance=400), chances(traits=[], idee="pacifiste"))


class Ordinaire(unittest.TestCase):
    """Le fret et les remèdes suivent les mêmes règles que les armes."""

    def depart(self, quoi="fret"):
        c = partie()
        client = next(o for o in sorted(c.societe["orgs"]) if o != c.societe["pouvoir"]["ONU"])
        partir(c, {"id": "contrat", "type": quoi, "client": client, "titre": "Essai", "de": c.lieu, "vers": "Lune", "delai": 60, "niveau": 0, "indemnite": 1000, "influence": 0, "onu": False, "ordre": "", "objet": "", "etapes": []})
        return c, CV.cargaison(c)

    def test_une_caisse_volee_baisse_la_paie(self):
        for quoi in ("fret", "vaccins"):
            c, x = self.depart(quoi)
            self.assertEqual((x["quoi"], x["total"]), (quoi, CV.QUOI[quoi]["caisses"]))
            detenteurs = json.dumps(c.societe["armes"]["detenteurs"], sort_keys=True)
            CV._perdre(c, 2, CV.convoiteux(c, x["proprio"], quoi)[0], x["cle"], su=False, comment="volee")
            self.assertEqual(CV.registre(c), x["total"])
            CV.peser(c)
            self.assertAlmostEqual(T.manque(c), 2 / x["total"])
            self.assertEqual(json.dumps(c.societe["armes"]["detenteurs"], sort_keys=True), detenteurs, "des caisses de fret n'arment personne")
            CV.terminer(c, c.mission["contenu"])
            self.assertIsNone(CV.cargaison(c))

    def test_ce_que_l_on_largue_n_est_compte_qu_une_fois(self):
        c, x = self.depart()
        c.mission["manque"] = 0.35
        CV.appliquer(c, {"manque": 0.35})
        self.assertEqual(CV.registre(c), x["total"] - 4)
        CV.peser(c)
        self.assertEqual(T.manque(c), 0.35)

    def test_le_fret_tente_moins_que_les_armes(self):
        c, x = self.depart()
        n = sorted(c.equipage)[0]
        from chantier import equite as EQ
        with patch.object(EQ, "motifs", return_value={"cupidite": 0.6, "revolte": 0.5}):
            fret = CV.tentation(c, n, True)[0]
            x["quoi"] = G
            self.assertGreater(CV.tentation(c, n, True)[0], fret)
            self.assertGreater(fret, 0)

    def test_allie_ou_ennemi_la_meme_question(self):
        c = partie()
        o = proprio(c)
        with patch.object(CV, "ose", return_value="tete") as q:
            CV._attaquant(c, o, G, "offre")
            CV._patron(c, o, G)
        self.assertEqual(q.call_count, 2)
        self.assertEqual({a.args[2] for a in q.call_args_list}, {G})


if __name__ == "__main__":
    unittest.main()
