"""S4 · Témoin de présence et d’aptitude sur un patrouilleur. Préparation indépendante."""
from tempfile import TemporaryDirectory
from pathlib import Path
from collections import Counter
import json
from issues import Carriere,T,coque,renforcer
from vaisseau.jeu import Jeu
from chantier import aptitudes as AP, horloge as H, sante as SA, commandement as COM, climat, bord3d as B
c=Carriere("14")
c.rang,c.credits=3,50000
k='assaut'
cl=T._clients(c,T.TYPES[k])[0]
coque(c,'patrouilleur')
renforcer(c,29)
m=T._offre(c,k,cl,ports=['Lune'])
assert not T.obstacles(c,m)
c.choisie=m
j=Jeu(carriere=c)
print(c.graine,c.modele,c.personnes(),c.lieu,m['vers'],m['titre'],c.trajet(m),c.credits)
e=j.agir(dict(type='ligne',ligne='partir'))
print(e.get('refus'),e.get('instant'),e.get('mission',{}).get('titre'))
assert not e['refus']

def lire(j):
    c=j.c
    n=c.capitaine['nom']
    q=c.vie['quarts']['gens']
    nomine=c.successeur()
    def etat(n):
        p=SA.corps(c,n)
        if p is None: return 'absent'
        return SA.signes(c,n)['etat']
    def apte(n):
        return n in q and n not in c.perso['absents'] and not (SA.corps(c,n) or {}).get('hors_bord') and etat(n) not in ('deces','inconscient','absent')
    sim=c.bord3d
    lieu=climat._lieux(c).ou[tuple(q[n]['case'])]
    case=sim.plan.gens[n].case
    return dict(instant=H.instant(c),etat=etat(n),conscience=SA.capacites(c,n)['conscience'],disponible=COM.titulaire_peut_agir(c),
       qui=Counter(map(etat,q)),nomine=etat(nomine) if nomine else None,
       autres_aptes=sum(apte(g) for g in c.equipage),dossier=bool(j.vue_medicale()),
       aptitudes={k:sum(AP.facteur(c,g,k)>0 for g in q if g!=n) for k in ('porter','soigner','pilotage','radio')},
       temperature=round(climat.temperatures(c)[lieu],3),corps=round(SA.corps(c,n)['temperature_centrale'],3),
       o2=round(sim.o2(case)/1000,3),co2=round(sim.co2(case)/1000,3),souffle=B._souffle(sim,case))

for i in range(40):
    t=H.instant(j.c)
    if t >= 799200: break
    e=j.agir(dict(type='temps',secondes=min(86400,799200-t)))
    assert not e['refus'],e['refus']
    assert H.instant(j.c)>t, e.get('avance')
    print(json.dumps(lire(j),ensure_ascii=False),flush=True)
assert H.instant(j.c)==799200
a=lire(j)
print("avant", a,flush=True)
with TemporaryDirectory() as td:
    f=Path(td)/'partie.json'
    assert not j.agir(dict(type='sauver',fichier=str(f)))['refus']
    d=Jeu(f)
    b=lire(d)
    print("après",b,flush=True)
    assert a==b
    assert b['nomine']=='inconscient' and b['qui']=={'inconscient':29}
    assert not b['autres_aptes'] and not any(b['aptitudes'].values())
    assert not b['disponible'] and not b['dossier']
    assert not d.commandement_disponible
    print("Aucun remplaçant apte au relevé, nomination théorique conservée après reprise.")
