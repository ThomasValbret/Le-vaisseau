"""Occasions de tricher, fautes et esclavage : python3 -m unittest tests.test_occasions"""
import json
import unittest

from chantier import allegeance as A
from chantier import fautes as F
from chantier import histoire as H
from chantier import occasions as OC
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import servitude as SV
from technologies.monde import Monde
from technologies.partie import Arbre
from societe import reseau as SO


def ouverte(c, modeles):
    """La première occasion que ce monde permet, parmi celles-là."""
    for k in modeles:
        o = OC.proposer(c, k)
        if o:
            return o
    raise AssertionError(f"aucune ne s'ouvre : {modeles}")


class Occasions(unittest.TestCase):
    def test_une_trentaine_au_moins_et_chacune_laisse_un_choix_honnete(self):
        self.assertGreaterEqual(len(OC.MODELES), 30)
        for k, t in OC.MODELES.items():
            with self.subTest(k):
                self.assertGreaterEqual(len(t["choix"]), 2)
                self.assertTrue(any("faute" in y for y in t["choix"]), "personne n'est tenté")
                self.assertTrue(any("faute" not in y for y in t["choix"]), "on ne peut pas refuser")

    def test_le_monde_change_les_occasions(self):
        textes = set()
        for g in range(5):
            o = OC.proposer(Carriere(g), "temoignage_achete")
            if o:
                textes.add(o["texte"])
                self.assertNotRegex(o["texte"], r"[{}<>]")
        self.assertGreater(len(textes), 1)

    def test_se_vendre_paie_et_laisse_une_trace_secrete(self):
        c = Carriere(3)
        o = ouverte(c, ["temoignage_achete", "sceau_prete", "quarantaine"])
        avant, vue = c.credits, next(x for x in OC.occasions(c) if x["id"] == o["id"])
        self.assertTrue(vue["choix"])
        r = OC.saisir(c, o["id"], 1)
        self.assertGreater(c.credits, avant)
        self.assertTrue(r["reponse"])
        self.assertEqual([len(F.etat(c)["fautes"]), F.apprises(c), OC.occasions(c)], [1, [], []])
        with self.assertRaises(Interdit):
            OC.saisir(c, o["id"], 1)

    def test_refuser_n_est_pas_une_faute(self):
        c = Carriere(3)
        o = ouverte(c, ["temoignage_achete", "sceau_prete", "quarantaine"])
        OC.saisir(c, o["id"], 1 + next(i for i, y in enumerate(o["choix"]) if "faute" not in y and not y.get("denonce")))
        self.assertEqual(F.etat(c)["fautes"], [])

    def test_une_rente_tombe_chaque_mois_et_se_rappelle_a_vous(self):
        c = Carriere(3)
        OC.saisir(c, ouverte(c, ["rente"])["id"], 1)
        rente = next(iter(F.etat(c)["rentes"].values()))["solde"]
        avant = c.credits
        OC.rentes(c)
        self.assertEqual(c.credits - avant, rente)
        self.assertIsNone(OC.proposer(c, "patron"))
        c.jour += 100
        self.assertIsNotNone(OC.proposer(c, "patron"))

    def test_on_peut_acheter_le_vaisseau_et_son_pavillon(self):
        c = Carriere(3)
        c.lieu = "Mars"
        o = ouverte(c, ["pavillon_achete"])
        OC.saisir(c, o["id"], 1 + next(i for i, y in enumerate(o["choix"]) if y.get("pavillon")))
        self.assertFalse(c.onu)

    def test_double_jeu_et_dettes(self):
        c = Carriere(3)
        A.changer(c, "corsaire", "Mars")
        self.assertIsNotNone(OC.proposer(c, "double_pavillon"))
        c.dette = 3000
        o = OC.proposer(c, "dette_effacee")
        self.assertIsNotNone(o)
        OC.saisir(c, o["id"], 1 + next(i for i, y in enumerate(o["choix"]) if y.get("efface")))
        self.assertEqual(c.dette, 0)

    def test_a_l_onu_on_ne_ment_que_si_on_vous_l_a_demande(self):
        c = Carriere(3)
        ment = {"texte": "Mentir", "effets": {"parole": {"type": "mensonge", "g": "Mars"}}}
        vrai = {"texte": "Dire vrai", "effets": {}}
        vus = set()
        for fait in range(30):
            m = OC.preparer(c, {"id": "histoire", "vers": "Mars", "fait": fait, "etapes": [{"texte": "On attend.", "choix": [vrai, ment]}]})
            e = m["etapes"][0]
            demande = "La veille" in e["texte"]
            self.assertEqual(len(e["choix"]) == 2, demande)
            vus.add(demande)
        self.assertEqual(vus, {True, False})

    def test_les_semaines_apportent_des_occasions(self):
        c, vues = Carriere(3), 0
        for _ in range(40):
            c.passer(10)
            c.credits = 5000
            vues = max(vues, len(F.etat(c)["vues"]))
        self.assertGreaterEqual(vues, 3)
        self.assertLessEqual(vues, 25)
        self.assertEqual(json.loads(json.dumps(c.exporter())), c.exporter())


class Fautes(unittest.TestCase):
    def setUp(self):
        self.c = Carriere(5)

    def test_paliers(self):
        self.assertEqual([F.palier(g) for g in (1, 24, 25, 49, 50, 74, 75, 100)], ["légère"] * 2 + ["sérieuse"] * 2 + ["grave"] * 2 + ["impardonnable"] * 2)

    def test_une_faute_apprise_coute_et_ne_se_juge_qu_une_fois(self):
        c = self.c
        o = c.societe["pouvoir"]["Mars"]
        f = F.commettre(c, "traite", 80, "avoir vendu un prisonnier", envers=o)
        relation = c.relations["ONU"]
        F.apprendre(c, f, "un mousse")
        self.assertLess(c.relations["ONU"], relation)
        self.assertLess(c.contacts[o], 0)
        self.assertEqual([x["id"] for x in F.apprises(c)], [f["id"]])
        F.juger(c, f["id"], "blâme")
        self.assertEqual(F.apprises(c), [])

    def test_un_temoin_trahi_parle_plus_qu_un_temoin_fidele(self):
        c = self.c
        f = F.commettre(c, "vol", 30, "avoir gardé une partie de l'argent confié", preuve=0)
        risque = lambda: sum(n for n, _ in F.sources(c, f))
        for p in c.equipage.values():
            p["confiance"] = 900
        fidele = risque()
        for p in c.equipage.values():
            p["confiance"] = 50
        self.assertGreater(risque(), fidele)

    def test_avouer_vaut_mieux_que_se_faire_prendre(self):
        pris, avoue = Carriere(5), Carriere(5)
        for c in (pris, avoue):
            F.commettre(c, "vol", 60, "avoir gardé une partie de l'argent confié")
        F.apprendre(pris, F.etat(pris)["fautes"][0], "un registre")
        F.avouer(avoue, F.etat(avoue)["fautes"][0]["id"])
        self.assertLess(F.apprises(avoue)[0]["gravite"], F.apprises(pris)[0]["gravite"])

    def test_tot_ou_tard_quelque_chose_se_sait(self):
        c = self.c
        for _ in range(8):
            F.commettre(c, "vol", 30, "avoir gardé une partie de l'argent confié", preuve=80)
        for mois in range(60):
            c.monde["mois"] += 1
            F.mois(c)
        self.assertTrue(F.apprises(c))

    def test_ecrans(self):
        F.commettre(self.c, "vol", 30, "avoir gardé une partie de l'argent confié")
        self.assertIn("argent confié", executer(self.c, "fautes")[1])
        for cmd in ("occasions", "radio", "soute", "detenus", "servitude"):
            self.assertTrue(executer(self.c, cmd)[1])


class Servitude(unittest.TestCase):
    def monde(self, g):
        m, t = H.nouveau(g), Monde(Arbre(g))
        return m, SO.nouveau(m, t)

    def test_certains_seulement_la_pratiquent(self):
        nombres = [sum(SV.degre(s, o) > 0 for o in s["orgs"]) for _, s in map(self.monde, range(4))]
        self.assertTrue(all(0 < n < 25 for n in nombres), nombres)

    def test_abolir_libere(self):
        m, s = self.monde(2)
        o = max(s["orgs"], key=lambda o: (SV.degre(s, o), o))
        self.assertGreater(SV.degre(s, o), 0)
        SV.abolir(s, m, o, "après une révolte", "Terre")
        self.assertEqual(SV.degre(s, o), 0)


if __name__ == "__main__":
    unittest.main()
