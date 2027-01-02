"""S2, vérification distincte des conditions du service avec appareil préparé."""
from tests.test_escale_lunaire import approche
from tests.test_stabilisation_quai import reprendre
from chantier import horloge as H, detours as DT, quarts as Q, objets_bord as OB
from chantier.carriere import Carriere
from vaisseau.partie_hybride import PartieHybride
from objets.atelier import modele
from copy import deepcopy

def essayer(c, situation):
    p=PartieHybride(c)
    plan=modele('eclaireur').exporter()
    plan['id']='temoin'
    c.vie['quarts']['atelier']={'drones':[plan], 'plans':{}}
    p._preparer_drones()
    d=c.vie['drones']['temoin']
    d.update(reserve=0.125,coups={'coque':2})
    for y in (c, reprendre(c)):
        z=PartieHybride(y)
        fiche=z.drones_3d['temoin']
        assert DM._hangar(y,fiche)
        avant=deepcopy(fiche)
        n=OB.nombre(y,'composants')
        t=H.instant(y)
        print(situation,'reprise',y is not c,'quai',DT.port_amarrage(y),'mission',bool(y.mission),'hangar',fiche.get('hangar'),'pièces',n)
        try:
            z.entretenir_drone('temoin')
        except ValueError as e:
            print('refus',e)
            assert fiche==avant and OB.nombre(y,'composants')==n
        else:
            print('consommation', n-OB.nombre(y,'composants'), 'réserve',fiche['reserve'],'coups',fiche['coups'])
            assert n-OB.nombre(y,'composants')==3 and fiche['reserve']>0.125 and not fiche['coups']
        assert H.instant(y)==t

from chantier import bord3d as B3, drones_monde as DM
from tests.test_trajets import partir
c=partir(None)
s=c.vie['solaire']
for phase in ('evasion','spirale','plongee'):
    s.pop(phase,None)
p,v=B3._port(c,'Lune',s['jour0'])
s.update(entraine=True, coupe=3600, position=p, vitesse=v, quai=7)
c.bord3d.vol.position=tuple(p)
c.bord3d.vol._vitesse(tuple(v))
Q.avancer_secondes(c,60)
assert DT.port_amarrage(c)=='Lune' and DT.amarre(c)
essayer(c,'escale')
essayer(Carriere('trace'),'initial')
