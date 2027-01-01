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


    def test_constat_ne_parvient_au_capitaine_que_par_le_rapport(self):
        from vaisseau.jeu import Jeu
        from chantier import cameras as CAM, quarts as Q
        from chantier.vaisseau import Interdit
        from technologies.catalogue import TECHNOS
        j = Jeu(graine="parole")
        c = j.c
        case, t = machine(c, "capteur")
        nom = next(iter(c.equipage))
        k = next(k for k, f in TECHNOS.items() if f.cible == "capteur" and f.installation == "logiciel")
        c.vaisseau.retoucher(case, modification("mise_a_jour", {}, "", c.jour, techno=k, copie="Terre"))
        with patch.object(IV, "PIEGEES", 100), patch.object(IV.PE, "aptitude", return_value=1.0):
            texte = IV.finir(c, nom, "inspecter", case)
        j._ligne({"ligne": "archives machines"})
        self.assertNotIn(texte, str(j.console))
        with patch.object(Q, "canal", return_value=("injoignable", None)):
            with self.assertRaises(Interdit):
                CAM.transmettre_rapport(c, nom, "machines")
        self.assertEqual(TEM.rapports_recus(c, "machines"), [])
        c.vie["quarts"]["gens"][nom]["case"] = list(c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"])
        CAM.transmettre_rapport(c, nom, "machines")
        rapport = TEM.rapports_recus(c, "machines")[0]
        self.assertEqual(rapport["inspections"], TEM.inspections_connues(c, nom))
        j._ligne({"ligne": "archives machines 1"})
        self.assertIn(texte, str(j.console))
        self.assertEqual(TEM.inspections_connues(c, c.capitaine["nom"]), [])
        self.assertIn(texte, str(CAM.rapport_bord(c, "machines")["inspections"]))
        t["modifs"].clear()
        self.assertEqual(TEM.rapports_recus(c, "machines")[0], rapport)


if __name__ == "__main__":
    unittest.main()
