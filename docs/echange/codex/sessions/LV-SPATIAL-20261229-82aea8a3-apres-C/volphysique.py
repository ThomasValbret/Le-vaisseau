"""S2 : en vol, comparer le même départ sous des commandes distinctes."""
from tests.test_marche_vol import etat, partir, Jeu, reprendre
from chantier import horloge as H
import sys,os,hashlib,json,time
from pathlib import Path
def empreinte(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,allow_nan=False).encode()).hexdigest()

mode=sys.argv[1]
source=reprendre(partir("garant"))
j=Jeu(carriere=source)
initial=etat(source)
debut=time.process_time()
t0=H.instant(source)
coupes={'continu':[], 'depart':[1], 'croisiere':[901], 'reprise':[30,930]}[mode]
for t in [*coupes,1801]:
    dt=t+t0-H.instant(j.c)
    assert j.avancer_secondes(dt)['avance']['jouees']==dt
    if t<1801 and mode!='depart':
        j=Jeu(carriere=reprendre(j.c))
    print(mode,t, time.process_time()-debut, j.c.bord3d.vol.ergols)
final=etat(j.c)
assert final["temps"]==t0+1801 and final["ergols"]["gaz"]<initial["ergols"]["gaz"]
vues=final.pop("observations")
final['observations']=sorted((list(k),d) for k,d in vues.items())
print(mode, len(vues), empreinte(final))
Path(os.environ['P'],mode+'.json').write_text(json.dumps(final,sort_keys=True,allow_nan=False))
