"""K0 — les traces existantes d'une machine ne deviennent pas du savoir gratuit."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import interventions as IV, temoignages as TEM, horloge as HOR
from chantier.carriere import Carriere
from fiches.fiche import modification
from tests.test_interventions import machine


class TracesInspection(unittest.TestCase):
    def test_constat_du_travailleur_pas_un_rapport_du_capitaine(self):
        c = Carriere("parole")
        case, t = machine(c, "capteur")
        nom = next(iter(c.equipage))
        c.vaisseau.retoucher(case, modification("mise_a_jour", {}, "", c.jour,
                                               techno="trace_essai", copie="Terre"))
        self.assertEqual(TEM.inspections_connues(c, nom), [])
        with patch.object(IV, "PIEGEES", 100), patch.object(IV.PE, "aptitude", return_value=1.0):
            self.assertEqual(IV.portes(c.graine, [t]), 1)
            texte = IV.finir(c, nom, "inspecter", case)
            self.assertEqual(IV.portes(c.graine, [t]), 0)
        self.assertIn("fermé une porte", texte)
        docs = TEM.inspections_connues(c, nom)
        self.assertEqual(docs[-1]["date"], HOR.instant(c))
        self.assertEqual(docs[-1]["donnees"]["case"], list(case))
        self.assertEqual(docs[-1]["donnees"]["texte"], texte)
        self.assertEqual(TEM.inspections_connues(c, c.capitaine["nom"]), [])
        self.assertEqual(TEM.rapports_recus(c, "machines"), [])
        avant = deepcopy(c.vie)
        TEM.inspections_connues(c, nom)
        self.assertEqual(c.vie, avant)
        # Le constat décrit une ancienne inspection, pas le composant vivant.
        t["modifs"].clear()
        self.assertEqual(TEM.inspections_connues(c, nom), docs)
        d = Carriere.importer(c.exporter())
        self.assertEqual(TEM.inspections_connues(d, nom), docs)


if __name__ == "__main__":
    unittest.main()
