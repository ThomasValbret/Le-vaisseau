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
                             destinataire=TEM.adresse_personnelle(c))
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
        sauve = c.exporter()
        del sauve["capitaine"]["personne_id"]
        c = Carriere.importer(sauve)
        r = c.vie["rapports_bord"]["machines"]
        self.assertNotIn("auteur_id", r)
        avant = deepcopy(c.vie)
        self.assertEqual(TEM.reperes_commandement(c), [])
        self.assertIn("coque non attribuée", str(TEM.archives(c, "machines", 1)))
        self.assertEqual(c.vie, avant)
        F.ranger(c, c.modele, Vaisseau.importer(c.vaisseau.exporter()), "bord")
        F.embarquer(c, c.modele)
        self.assertEqual(TEM.rapports_recus(c, "machines"), [r])
        self.assertNotIn("coque", TEM.rapports_recus(c, "machines")[0])
        self.assertEqual(TEM.reperes_commandement(c), [])


class AcquisitionCoque(unittest.TestCase):
    def test_rapport_ne_recycle_pas_les_memoires_d_une_autre_coque(self):
        from unittest.mock import patch
        from chantier import cameras as CAM
        from vaisseau.jeu import Jeu
        c = Jeu(graine="identites").c
        nom = next(iter(c.equipage))
        gens = c.vie["quarts"]["gens"]
        gens[nom]["case"] = list(gens[c.capitaine["nom"]]["case"])
        coque = F.assurer_coque(c)
        c.vie.setdefault("observations_bord", {}).setdefault(nom, {})["ancienne"] = {
            "coque": "coque-ancienne", "case": [999, 999], "date": HOR.instant(c),
            "feu": True, "degrade": True}
        c.vie.setdefault("mesures_bord", {}).setdefault(nom, {})["navigation"] = {
            "coque": "coque-ancienne", "date": HOR.instant(c), "vitesse_kms": 12345,
            "instrument": "ancien"}
        # Même personne et même canal, mais une inspection sur une autre coque.
        TEM.constater_inspection(c, nom, (1, 2), "capteur", "Constat courant")
        doc = c.vie[TEM.CLE]["documents"][-1]
        doc["coque"] = "coque-ancienne"
        # Le témoin n'acquiert pas de nouvelle mesure à un poste dans cette fixture.
        with patch.object(CAM, "observer_bord", return_value=None):
            CAM.transmettre_rapport(c, nom, "navigation")
            CAM.transmettre_rapport(c, nom, "machines")
        n = TEM.rapports_recus(c, "navigation")[-1]
        m = TEM.rapports_recus(c, "machines")[-1]
        self.assertEqual(n["coque"], coque)
        self.assertEqual(n["mesures"], {})
        self.assertFalse(any(o["case"] == [999, 999] for o in m["observations"]))
        self.assertNotIn("inspections", m)
        self.assertEqual(c.vie["rapports_bord"]["machines"], m)
        self.assertEqual(len(TEM.inspections_connues(c, nom)), 1)
        self.assertEqual(CAM.rapport_bord(c, "machines")["source"], nom)
