"""Ce que dit le capitaine : python3 -m unittest tests.test_communications"""
import json
import unittest
from copy import deepcopy

from chantier import allegeance as A
from chantier import communications as CO
from chantier import fautes as F
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit


def forcer(hasard):
    """Toutes les chances d'un côté : 0 réussit toujours, 99 échoue toujours."""
    def poser(test):
        def essai(self):
            avant, CO._tirer = CO._tirer, lambda *a: hasard
            try:
                test(self)
            finally:
                CO._tirer = avant
        essai.__name__ = test.__name__
        return essai
    return poser


class Radio(unittest.TestCase):
    def setUp(self):
        self.c = Carriere(4)
        self.c.credits = 20000

    def test_lire_ne_change_rien(self):
        avant = json.dumps(self.c.exporter())
        for x in CO.interlocuteurs(self.c):
            CO.sujets(self.c, x["id"])
        executer(self.c, "radio 3")
        self.assertEqual(json.dumps(self.c.exporter()), avant)

    def test_la_reponse_met_le_temps_de_la_lumiere(self):
        liste = {x["id"]: x for x in CO.interlocuteurs(self.c)}
        self.assertEqual(liste["port:Terre"]["delai_min"], 0)
        self.assertGreater(liste["port:Mars"]["delai_min"], 2)
        r = CO.parler(self.c, "port:Mars", "donnees", "journal")
        self.assertAlmostEqual(r["attend"], 2 * liste["port:Mars"]["delai_min"], delta=0.11)

    def test_acheter_puis_vendre(self):
        c = self.c
        choix = next(y for y in CO.sujets(c, "port:Terre") if y["cle"] == "acheter")["choix"]
        x = next(y for y in choix if not y["refus"])
        CO.parler(c, "port:Terre", "acheter", x["cle"])
        self.assertLess(c.credits, 20000)
        self.assertEqual(CO.tonnage(c), int(x["cle"].split("|")[1]))
        CO.parler(c, "port:Terre", "vendre", f"{x['cle'].split('|')[0]}|{CO.tonnage(c)}")
        self.assertEqual(CO.tonnage(c), 0)
        self.assertLess(c.credits, 20000, "acheter et revendre sur place ne rapporte rien")

    def test_les_marchandises_pesent_et_se_chargent_a_quai(self):
        c = self.c
        avant = c.charge()
        CO.soute(c)["eau"] = 10
        self.assertAlmostEqual(c.charge() - avant, 10)
        self.assertTrue(next(y for y in CO.sujets(c, "port:Mars") if y["cle"] == "vendre")["refus"])

    @forcer(0)
    def test_un_port_ferme_s_ouvre_par_la_parole(self):
        c = self.c
        A.changer(c, "service", "Mars")
        c.relations["Vénus"] = A.RANCUNE - 5
        self.assertTrue(A.refuse(c, "Vénus"))
        CO.pretexter(c, "avarie")
        CO._demasquer, garde = lambda *a: None, CO._demasquer
        try:
            CO.parler(c, "port:Vénus", "accostage", "demander")
        finally:
            CO._demasquer = garde
        self.assertFalse(A.refuse(c, "Vénus"))

    def test_un_detenu_se_livre_ou_se_libere(self):
        c = self.c
        o = c.societe["pouvoir"]["ONU"]
        for quoi in ("rendre", "liberer"):
            d = CO.ecrouer(c, "un pirate", o if quoi == "rendre" else c.societe["pouvoir"]["Mars"], 500, de=CO._trouver(c, "port:Terre"))
            avant = c.credits
            F.etat(c)["paroles"].clear()
            CO.parler(c, "port:Terre", "remettre_detenus", f"{quoi}|{d['id']}")
            self.assertEqual(c.credits - avant, 500 if quoi == "rendre" else 0)
        self.assertEqual(F.etat(c)["detenus"], [])
        self.assertEqual([f["sorte"] for f in F.etat(c)["fautes"]], ["trahison"])

    @forcer(0)
    def test_un_discours_se_sent_dans_la_region(self):
        c = self.c
        avant = c.societe["peuples"]["Terre"]["information"]
        CO.parler(c, "port:Terre", "discours", "verite")
        self.assertGreater(c.societe["peuples"]["Terre"]["information"], avant)
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Terre", "discours", "verite")

    def test_un_garant_n_a_pas_de_pretexte(self):
        with self.assertRaises(Interdit):
            CO.pretexter(self.c, "marchand")


class DoubleJeu(unittest.TestCase):
    def setUp(self):
        self.c = Carriere(4)
        A.changer(self.c, "corsaire", "Mars")
        self.c.relations["Lune"] = A.RANCUNE - 5

    def test_seulement_de_loin_et_sous_un_pretexte(self):
        c = self.c
        self.assertTrue(all(y["refus"] for y in CO.sujets(c, "port:Lune")))
        CO.pretexter(c, "marchand")
        libre = [y["cle"] for y in CO.sujets(c, "port:Lune") if not y["refus"]]
        proche = next(x for x in CO.interlocuteurs(c) if x["id"] == "port:Lune")["delai_min"] <= 0
        self.assertEqual(bool(libre), not proche)

    @forcer(0)
    def test_perce_a_jour(self):
        c = self.c
        CO.pretexter(c, "hopital")
        avant = c.relations["Lune"]
        x = {"id": "port:Lune", "nom": "l'autorité du port, Lune", "genre": "port", "org": c.societe["pouvoir"]["Lune"], "delai_min": 1}
        self.assertTrue(CO._demasquer(c, x))
        self.assertIsNone(F.etat(c)["pretexte"])
        self.assertLess(c.relations["Lune"], avant)
        self.assertEqual(F.apprises(c)[0]["sorte"], "usurpation")

    def test_le_meme_mensonge_s_use(self):
        c = self.c
        CO.pretexter(c, "avarie")
        avant = CO.risque_pretexte(c)
        F.etat(c)["usage"] = 5
        self.assertGreater(CO.risque_pretexte(c), avant)


class AvantLAssaut(unittest.TestCase):
    def setUp(self):
        c = self.c = Carriere(4)
        etape = {"texte": "Une porte, et quelqu'un derrière.", "force": 2, "choix": [{"texte": "Entrer", "suite": "On entre.", "combat": "abordage", "effets": {"choc": 400}}]}
        c.mission = {"contenu": {"id": "essai", "type": "otages", "de": "Terre", "vers": "Mars", "client": c.societe["pouvoir"]["ONU"], "etapes": [etape]}, "etape": -1, "duree": 20, "jours": 5}

    def test_l_adversaire_et_l_equipage_se_parlent(self):
        self.assertEqual([x["id"] for x in CO.interlocuteurs(self.c)][:2], ["adversaire", "bord"])

    @forcer(0)
    def test_une_parole_juste_rend_l_assaut_moins_dur(self):
        for qui, cle, choix in (("adversaire", "otages", "ecouter"), ("adversaire", "reddition", "honneur"), ("bord", "abordage", "verite")):
            with self.subTest(cle):
                c = deepcopy(self.c)
                CO.parler(c, qui, cle, choix)
                self.assertLess(c.mission["contenu"]["etapes"][0]["choix"][0]["effets"]["choc"], 400)

    @forcer(99)
    def test_une_parole_fausse_le_rend_pire(self):
        CO.parler(self.c, "adversaire", "otages", "ecouter")
        self.assertEqual(self.c.mission["contenu"]["etapes"][0]["force"], 3)


if __name__ == "__main__":
    unittest.main()
