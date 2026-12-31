"""K0 — les propositions précèdent les décisions et les fautes effectives."""
import unittest
from copy import deepcopy
from chantier import occasions as OC, fautes as F, temoignages as TEM
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.test_occasions import ouverte


class ProvenanceOccasions(unittest.TestCase):
    def faits(self, c, o):
        return [x for x in c.vie[TEM.CLE]["faits"]
                if x["fournisseur"] == "occasions" and x["reference"] == o["id"]]

    def test_decision_et_faute_reliees_a_une_proposition_reelle(self):
        c = Carriere(3)
        o = ouverte(c, ["temoignage_achete", "sceau_prete", "quarantaine"])
        proposition = deepcopy(self.faits(c, o)[0])
        self.assertEqual(proposition["nature"], "proposition")
        self.assertEqual(TEM.documents_prives(c, "occasions"), [])
        avant = deepcopy(c.vie)
        OC.occasions(c)
        with self.assertRaises(Interdit):
            OC.saisir(c, o["id"], 0)
        self.assertEqual(c.vie, avant)
        k = next(i for i, y in enumerate(o["choix"], 1) if "faute" in y)
        OC.saisir(c, o["id"], k)
        faits = self.faits(c, o)
        self.assertEqual(faits[0], proposition)
        self.assertEqual([x["nature"] for x in faits], ["proposition", "decision", "faute_commise"])
        self.assertEqual(faits[-1]["donnees"]["faute"], F.etat(c)["fautes"][-1]["id"])
        self.assertEqual(faits[1]["donnees"]["acteur"], c.capitaine["nom"])
        documents = TEM.documents_prives(c, "occasions")
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["donnees"]["source"], "Interlocuteur de l'occasion")
        self.assertIn(o["choix"][k - 1]["texte"], str(TEM.archives(c, "occasions", 1)))
        repris = Carriere.importer(c.exporter())
        self.assertEqual(self.faits(repris, o), faits)

    def test_refus_sans_faute_ni_mensonge_impose(self):
        c = Carriere(3)
        o = ouverte(c, ["temoignage_achete", "sceau_prete", "quarantaine"])
        k = next(i for i, y in enumerate(o["choix"], 1) if "faute" not in y)
        OC.saisir(c, o["id"], k)
        self.assertEqual([x["nature"] for x in self.faits(c, o)], ["proposition", "decision"])
        self.assertEqual(F.etat(c)["fautes"], [])

    def test_rente_conserve_la_preuve_precedente(self):
        c = Carriere(3)
        OC.saisir(c, ouverte(c, ["rente"])["id"], 1)
        f = F.etat(c)["fautes"][-1]
        avant = deepcopy(f)
        OC.rentes(c)
        versions = [x for x in c.vie[TEM.CLE]["faits"]
                    if x["fournisseur"] == "fautes" and x["reference"] == f["id"]]
        self.assertEqual(versions[0]["donnees"], avant)
        self.assertEqual(versions[-1]["nature"], "versement_rente")
        self.assertEqual(versions[-1]["donnees"], f)


if __name__ == "__main__":
    unittest.main()
