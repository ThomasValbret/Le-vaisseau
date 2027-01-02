"""Contre-épreuve S2, sur une copie du scénario déjà au dépôt."""
from copy import deepcopy
from tests.test_drones_monde import DronesMonde
from tests.test_stabilisation_quai import reprendre
from chantier import drones_monde as DM, quarts as Q, detours as DT, objets_bord as OB
from vaisseau.partie_hybride import PartieHybride
from vaisseau.jeu import Jeu

j,b,g,d = DronesMonde().situation()
c = j.c
uid = d['id']
g.x, g.y = b.nous.x + .1, b.nous.y
g.vx, g.vy = b.nous.vx, b.nous.vy
b._affecter(g,'bord')
b._etat_drones()
b.rendre()
assert j.agir({'type':'bataille','action':'quitter'})['refus'] is None
assert d['statut']=='déployé'
for nom in ['avant','apres','reprise']:
    if nom=='apres':
        Q.avancer_secondes(c,1)
    elif nom=='reprise':
        c=reprendre(c)
        j=Jeu(carriere=c)
    p=PartieHybride(c,jeu=j)
    d=c.vie['drones'][uid]
    if nom!='avant':
        assert d['statut']=='bord' and not d['vol_autonome']
    def etat():
        return deepcopy(d),OB.nombre(c,'composants')
    avant=etat()
    print(nom,uid,d['statut'],d.get('vol_autonome'),DM._hangar(c,d),bool(c.mission),DT.port_amarrage(c),d['reserve'],avant[1])
    try:
        p.entretenir_drone(uid)
    except ValueError as e:
        print('refus', str(e))
        assert etat()==avant
    else:
        print('entretien',d['reserve'],etat()[1])
