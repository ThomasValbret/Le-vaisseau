"""Une consultation du monde ne simule pas un échange avec le commandement."""
from copy import deepcopy
import unittest

from chantier import horloge, interface, personnes, temoignages
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu


class LecturesMonde(unittest.TestCase):
    def test_panneau_et_consultation_locale_sans_reception(self):
        jeu = Jeu(graine="parole")
        c = jeu.c
        jeu._ecrire("Message de veille.")
        avant = deepcopy(c.vie["journal_recu"])
        date = horloge.instant(c)
        for ligne in ("organisations", "organisations Terre", "personnalites", "depeches",
                      "evenements", "recherche", "nouvelles", "monde", "flux", "carte",
                      "habitats", "factions", "trafic", "populations", "politiques", "ondes"):
            with self.subTest(ligne=ligne):
                _, texte, _ = interface.executer(c, ligne)
                self.assertTrue(texte.strip())
                jeu._ligne({"ligne": ligne})
                self.assertEqual(jeu.console[-1], texte.strip("\n"))
                self.assertEqual(horloge.instant(c), date)
                self.assertEqual(len(c.vie["journal_recu"]), len(avant))
                self.assertEqual(c.vie["journal_recu"], avant)
        # L'action suivante garde sa trace. Le mode de lecture n'est pas persistant.
        jeu._ligne({"ligne": "partir"})
        self.assertIsNotNone(c.mission)
        self.assertGreater(len(c.vie["journal_recu"]), len(avant))
        self.assertEqual(c.vie["journal_recu"][-1]["texte"], jeu.console[-1])

    def test_confidence_existante_garde_date_et_destinataire(self):
        # Sur cette graine Lin accepte de parler de son parcours.
        jeu = Jeu(carriere=Carriere(10))
        c = jeu.c
        texte = personnes.decouvrir(c, "Lin", "parcours")
        docs = deepcopy(temoignages.documents_prives(c, "confidences"))
        self.assertEqual(len(docs), 1)
        notices = deepcopy(temoignages.notices_recues(c))
        for commande in ("confidences", "confidences 1", "archives confidences 1"):
            jeu._ligne({"ligne": commande})
            self.assertIn(texte, jeu.console[-1])
            self.assertIn(str(docs[0]["date"]) + " s", jeu.console[-1])
            self.assertEqual(temoignages.documents_prives(c, "confidences"), docs)
            self.assertEqual(temoignages.notices_recues(c), notices)

    def test_organisations_en_vol_par_le_controleur(self):
        jeu = Jeu(graine="parole")
        jeu._ligne({"ligne": "partir"})
        avant = jeu.etat()
        recus = deepcopy(jeu.c.vie["journal_recu"])
        for _ in range(2):
            vue = jeu.agir({"type": "ligne", "ligne": "organisations"})
            self.assertIsNone(vue["refus"])
            self.assertTrue(vue["console"][-1].strip())
            self.assertEqual(vue["console"][-1], interface.executer(jeu.c, "organisations")[1].strip("\n"))
            self.assertEqual(vue["instant"], avant["instant"])
            self.assertEqual(vue["journal"], avant["journal"])
            self.assertEqual(jeu.c.vie["journal_recu"], recus)


if __name__ == "__main__":
    unittest.main()
