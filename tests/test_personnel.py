import json
import unittest
from collections import Counter
from unittest import mock

from technologies.catalogue import TECHNOS

from chantier import contenu as C
from chantier import personnel as P
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit


def riche(graine="parole", somme=5000):
    c = Carriere(graine)
    c.capitaine["epargne"] = somme
    c.credits = 10**6
    return c


def partout():
    """Toutes les cliniques posent tout : pour tester les règles sans dépendre de l'offre d'un port."""
    return mock.patch.object(P.S, "en_vente", return_value=True)


class Contenu(unittest.TestCase):
    def test_references(self):
        for k, i in P.IMPLANTS.items():
            self.assertEqual(TECHNOS[k].domaine, "corps")
            self.assertIn(i.get("apres"), {None, *P.IMPLANTS})
        self.assertIn(P.RETRAIT, TECHNOS)
        for table in (P.OBJETS, P.IMPLANTS, P.FORMATIONS):
            for x in table.values():
                self.assertLessEqual(set(x.get("effets", {})), set(P.LIBELLES))
                self.assertLessEqual(set(x.get("lieux", ())), set(C.LIEUX))
                self.assertIn(x.get("techno"), {None, *TECHNOS})
        self.assertEqual({o["place"] for o in P.OBJETS.values()}, set(P.PLACES))
        self.assertEqual(set(P.LOYERS), set(C.LIEUX))
        self.assertEqual(set(P.JUGEMENTS), set(C.FACTIONS))

    def test_une_clinique_au_moins_des_le_depart(self):
        for graine in range(8):
            c = Carriere(graine)
            self.assertTrue(any(P.S.en_vente(c.bord, k, l) for k in P.IMPLANTS for l in C.LIEUX))


class Materiel(unittest.TestCase):
    def test_acheter_equiper_et_ressentir(self):
        c = riche()
        caisse, quart = c.credits, P.quart(c)
        P.acheter(c, "montre")
        self.assertEqual((c.credits, c.capitaine["epargne"]), (caisse, 5000 - 15))
        self.assertEqual(P.quart(c), quart + 1)
        P.acheter(c, "carnet")  # même poche : la montre va au coffre
        self.assertEqual([o["id"] for o in c.perso["coffre"]], ["montre"])
        P.prendre(c, "montre", "Maud")
        self.assertEqual(c.perso["coffre"], [])
        self.assertEqual(P.vie(c.equipage["Maud"])["objets"]["poche"]["id"], "montre")

    def test_refus(self):
        c = riche(somme=10)
        for id_ in ("scaphandre_mineur", "montre", "rien"):
            with self.subTest(id_), self.assertRaises(Interdit):
                P.acheter(c, id_)
        self.assertEqual(c.capitaine["epargne"], 10)

    def test_un_cadeau_touche_mais_pas_deux_de_suite(self):
        c = riche()
        avant = c.equipage["Jun"]["confiance"]
        P.acheter(c, "trousse_outils", "Jun")
        apres = c.equipage["Jun"]["confiance"]
        P.acheter(c, "liseuse", "Jun")
        self.assertGreater(apres, avant)
        self.assertEqual(c.equipage["Jun"]["confiance"], apres)
        self.assertGreater(P.rendement(c.equipage["Jun"]), 1)


class Corps(unittest.TestCase):
    def test_une_memoire_assistee_ne_temoigne_plus(self):
        c = riche()
        self.assertEqual(P.parole(c, c.capitaine), 100)
        with partout():
            with self.assertRaises(Interdit):
                P.implanter(c, "memoire_assistee")  # il faut d'abord l'implant cortical
            P.implanter(c, "implant_cortical")
            P.implanter(c, "memoire_assistee")
        self.assertLess(P.parole(c, c.capitaine), 50)
        self.assertGreater(P.effet(c.capitaine, "etude"), 50)
        part, texte = P.temoignage(c)
        self.assertEqual(part, 1)
        self.assertIn("témoigne à votre place", texte)
        for f in c.equipage.values():
            P.vie(f)["traces"] = 60
        self.assertLess(P.temoignage(c)[0], 1)

    def test_retirer_laisse_un_doute(self):
        c = riche()
        with partout():
            P.implanter(c, "implant_cortical")
            P.implanter(c, "memoire_assistee")
            with self.assertRaises(Interdit):
                P.retirer(c, "implant_cortical")
            P.retirer(c, "memoire_assistee")
            P.retirer(c, "implant_cortical")
        self.assertTrue(80 <= P.parole(c, c.capitaine) < 100)

    def test_chacun_peut_refuser(self):
        c = riche()
        contre = next(n for n in c.equipage if P.avis(c, n) < 0)
        pour = next(n for n in c.equipage if P.avis(c, n) > 0)
        c.equipage[contre]["confiance"] = 1000
        epargne = c.capitaine["epargne"]
        with partout():
            with self.assertRaises(Interdit):
                P.implanter(c, "interfaces_peau", contre)
            self.assertEqual(c.capitaine["epargne"], epargne)
            P.implanter(c, "interface_nerveuse", pour)
        self.assertGreater(c.equipage[pour]["repos"], c.jour)

    def test_une_prothese_rend_la_main(self):
        c = riche()
        with partout():
            with self.assertRaises(Interdit):
                P.implanter(c, "protheses", "Jun")
            P.vie(c.equipage["Jun"])["sequelle"] = True
            self.assertLess(P.rendement(c.equipage["Jun"]), 1)
            P.implanter(c, "protheses", "Jun")
        self.assertEqual(P.rendement(c.equipage["Jun"]), 1)

    def test_entretien_impaye(self):
        c = riche()
        with partout():
            P.implanter(c, "implant_cortical")
        parole = P.parole(c, c.capitaine)
        c.capitaine["epargne"] = 0
        P.mois(c)
        self.assertEqual(P.effet(c.capitaine, "etude"), 0)
        self.assertEqual(P.parole(c, c.capitaine), parole)
        c.capitaine["epargne"] = 50
        P.mois(c)
        self.assertGreater(P.effet(c.capitaine, "etude"), 0)


class Logement(unittest.TestCase):
    def test_acheter_recevoir_vendre(self):
        c = riche()
        prix = P.loger(c, "appartement")
        self.assertEqual(c.capitaine["epargne"], 5000 - prix)
        triste = min(c.equipage, key=lambda n: (c.equipage[n]["confiance"], n))
        avant, rel = c.equipage[triste]["confiance"], c.relations["ONU"]
        P._rentrer(c)
        self.assertGreater(c.equipage[triste]["confiance"], avant)
        self.assertEqual(c.relations["ONU"], rel + 1)
        with self.assertRaises(Interdit):
            P.loger(c, "maison")
        self.assertLess(P.rendre(c), prix)

    def test_un_embargo_fait_chuter_les_prix(self):
        c = riche()
        avant = P.prix_logement(c, "maison", "Mars")
        c.monde["embargos"]["Mars"] = 0
        self.assertLess(P.prix_logement(c, "maison", "Mars"), avant)

    def test_trois_mois_impayes(self):
        c = riche()
        P.loger(c, "chambre")
        c.capitaine["epargne"] = 0
        for _ in range(P.IMPAYES):
            self.assertTrue(P.vie(c.capitaine)["foyer"])
            P.mois(c)
        self.assertIsNone(P.vie(c.capitaine)["foyer"])


class Etudes(unittest.TestCase):
    def setUp(self):
        self.c = riche()
        self.c.acte = 4  # les missions écrites ne retiennent plus personne

    def test_partir_libere_le_poste_et_oblige_a_recruter(self):
        c = self.c
        P.former(c, "brevet", "place", "Maud")
        self.assertNotIn("Maud", c.equipage)
        self.assertNotIn("machines", c.postes)
        self.assertTrue(any("Place à pourvoir" in p for p in c.empechements()))
        c.recruter("machines", 1)
        self.assertFalse(any("Place à pourvoir" in p for p in c.empechements()))
        with mock.patch.object(c.vaisseau, "somme", return_value=c.personnes()), self.assertRaises(Interdit):
            P.rappeler(c, "Maud")  # la place est prise : il faut un couchage de plus

    def test_revenir_diplome_avec_son_savoir(self):
        c = self.c
        avant = c.equipage["Maud"]["competence"]
        savoirs = {k for k, q in c.bord.detenteurs.items() if "Maud" in q}
        P.former(c, "brevet", "place", "Maud")
        c.passer(P.FORMATIONS["brevet"]["jours"])
        self.assertTrue(c.perso["absents"]["Maud"]["fini"])
        P.rappeler(c, "maud")
        self.assertGreater(c.equipage["Maud"]["competence"], avant)
        self.assertEqual({k for k, q in c.bord.detenteurs.items() if "Maud" in q}, savoirs)
        self.assertEqual(P.empechements(c), [])

    def test_attendre_trop_longtemps(self):
        c = self.c
        P.former(c, "brevet", "place", "Maud")
        c.jour += P.FORMATIONS["brevet"]["jours"]
        P.journee(c)
        c.jour += P.ATTENTE
        P.journee(c)
        self.assertEqual(c.perso["absents"], {})

    def test_a_distance_on_garde_son_poste_mais_on_travaille_moins(self):
        c = self.c
        P.former(c, "brevet", "distance", "Maud")
        self.assertEqual(c.postes["machines"], "Maud")
        self.assertLess(P.rendement(c.equipage["Maud"]), 1)
        c.passer(10)
        self.assertEqual(P.vie(c.equipage["Maud"])["etude"]["faits"], 10 * P.A_DISTANCE)
        with self.assertRaises(Interdit):
            P.former(c, "chantier_naval", "distance", "Idriss")

    def test_le_capitaine_etudie_sans_quitter_son_vaisseau(self):
        c = self.c
        P.former(c, "commandement", "place")
        capacite = c.encadrement()[0]
        c.passer(P.FORMATIONS["commandement"]["jours"])
        self.assertEqual(c.encadrement()[0], capacite + 5)
        self.assertLess(c.relations["ONU"], 10)  # l'ONU s'impatiente

    def test_les_missions_retiennent_leurs_personnages(self):
        c = self.c
        c.acte = 0
        with self.assertRaises(Interdit):
            P.former(c, "brevet", "place", "Jun")
        self.assertTrue(P.retenu(c, "Tomas"))

    def test_une_demande_devient_un_choix(self):
        c = self.c
        etape = P.affaire(c, {"type": "etudes", "noms": ["Maud"], "formation": "brevet"})
        self.assertEqual(len(etape["choix"]), 3)
        P.appliquer(c, etape["choix"][0]["effets"])
        c.equipage["Maud"]["epargne"] = 100
        P.escale(c)
        self.assertIn("Maud", c.perso["absents"])


class Succession(unittest.TestCase):
    def ancien(self, c):
        """Le capitaine meurt, Solène prend sa place."""
        ancien = c.capitaine
        fiche = c.equipage["Solène"]
        c._quitter("Solène")
        c.capitaine = {**fiche, "nom": "Solène"}
        return ancien

    def test_avec_testament(self):
        c = riche(somme=1000)
        P.loger(c, "appartement")
        P.acheter(c, "montre")
        reste = c.capitaine["epargne"]
        P.tester(c, "Solène")
        deja = c.equipage["Solène"]["epargne"]
        self.assertEqual(P.succession(c, self.ancien(c)), "Solène")
        self.assertEqual(c.capitaine["epargne"], deja + round(reste * 0.7))
        self.assertEqual(P.vie(c.capitaine)["foyer"]["type"], "appartement")
        self.assertIn("a appartenu à", c.perso["coffre"][0]["histoire"][-1])

    def test_sans_testament_les_objets_restent(self):
        c = riche()
        P.acheter(c, "montre")
        deja = c.equipage["Solène"]["epargne"]
        self.assertIsNone(P.succession(c, self.ancien(c)))
        self.assertEqual(c.capitaine["epargne"], deja)
        self.assertEqual(len(c.perso["coffre"]), 1)

    def test_le_nouveau_capitaine_garde_son_corps(self):
        c = riche()
        with partout():
            P._poser_implant(c, "Solène", c.equipage["Solène"], "implant_cortical")
        P.succession(c, self.ancien(c))
        self.assertLess(P.parole(c, c.capitaine), 100)


class Partie(unittest.TestCase):
    def test_sauvegarde(self):
        c = riche()
        c.acte = 4
        P.acheter(c, "montre")
        P.loger(c, "appartement")
        P.former(c, "brevet", "place", "Maud")
        d = json.loads(json.dumps(c.exporter()))
        self.assertEqual(Carriere.importer(d).exporter(), d)

    def test_l_equipage_vit_sa_vie(self):
        faits = Counter()
        for graine in range(6):
            c = riche(graine)
            for f in c.equipage.values():
                f["epargne"] = 400
            for _ in range(40):
                c.jour += 20
                P.escale(c)
            faits.update(m for _, t in c.journal for m in ("achète enfin", "revient du port", "se fait poser", "aux siens") if m in t)
            faits["études"] += sum(a["type"] == "etudes" for a in c.vie["affaires"])
        self.assertEqual(len(faits), 5, faits)

    def test_commandes(self):
        c = riche()
        for ligne in ("perso", "perso Maud", "boutique", "acheter montre", "acheter trousse_outils Jun", "coffre", "clinique", "logements", "loger chambre", "rendre",
                      "formations", "former commandement distance", "absents", "testament Maud", "testament", "aide"):
            c, texte, _ = executer(c, ligne)
            self.assertTrue(texte and "inconnue. Tapez" not in texte and "Il manque" not in texte, ligne)
        for ligne in ("acheter", "acheter rien", "implanter rien", "loger rien", "former", "former brevet", "former rien place", "rappeler X", "prendre montre",
                      "retirer_implant rien", "perso X", "testament X"):
            avant = c.exporter()
            c, texte, _ = executer(c, ligne)
            self.assertTrue(texte)
            self.assertEqual(c.exporter()["capitaine"]["epargne"], avant["capitaine"]["epargne"], ligne)


if __name__ == "__main__":
    unittest.main()
