"""Les classements de carrière ne sont pas ceux du simulateur autonome."""
from copy import deepcopy
import json
import unittest

from chantier import horloge, identifiants, interface, receptions_evenements, temoignages as T
from chantier.carriere import Carriere
from societe import catalogue, ecrans, origines, reseau


def lire(c, ligne):
    return interface.executer(c, ligne)[1]


def mesurer(c, nom, identite, libelle, *, aspect="organisation", fin=None, **valeurs):
    donnees = {"id": identite, **valeurs}
    return T.observer(c, identifiants.personne(c, nom), identite, aspect, libelle=libelle,
                      signal=donnees, perception=donnees, interpretation=donnees,
                      certitude=.8, fondement="audience du port", perime_a=fin)


class Indicateurs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.depart = json.dumps(Carriere("parole").exporter())

    def setUp(self):
        self.c = Carriere.importer(json.loads(self.depart))

    def test_le_monde_peut_changer_sans_informer_le_bord(self):
        c = self.c
        commandes = ("monde", "organisations", "organisations mars", "organisation premiers")
        avant = c.exporter()
        ecrans_avant = [lire(c, ligne) for ligne in commandes]
        self.assertEqual(c.exporter(), avant)
        self.assertIn("inconnus", ecrans_avant[0])
        self.assertIn("Aucune organisation", ecrans_avant[-1])
        s = c.societe
        m = c.monde
        autonome = ecrans.organisations(s, "Mars")
        m["factions"]["Mars"].update(chef="Nom non reçu", soutien=7, credit=9, reserve=8)
        m["embargos"] = {"Mars": True}
        for o in s["presentes"]["Mars"]:
            s["orgs"][o]["influence"] = 1
        self.assertNotEqual(ecrans.organisations(s, "Mars"), autonome)
        self.assertEqual([lire(c, ligne) for ligne in commandes], ecrans_avant)

    def test_reception_personnelle_a_date_et_releve(self):
        c = self.c
        ref = mesurer(c, "Awa", "Mars", "Mars", aspect="indicateurs_politiques", reserve=734)
        t = T.decider_transmission(c, ref, identifiants.personne(c, "Awa"),
                                   identifiants.personne(c), source="Awa", canal="liaison")
        T.emettre(c, t, 0)
        self.assertNotIn("réserves 734", lire(c, "monde"))
        T.clore_transmission(c, t, recue=True)
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        rendu = lire(c, "monde")
        self.assertIn("réserves 734", rendu)
        self.assertIn("Awa (liaison)", rendu)
        self.assertIn(f"reçu à {horloge.instant_du_pas(c)} s", rendu)
        c.succeder("Maud", "relève")
        self.assertNotIn("réserves 734", lire(c, "monde"))

    def test_classement_observe_sans_perime_ni_contredit(self):
        c = self.c
        for o, nom, valeur in (("x", "Alpha", 25), ("y", "Bêta", 64),
                               ("z", "Gamma", 81), ("z", "Gamma", 93)):
            mesurer(c, None, o, nom, lieu="Mars", influence=valeur)
        mesurer(c, None, "w", "Delta", lieu="Mars", influence=99, fin=horloge.instant_du_pas(c) + 1)
        c.passer(1)
        avant = c.exporter()
        liste = lire(c, "organisations mars")
        self.assertLess(liste.index("Bêta"), liste.index("Alpha"))
        self.assertIn("Sans classement · Gamma", liste)
        self.assertIn("Sans classement · Delta", liste)
        self.assertIn("périmé", liste)
        fiche = lire(c, "organisation gamma")
        self.assertEqual(fiche.count("contredit"), 2)
        self.assertNotIn("Alpha", lire(c, "organisations Terre"))
        self.assertEqual(c.exporter(), avant)

    def test_une_source_h1_recue_ne_donne_pas_le_classement(self):
        c = self.c
        acte = origines.contextes(c.societe, c.monde, debut=136, fin=136, habitat="h248")[0]
        self.assertNotIn(acte["texte"], lire(c, "organisations"))
        nouvelle, = [n for n in c.societe["nouvelles"] if n["fait"] == acte["fait"]]
        lieu = catalogue.org(c.societe, acte["institutions"][0]).lieu
        self.assertNotIn("Source des nouvelles", lire(c, "organisations"))
        entendues = reseau._a_bord(c.societe, c.monde, lieu)
        self.assertTrue(any(n is nouvelle for n, _ in entendues))
        receptions_evenements.attester_reception(c, nouvelle, lieu)
        source = nouvelle["recues"][reseau.BORD][3]
        liste = lire(c, "organisations")
        self.assertIn(f"Source des nouvelles · {source}", liste)
        self.assertIn("Influence inconnue", liste)
        self.assertIn(acte["texte"], lire(c, "evenements"))
        self.assertEqual(lire(Carriere.importer(c.exporter()), "organisations"), liste)

    def test_reponse_privee_sans_opinion_ni_transfert_a_la_releve(self):
        c = self.c
        T.recevoir_document_prive(c, "radio", "org:test", "reponse", "Contenu privé", "Atelier test", "radio")
        avant = deepcopy(c.exporter())
        rendu = lire(c, "organisation test")
        self.assertIn("Atelier test", rendu)
        self.assertNotIn("Contenu privé", rendu)
        self.assertNotIn("influence", rendu)
        self.assertEqual(c.exporter(), avant)
        c.succeder("Maud", "relève")
        self.assertNotIn("Atelier test", lire(c, "organisations"))
