"""Distinguer ce que le réseau transporte de ce que le titulaire a reçu."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from chantier import communications, histoire, horloge, interface
from chantier import receptions_evenements as REC, temoignages as TEM
from chantier.carriere import Carriere
from societe import ecrans, origines, reseau
from technologies.catalogue import TECHNOS


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def lire(c, ligne):
    return interface.executer(c, ligne)[1]


class VersionsCarriere(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("parole")
        self.s = self.c.societe
        self.m = self.c.monde
        self.source = min(reseau.au(self.s, "Mars"))

    def ecouter(self):
        for nouvelle, _ in reseau._a_bord(self.s, self.m, "Mars"):
            REC.attester_reception(self.c, nouvelle, "Mars")

    def test_h1_contexte_local_puis_reception_sans_remonter_a_la_verite(self):
        accord, cours = origines.contextes(self.s, self.m, debut=136, fin=137, habitat="h248")
        numero = cours["fait"]
        piece, = [n for n in self.s["nouvelles"] if n["fait"] == numero]
        self.assertNotIn(reseau.BORD, piece["recues"])
        for ligne in ("monde", "nouvelles", f"pourquoi {numero}"):
            self.assertNotIn(cours["texte"], lire(self.c, ligne))
        self.assertEqual(lire(self.c, f"pourquoi {numero}"), lire(self.c, "pourquoi 999999"))
        self.ecouter()
        self.assertIn(reseau.BORD, piece["recues"])
        date = horloge.instant(self.c)
        par = piece["recues"][reseau.BORD][3]
        fait = histoire.fait(self.m, numero)
        self.assertIn(accord["fait"], fait["causes"])
        anciennes = [lire(self.c, commande) for commande in ("monde", "nouvelles", f"pourquoi {numero}")]
        for texte in anciennes:
            self.assertIn(cours["texte"], texte)
            self.assertIn(f"{date} s", texte)
            self.assertIn(par, texte)
        self.assertNotIn(accord["texte"], anciennes[-1])  # lien causal jamais transmis
        fait["texte"] = "Détail privé modifié"
        piece["texte"] = "Récit ultérieur en circulation."
        self.assertIn(piece["texte"], ecrans.nouvelles(self.s, self.m))
        r = reprendre(self.c)
        avant = deepcopy(r.exporter())
        for commande, attendu in zip(("monde", "nouvelles", f"pourquoi {numero}"), anciennes):
            self.assertEqual(lire(r, commande), attendu)
        self.assertEqual(r.exporter(), avant)

    def test_une_trace_au_mois_ne_reconstitue_pas_une_piece_supprimee(self):
        self.ecouter()
        self.assertTrue(REC.versions_recues(self.c))
        interne = self.c.vie[TEM.CLE]
        interne["documents"] = [d for d in interne["documents"] if d["fournisseur"] != REC.FOURNISSEUR]
        r = reprendre(self.c)
        avant = deepcopy(r.exporter())
        self.assertTrue(r.societe["bord"])
        for ligne in ("monde", "nouvelles"):
            self.assertIn("Aucune version reçue", lire(r, ligne))
        self.assertFalse(REC.versions_recues(r))
        self.assertEqual(r.exporter(), avant)

    def test_la_piece_personnelle_ne_suit_pas_la_coque_ni_la_releve(self):
        self.ecouter()
        piece = REC.versions_recues(self.c)[0]
        numero = piece["reference"]["fait"]
        secret = "Mon témoignage personnel."
        TEM.recevoir_document_prive(self.c, REC.FOURNISSEUR, piece["reference"], REC.NATURE,
                                    secret, "Lin", "entretien")
        r = reprendre(self.c)
        commandes = ("monde", "nouvelles", f"pourquoi {numero}")
        for commande in commandes:
            self.assertIn(secret, lire(r, commande))
        r.succeder("Tomas", "retraite")
        r = reprendre(r)
        for commande in commandes:
            texte = lire(r, commande)
            self.assertNotIn(secret, texte)
            self.assertIn(piece["contenu"], texte)
        r.vie["coque_bord"] = "autre-coque"
        for commande in commandes:
            self.assertNotIn(piece["contenu"], lire(r, commande))

    def test_dementi_et_renvois_limites_aux_pieces_transmises(self):
        initial = histoire.ajouter(self.m, "catastrophe", "Mars", texte="Un premier récit")
        prive = histoire.ajouter(self.m, "catastrophe", "Mars", texte="Cause cachée")
        fin = histoire.ajouter(self.m, "dementi", "Mars", causes=[initial["id"]], texte="Démenti reçu")
        info = reseau._publier(self.s, self.m, "Un premier récit.", (self.source,), initial["id"],
                               "catastrophe", lieu="Mars")
        self.ecouter()
        avant = lire(self.c, "nouvelles")
        self.assertIn(info["texte"], avant)
        self.assertNotIn("Démenti reçu", avant)
        reseau._publier(self.s, self.m, "Démenti reçu.", (self.source,), fin["id"], "dementi", lieu="Mars")
        self.ecouter()
        fin["causes"] = [prive["id"]]
        self.s["nouvelles"].clear()
        r = reprendre(self.c)
        for commande in ("monde", "nouvelles", f"pourquoi {fin['id']}"):
            texte = lire(r, commande)
            self.assertIn("Démenti reçu.", texte)
            self.assertIn("Un premier récit.", texte)
            self.assertIn("contestée", texte)
            self.assertNotIn("Cause cachée", texte)

    def test_renseignement_de_registre_uniquement_a_la_reponse(self):
        n = reseau._publier(self.s, self.m, "Registre local.", (), None, "catastrophe", lieu="Mars")
        x = {"org": self.source, "lieu": "Mars", "id": "test-registre"}
        with patch.object(communications, "_tirer", return_value=100):
            communications._p_donnees(self.c, x, "demander")
        self.assertNotIn(n["texte"], lire(self.c, "nouvelles"))
        with patch.object(communications, "_tirer", return_value=0):
            communications._p_donnees(self.c, x, "demander")
        r = reprendre(self.c)
        self.assertIn(n["texte"], lire(r, "nouvelles"))
        unique, = [p for p in REC.versions_recues(r) if p["contenu"] == n["texte"]]
        self.assertEqual(unique["provenance"]["source"], self.source)
        self.assertEqual(unique["date_reception"], horloge.instant(self.c))

    def test_annonces_sans_fait_au_pas_reel_du_bord(self):
        for etat in ("visible", "cachée"):
            cle = next(k for k in TECHNOS if self.c.bord.vue(k) == etat)
            reseau._publier(self.s, self.m, f"Annonce {etat}.", (self.source,), None,
                            "technique", lieu="Mars", techno=cle)
        self.c.lieu = "Mars"
        self.c.jour = histoire.MOIS
        with patch.object(reseau, "avancer", side_effect=lambda s, m, _, lieu: reseau._a_bord(s, m, lieu)):
            self.c._un_jour()
        r = reprendre(self.c)
        for ligne in ("monde", "nouvelles"):
            texte = lire(r, ligne)
            self.assertIn("Annonce visible.", texte)
            self.assertNotIn("Annonce cachée.", texte)
        annonce, = [v for v in REC.versions_recues(r) if v["contenu"].startswith("Annonce ")]
        self.assertIsNone(annonce["reference"]["fait"])
        self.assertEqual(annonce["date_reception"], horloge.instant(self.c))

    def test_cycle_et_renvoi_vers_une_piece_non_recue(self):
        a, b, inconnu = [histoire.ajouter(self.m, "catastrophe", "Mars", texte=t)["id"]
                         for t in ("a", "b", "c")]
        for fait, autre in ((a, b), (b, a)):
            reseau._publier(self.s, self.m, f"Pièce {fait}.", (self.source,), fait,
                            "catastrophe", lieu="Mars", causes=[autre, inconnu])
        self.ecouter()
        texte = lire(reprendre(self.c), f"pourquoi {a}")
        for fait in (a, b):
            self.assertEqual(texte.count(f"Pièce {fait}."), 1)
            self.assertIn(f"Cause rapportée · [{fait}]", texte)
        self.assertNotIn(f"[{inconnu}]", texte)

    def test_aucun_plafond_de_recits_transmis(self):
        for i in range(70):
            reseau._publier(self.s, self.m, f"Transmission {i}.", (self.source,), None,
                            "technique", lieu="Mars")
        self.ecouter()
        for ligne in ("monde", "nouvelles"):
            self.assertEqual(lire(self.c, ligne).count("Transmission "), 70)
