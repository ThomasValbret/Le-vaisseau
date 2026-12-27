"""Ne pas suivre les ordres : le cap que l'on change, ce qu'en pense le bord, et ce qu'il en coûte. Voir insoumission.py."""

import json
import unittest
from unittest.mock import patch

from chantier import allegeance as A
from chantier import bord3d as B3
from chantier import commandement as COM
from chantier import fautes as FA
from chantier import insoumission as INS
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from tests.aide import officiers, quitter_la_planete


def confiance(c):
    return {n: p["confiance"] for n, p in c.equipage.items()}


class AuPort(unittest.TestCase):
    def setUp(self):
        self.c = officiers(Carriere("a"))
        Q.activer(self.c)

    def test_au_debut_personne_ne_veut_deserter(self):
        c = self.c
        self.assertEqual({suit for _, suit, _ in INS.voix(c, "Mars")}, {False})
        texte = executer(c, "cap Mars")[1]
        self.assertIn("9 sur 9 s'y opposent", texte)
        self.assertEqual(confiance(c), confiance(officiers(Carriere("a"))))   # demander ne coûte rien

    def test_l_equipage_qui_a_tout_vecu_avec_vous_vous_suit(self):
        for p in self.c.equipage.values():
            p["confiance"] = 750
            p["service"]["missions"] = 10
        self.assertEqual({suit for _, suit, _ in INS.voix(self.c, "Mars")}, {True})

    def test_chacun_a_ses_raisons(self):
        c = self.c
        avant = {n: p for n, (suit, _, p) in INS.avis(c, "Mars").items()}
        c.arrieres = 2
        apres = {n: p for n, (suit, _, p) in INS.avis(c, "Mars").items()}
        self.assertTrue(all(apres[n] <= avant[n] for n in avant))
        self.assertLess(sum(INS.avis(c, "Mars", "aucune route")[n][2] for n in avant), sum(apres.values()))

    def test_changer_d_avis_avant_de_partir_ne_coute_rien(self):
        c, avant = self.c, confiance(self.c)
        vers = c.mission_suivante()["vers"]
        INS.aller(c, "Mars")
        self.assertEqual(c.mission_suivante()["vers"], "Mars")
        INS.revenir(c)
        self.assertEqual(c.mission_suivante()["vers"], vers)
        self.assertEqual(confiance(c), avant)
        self.assertIsNone(INS.etat(c))

    def test_partir_ailleurs_abandonne_l_ordre(self):
        c, avant = self.c, confiance(self.c)
        titre = c.mission_suivante()["titre"]
        INS.aller(c, "Mars")
        c.partir()
        self.assertEqual((c.mission["contenu"]["vers"], c.mission["contenu"]["indemnite"]), ("Mars", 0))
        self.assertEqual(INS.etat(c)["ordre"]["titre"], titre)
        self.assertTrue(all(confiance(c)[n] < avant[n] for n in avant))
        self.assertTrue(A.assez(c, A.mutins(c)[1]) or min(confiance(c).values()) < 420)
        self.assertIn("nous allons ailleurs", " ".join(A.causes(c)))
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(INS.vue(d), INS.vue(c))

    def test_le_terme_passe_c_est_une_desertion_et_l_onu_juge(self):
        c = self.c
        INS.aller(c, "Mars")
        c.partir()
        c.jour = INS.etat(c)["terme"]
        INS.jour(c)
        self.assertEqual(FA.apprises(c), [])
        c.jour += 1
        INS.jour(c)
        (f,) = FA.apprises(c)
        self.assertEqual(f["sorte"], "desertion")
        self.assertIsNone(INS.etat(c))
        onu = c.relations["ONU"]
        COM.examiner(c)
        self.assertLess(c.relations["ONU"], onu)
        self.assertEqual(FA.apprises(c), [])

    def test_l_ordre_se_reprend_d_un_autre_port(self):
        c = self.c
        INS.aller(c, "Mars")
        c.partir()
        c.vie["quarts"]["voyage"], c.lieu, c.mission = None, "Mars", None
        m = c.mission_suivante()
        self.assertEqual((m["de"], m["vers"]), ("Mars", "Lune"))
        triste = confiance(c)
        with patch.object(type(c), "empechements", lambda _: []):   # la route du retour n'est pas le sujet
            c.partir()
        self.assertIsNone(INS.etat(c))
        self.assertTrue(all(confiance(c)[n] > triste[n] for n in triste))
        self.assertEqual(c.mission["contenu"]["id"], "premiere_parole")

    def test_sans_maitre_on_va_ou_l_on_veut(self):
        c = self.c
        A.changer(c, "libre", None)
        self.assertIsNone(INS.ordre(c))
        self.assertEqual(INS.voix(c, "Mars"), [])
        INS.aller(c, "Mars")
        avant = confiance(c)
        c.partir()
        self.assertEqual(confiance(c), avant)
        self.assertIsNone(INS.etat(c))

    def test_ce_qui_n_a_pas_de_sens_se_refuse(self):
        for lieu in ("Atlantide", self.c.lieu):
            with self.assertRaises(Interdit):
                INS.aller(self.c, lieu)
        with self.assertRaises(Interdit):
            INS.revenir(self.c)


class EnVol(unittest.TestCase):
    """De la Lune à Mars, et l'on tourne bride."""

    @classmethod
    def setUpClass(cls):
        c = officiers(Carriere("a"))
        c.lieu = "Lune"
        Q.activer(c)
        m = {**c.mission_suivante(), "de": "Lune", "vers": "Mars"}
        with patch.object(type(c), "mission_suivante", lambda _: m):
            c.partir()
        B3.ouvrir(c)
        quitter_la_planete(c)
        B3.avancer(c, 1440)
        cls.parti = json.dumps(c.exporter())

    def setUp(self):
        self.c = Carriere.importer(json.loads(self.parti))
        B3.ouvrir(self.c)

    def test_on_change_de_port_puis_l_on_revient(self):
        c = self.c
        etapes, voyage = c.mission["contenu"]["etapes"], dict(c.vie["quarts"]["voyage"])
        INS.aller(c, "Terre")
        self.assertEqual(c.mission["contenu"]["vers"], "Terre")
        self.assertEqual(c.vie["quarts"]["voyage"]["jours"], c.mission["duree"] - c.mission["jours"])
        self.assertTrue(c.vie["quarts"]["voyage"]["fini"])
        B3.avancer(c, 60)
        self.assertLess(c.vie["solaire"]["arrivee"] / 86400, c.mission["duree"] + 30)
        triste = confiance(c)
        INS.revenir(c)
        self.assertEqual((c.mission["contenu"]["vers"], c.mission["contenu"]["etapes"]), ("Mars", etapes))
        self.assertEqual(c.vie["quarts"]["voyage"]["but"], voyage["but"])
        self.assertTrue(all(confiance(c)[n] > triste[n] for n in triste))
        self.assertIsNone(INS.etat(c))
        B3.avancer(c, 60)

    def test_la_revolte_exige_de_reprendre_la_route(self):
        c, voyage = self.c, dict(self.c.vie["quarts"]["voyage"])
        INS.aller(c, "Terre")
        for p in c.equipage.values():
            p["confiance"] = 100
        meneur, bande = A.mutins(c)
        crise = A._mutinerie(c, meneur, bande)
        self.assertIn("reprenne la route de Mars", crise["texte"])
        self.assertIn("Céder, et reprendre la route de Mars", crise["choix"][0]["texte"])
        i, e = c.mission["etape"], c.mission["contenu"]["etapes"]
        c.mission["contenu"]["etapes"] = [*e[:i], crise, *e[i:]]
        c.vie["quarts"]["voyage"] = None
        c.choisir(1)
        self.assertEqual(c.mission["contenu"]["vers"], "Mars")
        self.assertIsNone(INS.etat(c))
        self.assertEqual({k: c.vie["quarts"]["voyage"][k] for k in ("but", "jours")}, {k: voyage[k] for k in ("but", "jours")})

    def test_les_vivres_qui_manquent_sont_une_raison(self):
        c = self.c
        self.assertIsNone(INS.intenable(c, INS.ordre(c)))
        with patch.object(type(c), "autonomie", lambda *_: 20):
            raison = INS.intenable(c, INS.ordre(c))
        self.assertIn("vivres", raison)
        self.assertLess(sum(p for *_, p in INS.avis(c, "Terre", raison).values()), sum(p for *_, p in INS.avis(c, "Terre").values()))


if __name__ == "__main__":
    unittest.main()
