"""Les vues natives lisent la carrière réelle, sans ajouter un second monde."""
import unittest
from copy import deepcopy

from chantier import histoire as H
from societe import reseau as SO
from vaisseau.carte3d import carte, point
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class VuesCarriere(unittest.TestCase):
    def voyage(self):
        jeu = Jeu(accueil=True)
        etat = jeu.agir({"type": "partie", "faire": "scenario",
                         "scenario": "voyage", "graine": "parole"})
        self.assertIsNone(etat["refus"])
        return PartieHybride(jeu.c, jeu=jeu)

    def test_notre_position_en_voyage_vient_de_la_carte_canonique(self):
        partie = self.voyage()
        attendu = partie.jeu.carte_connue()
        vue = carte(partie)
        self.assertIsNotNone(vue["bord"])
        self.assertEqual(point(vue["bord"]), point(attendu["bord"]))
        self.assertEqual(vue["bord"]["trace"], attendu["bord"]["trace"])
        self.assertEqual(vue["bord"]["id"], "bord")
        self.assertEqual(vue["bord"]["nom"], "Notre vaisseau")
        self.assertEqual(vue["bord"]["portee"], attendu["bord"]["portee"])

    def test_les_contacts_et_habitats_restent_ceux_connus_du_capitaine(self):
        partie = self.voyage()
        attendu = partie.jeu.carte_connue()
        vue = carte(partie)
        self.assertEqual(vue["navires"], attendu["navires"])
        self.assertEqual(vue["habitats"], attendu["habitats"])
        self.assertEqual(vue["astres"], attendu["astres"])
        self.assertEqual([x["id"] for x in vue["ports"]],
                         ["port:" + x["nom"] for x in attendu["ports"]])

    def test_projection_sans_contacts_futurs_ni_avancement_du_monde(self):
        partie = self.voyage()
        avant = deepcopy(partie.c.exporter())
        attendu = partie.jeu.carte_connue(5)
        vue = carte(partie, 5)
        self.assertEqual(vue["projection"], 5)
        self.assertTrue(vue["bord"]["projection"])
        self.assertEqual(point(vue["bord"]), point(attendu["bord"]))
        self.assertEqual(vue["navires"], [])
        self.assertEqual(partie.c.exporter(), avant)

    def test_position_a_quai_et_coordonnees_des_ports(self):
        partie = PartieHybride.nouvelle("parole")
        attendu = partie.jeu.carte_connue()
        vue = carte(partie)
        self.assertEqual(point(vue["bord"]), point(attendu["bord"]))
        self.assertEqual([point(x) for x in vue["ports"]],
                         [point(x) for x in attendu["ports"]])

    def test_depeches_structurees_recues_pas_journal_ni_verite_cachee(self):
        partie = PartieHybride.nouvelle("parole")
        c = partie.c
        c.noter("JOURNAL LOCAL NON TRANSMIS COMME DEPECHE")
        SO._publier(c.societe, c.monde, "DEPECHE NON RECUE", (), type_="annonce")
        recue = SO._publier(c.societe, c.monde, "DEPECHE RECUE", (), type_="annonce")
        SO._recevoir(c.societe, c.monde, recue, SO.BORD, 73, SO.EXACTE, "Source de test")
        avant = deepcopy(c.exporter())
        attendu = [{"date": H.date(mois), "texte": texte, "fiabilite": fiab, "source": source}
                   for mois, texte, fiab, source in SO.entendues(c.societe, c.monde)]
        nouvelles = partie.nouvelles_monde()
        self.assertEqual(nouvelles, attendu)
        # Le format réellement consommé par le dialogue Qt ne lève plus TypeError.
        rendu = "\n\n".join(f"{n['date']} — {n['texte']}\nSource : {n['source']} · fiabilité {n['fiabilite']}"
                            for n in nouvelles[:40])
        self.assertIn("DEPECHE RECUE", rendu)
        self.assertNotIn("DEPECHE NON RECUE", rendu)
        self.assertNotIn("JOURNAL LOCAL", rendu)
        self.assertIn("Source de test", rendu)
        self.assertEqual(c.exporter(), avant)

    def test_duree_de_projection_invalide_refusee_avant_lecture(self):
        partie = PartieHybride.nouvelle("parole")
        for duree in (-1, 4001, float("nan"), "5"):
            with self.subTest(duree=duree), self.assertRaises(ValueError):
                carte(partie, duree)
