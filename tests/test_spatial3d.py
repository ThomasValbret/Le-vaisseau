import json
import math
import unittest
from chantier.spatial3d import *


class Physique3D(unittest.TestCase):
    def test_derivation_relativiste(self):
        v=Vol3D(1e6,{"test":1e9})
        # Test analytique du boost à accélération propre constante.
        v.acceleration=(G,0,0)
        v.u=(C*math.sinh(1),0,0)
        self.assertAlmostEqual(v.gamma,math.cosh(1))
        self.assertLess(norme(v.vitesse),C)
        # Départ sans moteur : dérive, temps propre dilaté.
        v.avancer(10)
        self.assertAlmostEqual(v.temps,10*math.cosh(1),places=7)
        self.assertAlmostEqual(v.position[0],10*C*math.sinh(1),places=5)
        self.assertEqual(v.acceleration,ZERO)

    def test_boost_a_vitesse_relativiste(self):
        p=Propulseur("essai mathématique",ZERO,(1,0,0),2e6*C*.01,C*(1-1e-10),"gaz",0,1)
        v=Vol3D(1e6,{"gaz":1e6},propulseurs=[p])
        v.avancer(20)
        self.assertAlmostEqual(v.vitesse[0]/C,math.tanh(.2),places=5)
        self.assertAlmostEqual(v.temps,math.sinh(.2)/.01,places=3)
        self.assertLess(norme(v.vitesse),C)

    def test_poussee_et_ergols(self):
        p=Propulseur("moteur",ZERO,(-1,0,0),10000,3000,"gaz",0,1)
        v=Vol3D(1000,{"gaz":1000},propulseurs=[p])
        v.avancer(1)
        self.assertLess(v.vitesse[0],0)
        self.assertGreater(v.acceleration[0]*-1,5)
        self.assertGreater(pesanteur(v,ZERO)[0],0)
        self.assertLess(v.ergols["gaz"],1000)
        with self.assertRaises(ValueError): p.regler(1,(0,1,0))

    def test_l_emplacement_et_l_orientation_font_le_vecteur(self):
        # Même poussée, deux orientations : le vecteur suit l'axe de chaque tuyère.
        avant=Propulseur("proue",(0,0,0),(-1,0,0),1000,3000,"gaz",0,1)
        cote=Propulseur("flanc",(0,0,0),(0,1,0),1000,3000,"gaz",0,1)
        v=Vol3D(1000,{"gaz":100},propulseurs=[avant])
        self.assertEqual(v.resultante()[0],(-1000,0,0))
        v.propulseurs=[cote]
        self.assertEqual(v.resultante()[0],(0,1000,0))
        # L'emplacement hors du centre de masse donne le couple, sans changer la force.
        pose=Propulseur("poupe",(4,2,0),(-1,0,0),1000,3000,"gaz",0,1)
        v.propulseurs=[pose];v.centre_masse=(0,0,0)
        force,couple=v.resultante()
        self.assertEqual(force,(-1000,0,0))
        self.assertEqual(couple,(0,0,2000))
        # Une tuyère orientable tourne le vecteur dans son débattement, pas au-delà.
        pose.angle=8
        pose.regler(1,(-1,0.1,0))
        force,_=v.resultante()
        self.assertGreater(force[1],0)
        self.assertLess(force[0],0)
        with self.assertRaises(ValueError):
            pose.regler(1,(0,1,0))

    def test_les_efforts_se_superposent_sans_connaitre_leur_origine(self):
        moteur=Propulseur("moteur",(0,0,0),(-1,0,0),1000,3000,"gaz",0,1)
        v=Vol3D(1000,{"gaz":100},propulseurs=[moteur])
        seul=v.resultante()
        # Un système encore absent se déclare comme un effort : le vol l'additionne.
        v.efforts.append(Effort("voile",(2,0,0),(0,400,0),"essai"))
        force,couple=v.resultante()
        self.assertEqual(force,(-1000,400,0))
        self.assertEqual(couple[2],seul[1][2]+800)
        v.avancer(1)
        self.assertGreater(v.vitesse[1],0)
        self.assertLess(v.vitesse[0],0)
        copie=Vol3D.importer(json.loads(json.dumps(v.exporter())))
        self.assertEqual(len(copie.efforts),1)
        self.assertEqual(copie.efforts[0].poussee,(0,400,0))
        copie.efforts.clear()
        self.assertEqual(copie.resultante()[0][1],0)

        class Cable:
            nom="câble";position=(0,0,0);source=""
            def force(self,vol):
                # Un système encore absent peut lire l'attitude sans changer Vol3D.
                return (0,0,50 if vol.attitude[0]>=0 else -50)
        v.efforts.append(Cable())
        self.assertEqual(v.resultante()[0][2],50)
        v.avancer(1)
        self.assertGreater(v.vitesse[2],0)
        sauve=Vol3D.importer(json.loads(json.dumps(v.exporter())))
        self.assertEqual(sauve.efforts[-1].poussee[2],50)

    def test_couple_sans_translation(self):
        p=Propulseur("gauche",(2,0,0),(0,1,0),100,1000,"gaz",0,1)
        q=Propulseur("droite",(-2,0,0),(0,-1,0),100,1000,"gaz",0,1)
        v=Vol3D(1000,{"gaz":100},(1e4,1e4,1e4),[p,q])
        v.avancer(1)
        self.assertAlmostEqual(norme(v.vitesse),0)
        self.assertGreater(v.omega[2],0)
        self.assertAlmostEqual(hypot(*v.attitude),1)

    def test_orbite_et_chute_libre(self):
        v=Vol3D(1000)
        ch=ChampCentral(3.986004418e14,6371000)
        rayon=6771000
        v.orbite_circulaire(ch,rayon)
        self.assertAlmostEqual(norme(v.vitesse),math.sqrt(ch.mu/rayon),places=6)
        self.assertEqual(pesanteur(v,ZERO),ZERO)
        v.avancer(120)
        self.assertLess(abs(norme(v.position)-rayon),1)
        self.assertEqual(v.acceleration,ZERO)
        self.assertGreater(norme(pesanteur(v,(10,0,0))),0)

    def test_tambour_et_bottes(self):
        v=Vol3D(1000)
        t=Tambour((1,0,0),ZERO,math.sqrt(G/10)*60/(2*math.pi),0,10,5)
        self.assertAlmostEqual(pesanteur(v,(0,10,0),t)[1],G)
        self.assertEqual(pesanteur(v,(6,10,0),t),ZERO)
        p=Plan3D(); p.cases[(0,0,0)]=Cellule(surfaces=[Surface((1,0,0)),Surface((0,1,0),"aluminium")])
        p.gens["A"]=Personne("A",(0,0,0))
        p.orienter("A",(1,0,0),v)
        with self.assertRaises(ValueError): p.orienter("A",(0,1,0),v)
        self.assertEqual(pesanteur(v,ZERO),ZERO)


class Chantier3D(unittest.TestCase):
    def test_un_montage_sangle_tient_sous_une_poussee_de_cote(self):
        """Le signe d'un reste d'arrondi ne doit pas éteindre un réacteur."""
        o=Objet("réacteur",(0,0,1),0,"sanglee")
        for reste in (0.,1e-17,-1e-17):
            self.assertTrue(montage_compatible(o,(.03,0.,reste)))
        self.assertFalse(montage_compatible(o,(0.,0.,.05*G)))   # tiré franchement hors de son sol

    def test_niveaux_passage_et_montage(self):
        p=Plan3D(); p.budget=1000
        p.cases[(0,0,0)]=Cellule(surfaces=[Surface((0,0,1))])
        self.assertEqual(p.ajouter_niveau(2,0),1)
        with self.assertRaises(ValueError): p.chemin((0,0,0),(0,0,1))
        p.ajouter_surface((0,0,1),(0,0,1),ouverture=True)
        self.assertEqual(len(p.chemin((0,0,0),(0,0,1))),2)
        p.ajouter_surface((0,0,0),(1,0,0))
        o=Objet("console",(1,0,0),100,"renforce")
        p.poser((0,0,0),o)
        self.assertEqual(p.budget,810)
        with self.assertRaises(ValueError): p.poser((0,0,0),o)
        copie=Plan3D.importer(json.loads(json.dumps(p.exporter())))
        self.assertEqual(copie.exporter(),p.exporter())

    def test_jet_libre(self):
        p=Plan3D()
        p.cases[(0,0,0)]=Cellule()
        p.cases[(1,0,0)]=Cellule("coque")
        self.assertFalse(p.jet_libre((0,0,0),(-1,0,0)))
        self.assertTrue(p.jet_libre((0,0,0),(1,0,0)))

    def test_sol_et_deplacement_sous_poussee(self):
        p=Plan3D()
        a,b=(0,0,0),(0,1,0)
        p.cases[a]=Cellule(surfaces=[Surface((-1,0,0)),Surface((0,0,1))])
        p.cases[b]=Cellule(surfaces=[Surface((-1,0,0))])
        p.gens["A"]=Personne("A",a)
        v=Vol3D(1000,acceleration=(-G,0,0))
        self.assertTrue(p.risques(v))
        p.orienter("A",(-1,0,0),v)
        self.assertFalse(p.risques(v))
        self.assertEqual(p.appui(p.gens["A"],v),"sol naturel")
        p.déplacer("A",b,v)
        v.acceleration=(-2*G,0,0)
        with self.assertRaises(ValueError):p.déplacer("A",a,v)

    def test_protection(self):
        p=Plan3D(); p.budget=2000
        c=(0,0,0); p.cases[c]=Cellule(surfaces=[Surface((1,0,0))])
        p.gens["A"]=Personne("A",c)
        v=Vol3D(1000,acceleration=(5*G,0,0))
        self.assertTrue(p.risques(v))
        p.poser(c,Objet("caisson",(1,0,0),950,"renforce","caisson"))
        p.attacher("A","caisson")
        self.assertFalse(p.risques(v))
        v.acceleration=(0,5*G,0)
        self.assertTrue(p.risques(v))


if __name__=="__main__": unittest.main()
