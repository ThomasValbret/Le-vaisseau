"""K — les connaissances biographiques privées suivent une personne, pas son nom."""
import unittest
from copy import deepcopy
from chantier import passes as PAS, identifiants as IDS
from chantier.carriere import Carriere


class BiographiesIdentites(unittest.TestCase):
    def test_confidence_suit_identite_pas_nom_declare_ni_poste(self):
        c = Carriere("parole")
        sujet, suivant = list(c.equipage)[:2]
        cle = PAS.histoires(c, sujet)[0]
        resume = PAS.HISTOIRES[cle]["resume"]
        ancien, ident = c.capitaine["nom"], IDS.personne(c)
        self.assertTrue(PAS.connaitre(c, sujet, cle, prive=True))
        self.assertIn(cle, c.vie["passes"]["gens"][sujet]["connues_par_id"][ident])
        repris = Carriere.importer(c.exporter())
        self.assertIn(resume, PAS.connues(repris, sujet))
        # Changement de désignation seulement, sans fabriquer une nouvelle personne.
        c.capitaine["nom"] = "Désignation de travail"
        avant = deepcopy(c.vie)
        self.assertIn(resume, PAS.connues(c, sujet))
        self.assertEqual(c.vie, avant)
        c.capitaine["nom"] = ancien
        c.succeder(suivant, "retraite")
        self.assertNotEqual(IDS.personne(c), ident)
        # Homonymie simulée pour le test de projection, pas un changement civil implémenté.
        c.capitaine["nom"] = ancien
        self.assertNotIn(resume, PAS.connues(c, sujet))

    def test_migration_ancienne_sans_recyclage_apres_succession(self):
        c = Carriere("parole")
        sujet, suivant = list(c.equipage)[:2]
        cle = PAS.histoires(c, sujet)[0]
        ancien, ident = c.capitaine["nom"], IDS.personne(c)
        e = c.vie["passes"]["gens"][sujet]
        e["connues_par"] = {ancien: [cle], "Adresse inconnue": [cle]}
        repris = Carriere.importer(c.exporter())
        e = repris.vie["passes"]["gens"][sujet]
        self.assertEqual(e["connues_par_id"][ident], [cle])
        self.assertEqual(e["connues_par_heritees"]["Adresse inconnue"], [cle])
        self.assertNotIn("connues_par", e)
        repris.succeder(suivant, "retraite")
        repris = Carriere.importer(repris.exporter())
        self.assertNotIn(PAS.HISTOIRES[cle]["resume"], PAS.connues(repris, sujet))

    def test_ancienne_adresse_ambigue_non_attribuee(self):
        c = Carriere("parole")
        sujet = next(iter(c.equipage))
        cle = PAS.histoires(c, sujet)[0]
        c.vie["passes"]["gens"][sujet]["connues_par"] = {c.capitaine["nom"]: [cle]}
        c.anciens.append({"nom": c.capitaine["nom"], "jour": c.jour, "cause": "archive ambiguë"})
        PAS.reprendre_identites(c)
        self.assertEqual(PAS.connues(c, sujet), [])
        self.assertIn(cle, c.vie["passes"]["gens"][sujet]["connues_par_heritees"][c.capitaine["nom"]])

    def test_audience_identifiee_ne_suit_pas_un_homonyme(self):
        c = Carriere("parole")
        ancien = c.capitaine["nom"]
        ident = IDS.personne(c)
        c.mission = {"audiences": {"capitaine": ancien, "capitaine_id": ident,
                                    "gens": [{"nom": "Témoin", "dit": "CONFIDENCE"}]}}
        self.assertEqual(len(PAS.audiences_recues(c)), 1)
        c.capitaine["nom"] = "Autre désignation"
        self.assertEqual(len(PAS.audiences_recues(c)), 1)
        c.capitaine["nom"] = ancien
        c.capitaine["personne_id"] = IDS.personne(c, next(iter(c.equipage)))
        self.assertEqual(PAS.audiences_recues(c), [])
        del c.mission["audiences"]["capitaine_id"]
        self.assertEqual(PAS.audiences_recues(c), [])


if __name__ == "__main__":
    unittest.main()
