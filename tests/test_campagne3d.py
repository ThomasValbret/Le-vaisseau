"""Portage des récits, décisions et besoins : un seul état 3D."""
import json
import unittest
from unittest.mock import patch
from vaisseau.partie3d import Partie3D
from chantier.spatial3d import Plan3D,Vol3D,Cellule,Surface,Objet,Personne,AXES,ZERO
from chantier.simulation3d import Simulation3D
from chantier import histoire as H


def rejoindre(p):
    p.sim.vol.position=tuple(p.mission["cible"])
    p.sim.vol._vitesse(p.vitesse_cible())
    p.avancer(5)


class Campagne3D(unittest.TestCase):
    def test_passagere_condition_et_sauvegarde(self):
        p=Partie3D.nouvelle("suite")
        p.partir();rejoindre(p);p.choisir(1)
        self.assertEqual(p.acte,1)
        self.assertEqual(p.offre()["id"],"la_passagere")
        p.partir()
        self.assertIn("Inès Okonkwo",p.sim.plan.gens)
        rejoindre(p)
        self.assertEqual(p.mission["phase"],"decision")
        self.assertIn("copie",p.mission["contenu"]["etapes"][p.mission["etape"]]["texte"])
        q=Partie3D.importer(json.loads(json.dumps(p.exporter())))
        q.choisir(0);q.avancer(5)
        self.assertEqual(q.mission["etape"],1)
        self.assertTrue(q.refus_choix(0))
        q.choisir(2);q.avancer(5)
        self.assertEqual(q.mission["etape"],2)
        q.choisir(0)
        self.assertEqual(q.acte,2);self.assertEqual(q.lieu,"Mars")
        self.assertNotIn("Inès Okonkwo",q.sim.plan.gens)
        self.assertIn("mediatrice_morte",q.drapeaux)

    def test_escorte_aller_retour(self):
        p=Partie3D.nouvelle("escorte");p.acte=4;p.echelon=2
        p.partir();self.assertEqual(p.mission["phase"],"decision")
        p.choisir(0);rejoindre(p);self.assertEqual(p.mission["etape"],1)
        p.choisir(1);p.avancer(5);self.assertEqual(p.mission["etape"],2)
        p.choisir(1);p.avancer(5)
        self.assertTrue(p.mission["retour"])
        rejoindre(p);self.assertEqual(p.mission["etape"],3)
        p.choisir(0);self.assertEqual(p.acte,5);self.assertIsNone(p.mission)

    def test_monde_heure_inertielle(self):
        p=Partie3D.nouvelle("monde")
        p.initialiser_monde()
        mois=p.monde["mois"]
        p.sim.vol.temps=H.MOIS*86400
        p.avancer_monde()
        self.assertEqual(p.monde["mois"],mois+1)
        self.assertEqual(p.sim.vol.propre,0)
        d=json.loads(json.dumps(p.exporter()))
        q=Partie3D.importer(d)
        self.assertEqual(q.monde["mois"],p.monde["mois"])
        self.assertEqual(q.bord.monde.mois,p.bord.monde.mois)
        self.assertEqual(q.nouvelles_monde(),p.nouvelles_monde())

    def test_poste_et_grade(self):
        p=Partie3D.nouvelle("grade")
        with self.assertRaises(ValueError):p.nommer("navigation","Solène")
        p.partir();rejoindre(p);p.choisir(0)
        p.nommer("navigation","Solène")
        self.assertTrue(p.poste_actif("navigation"))
        self.assertIn("Chef navigateur",p.dossier("Solène")["postes"])
        with self.assertRaises(ValueError):p.promouvoir()
        self.assertEqual(p.echelon,1)


class Nutrition3D(unittest.TestCase):
    def setUp(self):
        p=Plan3D();p.budget=100
        c=(0,0,0);p.cases[c]=Cellule(surfaces=[Surface(n) for n in AXES])
        p.gens["A"]=Personne("A",c)
        self.s=Simulation3D(p,Vol3D(1000),{"rations":2,"supplement:fer":1})
        self.s.poser(c,Objet("Cuisine test",(1,0,0),0,"arrime","extension",1,capacites={"services":{"faim":1}}))
        self.s.poser(c,Objet("Lit test",(-1,0,0),0,"arrime","extension",1,capacites={"services":{"soins":1}}))

    def test_repas_et_reserves(self):
        s=self.s;v=s.vies["A"];v.faim=.8;v.reserves["energie"]=0.
        s.regler_repas("collectif");s.avancer(5)
        self.assertEqual(s.stock("rations"),2)
        s.regler_repas("personnel");s.avancer(10)
        self.assertLess(s.stock("rations"),2)
        self.assertGreater(v.reserves["energie"],0.)
        self.assertNotIn("reserves",s.tableau()["equipage"]["A"])

    def test_diagnostic_et_pharmacie(self):
        s=self.s;v=s.vies["A"];v.carences["fer"]=50
        self.assertFalse(s.carences_connues("A"))
        self.assertIn("fer",s.diagnostiquer("A"))
        s.prescrire("A","fer",2);s.avancer(5)
        self.assertEqual(s.stock("supplement:fer"),0)
        self.assertLess(v.carences["fer"],50)
        self.assertEqual(v.traitements["fer"],1)
        q=Simulation3D.importer(json.loads(json.dumps(s.exporter())))
        self.assertEqual(q.vies["A"].traitements,v.traitements)
        self.assertEqual(q.carences_connues("A"),s.carences_connues("A"))


if __name__=="__main__":unittest.main()
