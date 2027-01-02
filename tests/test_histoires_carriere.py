"""Le passé du bord appartient à la carrière avant la première journée."""
import unittest
from copy import deepcopy

from chantier import passes, personnel, temoignages
from chantier.carriere import Carriere


def histoires_par_personne(c):
    return {f["personne_id"]: passes.histoires(c, nom) for nom, f in c.equipage.items()}


class HistoiresCarriere(unittest.TestCase):
    def test_le_premier_jour_ne_redistribue_pas_les_histoires(self):
        c = Carriere("parole")
        avant = c.exporter()
        depart = histoires_par_personne(c)
        self.assertEqual(len(depart), len(c.equipage))
        self.assertTrue(all(depart.values()))
        self.assertFalse(any(passes.connues(c, n) for n in c.equipage))
        self.assertEqual(c.exporter(), avant)
        c.passer(1)
        self.assertEqual(histoires_par_personne(c), depart)
        self.assertEqual(histoires_par_personne(Carriere.importer(c.exporter())), depart)

    def test_ancienne_sauvegarde_partielle_garde_dates_et_confidence(self):
        c = Carriere("parole")
        d = c.exporter()
        d["vie"].pop("passes", None)
        ancien = Carriere.importer(d)
        self.assertFalse(any(passes.connues(ancien, n) for n in ancien.equipage))
        nom = "Maud"
        # Une attribution antérieure au tirage collectif a priorité sur lui.
        fixe = {"histoires": ["mariage", "contamination"], "dates": {"mariage": 51},
                "connues": [], "finies": [], "connues_par": {c.capitaine["nom"]: ["mariage"]}}
        d["vie"]["passes"] = {"gens": {nom: deepcopy(fixe)}, "porte": "ouverte",
                              "demandes": [], "promesses": []}
        reprise = Carriere.importer(d)
        depart = histoires_par_personne(reprise)
        # Le contenu reste exact, mais l'adresse historique est archivée
        # et le droit de lecture est désormais lié à la personne.
        attendu = deepcopy(fixe)
        attendu["connues_par_heritees"] = attendu.pop("connues_par")
        attendu["connues_par_id"] = {c.capitaine["personne_id"]: ["mariage"]}
        self.assertEqual(reprise.vie["passes"]["gens"][nom], attendu)
        reprise = Carriere.importer(reprise.exporter())
        self.assertEqual(reprise.vie["passes"]["gens"][nom], attendu)
        self.assertEqual(passes.connues(reprise, nom), [passes.HISTOIRES["mariage"]["resume"]])
        reprise.passer(1)
        self.assertEqual(histoires_par_personne(reprise), depart)
        self.assertEqual(reprise.vie["passes"]["gens"][nom]["dates"], fixe["dates"])
        self.assertEqual(temoignages.documents_prives(reprise, "confidences"), [])
        reprise.succeder("Idriss", "retraite")
        self.assertEqual(passes.connues(Carriere.importer(reprise.exporter()), nom), [])

    def test_une_recrue_ne_modifie_pas_le_passe_du_bord(self):
        c = Carriere("parole")
        depart = histoires_par_personne(c)
        autre = c.embaucher("Maud", c.equipage["Maud"])
        self.assertNotEqual(autre, "Maud")
        self.assertFalse(passes.connues(c, autre))
        apres = histoires_par_personne(c)
        self.assertNotIn(c.equipage[autre]["personne_id"], depart)
        self.assertEqual({k: apres[k] for k in depart}, depart)
        c.passer(1)
        self.assertEqual(histoires_par_personne(c), apres)

    def test_etudes_a_terre_et_reprise_ne_font_pas_oublier_une_confidence(self):
        c = Carriere("parole")
        nom = "Maud"
        identite = c.equipage[nom]["personne_id"]
        histoire = passes.histoires(c, nom)
        passes.connaitre(c, nom, histoire[0], prive=True)
        connu = passes.connues(c, nom)
        personnel.former(c, "secourisme", "place", nom)
        c.passer(1)
        r = Carriere.importer(c.exporter())
        self.assertNotIn(nom, r.equipage)
        personnel.rappeler(r, nom)
        self.assertEqual(r.equipage[nom]["personne_id"], identite)
        self.assertEqual(passes.histoires(r, nom), histoire)
        self.assertEqual(passes.connues(r, nom), connu)
