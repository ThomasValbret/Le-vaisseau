"""Contrat de temps du jeu : les nouveaux systèmes ne pilotent jamais le temps."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from chantier import familles as F, sante as S, quarts as Q, intendance as I
from chantier.carriere import Carriere

class HorlogeFamilles(unittest.TestCase):
    def setUp(self):
        self.c=Carriere("horloge-familles")
        self.a,self.b=sorted(self.c.equipage)[:2]
        for n,t in ((self.a,"ovocytaire"),(self.b,"spermatique")):
            self.c.equipage[n].update(type_reproductif=t,naissance=self.c.annee()-25)
        Q.activer(self.c)
        with patch.object(F,"probabilites_multiples",return_value=dict(monozygotes=0,dizygotes=0,triples=0,quadruples=0)):
            self.assertTrue(F.debut_grossesse(self.c,self.a,self.b))
    def test_reliquat_persistant(self):
        c=self.c;avant=I.minute(c)
        self.assertEqual(Q.secondes_ecoulees(c,37),0)
        copie=Carriere.importer(c.exporter())
        self.assertEqual(copie.vie["quarts"]["seconde"],37)
        self.assertEqual(Q.secondes_ecoulees(copie,22),0)
        self.assertEqual(Q.secondes_ecoulees(copie,1),1)
        self.assertEqual(copie.vie["quarts"]["seconde"],0)
        self.assertEqual(I.minute(copie),avant)
    def test_cursor_absolu_pas_de_double_avance(self):
        c=self.c;debut=I.minute(c)
        S.avancer(c,5,debut_bord=debut)
        S.avancer(c,5,debut_bord=debut)
        self.assertEqual(S.corps(c,self.a)["minute"],debut+5)
        self.assertEqual(I.minute(c),debut)
    def test_naissance_exacte_dans_escale(self):
        c=self.c;g=F.etat(c)["grossesses"][self.a];debut=I.minute(c)
        # Représenter un travail déjà en cours, avec une échéance dans 7 min.
        g.update(etat="travail",debut=c.jour-266,debut_travail=debut,fin_travail=debut+7)
        with patch.object(F,"_u",return_value=.9):
            c.passer(1)
        self.assertEqual(len(F.presents(c)),1)
        n,e=next(iter(F.presents(c).items()))
        p=S.corps(c,n)
        self.assertEqual(e["minute_naissance"],debut+7)
        self.assertEqual(p["minute"],I.minute(c))
        self.assertEqual(p["arrivee"],debut+7)
        self.assertAlmostEqual(F.age(c,e),(1440-7)/(1440*365.25))
        self.assertEqual(S.corps(c,self.a)["postpartum_jusqua"],debut+7+42*1440)
        S.avancer_jusqua_bord(c,I.minute(c))
        self.assertEqual(len(F.presents(c)),1)
    def test_minuit_sans_voyage(self):
        c=self.c;c.choisie=c.mission_suivante();c.partir()
        q=c.vie["quarts"];q["voyage"]=None
        q["minute"]=1439
        debut=I.minute(c)
        S.avancer_jusqua_bord(c,debut)
        jour=c.jour
        # Le moteur journalier reste celui de carrière. Le test isole les
        # conséquences de navigation, déjà couvertes par les essais historiques.
        with patch("chantier.propulsions.surveiller",side_effect=lambda c:c.mission.update(retard=3)):
            q["minute"]+=1
            Q.franchir_minuit(c)
        self.assertEqual(c.jour,jour+1)
        self.assertEqual(I.minute(c),debut+1)
        self.assertEqual(S.corps(c,self.a)["minute"],debut+1)

    def test_corps_ne_declenche_pas_une_naissance_en_avance(self):
        c=self.c;g=F.etat(c)["grossesses"][self.a];debut=I.minute(c)
        g.update(etat="travail",debut=c.jour-266,debut_travail=debut,fin_travail=debut+2)
        S.avancer(c,2)
        F.actualiser_travail(c)
        self.assertFalse(F.presents(c))
        c.vie["quarts"]["minute"]+=2
        F.actualiser_travail(c)
        self.assertEqual(len(F.presents(c)),1)
    def test_acceleration_avec_enfant(self):
        from chantier import bord3d as B3
        c=self.c;g=F.etat(c)["grossesses"][self.a]
        g["debut"]=c.jour-266
        n=F.naissance(c,g)
        B3.ouvrir(c)
        d=deepcopy(c.exporter())
        x,y=Carriere.importer(deepcopy(d)),Carriere.importer(deepcopy(d))
        depart=I.minute(x)
        Q.avancer(x,3,1);Q.avancer(y,3,30)
        self.assertEqual(I.minute(x),depart+3)
        self.assertEqual(I.minute(x),I.minute(y))
        self.assertEqual(S.corps(x,n),S.corps(y,n))
        self.assertEqual(F.enfants(x)[n],F.enfants(y)[n])
    def test_rappel_drones_consomme_le_temps_accepte(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        from vaisseau.combat3d import Combat3D
        c=self.c;debut=I.minute(c)
        # 37 secondes du combat déjà jouées, puis 23 de récupération.
        Q.secondes_ecoulees(c,37)
        objet=SimpleNamespace(carriere=SimpleNamespace(c=c),fin="croisement",
            flotte=[object()],groupes=[],_drones_amarres=False,
            _mouvement_bord=Mock(),_voler_drones=Mock(),_etat_drones=Mock(),
            p=SimpleNamespace(equipage={}))
        objet._horloge=lambda:Combat3D._horloge(objet)
        Combat3D.rappel_apres_combat(objet,23)
        self.assertEqual(objet._mouvement_bord.call_count,23)
        self.assertEqual(I.minute(c),debut+1)
        self.assertEqual(S.corps(c,self.a)["minute"],debut+1)
        self.assertEqual(c.vie["quarts"]["seconde"],0)
