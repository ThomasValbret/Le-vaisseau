import json
import unittest

from chantier import commandement as COM
from chantier import personnes as PE
from vaisseau.jeu import Jeu

SECRETS = ("competences", "traits", "confiance", "attirance", "constitution", "religion", "idee", "contact")


class Passerelle(unittest.TestCase):
    def setUp(self):
        self.j = Jeu()
        self.c = self.j.c

    def agir(self, faire, **d):
        return self.j.agir({"type": "commander", "faire": faire, **d})

    def test_l_ecran_ne_dit_rien_de_cache(self):
        e = self.j.etat()
        self.assertTrue(e["passerelle"]["vivier"])
        for x in (*e["passerelle"]["vivier"], *(g["gestion"] or {} for g in e["gens"]), *(g["dossier"] for g in e["gens"])):
            self.assertFalse(set(SECRETS) & set(x))
        json.dumps(e)

    def test_engager_puis_renvoyer(self):
        self.c.credits, self.c.relations["ONU"] = 9999, 50
        x = self.j.etat()["passerelle"]["vivier"][0]
        self.c.vaisseau.somme = lambda k, f=type(self.c.vaisseau).somme, v=self.c.vaisseau: f(v, k) + 20   # assez de couchages
        e = self.agir("engager", id=x["id"])
        self.assertIsNone(e["refus"])
        self.assertIn(x["nom"], [g["nom"] for g in e["gens"]])
        e = self.agir("renvoyer", nom=x["nom"])
        self.assertIsNone(e["refus"])
        self.assertNotIn(x["nom"], [g["nom"] for g in e["gens"]])

    def test_punir_ce_que_l_on_reproche(self):
        PE.manquements(self.c).append({"nom": "Jun", "sorte": "ivresse", "texte": "Jun a pris son quart en état d'ivresse", "jour": self.c.jour})
        e = self.j.etat()
        self.assertTrue(next(g for g in e["gens"] if g["nom"] == "Jun")["gestion"]["manquements"])
        e = self.agir("punir", nom="Jun", peine="blame")
        self.assertIsNone(e["refus"])
        self.assertFalse(e["passerelle"]["manquements"])

    def test_entrainer_et_arreter(self):
        e = self.agir("entrainer", nom="Jun", quoi="constitution")
        g = next(g for g in e["gens"] if g["nom"] == "Jun")
        self.assertEqual(g["gestion"]["entraine"]["reste"], PE.JOURS_ENTRAINEMENT["constitution"])
        self.agir("cesser", nom="Jun")
        self.assertFalse(PE.en_formation(self.c))

    def test_un_poste_ne_s_offre_que_si_le_grade_l_ouvre(self):
        postes = lambda: next(g for g in self.j.etat()["gens"] if g["nom"] == "Maud")["gestion"]["postes"]
        self.assertNotIn("machines", postes())
        self.c.echelon = 2
        self.assertIn("machines", postes())
        self.assertIsNone(self.agir("nommer", nom="Maud", poste="machines")["refus"])
        self.assertEqual(COM.domaine(self.c, "machines")["officier"], "Maud")

    def test_convoquer_c_est_se_parler(self):
        self.j.agir({"type": "homme", "action": "appeler", "nom": "Jun"})
        for _ in range(40):
            if vus := [x for x in self.j.agir({"type": "temps", "n": 5})["evenements"] if x["type"] == "rencontre"]:
                break
        self.assertIn("Jun est devant vous. ", vus[0]["texte"])
        self.assertEqual(self.c.equipage["Jun"]["convoque"], self.c.jour)

    def test_demandes_illisibles(self):
        for d in ({"faire": "rien"}, {"faire": "punir", "nom": "Jun", "peine": "fouet"}, {"faire": "engager", "id": 999}, {"faire": "nommer", "nom": "Jun"}):
            self.assertTrue(self.j.agir({"type": "commander", **d})["refus"])


if __name__ == "__main__":
    unittest.main()
