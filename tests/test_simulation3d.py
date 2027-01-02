"""Contrats du moteur actif : aucun recours à la simulation 2D."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chantier.spatial3d import Plan3D,Vol3D,Objet,Surface,Cellule,Personne,Effort,AXES,G,ZERO,add,mul,norme
from chantier.simulation3d import Simulation3D,P_NOM
from vaisseau.partie3d import Partie3D


def plan(*coords):
    p=Plan3D();p.budget=10000
    for c in coords:p.cases[c]=Cellule()
    for c,cell in p.cases.items():
        cell.surfaces=[Surface(mul(d,-1)) for d in AXES if add(c,d) not in p.cases]
    return p


class SimulationAutonome(unittest.TestCase):
    def test_decouverte_ressources_et_delestage(self):
        c=(0,0,0);p=plan(c)
        s=Simulation3D(p,Vol3D(1000),{"matiere":2})
        o=Objet("Convertisseur",(-1,0,0),10,"arrime","extension",20,
                capacites={"energie":-4,"production":{"produit":360},"consommation":{"matiere":720}})
        s.poser(c,o);s.avancer(5)
        self.assertEqual(s.stock("produit"),0)
        self.assertEqual(s.machines[o.uid].service,0)
        self.assertEqual(s.vol.masse_seche,1020)
        s.poser(c,Objet("Source",(1,0,0),10,"arrime","extension",10,capacites={"energie":4,"vide":True}))
        s.avancer(10)
        self.assertAlmostEqual(s.stock("produit"),1)
        self.assertAlmostEqual(s.stock("matiere"),0)
        s.avancer(5);self.assertAlmostEqual(s.stock("produit"),1)
        o.actif=False;s.reconcilier();s.alimenter()
        self.assertEqual(s.machines[o.uid].service,0)

    def test_depressurisation_et_reparation(self):
        c=(0,0,0);p=plan(c)
        s=Simulation3D(p,Vol3D(1000),{"air":100,"composants":2})
        self.assertAlmostEqual(s.p(c),P_NOM)
        s.breche(c,(1,0,0));s.avancer(5)
        self.assertLess(s.p(c),P_NOM*.5)
        self.assertTrue(s.alertes)
        avant=s.p(c);s.colmater(c,(1,0,0));self.assertEqual(s.stock("composants"),1)
        s.poser(c,Objet("Recycleur autonome",(-1,0,0),0,"arrime","extension",1,
                       capacites={"air":12,"vide":True}))
        s.avancer(10)
        self.assertGreater(s.p(c),avant)
        self.assertLess(s.stock("air"),100)

    def test_equipage_ordre_et_services(self):
        a,b,c=(0,0,0),(0,1,0),(0,2,0);p=plan(a,b,c)
        p.gens["A"]=Personne("A",a);s=Simulation3D(p,Vol3D(1000),{"rations":2})
        o=Objet("Cuisine nouvelle",(0,-1,0),0,"arrime","extension",1,capacites={"services":{"faim":1}})
        s.poser(c,o);s.vies["A"].faim=.8
        s.ordonner("A",c);s.avancer(1)
        self.assertEqual(p.gens["A"].case,a)
        s.avancer(4)
        self.assertEqual(p.gens["A"].case,c)
        avant=s.stock("rations");s.avancer(10)
        self.assertLess(s.stock("rations"),avant)
        self.assertEqual(s.vies["A"].tache,"faim")

    def _poussee(self,protection):
        c=(0,0,0);p=plan(c);p.gens["A"]=Personne("A",c)
        if protection:
            p.cases[c].objets.append(Objet("Siège test",(1,0,0),0,"renforce","extension",1,
                                             capacites={"retenue_g":3}))
        s=Simulation3D(p,Vol3D(1000,{"essai":1000}))
        s.poser(c,Objet("Moteur",(1,0,0),0,"arrime","extension",1,
                         capacites={"lieu":"exterieur","vide":True,"poussee":90,"ejection":100,"carburant":"essai"}))
        s.tenir((2.7*G,0,0))
        return s

    def test_mise_en_securite_automatique(self):
        s=self._poussee(True);s.avancer(10)
        self.assertEqual(s.plan.gens["A"].protection,"extension")
        self.assertGreater(norme(s.vol.acceleration),2*G)
        self.assertLess(s.vol.ergols["essai"],1000)

    def test_poussee_au_dela_de_douze_g_depend_du_moteur_et_des_ergols(self):
        case = (0, 0, 0)
        simulation = Simulation3D(plan(case), Vol3D(1000, {"essai": 1000}))
        moteur = Objet("Moteur", (1, 0, 0), 0, "renforce", "extension", 1,
                       capacites={"lieu": "exterieur", "vide": True, "poussee": 420,
                                  "ejection": 100, "carburant": "essai"})
        simulation.poser(case, moteur)
        consigne = (14 * G, 0, 0)
        simulation.tenir(consigne)
        simulation.pas_max = .25
        reprise = Simulation3D.importer(json.loads(json.dumps(simulation.exporter())))
        self.assertEqual(reprise.cible_acc, consigne)
        simulation.avancer(1)
        for _ in range(4):
            reprise.avancer(.25)
        for sim in (simulation, reprise):
            self.assertEqual(sim.vol.propre, 1)
            self.assertAlmostEqual(norme(sim.vol.acceleration), 14 * G, delta=.1 * G)
            self.assertLess(sim.vol.ergols["essai"], 1000)
        self.assertAlmostEqual(reprise.vol.ergols["essai"], simulation.vol.ergols["essai"])
        self.assertAlmostEqual(norme(reprise.vol.vitesse), norme(simulation.vol.vitesse))
        simulation.vol.ergols["essai"] = 0
        simulation.avancer(1)
        self.assertEqual(norme(simulation.vol.acceleration), 0)

    def test_deux_types_de_propulseurs_donnent_leur_poussee(self):
        from chantier.capacites3d import fiche
        c=(0,0,0);p=plan(c)
        s=Simulation3D(p,Vol3D(10000,{"fusion":1e6,"liquide":1e6,"gaz":1e6}))
        fusion=Objet("Moteur à fusion",(1,0,0),0,"arrime","moteur",1,capacites={"lieu":"exterieur","vide":True,"axe":[1,0,0]})
        chimique=Objet("Moteur chimique",(-1,0,0),0,"arrime","moteur_chimique",1,capacites={"lieu":"exterieur","vide":True,"axe":[-1,0,0]})
        retro=Objet("Tuyères liquides",(0,1,0),0,"arrime","tuyeres_liquides",1,
                    capacites={"lieu":"exterieur","vide":True,"axe":[0,1,0],"ejection":0.65,"carburant":"liquide"})
        s.poser(c,fusion);s.poser(c,chimique);s.poser(c,retro)
        s.reconcilier()
        par_type={m.objet.type:m for m in s.machines.values()}
        self.assertAlmostEqual(next(p.poussee for p in s.vol.propulseurs if p.source==par_type["moteur"].uid), fiche(fusion)["poussee"]*1000)
        self.assertAlmostEqual(next(p.poussee for p in s.vol.propulseurs if p.source==par_type["moteur_chimique"].uid), fiche(chimique)["jet"]*1000)
        self.assertAlmostEqual(next(p.poussee for p in s.vol.propulseurs if p.source==par_type["tuyeres_liquides"].uid), fiche(retro)["lateral"]*1000)
        s.tenir((0.01,0,0));s.avancer(5)
        self.assertGreater(norme(s.vol.acceleration),0)
        self.assertLess(s.vol.ergols["fusion"]+s.vol.ergols["liquide"],2e6)
        # Réorienter l'objet change l'axe du propulseur, donc le vecteur.
        fusion.capacites["axe"]=[0,1,0]
        s.reconcilier()
        p=next(p for p in s.vol.propulseurs if p.source==par_type["moteur"].uid)
        self.assertEqual(p.axe,(0.0,1.0,0.0))

    def test_un_effort_pose_se_superpose_sans_nouveau_propulseur(self):
        c=(0,0,0);p=plan(c)
        s=Simulation3D(p,Vol3D(10000,{"fusion":1e6}))
        s.poser(c,Objet("Moteur à fusion",(1,0,0),0,"arrime","moteur",1,capacites={"lieu":"exterieur","vide":True,"axe":[1,0,0]}))
        cable=Objet("Câble d'essai",(0,1,0),0,"arrime","extension",1,
                    capacites={"lieu":"exterieur","vide":True,"axe":[0,1,0],"effort":2})
        s.poser(c,cable)
        s.alimenter()
        force,_=s.vol.resultante()
        self.assertGreater(force[1],1000)
        nprop=len(s.vol.propulseurs)
        cable.capacites["axe"]=[0,0,1]
        s.reconcilier();s.alimenter()
        force,_=s.vol.resultante()
        self.assertGreater(force[2],1000)
        self.assertEqual(len(s.vol.propulseurs),nprop)
        s.poser_effort(Effort("voile",(2,0,0),(0,400,0),"essai"))
        copie=Simulation3D.importer(json.loads(json.dumps(s.exporter())))
        self.assertTrue(any(e.source=="essai" for e in copie.vol.efforts))
        self.assertTrue(any(norme(e.poussee)>0 for e in copie.vol.efforts if e.source!="essai"))
        s.vol.efforts.clear();s.reconcilier();s.alimenter()
        self.assertGreater(norme(s.vol.resultante()[0]),0)
        self.assertEqual(len(s.vol.propulseurs),nprop)

    def test_tenir_compense_un_effort_deja_present(self):
        c=(0,0,0);p=plan(c)
        s=Simulation3D(p,Vol3D(10000,{"essai":1e6}))
        s.poser(c,Objet("Moteur",(-1,0,0),0,"arrime","extension",1,
                         capacites={"lieu":"exterieur","vide":True,"poussee":60,"ejection":100,"carburant":"essai","axe":[-1,0,0]}))
        s.poser_effort(Effort("voile",(0,0,0),(20000,0,0),"essai"))
        s.tenir((0,0,0));s.avancer(5)
        self.assertLess(abs(s.vol.acceleration[0]),1e-6)
        self.assertGreater(s.vol.propulseurs[0].gaz,0)
        s.tenir((-0.002,0,0));s.avancer(5)
        self.assertAlmostEqual(s.vol.acceleration[0],-0.002,places=5)

    def test_pas_de_poussee_sans_protection(self):
        s=self._poussee(False);s.avancer(10)
        self.assertEqual(norme(s.vol.vitesse),0)
        self.assertTrue(any("Poussée suspendue" in x for x in s.alertes))
        self.assertEqual(s.vol.ergols["essai"],1000)

    def test_incendie_et_extinction(self):
        c=(0,0,0);p=plan(c);p.gens["A"]=Personne("A",c)
        s=Simulation3D(p,Vol3D(1000),{"extincteur":2})
        s.allumer(c);s.avancer(30)
        self.assertLess(s.stock("extincteur"),2)
        self.assertFalse(s.feux)

    def test_sauvegarde_et_reprise(self):
        s=self._poussee(True);s.avancer(5)
        d=json.loads(json.dumps(s.exporter()));r=Simulation3D.importer(d)
        self.assertEqual(r.commandes,s.commandes)
        self.assertEqual(r.mode,s.mode)
        self.assertEqual(r.plan.gens["A"].protection,s.plan.gens["A"].protection)
        self.assertAlmostEqual(r.vol.propre,s.vol.propre)
        self.assertEqual(set(r.machines),set(s.machines))
        r.avancer(5);s.avancer(5)
        self.assertAlmostEqual(r.vol.ergols["essai"],s.vol.ergols["essai"],places=7)


class PartieActive(unittest.TestCase):
    def test_nouvelle_partie_et_mission(self):
        with patch("chantier.quarts.avancer",side_effect=AssertionError("2D interdit")):
            p=Partie3D.nouvelle("test")
            self.assertEqual(len(p.sim.plan.gens),10)
            self.assertEqual(p.sim.plan.bornes()[0],(-1,3))
            self.assertTrue(all(p.sim.respirable(g.case) for g in p.sim.plan.gens.values()))
            self.assertGreater(len(p.sim.vol.propulseurs),4)
            self.assertEqual(p.offre()["id"],"premiere_parole")
            p.partir();d=p.distance();position=p.sim.vol.position;p.avancer(5)
            self.assertNotEqual(p.sim.vol.position,position)
            self.assertGreater(p.distance(),0)
            self.assertEqual(p.mission["phase"],"route")
            # Fixture : au point d'arrivée, vitesse nulle.
            p.sim.vol.position=tuple(p.mission["cible"])
            p.sim.vol._vitesse(p.vitesse_cible())
            p.avancer(5)
            self.assertEqual(p.mission["phase"],"decision")
            p.choisir(0)
            self.assertEqual(p.lieu,"Lune")
            self.assertEqual(p.acte,1)
            self.assertIn("parole_tenue",p.drapeaux)
            self.assertIsNone(p.mission)

    def test_partie_persistante(self):
        p=Partie3D.nouvelle("test");p.partir();p.navigation(True);p.avancer(5)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"partie.json";p.sauver(f);q=Partie3D.charger(f)
        self.assertEqual(q.mission["contenu"]["id"],p.mission["contenu"]["id"])
        self.assertEqual(q.mission["auto"],True)
        self.assertAlmostEqual(q.sim.vol.propre,p.sim.vol.propre)
        self.assertEqual(q.capitaine,p.capitaine)

    def test_cli_sans_qt(self):
        r = subprocess.run([sys.executable, "-m", "vaisseau", "--help"], capture_output=True, text=True, check=True)
        self.assertIn("--partie", r.stdout)
        self.assertIn("--client {web,bureau}", r.stdout)
        r = subprocess.run([sys.executable, "-m", "chantier", "--help"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


if __name__=="__main__":unittest.main()
