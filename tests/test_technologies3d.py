import json
import unittest
from chantier.spatial3d import Plan3D,Vol3D,Objet,Surface,Cellule,AXES
from chantier.simulation3d import Simulation3D
from vaisseau.partie3d import Partie3D
from technologies.catalogue import TECHNOS
from technologies.bord import COMPRISE
from chantier import savoir as S


class Effets3D(unittest.TestCase):
    def test_effets_recalcul_et_reprise(self):
        p=Plan3D();p.budget=100
        c=(0,0,0);p.cases[c]=Cellule(surfaces=[Surface(n) for n in AXES])
        s=Simulation3D(p,Vol3D(1000,{"gaz":100}))
        o=Objet("Source",(1,0,0),0,"arrime","extension",1,capacites={"energie":4,"vide":True})
        s.poser(c,o);s.appliquer_technologies({"extension.energie":25})
        self.assertAlmostEqual(s.machines[o.uid].fiche["energie"],5)
        s.reconcilier();s.alimenter()
        self.assertAlmostEqual(s.machines[o.uid].fiche["energie"],5)
        q=Simulation3D.importer(json.loads(json.dumps(s.exporter())))
        self.assertAlmostEqual(q.machines[o.uid].fiche["energie"],5)
        q.appliquer_technologies({})
        self.assertAlmostEqual(q.machines[o.uid].fiche["energie"],4)

    def test_travaux_persistants(self):
        p=Partie3D.nouvelle("tech");p.initialiser_monde()
        # Fixture : technologie connue, non installée et sans cible absente.
        k=next(k for k,t in TECHNOS.items() if t.installation in ("logiciel","reglage") and k not in p.bord.installees
               and not S.cibles(k) and t.heures_installation()>0)
        p.bord.etats[k]=COMPRISE
        p.installer_technologie(k,"Maud")
        self.assertNotIn(k,p.bord.installees)
        self.assertEqual(len(p.installations_3d),1)
        q=Partie3D.importer(json.loads(json.dumps(p.exporter())))
        self.assertEqual(q.installations_3d,p.installations_3d)
        # L'achèvement doit réellement passer par une présence dans l'atelier.
        m=next(m for m in q.sim.machines.values() if m.objet.type=="atelier")
        q.sim.plan.gens["Maud"].case=m.case;q.sim.vies["Maud"].tache="veille"
        q.installations_3d[0]["reste"]=.0001
        q.avancer_technologies(5)
        self.assertIn(k,q.bord.installees)
        self.assertFalse(q.installations_3d)
