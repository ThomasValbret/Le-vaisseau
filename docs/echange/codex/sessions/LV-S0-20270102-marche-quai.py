"""LV-S0-20270102-marche. Témoin à quai sur la coque de tests, distinct du J51 privé."""
import json, tempfile, subprocess, sys, os, time, math
from pathlib import Path
from tests.test_stabilisation_quai import amarrer
from vaisseau.jeu import Jeu
from chantier import horloge as H, detours as DT, parois as PA

def etat(j):
    c=j.c
    v=c.bord3d.vol
    vues={}
    for nom,obs in c.vie.get('observations_bord',{}).items():
        for k,r in obs.items():
            ident=json.dumps([r['coque'],r['observateur_id'],k])
            assert ident not in vues and r['date']<=H.instant(c)
            vues[ident]=r
    return dict(date=H.instant(c),cases={n:g['case'] for n,g in c.vie['quarts']['gens'].items()},vues=vues,omega=v.omega,attitude=v.attitude,centre=v.centre_masse,plan=PA.centre_vol(c.bord3d.plan),position=v.position,vitesse=v.vitesse,ergols=v.ergols,stock=c.vie['reserves']['ergols'],quai=DT.port_amarrage(c))

def avance(j,n):
    if n:
        reponse=j.agir(dict(type='temps',secondes=n))
        assert reponse['avance']['jouees']==n,(reponse['avance'],reponse.get('refus'),j.evenements[:1])

def sauver(j,f):
    j.agir(dict(type='sauver',fichier=str(f)))
    assert f.exists()

if len(sys.argv)>1:
    f,n,s=sys.argv[1:]
    j=Jeu(fichier=f)
    avance(j,int(n))
    if n=='0':
        Path(s).write_text(json.dumps(etat(j)))
    else:
        sauver(j,Path(s))
    sys.exit()

erreurs=0
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    f=d/'initial.json'
    j=Jeu(carriere=amarrer())
    debut=H.instant(j.c)
    sauver(j,f)
    print('départ',debut,DT.port_amarrage(j.c),flush=True)
    for n in (1801,60,1800,1861):
        for coupe,reprise in [(0,False),(1,False),(30,True)]+([(60,True)] if n>60 else []):
            tic=time.monotonic()
            j=Jeu(fichier=f)
            avance(j,coupe)
            fin=d/f'{n}-{coupe}-fin.json'
            if reprise:
                pause=d/f'{n}-{coupe}-pause.json'
                sauver(j,pause)
                subprocess.run([sys.executable,__file__,str(pause),str(n-coupe),str(fin)],check=True)
            else:
                avance(j,n-coupe)
                sauver(j,fin)
            sortie=d/'mesures.json'
            subprocess.run([sys.executable,__file__,str(fin),'0',str(sortie)],check=True)
            x=json.loads(sortie.read_text())
            if not coupe: ref=x
            a,b=ref['vues'],x['vues']
            delta={k:round(math.dist(x[k],ref[k]),14) for k in ['omega','attitude','centre','plan','position','vitesse']}
            personnes=[k for k in x['cases'] if ref['cases'][k]!=x['cases'][k]]
            dates=sum(a[k]['date']!=b[k]['date'] for k in a.keys()&b.keys())
            plus=len(a.keys()^b.keys())
            retard=x['date']-max(v['date'] for v in b.values())
            autres=[k for k in ['ergols','stock','quai'] if ref[k]!=x[k]]
            ok=not personnes and not autres and a==b and max(delta.values())<1e-12 and x['date']==debut+n and retard==(debut+n)%60 and math.dist(x['centre'],x['plan'])<1e-12
            erreurs+=not ok
            print(n,coupe,'reprise' if reprise else 'continu',len(b),'retard',retard,'dates',dates,'clés ±',plus,personnes,autres,{k:v for k,v in delta.items() if v},'centre-plan',math.dist(x['centre'],x['plan']),ok,round(time.monotonic()-tic,2),flush=True)
print('anomalies',erreurs)
sys.exit(int(bool(erreurs)))
