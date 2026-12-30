"""K0 — les identités suivent les coques, pas le poste ni le modèle."""
import unittest
from copy import deepcopy
from chantier import flotte as F, temoignages as TEM, horloge as HOR
from chantier.carriere import Carriere
from chantier.vaisseau import Vaisseau, Interdit


class IdentiteCoque(unittest.TestCase):
    def rapport(self, c, feu=False):
        return TEM.recevoir_rapport(c, "machines", {
            "capitaine": c.capitaine["nom"], "auteur": next(iter(c.equipage)),
            "date": HOR.instant(c), "canal": "de vive voix", "mesures": {},
            "observations": [{"case": [1, 2], "date": HOR.instant(c),
                              "feu": feu, "degrade": False}]})

    def test_deux_coques_identiques_ne_se_confondent_pas_et_retour(self):
        c = Carriere("identites")
        c.propriete = "bord"
        premier = self.rapport(c)
        a = F.coque_bord(c)
        nom = premier["auteur"]
        TEM.constater_inspection(c, nom, (1, 2), "capteur", "Ancienne inspection")
        TEM.verser_document(c, "vivres", "rations", "recomptage",
                             {"texte": "Ancien écart", "source": c.capitaine["nom"],
                              "canal": "recomptage", "ecart": 10},
                             destinataire="personne:" + c.capitaine["nom"])
        modele = c.modele
        F.ranger(c, modele, Vaisseau.importer(c.vaisseau.exporter()), "bord")
        b = c.quais[0]["coque_bord"]
        self.assertNotEqual(a, b)
        F.embarquer(c, modele)
        self.assertEqual(F.coque_bord(c), b)
        self.assertEqual(TEM.reperes_commandement(c), [])
        self.assertEqual(TEM.inspections_du_bord(c, nom), [])
        self.assertEqual(len(TEM.inspections_connues(c, nom)), 1)
        self.assertEqual(TEM.rapports_recus(c, "machines"), [premier])
        second = self.rapport(c, True)
        self.assertEqual(second["coque"], b)
        self.assertIn("Coques distinctes", str(TEM.confronter_rapports(c, "machines", 1, 2)))
        self.assertNotIn("divergence (feu", str(TEM.confronter_rapports(c, "machines", 1, 2)))
        self.assertEqual(TEM.reperes_commandement(c)[0]["a"], 2)
        self.assertFalse(TEM.vue_consultation(c, "machines", 1, 1)["joindre"])
        with self.assertRaises(Interdit):
            TEM.joindre_auteur(c, "machines", 1)
        repris = Carriere.importer(c.exporter())
        self.assertEqual(F.coque_bord(repris), b)
        self.assertEqual(repris.quais[0]["coque_bord"], a)
        F.embarquer(repris, modele)
        self.assertEqual(F.coque_bord(repris), a)
        self.assertEqual(TEM.rapports_recus(repris, "machines"), [premier, second])
        self.assertEqual(TEM.reperes_commandement(repris)[0]["a"], 1)
        self.assertEqual(len(TEM.inspections_du_bord(repris, nom)), 1)

    def test_origine_heritee_non_inventee_et_lecture_pure(self):
        c = Carriere("ancienne")
        r = {"capitaine": c.capitaine["nom"], "auteur": next(iter(c.equipage)),
             "date": HOR.instant(c), "canal": "de vive voix", "mesures": {}, "observations": []}
        c.vie["rapports_bord"] = {"machines": r}
        avant = deepcopy(c.vie)
        self.assertEqual(TEM.reperes_commandement(c), [])
        self.assertIn("coque non attribuée", str(TEM.archives(c, "machines", 1)))
        self.assertEqual(c.vie, avant)
        F.ranger(c, c.modele, Vaisseau.importer(c.vaisseau.exporter()), "bord")
        F.embarquer(c, c.modele)
        self.assertEqual(TEM.rapports_recus(c, "machines"), [r])
        self.assertNotIn("coque", TEM.rapports_recus(c, "machines")[0])
        self.assertEqual(TEM.reperes_commandement(c), [])
