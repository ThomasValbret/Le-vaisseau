import json
import re
import unittest

from chantier import allegeance as A
from chantier import dossiers as D
from chantier import vie as V
from chantier.carriere import Carriere
from chantier.contenu import SPECIALITES
from chantier.interface import executer


class Dossiers(unittest.TestCase):
    def test_un_dossier_ne_dit_rien_du_caractere(self):
        c = Carriere(3)
        d = c.dossier("Maud")
        self.assertEqual(set(d), {"nom", "age", "origine", "grade", "specialite", "postes", "diplomes", "appreciation", "decouvert", "service", "au_repos", "avis"})
        json.dumps(d)
        c.postes.pop("second", None)
        avant = c.dossier("Maud")
        c.equipage["Maud"]["confiance"] = 0
        c.vie["liens"][V._cle("Maud", "Idriss")] = -90
        self.assertEqual(c.dossier("Maud"), avant)

    def test_aucun_ecran_ne_montre_la_confiance_ni_un_lien_chiffre(self):
        c = Carriere(3)
        for i, n in enumerate(c.equipage):
            c.equipage[n]["confiance"] = 137
        c.vie["liens"][V._cle("Awa", "Jun")] = 77
        for cmd in ("equipage", "liens", "camp", "capitaine", "postes", "vie", "dossier Awa", "dossier"):
            texte = executer(c, cmd)[1]
            self.assertNotIn("confiance", texte, cmd)
            self.assertIsNone(re.search(r"\b(137|13 %|\+?77)\b", texte), (cmd, texte))

    def test_les_notes_suivent_le_niveau_et_ne_bougent_plus(self):
        c = Carriere(5)
        self.assertEqual(set(D.MATIERES), set(SPECIALITES))
        forts, faibles = [], []
        for i in range(30):
            for niveau, liste in ((850, forts), (300, faibles)):
                fiche = D.entree({**c.equipage["Jun"], "competence": niveau, "technique": niveau}, 1)
                n = D.notes(c, f"X{i}", fiche)
                self.assertTrue(all(0 <= x <= 20 for x in n.values()))
                liste.append(D.moyenne(n))
        self.assertGreater(min(forts), sum(faibles) / 30)
        ecole = c.dossier("Jun")["diplomes"][0]
        c.equipage["Jun"]["competence"] = 990
        self.assertEqual(c.dossier("Jun")["diplomes"][0], ecole)
        self.assertIn("Brevet d'officier", c.dossier("Jun")["diplomes"])

    def test_le_second_menage_ses_amis_et_cache_une_mutinerie(self):
        c = Carriere(3)
        c.postes["second"] = "Maud"
        c.equipage["Jun"]["confiance"] = 100
        # Une appréciation est reçue lors d'un entretien, pas calculée
        # lorsque le capitaine ouvre le dossier. Garder les mêmes invariants
        # statistiques sur les avis effectivement transmis.
        self.assertIn("Aucun avis reçu", D.avis(c, "Jun"))
        def dit():
            # Même graine et mêmes dates dans chaque scénario, sans
            # faire reculer l'horloge d'une carrière déjà parcourue.
            copie = Carriere.importer(c.exporter())
            avis = []
            for i in range(20):
                copie.jour = 60 * i + 1
                D.transmettre_avis(copie, "Maud")
                avis.append(D.avis(copie, "Jun"))
            return avis
        self.assertTrue(all("Méfiez" in x or "Quelque chose" in x for x in dit()))
        self.assertGreater(sum("Méfiez" in x for x in dit()), 10)
        c.vie["liens"][V._cle("Maud", "Jun")] = 90
        self.assertLess(sum("Méfiez" in x for x in dit()), 10)
        c.vie["liens"].clear()
        c.equipage["Maud"]["confiance"] = 100
        self.assertFalse(any("Méfiez" in x for x in dit()))

    def test_seul_un_second_loyal_previent_le_capitaine(self):
        c = Carriere(3)
        c.postes["second"] = "Maud"
        for n in c.equipage:
            c.equipage[n]["confiance"] = 100 if n != "Maud" else 900
        self.assertTrue(A.mutins(c)[1])
        self.assertIn("coursives", executer(c, "camp")[1])
        c.equipage["Maud"]["confiance"] = 50
        self.assertNotIn("coursives", executer(c, "camp")[1])

    def test_les_etats_de_service_se_remplissent(self):
        c = Carriere(3)
        c.partir()
        while c.mission:
            if c.etape():
                c.choisir(1)
            else:
                c.passer(1)
        self.assertEqual(c.dossier("Awa")["service"]["missions"], 1)
        self.assertEqual(c.dossier()["service"]["missions"], 1)
        self.assertGreater(c.dossier("Awa")["service"]["jours"], 0)


if __name__ == "__main__":
    unittest.main()
