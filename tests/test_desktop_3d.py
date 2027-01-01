"""Tests Qt hors écran : vraie géométrie, navigation et import de la partie."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest

try:
    from PySide6.QtWidgets import QApplication, QCheckBox
    from PySide6.QtCore import Qt, QPoint
    from PySide6.QtTest import QTest
    from vaisseau.desktop_3d import Atelier3D,Toile3D,importer_partie
    from vaisseau.desktop_carte3d import FenetreCarte3D,COUCHES
    from vaisseau.jeu import Jeu
except ImportError as e:
    if "PySide6" not in str(e) and "libEGL" not in str(e) and "Qt" not in str(e):
        raise
    QApplication=None

from chantier import bord3d as B3
from chantier import cameras as CAM
from chantier.reseaux import Reseau
from chantier.spatial3d import Plan3D,Cellule,Surface,Vol3D
from chantier.simulation3d import Simulation3D
from vaisseau.partie3d import Partie3D
from vaisseau.partie_hybride import PartieHybride

from .aide import ancien_vaisseau


@unittest.skipIf(QApplication is None,"PySide6 indisponible")
class AtelierQt3D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_import_et_vue(self):
        ancien_vaisseau(self)   # un seul étage : on peut en ajouter un au-dessus
        j=Jeu(accueil=False);e=j.etat()
        p,v=importer_partie(j,e)
        self.assertTrue(p.cases)
        self.assertTrue(v.propulseurs)
        self.assertTrue(p.cases)
        self.assertTrue(any(x.accessible for x in p.cases.values()))
        a=Atelier3D(p,v,partie=Partie3D(Simulation3D(p,v)))
        a.show();self.app.processEvents()
        self.assertFalse(a.toile.grab().isNull())
        a.toile.changer_angle(4)
        a.ajouter_etage()
        self.assertEqual(p.bornes()[2],(0,1))
        self.assertEqual(a.toile.niveau,1)
        a.toile.setFocus()
        QTest.keyClick(a.toile,Qt.Key.Key_Down)
        self.assertEqual(a.toile.niveau,0)
        QTest.keyClick(a.toile,Qt.Key.Key_Right)
        self.assertEqual(a.toile.angle,5)
        self.assertEqual(a.toile.normale,(0,0,-1))
        QTest.keyClick(a.toile,Qt.Key.Key_Up)
        self.assertEqual(a.toile.niveau,0)
        self.assertFalse(a.toile.grab().isNull())
        a.toile.basculer("orbite")
        avant=a.toile.azimut
        point=a.toile.rect().center()
        QTest.mousePress(a.toile,Qt.MouseButton.RightButton,pos=point)
        QTest.mouseMove(a.toile,point+QPoint(40,12))
        QTest.mouseRelease(a.toile,Qt.MouseButton.RightButton,pos=point+QPoint(40,12))
        self.assertNotEqual(a.toile.azimut,avant)
        self.assertFalse(a.toile.grab().isNull())
        a.close()

    def test_decor_detaille(self):
        from vaisseau.desktop_decor3d import meuble,base_face
        from chantier.spatial3d import AXES,Objet,dot
        for n in AXES:
            u,v=base_face(n)
            self.assertEqual(dot(u,n),0);self.assertEqual(dot(v,n),0)
            volumes=[]
            meuble((0,0,0),Objet("Lit",n,0,"arrime","couchette"),n,lambda *x:volumes.append(x))
            self.assertGreater(len(volumes),10)
        p=PartieHybride.nouvelle("decor");a=Atelier3D(p.sim.plan,p.sim.vol,partie=p)
        a.show();self.app.processEvents()
        self.assertEqual(a.toile.mode,"coupe")
        detail=a.toile.grab().toImage()
        a.toile.couche("detail",False);self.app.processEvents()
        simple=a.toile.grab().toImage()
        self.assertNotEqual(detail,simple)
        a.toile.couche("detail",True)
        a.toile.basculer("orbite");self.app.processEvents()
        self.assertFalse(a.toile.grab().isNull())
        a.close()

    def test_rotation_libre_et_parois_reversibles_sans_effet_sur_la_carriere(self):
        partie = PartieHybride.nouvelle("parole")
        fenetre = Atelier3D(partie.sim.plan, partie.sim.vol, partie=partie)
        fenetre.toile.cadrer_interieur()
        fenetre.show()
        self.app.processEvents()
        try:
            toile = fenetre.toile
            avant = partie.c.exporter()
            point = toile.rect().center()
            QTest.mousePress(toile, Qt.MouseButton.RightButton, pos=point)
            QTest.mouseMove(toile, point + QPoint(40, 130))
            QTest.mouseRelease(toile, Qt.MouseButton.RightButton, pos=point + QPoint(40, 130))
            self.assertGreater(toile.elevation, 1.57)
            toile.cadrer_interieur()
            affichage = toile.grab().toImage()
            parois = next(c for c in fenetre.findChildren(QCheckBox) if c.text() == "Masquer les parois")
            parois.click()
            self.assertTrue(toile.masquer_parois)
            self.assertNotEqual(toile.grab().toImage(), affichage)
            polygones = [poly for poly, case in toile._hit if toile.plan.cases[case].accessible]
            self.assertTrue(polygones)
            point = polygones[-1].boundingRect().center().toPoint()
            QTest.mouseClick(toile, Qt.MouseButton.LeftButton, pos=point)
            self.assertIn(toile.selectionnee, toile.plan.cases)
            parois.click()
            self.assertFalse(toile.masquer_parois)
            self.assertEqual(partie.c.exporter(), avant)
        finally:
            fenetre.close()

    def test_textures_et_portraits(self):
        from vaisseau.desktop_textures3d import texture
        from vaisseau.desktop_sprites3d import portrait
        a=texture("acier","#536677","sol",(0,0,0),10)
        b=texture("regolithe","#536677","sol",(0,0,0),3)
        self.assertNotEqual(a,b)
        x=portrait("Maud","machines")
        self.assertEqual((x.width(),x.height()),(12,16))
        self.assertEqual(x,portrait("Maud","machines"))
        self.assertNotEqual(x,portrait("Maud","machines",blesse=True))

    def test_la_carriere_ne_montre_que_ce_que_le_capitaine_voit(self):
        p=PartieHybride.nouvelle("brouillard")
        a=Atelier3D(p.sim.plan,p.sim.vol,partie=p)
        self.assertIsNotNone(a.toile.connus)
        self.assertIn(p.capitaine,a.toile.connus)
        self.assertLessEqual(a.toile.connus,set(p.sim.plan.gens))
        vues,_,_=CAM.regard(p.c)
        cache=next(n for n in p.c.vie["quarts"]["gens"] if n!=p.capitaine)
        loin=next(k for k in p.c.vaisseau.cases if k not in vues)
        p.c.vie["quarts"]["gens"][cache]["case"]=list(loin)
        volume=B3.case_volume(p.c,loin)
        if volume is not None and cache in p.sim.plan.gens:
            p.sim.plan.gens[cache].case=tuple(volume)
        a.synchroniser();a.actualiser()
        self.assertNotIn(cache,a.toile.connus)
        a.personne.setCurrentText(cache)
        self.assertIn("hors de vue",a.info_personne.text())
        self.assertNotIn("santé",a.info_personne.text())
        banc=Atelier3D(p.sim.plan,p.sim.vol,partie=Partie3D(p.sim))
        self.assertIsNone(banc.toile.connus)
        self.assertIsNone(banc.toile.cases_vues)
        a.close();banc.close()

    def test_une_panne_de_conduite_reste_un_diagnostic_du_banc(self):
        plan = Plan3D()
        region = (0, 0, 0)
        plan.cases[region] = Cellule(surfaces=[Surface((0, 0, 1))])
        plan.reseaux = reseau = Reseau()
        de = reseau.ajouter_port("amont", "liquide")
        vers = reseau.ajouter_port("aval", "liquide")
        uid = reseau.ajouter_segment("conduite", "liquide", de, vers, 1, .1, 1)
        reseau.placer(uid, region, region)

        toile = Toile3D(plan, Vol3D(1000))
        self.addCleanup(toile.close)
        toile.animation.stop()
        toile.couche("detail", False)
        toile.carriere = True
        toile.cases_vues = set()
        en_carriere = toile.grab().toImage()
        reseau.segments[uid]["etat"] = 0
        self.assertEqual(toile.grab().toImage(), en_carriere)

        toile.carriere = False
        toile.cases_vues = None
        en_panne = toile.grab().toImage()
        reseau.segments[uid]["etat"] = 1000
        self.assertNotEqual(toile.grab().toImage(), en_panne)

    def test_banc_independant(self):
        p=Plan3D();p.cases[(0,0,0)]=Cellule(surfaces=[Surface((0,0,1))])
        v=Vol3D(1000)
        with self.assertRaises(ValueError):
            Atelier3D(p,v)
        a=Atelier3D(p,v,partie=Partie3D(Simulation3D(p,v)))
        a.pas.setValue(2)
        a.avancer()
        self.assertEqual(a.vol.propre,2)
        self.assertEqual(v.propre,0)
        a.close()


    def test_partie_active_et_horloge(self):
        p=Partie3D.nouvelle("qt")
        a=Atelier3D(p.sim.plan,p.sim.vol,partie=p)
        a.show();self.app.processEvents()
        a.avancer_de(5);a.actualiser()
        self.assertIs(a.vol,p.sim.vol)
        self.assertEqual(p.sim.vol.propre,5)
        self.assertIn("Temps propre 5 s",a.info_sim.text())
        self.assertIn("Première parole",a.info_mission.text())
        self.assertIn("personnel",a.info_repas.text())
        a.executer(lambda:p.sim.regler_repas("collectif"))
        self.assertIn("collectif",a.info_repas.text())
        self.assertFalse(a.toile.grab().isNull())
        a.close()


    def test_carte_native(self):
        p=Partie3D.nouvelle("carte-qt")
        d=FenetreCarte3D(p);d.show();self.app.processEvents()
        self.assertEqual(len(COUCHES),7)
        self.assertTrue(d.toile.donnees["astres"])
        self.assertFalse(d.toile.grab().isNull())
        d.toile.plan("XZ")
        d.couche("orbites",False)
        d.recherche.setText("Terre")
        self.assertGreater(d.resultats.count(),0)
        d.selectionner(d.resultats.item(0))
        self.assertIn("UA",d.fiche.text())
        d.jours.setValue(5);d.actualiser()
        self.assertEqual(d.toile.donnees["projection"],5)
        self.assertFalse(d.toile.grab().isNull())
        d.close()


if __name__=="__main__":unittest.main()
