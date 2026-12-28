"""Effets chroniques : propriétés des modèles, pas résultats cliniques."""
import unittest
from types import SimpleNamespace
from chantier import physiologie as PH,sommeil as SOM,sante as SA

class LongueDuree(unittest.TestCase):
    def test_solaire_deterministe_et_additif(self):
        for debut in (0,10000,50000):
            a=PH.fluence_solaire(71,debut,1440)
            b=sum(PH.fluence_solaire(71,debut+i,60) for i in range(0,1440,60))
            self.assertAlmostEqual(a,b,places=8)
        self.assertLess(PH.transport_reduit(20)[2],PH.transport_reduit(0)[2])
        self.assertGreater(PH.transport_reduit(20)[3],0)
    def test_microgravite_et_reexposition(self):
        c=SimpleNamespace(graine=71,vie={},jour=1)
        p=SA.initialiser(c,"A")
        PH.initialiser(p,30)
        p["environnement"]["gravite"]=0
        PH.accumuler_gravite(p,1440)
        PH.journee(c,"A",p,1440)
        self.assertLess(p["densite_osseuse"],1000)
        self.assertGreater(p["deconditionnement_cardio"],0)
        p["environnement"]["gravite"]=1000
        self.assertLess(PH.facteurs(p)["circulation"],1.)
    def test_sommeil_chronique_metabolique_et_recovery(self):
        p={}
        for d in range(14):
            SOM.avancer(p,d*1440,1200,False)
            SOM.avancer(p,d*1440+1200,240,True)
        charge=p["sommeil"]["charge_metabolique"]
        self.assertGreater(charge,.1)
        dette = p["sommeil"]["dette"]
        # La récupération de la dette précède celle de l'indice métabolique.
        # 14 nuits de 10 h ne remboursent que 28 h sur les 56 h accumulées.
        for d in range(14,56):
            SOM.avancer(p,d*1440,840,False)
            SOM.avancer(p,d*1440+840,600,True)
        self.assertLess(p["sommeil"]["dette"],dette)
        self.assertLess(p["sommeil"]["charge_metabolique"],charge)
    def test_apnee_reduit_sommeil_effectif(self):
        a,b={},{"maladies":[{"type":"apnee_sommeil","gravite":800,"active":True}]}
        SOM.avancer(a,0,480,True)
        SOM.avancer(b,0,480,True)
        self.assertGreater(b["sommeil"]["pression"],a["sommeil"]["pression"])
    def test_thermique_isolation(self):
        a,b={},{}
        PH.temperature(a,0,120)
        PH.temperature(b,0,120,isolation=.5)
        self.assertGreater(b["temperature_centrale"],a["temperature_centrale"])
