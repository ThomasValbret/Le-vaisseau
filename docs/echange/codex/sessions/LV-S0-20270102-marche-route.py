from tests.test_trajets import partir
from tests.test_stabilisation_quai import reprendre
from chantier import detours as D, horloge as H
from vaisseau.jeu import Jeu
from math import dist
src=partir("garant")
assert D.port_amarrage(src) is None
def parcours(temps):
    j=Jeu(carriere=reprendre(src))
    for n in temps:
        res=j.agir({'type':'temps','secondes':n})
        assert res['avance']['jouees']==n,res['avance']
    c=j.c
    vues={(r['coque'],r['observateur_id'],k):r['date'] for d in c.vie['observations_bord'].values() for k,r in d.items()}
    print("route",temps,"port",D.port_amarrage(c),H.instant(c),len(vues),max(vues.values()))
    return c,vues
x,a=parcours([1801])
y,b=parcours([1,1800])
print("cases",[n for n,g in x.vie['quarts']['gens'].items() if g['case']!=y.vie['quarts']['gens'][n]['case']], "dates",sum(a[k]!=b[k] for k in a.keys()&b.keys()),"clés uniques",len(a.keys()^b.keys()),"écart centre",dist(x.bord3d.vol.centre_masse,y.bord3d.vol.centre_masse))
