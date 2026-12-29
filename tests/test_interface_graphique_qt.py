"""Rendus des vrais clients : lisibilité et invariants, sans inventer d'armes."""
import os,unittest
from copy import deepcopy
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PySide6.QtWidgets import QApplication,QComboBox
    from PySide6.QtCore import QRectF
    from vaisseau.desktop_3d import Atelier3D,Toile3D
except ImportError:
    QApplication=None
from vaisseau.partie_hybride import PartieHybride
from vaisseau.lecture_bord import ARMES
from chantier.spatial3d import AXES,dot

@unittest.skipIf(QApplication is None,'Qt indisponible')
class LectureQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.p=PartieHybride.nouvelle('parole')
        self.a=Atelier3D(self.p.sim.plan,self.p.sim.vol,partie=self.p)
        self.a.resize(1600,1000);self.a.show();self.a.horloge.stop();self.a.toile.animation.stop()
        self.app.processEvents();self.addCleanup(self.a.close)
    def test_coupe_par_defaut_montre_la_face_des_meubles(self):
        t=self.a.toile
        faces=[o.face for c,x in t.plan.cases.items() if c[t.axe]==t.niveau for o in x.objets if o.type!='guide_fils']
        self.assertGreater(sum(dot(f,t.normale)>0 for f in faces),sum(dot(f,t.normale)<0 for f in faces))
        self.assertEqual(t.niveau,t.plan.gens[self.p.capitaine].case[t.axe])
    def test_etiquettes_sans_recouvrement_et_capture_reelle(self):
        t=self.a.toile;t.zoom=1.15;t.update();self.app.processEvents()
        self.assertFalse(t.grab().isNull())
        self.assertTrue(t.etiquettes_affichees)
        rectangles=[QRectF(*r) for _,_,r in t.etiquettes_affichees]
        for i,r in enumerate(rectangles):
            self.assertFalse(any(r.intersects(q) for q in rectangles[i+1:]))
    def test_pas_de_creation_ni_deplacement_d_armes_au_rendu(self):
        t=self.a.toile
        def armes():return [(c,o.type,o.face) for c,x in t.plan.cases.items() for o in x.objets if o.type in ARMES]
        avant=armes();self.assertEqual(len(avant),3)
        sauve=deepcopy(self.p.c.exporter())
        t.mode='orbite';t.coque=True;t.isoler=False;t.update();self.app.processEvents();t.grab()
        self.assertEqual(armes(),avant);self.assertEqual(self.p.c.exporter(),sauve)
        self.assertTrue(any(k in ARMES for k,_,_ in t.etiquettes_affichees))
    def test_avarie_cachee_ne_change_pas_le_rendu_nominal(self):
        t=self.a.toile;t.cases_vues=set();t.connus=set();t.couches['equipage']=False
        t.mode='coupe';t.niveau=0;t.zoom=1.1;t.update();self.app.processEvents()
        avant=t.grab().toImage()
        cell=next(x for c,x in t.plan.cases.items() if c[t.axe]==0 and any(o.type=='pilotage' for o in x.objets))
        objet=next(o for o in cell.objets if o.type=='pilotage');objet.etat=80
        t.update();self.app.processEvents()
        self.assertEqual(t.grab().toImage(),avant)
    def test_porte_demande_un_etat_explicite_pas_une_bascule_secrete(self):
        from unittest.mock import patch
        self.a.toile.selectionnee=next(iter(self.p.sim.portes))
        with patch.object(self.p, "porte", return_value="Ordre transmis") as porte:
            self.a.manoeuvrer_porte(False)
            self.assertFalse(porte.call_args.args[1])
        with self.assertRaises(ValueError):
            self.a.basculer_porte()

    def test_noms_qt2d_lisibles_sans_chevauchement(self):
        from vaisseau.desktop import Toile
        toile=Toile();toile.resize(1000,700);toile.show();self.addCleanup(toile.close)
        etat=self.p.raccorder().etat()
        toile._plan(etat, "bord")
        self.app.processEvents()
        noms=toile.etiquettes_personnes
        self.assertTrue(noms)
        self.assertIn(self.p.capitaine,[nom for nom,_ in noms])
        for i,(_,rect) in enumerate(noms):
            self.assertFalse(any(rect.intersects(autre) for _,autre in noms[i+1:]))
        self.assertFalse(toile.grab().isNull())

    def test_combobox_de_commandement_nommees(self):
        p=self.a.panneau_services
        self.assertEqual(p.service.accessibleName(),'Service destinataire')
        self.assertEqual(p.mode.accessibleName(),'Délégation demandée')
        self.assertEqual(p.avis.accessibleName(),'Proposition à arbitrer')
        self.assertEqual(self.a.choix_mission.accessibleName(),'Décision de mission en attente')

if __name__=='__main__':unittest.main()
